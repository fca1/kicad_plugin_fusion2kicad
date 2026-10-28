"""Prévention des collisions et refus d’une autre instance avant IPC."""
import importlib
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plugin'))
from passerelle_fusion import windows_ipc as ipc


class WindowsIpcTests(unittest.TestCase):
    def test_reservation_is_idempotent_and_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=ipc.reserve_standard_socket(tmp)
            self.assertTrue(path.is_file())
            path.write_text('Contenu préexistant',encoding='utf-8')
            self.assertEqual(ipc.reserve_standard_socket(tmp),path)
            self.assertEqual(path.read_text(encoding='utf-8'),'Contenu préexistant')

    def test_nearest_editor_not_manager_is_selected(self):
        table={1:(2,'pythonw.exe'),2:(3,'pythonw.exe'),3:(4,'pcbnew.exe'),4:(0,'kicad.exe')}
        self.assertEqual(ipc.launching_editor(table,1),3)
        self.assertEqual(ipc.launching_editor({1:(4,'pythonw.exe'),4:(0,'kicad.exe')},1),4)
        with self.assertRaises(ValueError):ipc.launching_editor({1:(1,'python.exe')},1)

    def test_wrong_owner_is_rejected_without_retrying_another_socket(self):
        with patch.object(ipc,'reserve_standard_socket'), patch.object(ipc,'launching_editor',return_value=123), patch.object(ipc,'pipe_owner',return_value=456) as owner:
            with self.assertRaisesRegex(ValueError,'autre instance'):
                ipc.validate_endpoint('ipc://canal')
            owner.assert_called_once_with('ipc://canal')

    def test_correct_owner_is_accepted(self):
        with patch.object(ipc,'reserve_standard_socket'), patch.object(ipc,'launching_editor',return_value=123), patch.object(ipc,'pipe_owner',return_value=123):
            self.assertEqual(ipc.validate_endpoint('ipc://canal'),123)
