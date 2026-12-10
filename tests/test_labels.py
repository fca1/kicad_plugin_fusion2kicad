"""Régressions du retour de champs sur une carte translatée et une empreinte Bottom."""
import unittest
import xml.etree.ElementTree as ET

from tools.labels_fusion import label_plan, label_commands
from tools.kicad_routage_vers_fusion import parse, nodes


def board(origin, pos, size, angle, justify):
    return parse(f'''(kicad_pcb (footprint "condensateur" (layer "B.Cu") (at {origin} -90)
      (property "Reference" "C1" (at {pos} {angle}) (unlocked yes)
        (effects (font (size {size} {size})) (justify {justify} mirror)))))''')


class LabelTests(unittest.TestCase):
    def setUp(self):
        self.base = board('198 -5', '-3.4544 1.27', 1.895348, 0, 'left bottom')
        self.element = ET.fromstring('<element name="C1" x="198" y="5" smashed="yes">'
                                     '<attribute name="NAME" size="2.0828" rot="SMR0"/></element>')

    def plan(self, current):
        return label_plan({'C1':nodes(current, 'footprint')[0]}, self.base, {'C1':self.element}, {})

    def test_origine_de_carte_independante(self):
        self.assertEqual(self.plan(board('240 130','-3.4544 1.27',1.895348,0,'left bottom')), [])

    def test_rotation_miroir_position_taille_et_alignement(self):
        row, = self.plan(board('240 130','-6 2',1.5,48,'right top'))
        self.assertEqual(row['xy'], [196,11])
        self.assertEqual(row['angle'],312)
        self.assertEqual(row['size'],1.687452)
        self.assertEqual(row['align'],'top-right')
        commands = label_commands([row],310)
        self.assertIn("ROTATE =SMR312 'C1>NAME';",commands)
        self.assertIn("MOVE 'C1>NAME' (196 11);",commands)

    def test_alignements_intermediaires_explicites(self):
        for justify, expected in [('bottom','BOTTOM-CENTER'), ('top','TOP-CENTER'),
                                  ('left','CENTER-LEFT'), ('right','CENTER-RIGHT')]:
            rows = self.plan(board('198 -5','-6 2',1.5,48,justify))
            self.assertIn(f'CHANGE ALIGN {expected} (310 310);', label_commands(rows,310))

    def test_texte_absent_signale(self):
        self.element.remove(self.element.find('attribute'))
        with self.assertRaisesRegex(ValueError,'C1>NAME'):
            self.plan(board('198 -5','-6 2',1.5,48,'right top'))
