"""Contrats du canal local et des refus avant toute écriture CAO."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
link=load('direct_link','plugin/passerelle_fusion/direct_link.py')

class DirectTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.manifest=self.root/'retour_fusion.json';self.manifest.write_text('{}')
    def session(self,name='a',heartbeat=None):
        p=self.root/name;p.mkdir()
        link.write_json(p/'session.json',dict(protocol=1,id=name,token='test',heartbeat=time.time() if heartbeat is None else heartbeat))
        return p
    def test_discovery_refuses_stale_and_ambiguous(self):
        self.session(heartbeat=0)
        with self.assertRaises(ValueError): link.discover(self.root)
        self.session('b'); self.assertEqual(link.discover(self.root)[1]['id'],'b')
        self.session('c')
        with self.assertRaises(ValueError): link.discover(self.root)
    def test_exclusive_claim_survives_new_client(self):
        self.session(); a=link.submit(self.manifest,self.root); b=link.submit(self.manifest,self.root)
        self.assertNotEqual(a['id'],b['id'])
        link.claim(self.manifest,a['id'])
        with self.assertRaises(FileExistsError): link.claim(self.manifest,b['id'])
        with self.assertRaises(ValueError): link.submit(self.manifest,self.root)
    def test_timeout_does_not_remove_request(self):
        self.session(); pending=link.submit(self.manifest,self.root);pending['deadline']=0
        self.assertFalse(link.response(pending)['ok'])
        self.assertTrue((Path(pending['folder'])/(pending['id']+'.request')).exists())
    def test_unreadable_response_still_times_out(self):
        self.session(); pending=link.submit(self.manifest,self.root)
        (Path(pending['folder'])/(pending['id']+'.response')).write_text('{broken')
        self.assertIsNone(link.response(pending))
        pending['deadline']=0
        self.assertFalse(link.response(pending)['ok'])
    def receiver(self):
        core=types.ModuleType('adsk.core');core.CustomEventHandler=object
        core.DialogResults=types.SimpleNamespace(DialogYes=1)
        core.MessageBoxButtonTypes=types.SimpleNamespace(YesNoButtonType=1)
        electron=types.ModuleType('adsk.electron');electron.Board=types.SimpleNamespace(cast=lambda x:x);electron.Units=None
        adsk=types.ModuleType('adsk');adsk.core=core;adsk.electron=electron
        package=types.ModuleType('direct_test_package');package.__path__=[]
        engine=types.ModuleType('direct_test_package.engine');self.applied=[]
        def apply(board,path,units):
            self.applied.append(str(path));return dict(success=True,verified=True,rollback_verified=False)
        engine.apply_return=apply
        modules={'adsk':adsk,'adsk.core':core,'adsk.electron':electron,'direct_test_package':package,
                 'direct_test_package.direct_link':link,'direct_test_package.engine':engine}
        with patch.dict(sys.modules,modules):
            module=load('direct_test_package.receiver','fusion/PasserelleNovember/receiver.py')
        r=module.Receiver.__new__(module.Receiver);r.busy=False;r.session=dict(id='a',token='test')
        self.doc=types.SimpleNamespace(name='COPIE');self.board=types.SimpleNamespace(executeCommands=True)
        self.ui=types.SimpleNamespace(activeCommand='',messageBox=lambda *args:1)
        r.app=types.SimpleNamespace(activeDocument=self.doc,activeProduct=self.board,userInterface=self.ui)
        return r
    def request(self):
        return dict(session='a',token='test',id='x',deadline=time.time()+180,manifest=str(self.manifest),sha256=link.digest(self.manifest))
    def test_cancel_never_applies_or_claims(self):
        r=self.receiver();self.ui.messageBox=lambda *args:0
        self.assertTrue(r.handle(self.request())['cancelled'])
        self.assertEqual(self.applied,[]);self.assertFalse(link.claim_path(self.manifest).exists())
    def test_changed_target_during_confirmation_refused(self):
        r=self.receiver()
        def confirm(*args): r.app.activeDocument=object();return 1
        self.ui.messageBox=confirm
        with self.assertRaisesRegex(ValueError,'PCB actif'):r.handle(self.request())
        self.assertEqual(self.applied,[])
    def test_success_and_duplicate_apply_once(self):
        r=self.receiver();self.ui.activeCommand='Electron::Group'
        req=self.request();self.assertTrue(r.handle(req)['ok'])
        with self.assertRaisesRegex(ValueError,'double'):r.handle(req)
        self.assertEqual(len(self.applied),1)
    def test_busy_expired_and_modified_refused(self):
        r=self.receiver();req=self.request();r.busy=True
        with self.assertRaisesRegex(ValueError,'en cours'):r.handle(req)
        r.busy=False;req['deadline']=0
        with self.assertRaisesRegex(ValueError,'expirée'):r.handle(req)
        req=self.request();self.manifest.write_text('{"changed":true}')
        with self.assertRaisesRegex(ValueError,'changé'):r.handle(req)
        self.assertEqual(self.applied,[])

if __name__=='__main__':unittest.main()
