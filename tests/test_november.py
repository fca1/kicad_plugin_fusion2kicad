import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT/file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

engine = load('november_engine', 'fusion/PasserelleNovember/engine.py')


class GeometryTests(unittest.TestCase):
    def test_bottom_legacy_alias_empty_only(self):
        from types import SimpleNamespace as NS
        def board(*layers):
            return NS(layers=NS(count=len(layers), item=lambda i: layers[i]))
        top = NS(name='Top', number=1, code='ct', used=True)
        bottom = NS(name='Bottom', number=304, code='cb', used=True)
        alias = NS(name='Bottom', number=16, code='c16', used=False)
        for layers in ((top, alias, bottom), (bottom, top, alias), (top, bottom)):
            self.assertEqual(engine.layer_tokens(board(*layers))['BOTTOM'], 'cb')
        self.assertEqual(engine.layer_tokens(board(top, alias))['BOTTOM'], '16')
        alias.used = True
        with self.assertRaisesRegex(ValueError, 'ambigu'):
            engine.layer_tokens(board(top, alias, bottom))
        alias.used = False
        alias.code = 'inconnu'
        with self.assertRaisesRegex(ValueError, 'ambigu'):
            engine.layer_tokens(board(top, alias, bottom))

    def test_collinear_splits_and_extra_copper(self):
        whole = dict(start=[0, 0], end=[3, 0])
        parts = [dict(start=[0, 0], end=[1, 0]), dict(start=[3, 0], end=[1, 0])]
        self.assertTrue(engine.covered(whole, parts))
        self.assertFalse(engine.covered(whole, parts[:1]))
        self.assertFalse(engine.covered(whole, [dict(start=[0, .1], end=[3, .1])]))

    def test_width_at_native_precision_and_one_unit_difference(self):
        from types import SimpleNamespace
        units = SimpleNamespace(mm2u=lambda value: round(value/0.000003125))
        wire = dict(net='N$18', layer=1, width=1.388001, start=[0, 0], end=[0, .006])
        report = dict(source_layer_names={'1':'Top'}, fusion_segments=[wire], vias=[], zones=[])
        actual = dict(wire, layer='Top', width=1.388, curve=0)
        snapshot = dict(wires=[actual], vias=[], zones=[])
        engine.verify_routing(report, snapshot, snapshot, units)
        actual['width'] += 0.000003125
        with self.assertRaisesRegex(ValueError, 'Routage non conforme'):
            engine.verify_routing(report, snapshot, snapshot, units)

    def test_modified_guard_fails_before_batch(self):
        import tempfile
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'retour_fusion.json'
            (path.parent/'guard.ulp').write_text('exit(0);')
            path.write_text(json.dumps(dict(schema=1, guard='guard.ulp', guard_sha256='wrong',
                                           report=dict(layer_mapping={'F.Cu':1, 'B.Cu':16}))))
            board = Mock()
            with self.assertRaisesRegex(ValueError, 'altéré'):
                engine.apply_return(board, path, Mock())
            board.executeCommands.assert_not_called()

    def test_api_success_without_guard_receipt_never_applies(self):
        import tempfile
        import hashlib
        from unittest.mock import Mock, patch
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'retour_fusion.json'
            guard = path.parent/'guard.ulp'
            guard.write_text('exit(1);')
            path.write_text(json.dumps(dict(schema=1, guard='guard.ulp',
                guard_sha256=hashlib.sha256(guard.read_bytes()).hexdigest(), commands=['RATSNEST;'],
                report=dict(layer_mapping={'F.Cu':1, 'B.Cu':16}))))
            with patch.object(engine, 'layer_tokens', return_value={}), \
                 patch.object(engine, 'routing_snapshot', return_value={}), \
                 patch.object(engine, 'identity_snapshot', return_value=[]), \
                 patch.object(engine, 'run_batch', return_value={'success':True}) as batch:
                with self.assertRaisesRegex(ValueError, 'Aucun reçu'):
                    engine.apply_return(Mock(), path, Mock())
                self.assertEqual(batch.call_count, 1)
                self.assertTrue(batch.call_args.args[1][0].startswith('RUN '))


