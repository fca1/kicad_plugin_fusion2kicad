"""Préparation indépendante du routeur et isolation des éditeurs IPC."""
from pathlib import Path
import importlib
import json
import os
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch
from tools.build_plugin import build

ROOT = Path(__file__).resolve().parents[1]

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in list(sys.modules):
            if name == 'passerelle_fusion' or name.startswith('passerelle_fusion.'):
                del sys.modules[name]
        package = build(self.root/'bundle')
        sys.path.insert(0, str(package.parent)); self.addCleanup(sys.path.remove, str(package.parent))
        self.workflow = importlib.import_module('passerelle_fusion.workflow')

    def test_source_required_without_fallback(self):
        for source in ('', str(self.root/'absent.brd')):
            with self.assertRaisesRegex(ValueError, 'fichier source'):
                self.workflow.prepare_board(None, self.root, source)

    def test_prepare_does_not_require_or_launch_router(self):
        folder = self.root/'job/resultat'; folder.mkdir(parents=True)
        project = folder/'carte.kicad_pro'; project.write_text('{}')
        project.with_suffix('.kicad_pcb').write_text('(kicad_pcb)')
        (folder/'rapport_regles.json').write_text(json.dumps({'warnings':['Règle non traduite']}))
        with patch.object(self.workflow, 'create_from_brd', return_value=(project, 'Prêt')), \
             patch('subprocess.Popen') as popen:
            result = self.workflow.prepare_board(None, self.root, str(ROOT/'inputs/cube_pcb1/original.brd'))
            popen.assert_not_called()
        self.assertNotIn('open_krt', result)
        self.assertTrue(result['message'].startswith('PCB prêt.'))
        self.assertNotIn('open_board', result)
        self.assertEqual(Path(result['target']), project.with_suffix('.kicad_pcb'))
        self.assertLessEqual(len(result['message'].splitlines()), 3)
        self.assertIn('1 avertissement', result['message'])
        self.assertIn('README.txt', result['message'])
        self.assertFalse(hasattr(self.workflow, 'find_krt'))
        self.assertFalse((self.root/'bundle/passerelle_fusion/krt_dialog.py').exists())


    def test_open_board_isolates_each_editor_and_preserves_parent_environment(self):
        executable = self.root/('pcbnew.exe' if os.name == 'nt' else 'pcbnew')
        executable.touch()
        board = self.root/'carte avec espaces.kicad_pcb'; board.touch()
        runtime = SimpleNamespace(cli=self.root/'kicad-cli.exe')
        with patch.dict(os.environ, {'KICAD_API_SOCKET':'ancien', 'KICAD_API_TOKEN':'secret'}), \
             patch.object(self.workflow.subprocess, 'Popen') as launch:
            self.workflow.open_board(runtime, board)
            self.workflow.open_board(runtime, board)
            calls = launch.call_args_list
            self.assertEqual(calls[0].args[0], [str(executable), str(board)])
            environments = [call.kwargs['env'] for call in calls]
            self.assertNotEqual(environments[0]['TEMP'], environments[1]['TEMP'])
            for env in environments:
                self.assertNotIn('KICAD_API_SOCKET', env)
                self.assertNotIn('KICAD_API_TOKEN', env)
                self.assertEqual(env['TEMP'], env['TMP'])
                self.assertTrue(Path(env['TEMP']).is_dir())
                os.rmdir(env['TEMP'])
            self.assertEqual(os.environ['KICAD_API_SOCKET'], 'ancien')

    def test_launch_failure_removes_only_empty_session(self):
        executable = self.root/('pcbnew.exe' if os.name == 'nt' else 'pcbnew'); executable.touch()
        board = self.root/'carte.kicad_pcb'; board.touch()
        with patch.object(self.workflow.subprocess, 'Popen', side_effect=OSError('refus')) as launch:
            with self.assertRaises(OSError):
                self.workflow.open_board(SimpleNamespace(cli=self.root/'kicad-cli.exe'), board)
            self.assertFalse(Path(launch.call_args.kwargs['env']['TEMP']).exists())
