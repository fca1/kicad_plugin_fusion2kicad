"""Contrôles empêchant un routage aminci ou une cible périmée d'être appliqués."""
from pathlib import Path
import importlib
import json
import os
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch, Mock

from tools.build_plugin import build
try:
    import pcbnew
except ImportError:
    pcbnew = None

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(pcbnew, 'Python KiCad requis')
class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in list(sys.modules):
            if name=='passerelle_fusion' or name.startswith('passerelle_fusion.'):
                del sys.modules[name]
        package = build(self.root/'bundle')
        sys.path.insert(0, str(package.parent)); self.addCleanup(sys.path.remove,str(package.parent))
        self.workflow = importlib.import_module('passerelle_fusion.workflow')

    def test_dimensions_include_every_track_and_via(self):
        path=self.root/'sample.kicad_pcb'
        path.write_text('(kicad_pcb (segment (net "POWER") (width 0.2)) (via (net "POWER") (size 0.5) (drill 0.2)))')
        report={'classes':[{'class':'POWER','after':dict(track_width=.5,clearance=.2,via_diameter=.6,via_drill=.3)}],
                'assignments':[{'pattern':'POWER','netclass':'POWER'}]}
        checked=self.workflow.audit_dimensions(path,report)
        self.assertFalse(checked['conforme']);self.assertEqual(len(checked['ecarts']),3)
        path.write_text('(kicad_pcb (segment (net "POWER") (width 0.5)) (via (net "POWER") (size 0.6) (drill 0.3)))')
        self.assertTrue(self.workflow.audit_dimensions(path,report)['conforme'])
        path.write_text('(kicad_pcb (segment (net "UNKNOWN") (width 1)))')
        self.assertFalse(self.workflow.audit_dimensions(path,report)['conforme'])

    def test_stale_bridge_never_submits_request(self):
        client=importlib.import_module('passerelle_fusion.bridge_client')
        (self.root/'session.json').write_text(json.dumps({'heartbeat':time.time()-60,'id':'old','token':'old'}))
        with patch.object(client,'bridge_root',return_value=self.root):
            with self.assertRaisesRegex(ValueError,'inactive'):
                client.request('apply',{})
        self.assertFalse((self.root/'old').exists())

    def test_automatic_open_uses_board_and_keeps_current_editor(self):
        project=self.root/'result.kicad_pro';project.write_text('{}')
        project.with_suffix('.kicad_pcb').write_text('(kicad_pcb)')
        editor=self.root/'pcbnew.exe';editor.write_text('test')
        with patch.object(self.workflow,'find_cli',return_value=self.root/'kicad-cli.exe'), patch.object(self.workflow.subprocess,'Popen') as popen:
            self.workflow.open_board(pcbnew,project)
            self.assertEqual(popen.call_args.args[0],[str(editor),str(project.with_suffix('.kicad_pcb'))])
            self.assertNotIn('PASSERELLE_FUSION_KRT_BOARD',popen.call_args.kwargs['env'])
            self.workflow.open_board(pcbnew,project,with_krt=True)
            self.assertEqual(popen.call_args.kwargs['env']['PASSERELLE_FUSION_KRT_BOARD'],
                             str(project.with_suffix('.kicad_pcb').resolve()))
            self.assertNotIn('PASSERELLE_FUSION_KRT_BOARD',os.environ)

    def test_prepare_for_dialog_imports_rules_without_routing(self):
        with patch.object(self.workflow,'find_krt',return_value=self.root), patch.object(self.workflow,'run_process') as run:
            result=self.workflow.prepare_for_krt(pcbnew,self.root,str(ROOT/'inputs/cube_pcb1/original.brd'))
            run.assert_not_called()
        self.assertTrue(result['open_krt'])
        board=pcbnew.LoadBoard(str(Path(result['target']).with_suffix('.kicad_pcb')))
        self.assertGreater(len(list(board.GetFootprints())),0)
        source=ET.parse(ROOT/'inputs/cube_pcb1/original.brd').getroot()
        copper=[w for w in source.findall('./drawing/board/signals/signal/wire') if w.get('layer') in ('1','16')]
        vias=source.findall('./drawing/board/signals/signal/via')
        self.assertEqual(len(list(board.GetTracks())),len(copper)+len(vias))
        report=json.loads((Path(result['target']).parent/'rapport_regles.json').read_text(encoding='utf-8'))
        self.assertEqual(len(report['assignments']),51)

    def test_dialog_waits_for_correct_editor_and_consumes_request_once(self):
        dialog=importlib.import_module('passerelle_fusion.krt_dialog')
        target=self.root/'target.kicad_pcb'
        board=Mock();board.GetFileName.return_value=str(self.root/'other.kicad_pcb')
        window=Mock();window.IsShown.return_value=True
        with patch.dict(os.environ,{dialog.ENVIRONMENT_KEY:str(target)}), patch.object(dialog.wx,'CallLater') as later, patch.object(dialog.pcbnew,'GetBoard',return_value=board), patch.object(dialog.wx,'GetTopLevelWindows',return_value=[window]), patch.object(dialog,'show_krt') as show:
            dialog.schedule_requested_dialog()
            self.assertNotIn(dialog.ENVIRONMENT_KEY,os.environ)
            callback=later.call_args.args[1]
            callback();show.assert_not_called()
            board.GetFileName.return_value=str(target)
            later.call_args.args[1]();show.assert_called_once()
            count=later.call_count
            dialog.schedule_requested_dialog()
            self.assertEqual(later.call_count,count)
        self.assertEqual(json.loads(target.with_suffix('.krt-dialog.json').read_text())['state'],'dialogue_closed')

    def test_dialog_timeout_never_opens_on_another_board(self):
        dialog=importlib.import_module('passerelle_fusion.krt_dialog')
        target=self.root/'target.kicad_pcb'
        with patch.dict(os.environ,{dialog.ENVIRONMENT_KEY:str(target)}), patch.object(dialog.wx,'CallLater') as later, patch.object(dialog.pcbnew,'GetBoard',return_value=None), patch.object(dialog.wx,'GetTopLevelWindows',return_value=[]), patch.object(dialog,'show_krt') as show, patch.object(dialog.wx,'MessageBox'), patch.object(dialog.time,'monotonic',side_effect=[0,61]):
            dialog.schedule_requested_dialog();later.call_args.args[1]()
            show.assert_not_called()
        self.assertEqual(json.loads(target.with_suffix('.krt-dialog.json').read_text())['state'],'timeout')

    def test_bad_dimensions_prevent_any_apply_request(self):
        job=self.root/'job';job.mkdir()
        snapshot=job/'board.kicad_pcb';snapshot.write_text('(kicad_pcb (segment (net "POWER") (width 0.2)))')
        rules={'classes':[{'class':'POWER','after':dict(track_width=.5,clearance=.2,via_diameter=.6,via_drill=.3)}],
                'assignments':[{'pattern':'POWER','netclass':'POWER'}]}
        with patch.object(self.workflow,'export_source',return_value={'path':str(job/'source.brd')}), patch.object(self.workflow,'import_board'), patch.object(self.workflow,'transfer',return_value=rules), patch.object(self.workflow,'request') as request:
            with self.assertRaisesRegex(ValueError,'plus petits'):
                self.workflow.apply_to_fusion(pcbnew,job,snapshot)
            request.assert_not_called()

    def test_drc_errors_prevent_any_apply_request(self):
        job=self.root/'job';job.mkdir()
        snapshot=job/'board.kicad_pcb';snapshot.write_text('(kicad_pcb)')
        with patch.object(self.workflow,'export_source',return_value={'path':str(job/'source.brd')}), patch.object(self.workflow,'import_board'), patch.object(self.workflow,'transfer',return_value={'classes':[],'assignments':[]}), patch.object(self.workflow,'drc',return_value={'erreurs':1,'non_connectes':0,'rapport':'drc.json'}), patch.object(self.workflow,'request') as request:
            with self.assertRaisesRegex(ValueError,'1 erreurs'):
                self.workflow.apply_to_fusion(pcbnew,job,snapshot)
            request.assert_not_called()
