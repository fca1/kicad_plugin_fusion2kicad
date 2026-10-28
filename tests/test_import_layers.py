"""Contrôle indépendant des couches, y compris si le rapport CLI est vide."""
import importlib
from pathlib import Path
import sys
import tempfile
import unittest
from tools.build_plugin import build


class ImportLayerTests(unittest.TestCase):
    def test_undefined_layers_are_grouped_and_pad_selectors_are_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = build(Path(tmp)/'bundle')
            for name in list(sys.modules):
                if name == 'passerelle_fusion' or name.startswith('passerelle_fusion.'):
                    del sys.modules[name]
            sys.path.insert(0, str(package.parent))
            try:
                module = importlib.import_module('passerelle_fusion.import_board')
                board = module.parse('''(kicad_pcb
                  (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (25 "Edge.Cuts" user))
                  (footprint "test" (layer "F.Cu") (property "Reference" "U1")
                    (pad "1" thru_hole circle (layers "*.Cu"))
                    (pad "2" thru_hole circle (layers "F&B.Cu"))
                    (fp_line (layer "UNDEFINED")))
                  (gr_line (layer "MissingLayer")))''')
                self.assertEqual(module.validate_import_layers(board),
                                 ['U1 : couche UNDEFINED', 'carte : couche MissingLayer'])
                board = module.parse('''(kicad_pcb (layers (25 "Edge.Cuts" user))
                                        (gr_line (layer "Edge.Cuts")))''')
                self.assertEqual(module.validate_import_layers(board), [])
            finally:
                sys.path.remove(str(package.parent))
