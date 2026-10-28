"""Contrôle réel du paquet avec le Python fourni par KiCad 10."""
import hashlib
import contextlib
import importlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import subprocess

from tools.build_plugin import build
from tests.junction_fixture import connected_fixture

try:
    import pcbnew
    from tests.native_runtime import NativeRuntime
    runtime = NativeRuntime()
except ImportError:
    pcbnew = None

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(pcbnew, 'Exécuter avec le Python KiCad pour tester le plugin')
class PluginIntegrationTests(unittest.TestCase):
    def test_zone_warning_still_returns_ulp_and_visible_limitation(self):
        from tests.test_zones import ZONE
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            service=self.service(folder)
            path=folder/'zones.kicad_pcb'
            source=connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8'))
            path.write_text(source.rstrip()[:-1]+ZONE+ZONE+')',encoding='utf-8')
            board=pcbnew.LoadBoard(str(path))
            before=path.read_bytes()
            target,message=service.run(runtime,board,ROOT/'inputs/cube_pcb1/original.brd',folder/'jobs',False)
            self.assertTrue((target/'carte_fusion_pistes_vias.ulp').is_file())
            self.assertIn('zones KiCad non transférées ; zones Fusion conservées',message)
            self.assertIn('0 zone(s) transférée(s)',message)
            self.assertIn('Zones multiples', (target/'README.txt').read_text(encoding='utf-8'))
            self.assertTrue(service.run_command(target).startswith("RUN '"))
            self.assertEqual(path.read_bytes(),before)

    def test_prepared_board_opens_isolated_editor_without_changing_current_document(self):
        # Une ouverture automatique puis une réouverture explicite ; le document
        # source reste intact, même avec des modifications non enregistrées.
        for state in ('empty', 'saved', 'modified'):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.service(root)
                action = importlib.import_module('passerelle_fusion.action')
                app = action.wx.GetApp() or action.wx.App(False)
                board = pcbnew.BOARD() if state == 'empty' else pcbnew.LoadBoard(
                    str(ROOT/'inputs/cube_pcb1/route.kicad_pcb'))
                if state == 'modified':
                    text = pcbnew.PCB_TEXT(board)
                    text.SetText('Modification non enregistrée')
                    board.Add(text)
                before = (board.GetFileName(), len(list(board.GetDrawings())))
                target = root/'résultat préparé.kicad_pcb'
                target.write_text('(kicad_pcb)', encoding='utf-8')
                (root/'result.json').write_text(json.dumps(dict(
                    ok=True, target=str(target), message='Prêt', open_board=True)), encoding='utf-8')
                with patch.object(runtime, 'get_board', return_value=board):
                    dialog = action.BridgeDialog(None, runtime)
                try:
                    dialog.brd.SetPath(str(ROOT/'inputs/cube_pcb1/original.brd'))
                    dialog.folder.SetPath(str(root))
                    dialog.job = root
                    dialog.process = MagicMock()
                    dialog.process.poll.return_value = 0
                    dialog.log = MagicMock()
                    with patch.object(action, 'open_board') as launch, \
                         patch.object(action.wx, 'LaunchDefaultApplication') as default, \
                         patch.object(dialog, 'copy_text') as copy:
                        dialog.poll_worker(None)
                        self.assertEqual(dialog.open.GetLabel(), 'Ouvrir le PCB')
                        launch.assert_called_once_with(runtime, target)
                        self.assertTrue(dialog.open.IsEnabled())
                        copy.assert_not_called()
                        dialog.open_result(None)
                        copy.assert_not_called()
                        self.assertEqual(launch.call_count, 2)
                        default.assert_not_called()
                    self.assertEqual(before, (board.GetFileName(), len(list(board.GetDrawings()))))
                finally:
                    dialog.Destroy()
                app.ProcessPendingEvents()

    def test_source_survives_dialog_reopening_but_not_new_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.service(Path(tmp))
            action = importlib.import_module('passerelle_fusion.action')
            app = action.wx.GetApp() or action.wx.App(False)
            source = str(ROOT/'inputs/cube_pcb1/original.brd')
            with patch.object(runtime, 'get_board', return_value=None):
                first = action.BridgeDialog(None, runtime)
                self.assertEqual(first.brd.GetPath(), '')
                first.Layout()
                self.assertFalse(hasattr(first,'details'))
                self.assertFalse(hasattr(first,'mode'))
                self.assertEqual(first.folder.GetPath(), '')
                for button in (first.go,first.return_button,first.copy,first.open,first.copy_result):
                    self.assertFalse(button.IsEnabled())
                controls=(first.brd,first.go,first.return_button,first.command,first.copy,first.folder,first.copy_result,first.result)
                self.assertEqual([c.GetPosition().y for c in controls], sorted(c.GetPosition().y for c in controls))
                for control in controls:
                    self.assertLessEqual(control.GetRect().GetBottom(), control.GetParent().GetClientSize().height)
                with patch.object(action.wx,'TheClipboard') as clipboard:
                    clipboard.Open.return_value=True
                    clipboard.SetData.return_value=True
                    first.result.SetValue('Résultat de contrôle')
                    first.copy_result_text(None)
                    self.assertEqual(clipboard.SetData.call_args.args[0].GetText(),'Résultat de contrôle')
                    clipboard.Close.assert_called_once()
                    clipboard.Flush.assert_called_once()

                first.brd.SetPath(source)
                first.on_source_changed(MagicMock())
                self.assertEqual(first.folder.GetPath(), str(Path(source).parent))
                self.assertTrue(first.go.IsEnabled())
                self.assertTrue(first.return_button.IsEnabled())
                custom=str(Path(tmp)/'destination choisie')
                first.folder.SetPath(custom)
                first.on_folder_changed(MagicMock())
                # Changer la source conserve le choix manuel et invalide l'ancien RUN.
                first.command.SetValue("RUN 'ancien.ulp';")
                first.target=Path(tmp)/'ancien'
                first.brd.SetPath(str(ROOT/'inputs/cube_pcb1/route.kicad_pcb'))
                first.on_source_changed(MagicMock())
                self.assertEqual(first.folder.GetPath(),custom)
                self.assertFalse(first.go.IsEnabled())
                self.assertFalse(first.copy.IsEnabled())
                self.assertEqual(first.command.GetValue(),'')
                first.brd.SetPath(source)
                first.on_source_changed(MagicMock())
                with patch.object(first, 'EndModal'):
                    first.on_close(None)
                first.Destroy()
                second = action.BridgeDialog(None, runtime)
                self.assertEqual(second.brd.GetPath(), source)
                self.assertEqual(second.folder.GetPath(),custom)
                # Un autre processus importe le même paquet sans sélection.
                code = ('import sys; sys.path.insert(0, '+repr(str(Path(tmp)/'bundle'))+'); '
                        'from passerelle_fusion.action import _session_source; '
                        'assert _session_source == ""')
                subprocess.run([sys.executable, '-c', code], check=True)
                second.brd.SetPath('')
                second.on_source_changed(MagicMock())
                self.assertEqual(second.folder.GetPath(),'')
                self.assertFalse(second.go.IsEnabled())
                with patch.object(second, 'EndModal'):
                    second.on_close(None)
                second.Destroy()
                third = action.BridgeDialog(None, runtime)
                self.assertEqual(third.brd.GetPath(), '')
                self.assertEqual(third.folder.GetPath(), '')
                third.Destroy()
            app.ProcessPendingEvents()

    def test_unresolved_contacts_warn_without_blocking_return(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            service = self.service(root)
            source = ROOT/'inputs/cube_pcb1/route.kicad_pcb'
            before = source.read_bytes()
            board = pcbnew.LoadBoard(str(source))
            target, message = service.run(
                runtime, board, ROOT/'inputs/cube_pcb1/original.brd', root/'jobs', False)
            report = json.loads((target/'rapport_conversion.json').read_text(encoding='utf-8'))
            self.assertTrue(report['covered_neckdowns'] or report['unresolved_junctions'])
            self.assertTrue((target/report['ulp_filename']).is_file())
            if report['unresolved_junctions']:
                self.assertTrue((target/'diagnostic_jonctions.json').is_file())
            self.assertIn('Rapports :', message)
            self.assertNotIn(report['warnings'][0], message)
            if report['unresolved_junctions']:
                self.assertIn('contact(s) non résolu(s)', message)
            self.assertIn(report['warnings'][0], (target/'README.txt').read_text(encoding='utf-8'))
            verification = json.loads((target/'verification_script.json').read_text())
            self.assertTrue(verification['checks_passed'])
            self.assertEqual(verification['unresolved_junctions_count'], len(report['unresolved_junctions']))
            self.assertEqual(source.read_bytes(), before)

    def test_dialog_routes_two_choices_and_clears_failed_return(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.service(Path(tmp))
            action = importlib.import_module('passerelle_fusion.action')
            dialog = MagicMock()
            dialog.process = None
            dialog.brd.GetPath.return_value = str(ROOT/'inputs/cube_pcb1/original.brd')
            dialog.folder.GetPath.return_value = tmp
            target = Path(tmp)/'resultat'
            with patch.object(action.wx, 'BusyCursor', side_effect=contextlib.nullcontext), \
                 patch.object(action, 'run', return_value=(target, 'Retour prêt')) as prepare_return:
                action.BridgeDialog.prepare(dialog, None, 'to_kicad')
                dialog.start_worker.assert_called_once()
                prepare_return.assert_not_called()

                dialog.reset_mock()
                action.BridgeDialog.prepare(dialog, None, 'from_kicad')
                dialog.start_worker.assert_not_called()
                prepare_return.assert_called_once_with(dialog.runtime, dialog.board, str(ROOT/'inputs/cube_pcb1/original.brd'), tmp, False)
                dialog.command.SetValue.assert_called_once_with(action.run_command(target))
                dialog.copy.Enable.assert_called_once()

                # Une nouvelle tentative ratée ne doit laisser ni ancienne
                # commande copiable, ni résultat ouvrable.
                dialog.reset_mock()
                prepare_return.side_effect = ValueError('Source invalide')
                with patch.object(action, 'print', create=True):
                    action.BridgeDialog.prepare(dialog, None, 'from_kicad')
                self.assertIsNone(dialog.target)
                dialog.command.Clear.assert_called_once()
                dialog.copy.Disable.assert_called_once()
                dialog.copy.Enable.assert_not_called()
                dialog.open.Enable.assert_not_called()
                dialog.result.SetValue.assert_called_once_with('Source invalide')

    def test_dialog_rejects_empty_source_before_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.service(Path(tmp))
            action=importlib.import_module('passerelle_fusion.action')
            dialog=MagicMock();dialog.process=None
            dialog.brd.GetPath.return_value=''
            for operation in ('to_kicad','from_kicad'):
                with patch.object(action,'run') as run, patch.object(action,'print',create=True):
                    action.BridgeDialog.prepare(dialog,None,operation)
                run.assert_not_called()
                dialog.start_worker.assert_not_called()
                self.assertIn('fichier source',dialog.result.SetValue.call_args.args[0])

    def service(self, folder):
        # Les imports différés ne doivent pas pointer vers le paquet temporaire
        # d'un test précédent, supprimé à sa sortie.
        for name in list(sys.modules):
            if name == 'passerelle_fusion' or name.startswith('passerelle_fusion.'):
                del sys.modules[name]
        package = build(folder/'bundle')
        sys.path.insert(0, str(package.parent))
        self.addCleanup(sys.path.remove, str(package.parent))
        return importlib.import_module('passerelle_fusion.service')

    def test_brd_import_without_open_board_and_source_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'chemin avec espaces et é'; folder.mkdir()
            service = self.service(folder)
            source = ROOT/'inputs/cube_pcb1/original.brd'
            before = source.read_bytes()
            for attempt in range(2):
                target, message = service.create_from_brd(runtime, source, folder/'jobs')
                self.assertTrue(target.is_file())
                board = pcbnew.LoadBoard(str(target.with_suffix('.kicad_pcb')))
                # Quatre empreintes supplémentaires représentent les trous libres.
                self.assertEqual(len(list(board.GetFootprints())), 92)
                report = json.loads((target.parent/'rapport_regles.json').read_text(encoding='utf-8'))
                self.assertEqual(len(report['assignments']), 51)
                self.assertTrue(target.with_suffix('.kicad_dru').is_file())
                self.assertIn('Projet créé depuis le BRD', message)
                manager = pcbnew.SETTINGS_MANAGER()
                self.assertTrue(manager.LoadProject(str(target), False))
                project = manager.GetProject(str(target))
                try:
                    board.SetProject(project)
                    self.assertEqual(board.GetNetCount(), 52)
                finally:
                    manager.UnloadProject(project, False)
            self.assertEqual(len(list((folder/'jobs').glob('fusion_*'))), 2)
            self.assertEqual(source.read_bytes(), before)

    def test_import_failures_never_publish_a_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            service = self.service(folder)
            importer = importlib.import_module('passerelle_fusion.import_board')
            source = ROOT/'inputs/cube_pcb1/original.brd'
            version = subprocess.CompletedProcess([], 0, '10.0.7', '')
            failure = subprocess.CompletedProcess([], 1, '', 'échec import')
            with patch.object(importer.subprocess, 'run', side_effect=[version, failure]):
                with self.assertRaisesRegex(ValueError, 'Import BRD échoué'):
                    service.create_from_brd(runtime, source, folder/'jobs')
            with patch.object(importer.subprocess, 'run', side_effect=[version, subprocess.TimeoutExpired([],180)]):
                with self.assertRaisesRegex(ValueError, '180 secondes'):
                    service.create_from_brd(runtime, source, folder/'jobs')
            with patch.object(importer, 'find_cli', side_effect=ValueError('kicad-cli introuvable')):
                with self.assertRaisesRegex(ValueError, 'introuvable'):
                    service.create_from_brd(runtime, source, folder/'jobs')
            self.assertFalse(list((folder/'jobs').glob('*/resultat')))

    def test_empty_board_explains_the_new_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            service = self.service(folder)
            board = pcbnew.BOARD(); board.SetFileName(str(folder/'empty.kicad_pcb'))
            with self.assertRaisesRegex(ValueError, 'Préparer vers KiCad'):
                service.run(runtime, board, ROOT/'inputs/cube_pcb1/original.brd', folder/'jobs', True)
            self.assertFalse((folder/'jobs').exists())

    def test_live_snapshot_both_modes_and_original_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            service = self.service(root)
            pcb = root/'source.kicad_pcb'; pro = root/'source.kicad_pro'
            pcb.write_text(connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8')),encoding='utf-8')
            shutil.copy2(ROOT/'inputs/cube_pcb1/source.kicad_pro',pro)
            before = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (pcb,pro)}
            manager = pcbnew.GetSettingsManager()
            self.assertTrue(manager.LoadProject(str(pro)))
            project = manager.GetProject(str(pro))
            try:
                board = pcbnew.LoadBoard(str(pcb));board.SetProject(project)
                # Modification en mémoire : l'instantané doit la contenir,
                # tandis que le fichier original ne doit jamais être enregistré.
                track = next(t for t in board.GetTracks() if t.GetClass()=='PCB_TRACK')
                old_width = track.GetWidth();track.SetWidth(old_width+10000)
                for rules in (True,False):
                    target,message = service.run(runtime,board,ROOT/'inputs/cube_pcb1/original.brd',root/'jobs',rules)
                    job = target.parent.parent if rules else target.parent
                    snapshot = pcbnew.LoadBoard(str(job/'sources/carte.kicad_pcb'))
                    self.assertTrue(any(t.GetWidth()==old_width+10000 for t in snapshot.GetTracks() if t.GetClass()=='PCB_TRACK'))
                    self.assertEqual(board.GetFileName(),str(pcb))
                    if rules:
                        report=json.loads((target.parent/'rapport_regles.json').read_text(encoding='utf-8'))
                        self.assertEqual(len(report['assignments']),51)
                        self.assertIn('BIG_POWER : piste 0.8 mm',message)
                    else:
                        report=json.loads((target/'rapport_conversion.json').read_text(encoding='utf-8'))
                        self.assertEqual(report['vias_kicad'],117)
                        self.assertFalse(report['options']['prepare_only'])
                        self.assertFalse(report['options']['confirm_apply'])
                        ulp=(target/report['ulp_filename']).read_text(encoding='ascii')
                        self.assertIn('exit("SCRIPT',ulp)
                        self.assertLess(ulp.index('if (issue!="")'),ulp.index('exit("SCRIPT'))
                        self.assertLess(ulp.index('if (fileerror())'),ulp.index('exit("SCRIPT'))
                        self.assertNotIn('Controles termines. Appliquer',ulp)
                        self.assertTrue((target/'carte_fusion_pistes_vias.ulp').is_file())
                        self.assertEqual(service.run_command(target),"RUN '"+str((target/'carte_fusion_pistes_vias.ulp').resolve())+"';")
                        self.assertIn("l''essai",service.run_command(target/"l'essai"))
                        verification=json.loads((target/'verification_script.json').read_text())
                        self.assertEqual([c['bottom_layer_simulated'] for c in verification['checks']],[16,304])
                        self.assertTrue(all(c['vias_exact']==117 for c in verification['checks']))
                self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in before})
            finally:
                manager.UnloadProject(project,False)
