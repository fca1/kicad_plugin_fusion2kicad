"""Zones : conservation du contour électrique et refus avant sortie partielle."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from tools.kicad_routage_vers_fusion import copper_zones, main, parse, nodes
from tools.verifier_script_routage import check
from tools.polygon_replacement import inventory
from tests.junction_fixture import connected_fixture

ROOT = Path(__file__).resolve().parents[1]
try:
    import pcbnew
except ImportError:
    pcbnew = None
ZONE = '''(zone (net "GND") (layer "B.Cu")
 (connect_pads yes (clearance 0.2)) (min_thickness 0.1)
 (fill yes (thermal_gap 0.2) (thermal_bridge_width 0.2) (island_removal_mode 0))
 (polygon (pts (xy 40 80) (xy 100 80) (xy 100 130) (xy 40 130))))'''


class ZoneTests(unittest.TestCase):
    def test_zone_limits_deliver_routing_without_polygon_changes(self):
        # Exerciser les deux verrous : analyse KiCad et remplacement Fusion.
        # Un cas avec une zone valide avant une zone refusée interdit aussi
        # un transfert partiel silencieux.
        variants = [ZONE+ZONE, ZONE.replace('connect_pads yes','connect_pads no'),
                    ZONE.replace('island_removal_mode 0','island_removal_mode 2'),
                    ZONE.replace('(zone','(zone (keepout (tracks not_allowed))'),
                    ZONE.replace('(polygon','(polygon (pts (xy 1 1) (xy 2 1) (xy 2 2))) (polygon'),
                    ZONE+ZONE.replace('B.Cu','F.Cu').replace('connect_pads yes','connect_pads no'),
                    ZONE, '', ZONE.replace('"GND"','"UNKNOWN_ZONE_NET"')]
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root=Path(tmp)
            original=connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8'))
            for i,variant in enumerate(variants):
                with self.subTest(variant=i):
                    pcb=root/f'zone{i}.kicad_pcb'
                    pcb.write_text(original.rstrip()[:-1]+variant+')',encoding='utf-8')
                    tree=ET.parse(ROOT/'inputs/cube_pcb1/original.brd')
                    if i in (6,7):
                        signal=next(s for s in tree.findall('.//signals/signal') if s.get('name')=='GND')
                        polygon=ET.SubElement(signal,'polygon',layer='16',width='0.1')
                        for x,y in [(0,0),(10,0),(9,10),(0,10)]:
                            ET.SubElement(polygon,'vertex',x=str(x),y=str(y))
                    brd=root/f'source{i}.brd';tree.write(brd)
                    before=(pcb.read_bytes(),brd.read_bytes())
                    out=root/f'resultat{i}'
                    main([str(pcb),str(brd),'--output',str(out)])
                    check(out)
                    report=json.loads((out/'rapport_conversion.json').read_text(encoding='utf-8'))
                    self.assertTrue(report['preserve_fusion_zones'])
                    self.assertEqual(report['zones_transferred'],0)
                    self.assertEqual(report['replaced_polygons'],[])
                    ulp=out/report['ulp_filename'];code=ulp.read_text()
                    self.assertNotIn('POLYGON ',code)
                    self.assertNotIn('DELETE ',code)
                    self.assertNotIn('setgroup(',code)
                    verified=json.loads((out/'verification_script.json').read_text())
                    self.assertTrue(all(c['segments_exact']>0 and c['vias_exact']>0 for c in verified['checks']))
                    self.assertEqual(before,(pcb.read_bytes(),brd.read_bytes()))
                    # Le vérificateur doit interdire une suppression injectée.
                    ulp.write_text(code.replace('GRID MM;','DELETE (>0 0);'))
                    with self.assertRaises(AssertionError):
                        check(out)

    def test_replacement_inventory_rejects_unmatched_and_complex_sources(self):
        xml = '<board><signals><signal name="GND"><polygon layer="16" width="0.1"><vertex x="0" y="0"/><vertex x="5" y="0"/><vertex x="5" y="5"/><vertex x="0" y="5"/></polygon></signal></signals></board>'
        zone = [dict(net='GND', layer=16)]
        self.assertEqual(len(inventory(ET.fromstring(xml), zone, {16:'Bottom'})), 1)
        for variant, destinations in [(xml, []), (xml.replace('name="GND"', 'name="OTHER"'), zone),
                                      (xml.replace('x="5" y="5"', 'x="4" y="5"'), zone),
                                      (xml.replace('x="0" y="0"', 'x="0" y="0" curve="90"'), zone)]:
            with self.subTest(xml=variant), self.assertRaises(AssertionError):
                inventory(ET.fromstring(variant), destinations, {16:'Bottom'})

    def test_replacement_delivery_guard_and_deletion_corruption(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root=Path(tmp)
            pcb=root/'zone.kicad_pcb'
            original=connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8'))
            pcb.write_text(original.rstrip()[:-1]+ZONE+')',encoding='utf-8')
            tree=ET.parse(ROOT/'inputs/cube_pcb1/original.brd')
            signal=next(s for s in tree.findall('.//signals/signal') if s.get('name')=='GND')
            polygon=ET.SubElement(signal,'polygon',layer='16',width='0.1')
            for x,y in [(0,0),(10,0),(10,10),(0,10)]:
                ET.SubElement(polygon,'vertex',x=str(x),y=str(y))
            brd=root/'source.brd';tree.write(brd)
            for flags in ([], ['--prepare-only', '--quiet-prepare'], ['--confirm-apply']):
                out=root/('confirm' if '--confirm-apply' in flags else 'quiet' if flags else 'normal')
                main([str(pcb),str(brd),'--output',str(out)]+flags)
                check(out)
                report=json.loads((out/'rapport_conversion.json').read_text())
                ulp=out/report['ulp_filename']; code=ulp.read_text()
                # Le SCR actif relance --apply : ce passage doit sortir avant
                # sa réécriture, tout en conservant contrôle et génération du corps.
                apply_pos = code.index('if (argc>1 && argv[1]=="--apply") {')
                launch_write = code.index('output(launcherPath, "wt") {')
                self.assertLess(code.index('if (issue!="")'), apply_pos)
                self.assertLess(code.index('output(scriptPath, "wt")'), apply_pos)
                self.assertLess(apply_pos, launch_write)
                self.assertIn('exit("SCRIPT \'" + scriptPath + "\';");',
                              code[apply_pos:launch_write])
                for old,new in [('DELETE (>0 0);',''),('clrgroup(B);',''),
                                ('polygonCount!=1','polygonCount!=2'),('RUN \'%s\' --apply','RUN \'%s\'')]:
                    ulp.write_text(code.replace(old,new))
                    with self.subTest(old=old,flags=flags), self.assertRaises(AssertionError):
                        check(out)
                ulp.write_text(code)

    def extract(self, root):
        return copper_zones(root, {'F.Cu':1,'B.Cu':16}, {'GND':'GND'},
                            lambda p: [float(p[0])-38.5011,136.0036-float(p[1])])

    def test_direct_zone_transforms_without_cached_fill(self):
        z = self.extract(parse('(kicad_pcb '+ZONE+')'))[0]
        self.assertEqual(z['net'], 'GND')
        self.assertEqual(z['layer'],16)
        self.assertAlmostEqual(z['vertices'][0][0],1.4989)
        self.assertAlmostEqual(z['vertices'][0][1],56.0036)
        self.assertEqual((z['isolate'],z['width'],z['orphans'],z['thermals']),(.2,.1,False,False))
        self.assertTrue(self.extract(parse('(kicad_pcb '+ZONE.replace('island_removal_mode 0','island_removal_mode 1')+')'))[0]['orphans'])

    def test_unsafe_zone_settings_rejected(self):
        variants = [ZONE.replace('connect_pads yes','connect_pads no'),
                    ZONE.replace('island_removal_mode 0','island_removal_mode 2'),
                    ZONE.replace('(fill yes','(fill yes (mode hatch)'),
                    ZONE.replace('(layer "B.Cu")','(layers "F.Cu" "B.Cu")'),
                    ZONE.replace('(zone','(zone (keepout (tracks not_allowed))'),
                    ZONE.replace('(zone','(zone (priority -1)'),
                    ZONE.replace('(zone','(zone (priority 1.5)'),
                    ZONE.replace('(min_thickness 0.1)','(min_thickness nan)'),
                    ZONE.replace('(xy 100 80) (xy 100 130)','(xy 100 130) (xy 100 80)'),
                    ZONE.replace('(xy 40 130)','(xy 40 80)'),
                    ZONE.replace('(polygon','(polygon (pts (xy 1 1) (xy 2 1) (xy 2 2))) (polygon')]
        for variant in variants:
            with self.subTest(zone=variant), self.assertRaises(AssertionError):
                self.extract(parse('(kicad_pcb '+variant+')'))
        with self.assertRaisesRegex(AssertionError,'multiples'):
            self.extract(parse('(kicad_pcb '+ZONE+ZONE+')'))
        with self.assertRaisesRegex(AssertionError,'locale'):
            self.extract(parse('(kicad_pcb '+ZONE+' (footprint (pad "1" thru_hole circle (zone_connect 1))))'))

    def test_delivery_and_corruption_detection(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            pcb = root/'zone.kicad_pcb'
            original = connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8'))
            pcb.write_text(original.rstrip()[:-1]+ZONE+')',encoding='utf-8')
            out = root/'resultat'
            main([str(pcb),str(ROOT/'inputs/cube_pcb1/original.brd'),'--output',str(out)])
            check(out)
            result=json.loads((out/'verification_script.json').read_text())
            self.assertTrue(all(c['zone_contours_exact']==1 for c in result['checks']))
            report=json.loads((out/'rapport_conversion.json').read_text())
            ulp=out/report['ulp_filename']
            code=ulp.read_text()
            for before,after in [("POLYGON 'GND'","POLYGON 'POWER'"),
                                 ('CHANGE THERMALS OFF','CHANGE THERMALS ON'),
                                 ('CHANGE ORPHANS OFF','CHANGE ORPHANS ON'),
                                 ('CHANGE ISOLATE 0.2','CHANGE ISOLATE 0.3')]:
                ulp.write_text(code.replace(before,after))
                with self.subTest(before=before), self.assertRaises(AssertionError): check(out)

    def test_distinct_layers_with_priorities_and_same_layer_rejection(self):
        bottom = ZONE.replace('(zone', '(zone (priority 6)')
        top = bottom.replace('B.Cu', 'F.Cu')
        result = self.extract(parse('(kicad_pcb '+bottom+top+')'))
        self.assertEqual([(z['layer'], z['rank']) for z in result], [(16, 1), (1, 1)])
        # Une priorité différente ou un contour disjoint ne doit pas contourner
        # le refus : les interactions sur une même couche ne sont pas validées.
        for other in (bottom.replace('priority 6', 'priority 2'),
                      bottom.replace('40 ', '140 ').replace('100 ', '200 ')):
            with self.assertRaisesRegex(AssertionError, 'même couche'):
                self.extract(parse('(kicad_pcb '+bottom+other+')'))

    def test_two_layer_delivery_and_missing_zone_detection(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            pcb = root/'zones.kicad_pcb'
            original = connected_fixture((ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8'))
            bottom = ZONE.replace('(zone', '(zone (priority 6)')
            pcb.write_text(original.rstrip()[:-1]+bottom+bottom.replace('B.Cu', 'F.Cu')+')', encoding='utf-8')
            out = root/'resultat'
            main([str(pcb), str(ROOT/'inputs/cube_pcb1/original.brd'), '--output', str(out)])
            check(out)
            result = json.loads((out/'verification_script.json').read_text())
            self.assertTrue(all(c['zone_contours_exact'] == 2 for c in result['checks']))
            report = json.loads((out/'rapport_conversion.json').read_text())
            ulp = out/report['ulp_filename']
            lines = ulp.read_text().splitlines(keepends=True)
            polygon_line = next(i for i, line in enumerate(lines) if "POLYGON 'GND'" in line)
            del lines[polygon_line]
            ulp.write_text(''.join(lines))
            with self.assertRaisesRegex(AssertionError, 'Zones différentes'):
                check(out)

    def test_arc_rejection_is_specific_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);pcb=root/'arc.kicad_pcb'
            pcb.write_text('(kicad_pcb (arc))')
            with self.assertRaisesRegex(AssertionError,'Arcs de pistes'):
                main([str(pcb),str(ROOT/'inputs/cube_pcb1/original.brd'),'--output',str(root/'resultat')])
            self.assertFalse((root/'resultat').exists())

    @unittest.skipUnless(pcbnew, 'Lecture sémantique par KiCad nécessaire')
    def test_island_and_connection_mapping_against_kicad(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'zone.kicad_pcb'
            original=(ROOT/'inputs/cube_pcb1/route.kicad_pcb').read_text(encoding='utf-8').rstrip()[:-1]
            for mode in (0,1):
                zone=ZONE.replace('island_removal_mode 0',f'island_removal_mode {mode}')
                path.write_text(original+zone+')',encoding='utf-8')
                board=pcbnew.LoadBoard(str(path)); actual=list(board.Zones())[0]
                result=self.extract(parse('(kicad_pcb '+zone+')'))[0]
                self.assertEqual(result['orphans'],actual.GetIslandRemovalMode()==pcbnew.ISLAND_REMOVAL_MODE_NEVER)
                self.assertEqual(actual.GetPadConnection(),2)
                self.assertEqual(result['width'],pcbnew.ToMM(actual.GetMinThickness()))