class ScriptReturnTests(unittest.TestCase):
    def test_receipt_script_and_independent_geometry_verdicts(self):
        import hashlib
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        wire = dict(net='N', layer=1, width=.4, start=[0, 0], end=[1, 0])
        before = dict(wires=[], vias=[], zones=[])
        routed = dict(wires=[dict(wire, layer='Top', curve=0)], vias=[], zones=[])
        units = SimpleNamespace(mm2u=lambda v: round(v/.000003125))
        for success, after, verified, restored in (
                (True, routed, True, False), (True, before, False, False),
                (False, before, False, True), (False, routed, False, False)):
            with self.subTest(success=success, verified=verified, restored=restored), tempfile.TemporaryDirectory() as tmp:
                manifest = Path(tmp)/'retour_fusion.json'
                guard = Path(tmp)/'guard.ulp'
                guard.write_text('exit(0);')
                manifest.write_text(json.dumps(dict(schema=1, guard='guard.ulp',
                    guard_sha256=hashlib.sha256(guard.read_bytes()).hexdigest(),
                    commands=["LINE 'N' 0.4 (0 0) (1 0);"], report=dict(
                        layer_mapping={'F.Cu':1,'B.Cu':16}, source_layer_names={'1':'Top'},
                        fusion_segments=[wire], vias=[], zones=[]))))
                paths = []
                def native(board, commands):
                    self.assertEqual(len(commands), 1)
                    if commands[0].startswith('RUN '):
                        Path(commands[0].split("'")[3]).write_text('OK')
                        return dict(success=True)
                    self.assertTrue(commands[0].startswith('SCRIPT '))
                    script = Path(commands[0].split("'")[1])
                    paths.append(script)
                    self.assertEqual(script.read_text(), "SET CONFIRM YES;\nLINE 'N' 0.4 (0 0) (1 0);\n")
                    return dict(success=success, rolled_back=not success, messages=[])
                with patch.object(engine, 'layer_tokens', return_value={}), \
                     patch.object(engine, 'routing_snapshot', side_effect=[before, after]), \
                     patch.object(engine, 'identity_snapshot', return_value=[]), \
                     patch.object(engine, 'run_batch', side_effect=native) as batch:
                    result = engine.apply_return(Mock(), manifest, units)
                self.assertEqual(batch.call_count, 2)
                self.assertEqual(result['verified'], verified)
                self.assertEqual(result['rollback_verified'], restored)
                self.assertEqual(result['execution_mode'], 'scr')
                self.assertFalse(paths[0].exists())
                journal = json.loads((Path(tmp)/'application_november.json').read_text(encoding='utf-8'))
                self.assertEqual(journal['result'], result)


@unittest.skipUnless(os.name == 'nt', 'Mémoire de session Windows')
class SessionTests(unittest.TestCase):
    def test_two_editors_reopening_clearing_and_exit(self):
        memory = load('session_memory_test', 'plugin/passerelle_fusion/session_memory.py')
        editors = [subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'],
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) for _ in range(2)]
        token = 'session-test-only'
        try:
            first, second = [memory.SessionMemory(p.pid, token) for p in editors]
            self.assertEqual(first.load(), ('', ''))
            self.assertEqual(second.load(), ('', ''))
            first.save('source.fbrd', 'destination')
            again = memory.SessionMemory(editors[0].pid, token)
            self.assertEqual(again.load(), ('source.fbrd', 'destination'))
            self.assertEqual(second.load(), ('', ''))
            first.save('', 'ignored')
            self.assertEqual(again.load(), ('', ''))
            editors[0].terminate(); editors[0].wait(timeout=5)
            for _ in range(30):
                try:
                    again.request('get')
                except (OSError, EOFError):
                    break
                time.sleep(.05)
            else:
                self.fail('La mémoire survit à la fermeture de l’éditeur')
        finally:
            for process in editors:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=5)
            for helper in memory._helpers:
                helper.wait(timeout=5)
