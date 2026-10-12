"""Les refus doivent survenir avant l'envoi d'une commande Electronics."""
from pathlib import Path
import importlib.util
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        core = types.ModuleType('adsk.core'); core.CustomEventHandler = object
        electron = types.ModuleType('adsk.electron')
        adsk = types.ModuleType('adsk'); adsk.core = core; adsk.electron = electron
        with patch.dict('sys.modules', {'adsk':adsk, 'adsk.core':core, 'adsk.electron':electron}):
            spec = importlib.util.spec_from_file_location('companion_test', ROOT/'fusion_addin/PasserelleKiCad/PasserelleKiCad.py')
            self.module = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.module)
        self.app = Mock(); self.doc = Mock()
        self.module.active = Mock(return_value=(self.app, self.doc, 'expected'))
        ulp = self.folder/'carte_fusion_pistes_vias.ulp'; ulp.write_text('exit(0);')
        self.message = dict(operation='apply', identity='expected', folder=str(self.folder),
                            ulp_sha256=self.module.fingerprint(ulp), source_sha256='old')

    def test_wrong_document_is_never_modified(self):
        self.message['identity']='other'
        with self.assertRaisesRegex(ValueError,'cible'):
            self.module.begin(self.message)
        self.app.executeTextCommand.assert_not_called()
        self.doc.board.exportManager.execute.assert_not_called()

    def test_changed_ulp_is_never_executed(self):
        self.message['ulp_sha256']='changed'
        with self.assertRaisesRegex(ValueError,'ULP a changé'):
            self.module.begin(self.message)
        self.app.executeTextCommand.assert_not_called()

    def test_changed_board_is_backed_up_but_never_modified(self):
        def export(doc, path): path.write_text('new content')
        with patch.object(self.module,'export',side_effect=export):
            with self.assertRaisesRegex(ValueError,'contenu Fusion a changé'):
                self.module.begin(self.message)
        self.assertEqual((self.folder/'fusion_avant.brd').read_text(),'new content')
        self.app.executeTextCommand.assert_not_called()

    def test_command_path_rejects_injected_command(self):
        with self.assertRaisesRegex(ValueError,'Chemin incompatible'):
            self.module.command_path(self.folder/"a'; QUIT; '.ulp")
