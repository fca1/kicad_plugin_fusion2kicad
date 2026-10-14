"""Vérifications du parcours HTTP réel : conversion, options, refus et téléchargements."""
import base64
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import LocalServer
from tests.junction_fixture import connected_fixture


class WebConversionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.server = LocalServer(0, Path(cls.temp.name))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.temp.cleanup()

    def request(self, path, payload=None, headers=None):
        values = {'Origin':self.base}
        if payload is not None:
            values['Content-Type']='application/json'
        values.update(headers or {})
        req = Request(self.base+path, json.dumps(payload).encode() if payload is not None else None, headers=values)
        try:
            response = urlopen(req, timeout=90)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read()

    def sample(self, **options):
        status, _, body = self.request('/api/example')
        self.assertEqual(status,200)
        value = json.loads(body)
        value['kicad']['data'] = base64.b64encode(connected_fixture(base64.b64decode(value['kicad']['data']).decode('utf-8')).encode()).decode()
        value['options']={'name':'test_carte', **options}
        return value

    def test_rules_http_and_zip(self):
        payload = self.sample()
        source = Path(__file__).resolve().parents[1]/'inputs/cube_pcb1/source.kicad_pro'
        payload.update(name='regles', no_custom_rules=True,
                       project={'name':source.name,'data':base64.b64encode(source.read_bytes()).decode()})
        status, _, data = self.request('/api/rules',payload)
        self.assertEqual(status,200,data)
        result = json.loads(data)
        self.assertEqual(result['report']['nets'],51)
        status, _, data = self.request(result['downloads']['livrables.zip'])
        self.assertEqual(status,200)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(len(z.namelist()),5)
            self.assertEqual(z.read('regles.kicad_pcb'),base64.b64decode(payload['kicad']['data']))
            project = json.loads(z.read('regles.kicad_pro'))
            self.assertEqual(len(project['net_settings']['netclass_patterns']),51)
        payload['project']['data']=base64.b64encode(b'{}').decode()
        status,_,_=self.request('/api/rules',payload)
        self.assertEqual(status,422)

    def test_prepare_download_and_geometry(self):
        status, _, body = self.request('/api/convert',self.sample())
        self.assertEqual(status,200,body)
        result=json.loads(body)
        self.assertEqual(result['report']['segments_kicad'],608)
        self.assertEqual(result['report']['vias_kicad'],117)
        self.assertEqual(result['report']['pads_checked'],288)
        self.assertTrue(result['verification']['checks_passed'])
        self.assertEqual(len(result['report']['via_fabrication_flags_not_transferred']),2)
        status, headers, data=self.request(result['downloads']['livrables.zip'])
        self.assertEqual(status,200)
        self.assertIn('attachment',headers['Content-Disposition'])
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(len(z.namelist()),5)
            self.assertFalse(any(name.endswith(('.brd','.kicad_pcb')) for name in z.namelist()))
            ulp=z.read('test_carte_pistes_vias.ulp').decode()
            self.assertTrue(ulp.rstrip().endswith('exit(0);'))
            self.assertNotIn('exit("SCRIPT',ulp)
            self.assertIn(' ROUND 1-%d STOP ',ulp)
        status,_,_=self.request('/api/jobs/'+result['id']+'/original.brd')
        self.assertEqual(status,404)

    def test_historical_contacts_warn_and_publish_an_ulp(self):
        status, _, body = self.request('/api/example')
        payload = json.loads(body)
        payload['options'] = {'name':'contacts_non_resolus'}
        status, _, body = self.request('/api/convert',payload)
        self.assertEqual(status,200,body)
        result = json.loads(body)
        self.assertTrue(result['report']['covered_neckdowns'] or result['report']['unresolved_junctions'])
        self.assertTrue(result['report']['warnings'])
        self.assertTrue(result['verification']['checks_passed'])
        status, _, ulp = self.request(result['downloads']['contacts_non_resolus_pistes_vias.ulp'])
        self.assertEqual(status,200)
        self.assertIn(b'output(scriptPath',ulp)

    def test_execute_option_and_mask(self):
        status,_,body=self.request('/api/convert',self.sample(action='execute',preserve_mask=False))
        self.assertEqual(status,200,body)
        result=json.loads(body)
        _,_,ulp=self.request(result['downloads']['test_carte_pistes_vias.ulp'])
        self.assertIn(b'exit("SCRIPT',ulp)
        self.assertNotIn(b' ROUND 1-%d STOP ',ulp)
        self.assertFalse(result['report']['options']['prepare_only'])
        self.assertFalse(result['report']['options']['preserve_via_mask'])

    def test_strict_policy_refuses_and_no_download_manifest(self):
        before=set(Path(self.temp.name).glob('*/ready.json'))
        status,_,body=self.request('/api/convert',self.sample(via_policy='strict'))
        self.assertEqual(status,422)
        self.assertIn('capping/filling',json.loads(body)['error'])
        self.assertEqual(set(Path(self.temp.name).glob('*/ready.json')),before)

    def test_shifted_pad_refused(self):
        payload=self.sample()
        text=base64.b64decode(payload['kicad']['data']).decode('utf-8')
        self.assertIn('(at 70.0311 97.3936)',text)
        payload['kicad']['data']=base64.b64encode(text.replace('(at 70.0311 97.3936)','(at 71.0311 97.3936)',1).encode()).decode()
        status,_,body=self.request('/api/convert',payload)
        self.assertEqual(status,422)
        self.assertIn('TP407',json.loads(body)['error'])

    def test_invalid_inputs_and_options(self):
        for change in [{'options':{'name':'../../sortie'}},{'brd':{'name':'incorrect.brd','data':'??'}},{'options':{'action':'inconnu'}},{'kicad':{'name':'mauvais.txt','data':'AA=='}}]:
            with self.subTest(change=change):
                payload=self.sample();payload.update(change)
                status,_,_=self.request('/api/convert',payload)
                self.assertEqual(status,422)
        status,_,_=self.request('/api/convert',{'options':{},'kicad':{'name':'a.kicad_pcb','data':base64.b64encode(b'bad').decode()},'brd':{'name':'b.brd','data':base64.b64encode(b'bad').decode()}})
        self.assertEqual(status,422)

    def test_local_origin_and_paths(self):
        for headers in [{'Origin':'https://example.org'},{'Host':'example.org'},{'Sec-Fetch-Site':'cross-site'}]:
            status,_,_=self.request('/api/health',headers=headers)
            self.assertEqual(status,403)
        for path in ['/../AGENTS.md','/inputs/cube_pcb1/original.brd','/api/jobs/../server.py']:
            status,_,_=self.request(path)
            self.assertEqual(status,404)
        status,headers,body=self.request('/')
        self.assertEqual(status,200)
        self.assertIn(b'PCB KiCad',body)
        self.assertIn("frame-ancestors 'none'",headers['Content-Security-Policy'])


if __name__=='__main__':
    unittest.main()
