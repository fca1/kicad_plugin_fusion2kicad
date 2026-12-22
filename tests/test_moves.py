"""Retour de la translation Bertin, réduit à un TP Bottom sans routage."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from tools.kicad_routage_vers_fusion import main
from tools.verifier_script_routage import check
from tools.labels_fusion import move_commands


BRD = """<eagle><drawing><layers><layer number="1" name="Top"/>
<layer number="16" name="Bottom"/></layers><board><plain/>
<designrules><param name="layerSetup" value="(1*16)"/><param name="msWidth" value="0.1mm"/></designrules>
<classes><class number="0" name="default" width="0" drill="0"/></classes>
<libraries><library name="EPI"><packages><package name="TEST">
<smd name="TP" layer="1" dx="1" dy="1" x="0" y="0"/>
</package></packages></library></libraries>
<elements><element name="TP2" library="EPI" package="TEST" x="44.45" y="18.796" rot="MR180"/></elements>
<signals><signal name="1V2_M"><contactref element="TP2" pad="TP"/></signal></signals>
</board></drawing></eagle>"""
BASE = """(kicad_pcb (layers (0 "F.Cu" signal) (31 "B.Cu" signal))
 (footprint "TEST" (layer "B.Cu") (at 44.45 -18.796)
 (property "Reference" "TP2" (at -1 0) (effects (font (size 1 1))))
 (pad "TP" smd rect (at 0 0) (size 1 1) (layers "B.Cu") (net "1V2_M"))))"""
MOVED = BASE.replace("44.45 -18.796", "44.6 -19.8")


class Moves(unittest.TestCase):
    def generate(self, pcb=MOVED, brd=BRD, base=BASE):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            for name, content in [('base', base), ('source', brd), ('pcb', pcb)]:
                (root/name).write_text(content, encoding='utf-8')
            main([str(root/'pcb'), str(root/'source'), '--label-baseline', str(root/'base'),
                  '--output', str(root/'out')])
            check(root/'out')
            return json.loads((root/'out/retour_fusion.json').read_text(encoding='utf-8'))

    def test_translation_seule(self):
        data = self.generate()
        self.assertEqual(data['schema'], 3)
        self.assertEqual([c for c in data['commands'] if c.startswith('MOVE ')], ["MOVE 'TP2' (44.6 19.8);"])
        pad, = data['report']['pads']
        self.assertEqual(pad['xy_fusion'], [44.45,18.796])
        self.assertEqual(pad['xy_target'], [44.6,19.8])
        self.assertEqual(data['report']['labels'], [])
        self.assertEqual(self.generate(BASE)['report']['moves'], [])

    def test_translation_carte_et_composant(self):
        def outline(pcb, x, y):
            return pcb[:-1]+f' (gr_line (start {x} {y}) (end {x+50} {y}) (layer "Edge.Cuts")))'
        base = outline(BASE,0,0)
        pcb = outline(MOVED.replace('44.6 -19.8','54.6 0.2'),10,20)
        self.assertEqual(self.generate(pcb, base=base)['report']['moves'][0]['target'], [44.6,19.8])

    def test_refus(self):
        for pcb, brd, diagnostic in [
            (MOVED, BRD.replace('rot="MR180"', 'locked="yes" rot="MR180"'), 'verrouillé'),
            (MOVED.replace('(at 44.6', '(locked yes) (at 44.6'), BRD, 'verrouillé'),
            (MOVED.replace('-19.8)', '-19.8 90)'), BRD, 'rotation'),
            (MOVED.replace('(at 0 0)', '(at 1 0)'), BRD, 'TP2.TP')]:
            with self.subTest(diagnostic), self.assertRaisesRegex(AssertionError, diagnostic):
                self.generate(pcb, brd)

    def test_symetries(self):
        for shape, size, angle in [('rect', '1 1', 90), ('rect', '2 1', 180),
                                   ('circle', '1 1', 37), ('roundrect', '1 1', 53)]:
            with self.subTest(shape, size=size):
                base = BASE.replace('smd rect', 'smd '+shape).replace('(size 1 1) (layers', f'(size {size}) (layers')
                if shape == 'roundrect':
                    base = base.replace('(net ', '(roundrect_rratio 0.5) (net ')
                pcb = base.replace('44.45 -18.796', '44.6 -19.8')
                self.generate(pcb.replace('(at 0 0)', f'(at 0 0 {angle})'), base=base)
                if shape == 'rect':
                    with self.assertRaisesRegex(AssertionError, 'orientation'):
                        self.generate(pcb.replace('(at 0 0)', '(at 0 0 45)'), base=base)

    def test_commande_invalide(self):
        for ref in ['TP2>NAME', 'TP*', 'TP2;RUN']:
            with self.assertRaises(ValueError):
                move_commands([dict(ref=ref, origin=[0,0], target=[1,1])])
