"""Contrôle réel du paquet avec le Python fourni par KiCad 10."""
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from tools.build_plugin import build

try:
    import pcbnew
except ImportError:
    pcbnew = None

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(pcbnew, 'Exécuter avec le Python KiCad pour tester le plugin')
class PluginIntegrationTests(unittest.TestCase):
    def test_live_snapshot_both_modes_and_original_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = build(root/'bundle')
            sys.path.insert(0,str(package.parent))
            service = importlib.import_module('passerelle_fusion.service')
            pcb = root/'source.kicad_pcb'; pro = root/'source.kicad_pro'
            shutil.copy2(ROOT/'inputs/cube_pcb1/route.kicad_pcb',pcb)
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
                    target,message = service.run(pcbnew,board,ROOT/'inputs/cube_pcb1/original.brd',root/'jobs',rules)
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
                sys.path.remove(str(package.parent))
