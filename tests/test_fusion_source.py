"""Contrat du traducteur séparé ; aucun fichier privé nécessaire."""
from pathlib import Path
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

from tools.fusion_source import prepare_source, read_source, translate, preflight_source


def board(setup='(1*64)'):
    return ET.fromstring(f'''<eagle><drawing><layers>
    <layer number="1" name="Top"/><layer number="304" name="Bottom"/>
    </layers><board><designrules><param name="layerSetup" value="{setup}"/>
    <rules><rule type="Minimum Copper Width" value="0.2mm" preferredvalue="0.4mm"/></rules>
    </designrules><signals><signal name="GND"><via extent="1-64"/>
    </signal></signals></board></drawing></eagle>''')


class SourceTests(unittest.TestCase):
    def test_milling_maps_geometry_and_keeps_source(self):
        root = self.shape_board()
        ET.SubElement(root.find('.//layers'), 'layer', number='46', name='Milling')
        ET.SubElement(root.find('.//layers'), 'layer', number='20', name='BoardOutline')
        wire = ET.SubElement(root.find('.//package'), 'wire', layer='46',
                             x1='1', y1='2', x2='3', y2='4', curve='90', width='.127')
        before = ET.tostring(root)
        converted, report = translate(root)
        self.assertEqual(ET.tostring(root), before)
        actual = converted.find('.//package/wire')
        self.assertEqual(actual.attrib, dict(wire.attrib, layer='20'))
        self.assertEqual(report['milling']['primitives'], 1)
        self.assertEqual(converted.find('.//element').get('rot'), 'MR90')

    def test_preflight_groups_xml_and_multiple_rule_errors(self):
        root = board()
        b = root.find('.//board'); ET.SubElement(b, 'unknown_a'); ET.SubElement(b, 'unknown_b')
        rules = root.find('.//rules'); rules.clear()
        for i in (1, 2):
            ET.SubElement(rules, 'rule', type='Minimum Copper Width', enabled='yes',
                          name=f'invalid-{i}', priority=str(i), onescope='unknown',
                          value='.2mm', preferredvalue='.3mm', check_polywidth='no')
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp); source = folder/'source.fbrd'
            with zipfile.ZipFile(source, 'w') as z:
                z.writestr('board.brd', ET.tostring(root))
            with self.assertRaises(ValueError) as failure:
                preflight_source(source, folder/'report.json')
            for text in ('unknown_a', 'unknown_b', 'invalid-1', 'invalid-2'):
                self.assertIn(text, str(failure.exception))
            self.assertTrue((folder/'report.json').is_file())

    def shape_board(self, rotation='MR90'):
        import math
        root = board()
        b = root.find('.//board')
        plain = ET.SubElement(b, 'plain')
        points = [(0, 0), (20, 0), (20, 20), (0, 20), (0, 0)]
        for a, z in zip(points, points[1:]):
            ET.SubElement(plain, 'wire', x1=str(a[0]), y1=str(a[1]),
                          x2=str(z[0]), y2=str(z[1]), layer='20', width='0')
        shape = ET.SubElement(b, 'boardshape')
        outline = ET.SubElement(shape, 'polygonoutlinesegments')
        for x, y in points:
            ET.SubElement(outline, 'vertex', x=str(x), y=str(y))
        holes = ET.SubElement(shape, 'polygonholelist')
        # Le trou local (2, 3), tourné de 90° puis miroité, arrive en (13, 12).
        contour = ET.SubElement(holes, 'polygonholesegments')
        circle = [(13+math.cos(i*math.tau/128), 12+math.sin(i*math.tau/128)) for i in range(128)]
        for x, y in circle + circle[:1]:
            ET.SubElement(contour, 'vertex', x=str(x), y=str(y))
        lib = ET.SubElement(ET.SubElement(b, 'libraries'), 'library', name='Test')
        pkg = ET.SubElement(ET.SubElement(lib, 'packages'), 'package', name='Support')
        ET.SubElement(pkg, 'hole', x='2', y='3', drill='2')
        ET.SubElement(ET.SubElement(b, 'elements'), 'element', name='MP1',
                      library='Test', package='Support', x='10', y='10', rot=rotation)
        return root

    def test_boardshape_preserves_primitives_and_source(self):
        root = self.shape_board(); before = ET.tostring(root)
        converted, report = translate(root)
        self.assertEqual(ET.tostring(root), before)
        self.assertIsNone(converted.find('.//boardshape'))
        for path in ('.//plain', './/packages', './/elements'):
            self.assertEqual(ET.tostring(root.find(path)), ET.tostring(converted.find(path)))
        self.assertEqual(report['boardshape']['holes'], 1)

    def test_boardshape_mismatch_and_unknown_geometry_refused(self):
        for change, message in [
            (lambda r: r.find('.//hole').set('drill', '1.9'), 'découpe'),
            (lambda r: r.find('.//element').set('rot', 'R90'), 'découpe'),
            (lambda r: r.find('.//wire').set('x1', '1'), 'extérieur'),
            (lambda r: r.find('.//polygonoutlinesegments/vertex').set('curve', '90'), 'segmentés'),
            (lambda r: ET.SubElement(r.find('.//boardshape'), 'unknown'), 'structure'),
            (lambda r: r.find('.//polygonholesegments').remove(r.find('.//polygonholesegments')[-1]), 'fermé'),
        ]:
            with self.subTest(message=message):
                root = self.shape_board(); change(root)
                with self.assertRaisesRegex(ValueError, message):
                    translate(root)

    def test_xml_brd_with_boardshape_is_translated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); source = p/'modern.brd'
            source.write_bytes(ET.tostring(self.shape_board()))
            result, report = prepare_source(source, p/'out')
            self.assertTrue(report['translated'])
            self.assertIsNone(ET.parse(result).find('.//boardshape'))

    def test_inset_concave_matches_native_geometry(self):
        try:
            import pcbnew
        except ImportError:
            self.skipTest('Oracle géométrique réservé à KiCad 10')
        from shapely.geometry import Polygon
        from tools.fusion_source import _inset
        points = [(0,0),(10,0),(10,4),(4,4),(4,10),(0,10)]
        native = pcbnew.SHAPE_POLY_SET(); native.NewOutline()
        for x,y in points:
            native.Append(x*1000000, y*1000000)
        native.Deflate(200000, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 1000)
        outline = native.COutline(0)
        expected = Polygon([(outline.CPoint(i).x/1e6, outline.CPoint(i).y/1e6)
                            for i in range(outline.PointCount())])
        vertices = [ET.Element('vertex', x=str(x), y=str(y)) for x,y in points]
        actual = Polygon([(float(v.get('x')),float(v.get('y'))) for v in _inset(vertices,.2)])
        self.assertLess(actual.hausdorff_distance(expected), .0021)
        self.assertTrue(Polygon(points).covers(actual))

    def test_inset_refuses_collapsed_or_invalid_contour(self):
        from tools.fusion_source import _inset
        for points, width in [([(0,0),(1,0),(1,1),(0,1)], 1),
                              ([(0,0),(2,2),(0,2),(2,0)], .1)]:
            vertices = [ET.Element('vertex', x=str(x), y=str(y)) for x,y in points]
            with self.assertRaises(ValueError):
                _inset(vertices,width)

    def test_archive_preserves_input_and_modern_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); source=folder/'source.fbrd'
            raw=ET.tostring(board())
            with zipfile.ZipFile(source,'w') as z:
                z.writestr('../../outside.brd',raw)
            before=source.read_bytes()
            target,report=prepare_source(source,folder/'output')
            self.assertEqual(source.read_bytes(),before)
            self.assertEqual((folder/'output/source_interne.brd').read_bytes(),raw)
            self.assertEqual(report['modern_rules'],1)
            root=ET.parse(target)
            self.assertEqual(root.find('.//via').get('extent'),'1-16')
            self.assertEqual(root.find('.//rule').get('preferredvalue'),'0.4mm')
            self.assertFalse((folder/'outside.brd').exists())
            with self.assertRaises(FileExistsError):prepare_source(source,folder/'output')

    def test_legacy_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/'source.brd';data=ET.tostring(board('(1*16)'))
            src.write_bytes(data)
            target,report=prepare_source(src,p/'out')
            self.assertFalse(report['translated'])
            self.assertEqual(target.read_bytes(),data)

    def test_only_stack_metadata_mentions_physical_stack(self):
        root = board()
        for tag in ('layerstackup', 'namedviews', 'sketches', 'constructions'):
            ET.SubElement(root.find('.//board'), tag)
        _, report = translate(root)
        metadata = [w for w in report['warnings'] if w.startswith('Métadonnée')]
        self.assertEqual(len(metadata), 4)
        for warning in metadata:
            self.assertEqual('empilement physique' in warning, 'layerstackup' in warning)

    def test_ambiguous_archive_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'two.fbrd'
            with zipfile.ZipFile(p,'w') as z:
                for n in ('one.brd','two.brd'):z.writestr(n,ET.tostring(board()))
            with self.assertRaisesRegex(ValueError,'un seul'):read_source(p)

    def test_unknown_stack_blind_via_and_override_rejected(self):
        with self.assertRaisesRegex(ValueError,'Empilement'):translate(board('(1*3*64)'))
        root=board();root.find('.//via').set('extent','1-2')
        with self.assertRaisesRegex(ValueError,'non traversant'):translate(root)
        root=board();elements=ET.SubElement(root.find('.//board'),'elements')
        element=ET.SubElement(elements,'element',name='R1')
        ET.SubElement(element,'pad',name='1',diameter='2')
        with self.assertRaisesRegex(ValueError,'Surcharge'):translate(root)

    def test_four_layers_and_no_mutation(self):
        root=board('(1+2*63+64)');before=ET.tostring(root)
        converted,report=translate(root)
        self.assertEqual(ET.tostring(root),before)
        self.assertEqual(report['layer_mapping'],{1:1,2:2,303:15,304:16})
        self.assertEqual(converted.find('.//param').get('value'),'(1+2*15+16)')

    def test_polygon_external_boundary_becomes_centerline(self):
        root=board();signal=root.find('.//signal')
        p=ET.SubElement(signal,'polygonpour',layer='304',width='0.2')
        outline=ET.SubElement(p,'polygonoutlineobjects')
        for x,y in ((0,0),(10,0),(10,10),(0,10)):
            ET.SubElement(outline,'vertex',x=str(x),y=str(y))
        result,_=translate(root);poly=result.find('.//polygon')
        coords=[(float(v.get('x')),float(v.get('y'))) for v in poly]
        self.assertEqual(set(coords),{(.1,.1),(.1,9.9),(9.9,.1),(9.9,9.9)})
        self.assertEqual(poly.get('layer'),'16')

