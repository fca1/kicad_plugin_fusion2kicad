"""Oracle natif KiCad pour les positions et orientations importées de Fusion."""
import math
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from tools.fusion_geometry import element_point, copper_angle

ROOT=Path(__file__).resolve().parents[1]

class GeometryTests(unittest.TestCase):
    def test_invalid_positions_and_rotations_remain_rejected(self):
        for attrs in ({'x':'nan','y':'0','rot':'MR90'}, {'x':'0','y':'inf','rot':'R0'}, {'x':'0','y':'0','rot':'MRnan'}):
            with self.subTest(attrs=attrs), self.assertRaises(ValueError):
                element_point(ET.Element('element',**attrs),2,3)

    def test_j3_position_matches_source_copper_endpoint(self):
        e=ET.Element('element',x='115.2',y='41.6',rot='MR270')
        self.assertLess(math.dist(element_point(e,-11.43,-1.27),[116.47,53.03]),1e-9)

    def test_native_import_mirrors_quarter_turns_and_free_angles(self):
        try:
            import pcbnew
        except ImportError:
            self.skipTest('Oracle natif KiCad nécessaire')
        import sys
        cli=Path(sys.executable).with_name('kicad-cli.exe')
        root=ET.parse(ROOT/'inputs/cube_pcb1/original.brd').getroot()
        board=root.find('./drawing/board')
        for tag in ('elements','libraries','signals','plain'):
            node=board.find(tag)
            if node is not None: board.remove(node)
        ET.SubElement(board,'plain')
        lib=ET.SubElement(ET.SubElement(board,'libraries'),'library',name='Regression')
        pkg=ET.SubElement(ET.SubElement(lib,'packages'),'package',name='Asymetrique')
        ET.SubElement(pkg,'smd',name='1',x='2',y='3',dx='4',dy='1',layer='1',rot='R17')
        ET.SubElement(pkg,'pad',name='2',x='-4',y='1',drill='0.8',diameter='1.5')
        ET.SubElement(pkg,'hole',x='-2',y='-3',drill='1')
        elements=ET.SubElement(board,'elements')
        for i,rot in enumerate(('R0','R90','R180','R270','R37','MR0','MR90','MR180','MR270','MR37')):
            ET.SubElement(elements,'element',name='J'+str(i),library='Regression',package='Asymetrique',value='TEST',x=str(20+i*15),y='30',rot=rot)
        ET.SubElement(board,'signals')
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'test.brd';target=Path(tmp)/'test.kicad_pcb'
            ET.ElementTree(root).write(source,encoding='utf-8',xml_declaration=True)
            subprocess.run([str(cli),'pcb','import','--format','eagle','-o',str(target),str(source)],check=True,capture_output=True,timeout=60)
            native=pcbnew.LoadBoard(str(target))
            footprints={fp.GetReference():fp for fp in native.GetFootprints()}
            for element in elements:
                fp=footprints[element.get('name')]
                ox,oy=pcbnew.ToMM(fp.GetPosition())
                with self.subTest(rotation=element.get('rot')):
                    for pad in fp.Pads():
                        local={'1':(2,3),'2':(-4,1),'':(-2,-3)}[pad.GetNumber()]
                        x,y=pcbnew.ToMM(pad.GetPosition())
                        # Éliminer la translation d'import et inverser Y.
                        actual=(x-ox+float(element.get('x')),oy-y+float(element.get('y')))
                        self.assertLess(math.dist(actual,element_point(element,*local)),2e-6)
                        if pad.GetNumber()=='1':
                            delta=(pad.GetOrientationDegrees()-copper_angle(element,17)+90)%180-90
                            self.assertAlmostEqual(delta,0,places=6)
