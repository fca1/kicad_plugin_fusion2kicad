"""Contrôles de transfert, de refus et d'empilements synthétiques 4/6 couches."""
import base64
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.regles_fusion_kicad import transfer, mm
from server import transfer_rules, ConversionError


class RulesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.brd = ROOT/'inputs/cube_pcb1/original.brd'
        self.pcb = ROOT/'inputs/cube_pcb1/route.kicad_pcb'
        self.pro = ROOT/'inputs/cube_pcb1/source.kicad_pro'

    def run_transfer(self, **changes):
        options = dict(brd_path=self.brd, pcb_path=self.pcb, pro_path=self.pro, output=self.folder/'out', name='test')
        options.update(changes)
        return transfer(**options)

    def test_actual_board_classes_and_source_preservation(self):
        sources = {p:p.read_bytes() for p in (self.brd,self.pcb,self.pro)}
        report = self.run_transfer()
        project = json.loads((self.folder/'out/test.kicad_pro').read_text(encoding='utf-8'))
        nc = {c['name']:c for c in project['net_settings']['classes']}
        self.assertEqual(nc['BIG_POWER']['track_width'], .8)
        self.assertEqual(nc['POWER']['track_width'], .5)
        self.assertEqual(nc['FSIGNAL']['track_width'], .1524)
        self.assertEqual(nc['Default']['via_diameter'], .5)
        self.assertEqual(nc['Default']['via_drill'], .3)
        self.assertEqual(report['board_rules_after']['min_copper_edge_clearance'], .3)
        self.assertEqual(report['board_rules_after']['min_hole_to_hole'], .254)
        self.assertEqual(report['nets'], 51)
        self.assertEqual(report['net_mapping']['!CMD_RESET'], '~{CMD_RESET}')
        self.assertEqual((self.folder/'out/test.kicad_pcb').read_bytes(), sources[self.pcb])
        for path, data in sources.items(): self.assertEqual(path.read_bytes(), data)
        self.assertIn('dpGapFactor', report['untranslated_rules'])
        self.assertIn('min_hole_clearance', report['board_rules_before'])

    def test_wrong_connectivity_refused(self):
        text = self.pcb.read_text(encoding='utf-8').replace('(net "DRIVE_IRQ")','(net "WRONG")',1)
        path = self.folder/'wrong.kicad_pcb'; path.write_text(text,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Connectivité'):
            self.run_transfer(pcb_path=path)
        self.assertFalse((self.folder/'out').exists())

    def test_custom_rules_and_nonempty_destination_refused(self):
        dru = self.folder/'source.kicad_dru'
        dru.write_text('(version 1)\n(rule "custom" (constraint clearance (min 1mm)))')
        with self.assertRaisesRegex(ValueError,'personnalisées'):
            self.run_transfer(dru_path=dru)
        self.run_transfer()
        with self.assertRaisesRegex(ValueError,'vide'):
            self.run_transfer()

    def multilayer(self, count):
        ids = [1,2,15,16] if count == 4 else [1,2,3,14,15,16]
        tree = ET.parse(self.brd)
        tree.find('./drawing/board/designrules/param[@name="layerSetup"]').set('value','('+'*'.join(map(str,ids))+')')
        brd = self.folder/f'{count}.brd'; tree.write(brd,encoding='utf-8')
        text = self.pcb.read_text(encoding='utf-8')
        marker = '(layers\n'
        self.assertIn(marker,text)
        additions = ''.join(f'\t\t({2*i+2} "In{i}.Cu" signal)\n' for i in range(1,count-1))
        text = text.replace(marker,marker+additions,1)
        # Placer une piste sur une couche interne pour contrôler une vraie sortie.
        start = text.index('(segment')
        text = text[:start]+text[start:].replace('(layer "F.Cu")','(layer "In1.Cu")',1)
        pcb = self.folder/f'{count}.kicad_pcb'; pcb.write_text(text,encoding='utf-8')
        return brd, pcb, ids

    def test_four_and_six_layers_rules_and_return(self):
        for count in (4,6):
            with self.subTest(count=count):
                brd,pcb,ids = self.multilayer(count)
                report = self.run_transfer(brd_path=brd,pcb_path=pcb,output=self.folder/f'rules{count}')
                self.assertEqual(list(report['layers'].values()),ids)
                output = self.folder/f'return{count}'
                args = [sys.executable,'-X','utf8',str(ROOT/'tools/kicad_routage_vers_fusion.py'),str(pcb),str(brd),'--output',str(output),'--name','test','--prepare-only']
                result = subprocess.run(args,capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(result.returncode,0,result.stderr)
                verify = subprocess.run([sys.executable,str(ROOT/'tools/verifier_script_routage.py'),str(output)],capture_output=True,text=True)
                self.assertEqual(verify.returncode,0,verify.stderr)
                code = (output/'test_pistes_vias.ulp').read_text()
                self.assertIn("LAYER 'Route2'",code)
                self.assertIn('layerFound != 1',code)
                self.assertIn('117 vias',code)

    def test_blind_via_and_mismatched_stack_refused(self):
        text = self.pcb.read_text(encoding='utf-8').replace('(via\n','(via blind\n',1)
        path = self.folder/'blind.kicad_pcb';path.write_text(text,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'traversants'):
            self.run_transfer(pcb_path=path)
        brd,pcb,_ = self.multilayer(4)
        with self.assertRaisesRegex(ValueError,'Empilements incompatibles'):
            self.run_transfer(brd_path=brd)

    def test_units_and_pairwise_majorant(self):
        self.assertEqual(mm('6mil'),.1524)
        self.assertEqual(mm('0.1inch'),2.54)
        for bad in ('nan','-1','1oops'):
            with self.assertRaises(ValueError): mm(bad)
        tree = ET.parse(self.brd)
        cls = tree.find('./drawing/board/classes/class[@number="1"]')
        ET.SubElement(cls,'clearance',{'class':'2','value':'0.7'})
        brd = self.folder/'pairs.brd';tree.write(brd,encoding='utf-8')
        report = self.run_transfer(brd_path=brd)
        values = {r['class']:r['after']['clearance'] for r in report['classes']}
        self.assertEqual(values['BIG_POWER'],.7)
        self.assertEqual(values['POWER'],.7)
        self.assertTrue(any('Matrice' in w for w in report['warnings']))

    def test_server_package_and_custom_rules_declaration(self):
        payload = {'name':'test','no_custom_rules':True}
        for key,path in [('brd',self.brd),('kicad',self.pcb),('project',self.pro)]:
            payload[key]={'name':path.name,'data':base64.b64encode(path.read_bytes()).decode()}
        result = transfer_rules(payload,self.folder/'jobs')
        self.assertEqual(len(result['downloads']),6)
        self.assertTrue((self.folder/'jobs'/result['id']/'ready.json').exists())
        payload['no_custom_rules']=False
        with self.assertRaisesRegex(ConversionError,'confirmez'):
            transfer_rules(payload,self.folder/'jobs')


if __name__ == '__main__': unittest.main()
