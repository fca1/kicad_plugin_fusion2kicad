"""Contrats IPC et intégration réelle via le serveur isolé de KiCad 11/nightly."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
from tools.build_plugin import build
from tests.junction_fixture import connected_fixture

ROOT = Path(__file__).resolve().parents[1]


class IpcTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = build(self.root/'bundle')
        for name in list(sys.modules):
            if name == 'passerelle_fusion' or name.startswith('passerelle_fusion.'):
                del sys.modules[name]
        sys.path.insert(0, str(self.package.parent)); self.addCleanup(sys.path.remove, str(self.package.parent))
        self.Runtime = importlib.import_module('passerelle_fusion.runtime').Runtime

    def test_no_default_socket_guess(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'bouton IPC'):
                self.Runtime()

    def test_snapshot_never_overwrites_or_saves_original(self):
        runtime = object.__new__(self.Runtime)
        board = Mock(); board.document.SerializeToString.return_value = b'target'
        runtime.get_board = Mock(return_value=board)
        path = self.root/'copy.kicad_pcb'
        board.save_as.side_effect = lambda *a, **kw: path.write_text('copy')
        runtime.snapshot(board, path, True)
        board.save_as.assert_called_once_with(str(path), overwrite=False, include_project=True)
        board.save.assert_not_called()
        other = Mock(); other.document.SerializeToString.return_value = b'other'
        runtime.get_board.return_value = other
        with self.assertRaisesRegex(RuntimeError, 'carte active'):
            runtime.snapshot(board, path)

    def test_package_imports_and_translates_without_swig(self):
        # Processus neuf : même la présence indirecte de pcbnew est interdite.
        code = '''
import sys, importlib.abc
class RejectSwig(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ('pcbnew', '_pcbnew'):
            raise AssertionError('SWIG importé')
sys.meta_path.insert(0, RejectSwig())
sys.path.insert(0, sys.argv[1])
from passerelle_fusion import action, runtime, service, workflow
from passerelle_fusion.core.fusion_source import _inset
import xml.etree.ElementTree as ET
vertices=[ET.Element('vertex',x=str(x),y=str(y)) for x,y in ((0,0),(10,0),(10,10),(0,10))]
assert len(_inset(vertices,.1)) == 4
assert 'pcbnew' not in sys.modules
'''
        subprocess.run([sys.executable, '-c', code, str(self.package.parent)], check=True,
                       capture_output=True, timeout=30)
        metadata = json.loads((self.package/'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(metadata['runtime']['type'], 'python')
        self.assertTrue((self.package/metadata['actions'][0]['entrypoint']).is_file())

    def test_trs_keeps_translation_rotation_and_refuses_scale_or_flip(self):
        from tools.kicad_routage_vers_fusion import field
        fp = ['footprint', 'sample', ['transform', ['translate','3','4'],
              ['rotate','90'], ['scale','1','1']]]
        self.assertEqual(field(fp, 'at'), ['3','4','90'])
        fp[-1][-1][-1] = '2'
        with self.assertRaisesRegex(AssertionError, 'redimensionnée'):
            field(fp, 'at')
        fp[-1][-1][-1] = '1'
        fp.append(['flip','yes'])
        with self.assertRaisesRegex(AssertionError, 'retournée'):
            field(fp, 'at')

    @unittest.skipUnless(os.environ.get('KICAD_TEST_CLI'), 'KICAD_TEST_CLI vers KiCad 11/10.99 requis')
    def test_real_headless_roundtrip_and_unsaved_snapshot(self):
        # Le socket privé ne suffit pas à isoler le serveur : les préférences
        # utilisateur peuvent activer le chargement des compléments au démarrage.
        # Sur 10.99-7102, cela bloque même une suite de ping sans accès au PCB.
        # Un profil vierge conserve api.enable_server à sa valeur par défaut
        # (false) ; la commande api-server démarre néanmoins son serveur dédié.
        # Tous les enfants CLI du parcours héritent de ce profil, puis le patch
        # restaure l'environnement avant la suppression du répertoire temporaire.
        config_home = self.root/'kicad-config'
        config_home.mkdir()
        environment = patch.dict(os.environ, {'KICAD_CONFIG_HOME': str(config_home)})
        environment.start()
        self.addCleanup(environment.stop)
        from kipy import KiCad
        from kipy.board_types import BoardText
        from kipy.geometry import Vector2
        from kipy.proto.board.board_types_pb2 import BoardLayer
        source = self.root/'source.kicad_pcb'
        source.write_text(connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8')), encoding='utf-8')
        project = source.with_suffix('.kicad_pro')
        project.write_bytes((ROOT/'inputs/cube_pcb1/source.kicad_pro').read_bytes())
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (source, project)}
        socket = self.root/'api.sock'
        log = (self.root/'server.log').open('w', encoding='utf-8')
        process = subprocess.Popen([os.environ['KICAD_TEST_CLI'], 'api-server', '--socket', str(socket), str(source)],
            stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            client = KiCad(socket_path='ipc://'+str(socket), timeout_ms=500)
            deadline = time.monotonic()+30
            while True:
                try:
                    client.ping(); break
                except Exception:
                    if process.poll() is not None or time.monotonic() > deadline:
                        log.flush()
                        self.fail((self.root/'server.log').read_text(encoding='utf-8'))
                    time.sleep(.2)
            runtime = self.Runtime(socket_path='ipc://'+str(socket))
            board = runtime.get_board()
            self.assertEqual(runtime.board_path(board), source.resolve())
            text = BoardText(); text.value = 'IPC unsaved snapshot test'
            text.position = Vector2.from_xy_mm(10, 10); text.layer = BoardLayer.BL_User_1
            board.create_items([text])
            probe = self.root/'probe.kicad_pcb'
            runtime.snapshot(board, probe)
            service = importlib.import_module('passerelle_fusion.service')
            target, _ = service.run(runtime, board, ROOT/'inputs/cube_pcb1/original.brd', self.root/'jobs', False)
            self.assertTrue((target/'carte_fusion_pistes_vias.ulp').is_file())
            snapshot = target.parent/'sources/carte.kicad_pcb'
            self.assertIn(text.value, snapshot.read_text(encoding='utf-8'))
            self.assertEqual(runtime.board_path(runtime.get_board()), source.resolve())
            self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})
            # Import source + règles : même installation CLI que le serveur IPC.
            result, _ = service.create_from_brd(runtime, ROOT/'inputs/cube_pcb1/original.brd', self.root/'imports')
            self.assertTrue(result.with_suffix('.kicad_pcb').is_file())
            self.assertEqual(len(json.loads((result.parent/'rapport_regles.json').read_text(encoding='utf-8'))['assignments']), 51)
            process.terminate(); process.wait(timeout=10)
            socket = self.root/'rules.sock'
            process = subprocess.Popen([os.environ['KICAD_TEST_CLI'], 'api-server', '--socket', str(socket), str(result.with_suffix('.kicad_pcb'))],
                stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            client = KiCad(socket_path='ipc://'+str(socket), timeout_ms=500)
            deadline = time.monotonic()+30
            while True:
                try:
                    client.ping(); break
                except Exception:
                    if process.poll() is not None or time.monotonic() > deadline:
                        self.fail('Serveur IPC de vérification des règles indisponible')
                    time.sleep(.2)
            from tools.verifier_regles_kicad import verify
            checked = verify(result.parent, result.stem, 'ipc://'+str(socket))
            self.assertEqual(checked['nets_checked'], 51)

        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait(timeout=10)
            log.close()
