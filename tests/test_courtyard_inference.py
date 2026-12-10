"""Contrôles du générateur sur des empreintes sans nom ni dimensions prédéfinis."""
import sys
import tempfile
import unittest
from pathlib import Path

from tools.build_plugin import build


class CourtyardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        package = build(Path(cls.tmp.name))
        sys.path.insert(0,str(package.parent))
        cls.addClassCleanup(sys.path.remove,str(package.parent))
        from passerelle_fusion import courtyard
        cls.court = courtyard

    def apply(self, drawings, side='F'):
        content = (f'(kicad_pcb (footprint "arbitrary" (layer "{side}.Cu")\n'
                   f'  (property "Reference" "X1")\n{drawings}))')
        parsed = self.court.parse(content)
        return self.court.add_courtyards(content, {'X1':parsed[1]}, {'X1'})

    def test_existing_and_ambiguous(self):
        shape = '(fp_rect (start -2 -1) (end 2 1) (layer "F.Fab"))'
        result, added, skipped = self.apply(shape+' (fp_rect (start -3 -2) (end 3 2) (layer "F.CrtYd"))')
        self.assertFalse(added or skipped)
        self.assertEqual(result.count('F.CrtYd'),1)
        _, added, skipped = self.apply(shape+' (fp_rect (start 5 5) (end 6 6) (layer "F.Fab"))')
        self.assertFalse(added)
        self.assertIn('X1',skipped)

    def test_asymmetric_pin_marker_and_side(self):
        for side in ('F','B'):
            result, added, skipped = self.apply(
                f'(fp_rect (start -2 -1) (end 2 1) (layer "{side}.Fab"))'
                f'(fp_circle (center -1 -1.5) (end -0.75 -1.5) (stroke (width 0.2)) (layer "{side}.SilkS"))',side)
            self.assertEqual(added,{'X1':side+'.CrtYd'})
            self.assertFalse(skipped)
            self.assertIn('-1.850000',result)

    def test_arc_extrema_and_unclosed_body(self):
        arc = self.court.arc_points((1,0),(0,1),(-1,0))
        self.assertAlmostEqual(max(y for x,y in arc),1)
        _, added, skipped = self.apply('(fp_line (start 0 0) (end 1 1) (layer "F.Fab"))')
        self.assertFalse(added)
        self.assertIn('X1',skipped)
