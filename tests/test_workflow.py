"""Préparation indépendante du routeur et isolation des éditeurs IPC."""
from pathlib import Path
import importlib
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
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

    def test_automatic_open_does_not_inherit_parent_socket(self):
        project = self.root/'result.kicad_pro'; project.write_text('{}')
        board = project.with_suffix('.kicad_pcb'); board.write_text('(kicad_pcb)')
        editor = self.root/('pcbnew.exe' if sys.platform == 'win32' else 'pcbnew'); editor.touch()
        runtime = SimpleNamespace(cli=self.root/'kicad-cli.exe')
        env = {'KICAD_API_SOCKET': 'parent', 'KICAD_API_TOKEN': 'parent-token',
               'PASSERELLE_FUSION_KRT_BOARD': 'old'}
        with patch.dict(os.environ, env), patch.object(self.workflow.subprocess, 'Popen') as popen:
            self.workflow.open_board(runtime, project)
            self.assertEqual(popen.call_args.args[0], [str(editor), str(board)])
            for key in env:
                self.assertNotIn(key, popen.call_args.kwargs['env'])
                self.assertEqual(os.environ[key], env[key])

    def test_prepare_does_not_require_or_launch_router(self):
        folder = self.root/'job/resultat'; folder.mkdir(parents=True)
        project = folder/'carte.kicad_pro'; project.write_text('{}')
        with patch.object(self.workflow, 'create_from_brd', return_value=(project, 'Prêt')), \
             patch.object(self.workflow.subprocess, 'Popen') as popen:
            result = self.workflow.prepare_board(None, self.root, str(ROOT/'inputs/cube_pcb1/original.brd'))
            popen.assert_not_called()
        self.assertNotIn('open_krt', result)
        self.assertIn('outil de votre choix', result['message'])
        self.assertTrue(result['open_board'])
        self.assertFalse(hasattr(self.workflow, 'find_krt'))
        self.assertFalse((self.root/'bundle/passerelle_fusion/krt_dialog.py').exists())
