"""Contrôles de transfert, de refus et d'empilements synthétiques 4/6 couches."""
import base64
import copy
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.regles_fusion_kicad import transfer, mm
from server import transfer_rules, ConversionError
from tests.junction_fixture import connected_fixture


class RulesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.brd = ROOT/'inputs/cube_pcb1/original.brd'
        self.pcb = ROOT/'inputs/cube_pcb1/route.kicad_pcb'
        self.pro = ROOT/'inputs/cube_pcb1/source.kicad_pro'

    def run_transfer(self, **changes):
        options = dict(brd_path=self.brd, pcb_path=self.pcb, pro_path=self.pro, output=self.folder/'out', name='test')
        options.update(changes)
        return transfer(**options)

    def test_actual_board_classes_and_source_preservation(self):
        sources = {p:p.read_bytes() for p in (self.brd,self.pcb,self.pro)}
        report = self.run_transfer()
        project = json.loads((self.folder/'out/test.kicad_pro').read_text(encoding='utf-8'))
        nc = {c['name']:c for c in project['net_settings']['classes']}
        self.assertEqual(nc['BIG_POWER']['track_width'], .8)
        self.assertEqual(nc['POWER']['track_width'], .5)
        self.assertEqual(nc['FSIGNAL']['track_width'], .1524)
        self.assertEqual(nc['Default']['via_diameter'], .5)
        self.assertEqual(nc['Default']['via_drill'], .3)
        self.assertEqual(report['board_rules_after']['min_copper_edge_clearance'], .3)
        self.assertEqual(report['board_rules_after']['min_hole_to_hole'], .254)
        self.assertEqual(report['nets'], 51)
        self.assertEqual(report['net_mapping']['!CMD_RESET'], '~{CMD_RESET}')
        self.assertEqual((self.folder/'out/test.kicad_pcb').read_bytes(), sources[self.pcb])
        for path, data in sources.items(): self.assertEqual(path.read_bytes(), data)
        self.assertIn('dpGapFactor', report['untranslated_rules'])
        self.assertIn('min_hole_clearance', report['board_rules_before'])

    def test_wrong_connectivity_refused(self):
        text = self.pcb.read_text(encoding='utf-8').replace('(net "DRIVE_IRQ")','(net "WRONG")',1)
        path = self.folder/'wrong.kicad_pcb'; path.write_text(text,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Connectivité'):
            self.run_transfer(pcb_path=path)
        self.assertFalse((self.folder/'out').exists())

    def test_annular_scope_and_real_drc(self):
        # Même anneau 0,3 mm : valide pour un pad (min 0,2), invalide
        # pour un via (min 0,6). Le DRC réel vérifie la portée du DRU.
        import pcbnew
        cli = shutil.which('kicad-cli') or str(Path(sys.executable).with_name('kicad-cli.exe'))
        tree = ET.parse(self.brd)
        for key, value in dict(rlMinPadTop='.2mm', rlMinPadBottom='.2mm',
                               rlMinViaOuter='.6mm', msDrill='.25mm').items():
            tree.find(f'.//designrules/param[@name="{key}"]').set('value', value)
        brd = self.folder/'rings.brd'; tree.write(brd)
        report = self.run_transfer(brd_path=brd)
        self.assertEqual(report['board_rules_after']['min_via_annular_width'], .2)
        self.assertEqual(report['classes'][0]['after']['via_diameter'], 1.45)
        board = pcbnew.BOARD()
        fp = pcbnew.FOOTPRINT(board); fp.SetReference('J1'); board.Add(fp)
        for index, ring in enumerate((.3, .1)):
            pad = pcbnew.PAD(fp); pad.SetNumber(str(index+1))
            pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetLayerSet(pcbnew.LSET.AllCuMask())
            pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(.25+2*ring), pcbnew.FromMM(.25+2*ring)))
            pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(.25), pcbnew.FromMM(.25)))
            pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(10+index*10), pcbnew.FromMM(10)))
            fp.Add(pad)
        for index, ring in enumerate((.3, .6)):
            via = pcbnew.PCB_VIA(board)
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetWidth(pcbnew.FromMM(.25+2*ring)); via.SetDrill(pcbnew.FromMM(.25))
            via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(30+index*10), pcbnew.FromMM(10)))
            board.Add(via)
        target = self.folder/'out/test.kicad_pcb'
        pcbnew.SaveBoard(str(target), board)
        result = subprocess.run([cli, 'pcb', 'drc', '--format', 'json', '-o',
                                 str(self.folder/'drc.json'), str(target)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        violations = json.loads((self.folder/'drc.json').read_text())['violations']
        self.assertFalse(any('rule' in v['type'] for v in violations), violations)
        annular = [v for v in violations if v['type']=='annular_width']
        xs = {round(item['pos']['x']) for v in annular for item in v['items']}
        self.assertEqual(xs, {20, 30}, annular)

    def test_npth_clearance_real_drc_and_plated_scope(self):
        import pcbnew
        report = self.run_transfer()
        self.assertEqual(report['npth_copper_clearance'], .3)
        project = json.loads((self.folder/'out/test.kicad_pro').read_text())
        self.assertEqual(project['board']['design_settings']['rules']['min_hole_clearance'],
                         report['board_rules_before']['min_hole_clearance'])
        board = pcbnew.BOARD()
        # Les distances 0,27/0,31 encadrent le seuil Fusion 0,30.
        # Même géométrie pour NPTH, PTH et via ; aucun net sur les objets.
        for index, kind in enumerate(('NPTH', 'NPTH', 'PTH', 'Via')):
            x = 10 + index*10
            if kind == 'Via':
                obj = pcbnew.PCB_VIA(board)
                obj.SetViaType(pcbnew.VIATYPE_THROUGH)
                obj.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                obj.SetWidth(pcbnew.FromMM(2)); obj.SetDrill(pcbnew.FromMM(2))
                board.Add(obj)
            else:
                fp = pcbnew.FOOTPRINT(board); fp.SetReference('H'+str(index)); board.Add(fp)
                obj = pcbnew.PAD(fp); obj.SetNumber('1')
                obj.SetAttribute(pcbnew.PAD_ATTRIB_NPTH if kind == 'NPTH' else pcbnew.PAD_ATTRIB_PTH)
                obj.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
                obj.SetLayerSet(pcbnew.LSET.AllCuMask())
                obj.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(2),pcbnew.FromMM(2)))
                obj.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(2),pcbnew.FromMM(2)))
                fp.Add(obj)
            obj.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(10)))
            gap = .31 if index == 1 else .27
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                track = pcbnew.PCB_TRACK(board); track.SetLayer(layer)
                track.SetWidth(pcbnew.FromMM(.2))
                y = 10+1+gap+.1
                track.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x-2),pcbnew.FromMM(y)))
                track.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x+2),pcbnew.FromMM(y)))
                board.Add(track)
        target = self.folder/'out/test.kicad_pcb'
        pcbnew.SaveBoard(str(target), board)
        # L’oracle SWIG reste dans KiCad 10 ; Python peut venir d’un venv.
        cli = str(Path(pcbnew.__file__).resolve().parents[2]/'kicad-cli.exe')
        result = subprocess.run([cli,'pcb','drc','--format','json','-o',
                                 str(self.folder/'drc.json'),str(target)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        violations = json.loads((self.folder/'drc.json').read_text())['violations']
        self.assertFalse(any('rule' in v['type'] for v in violations),violations)
        npth = [v for v in violations if 'Fusion cuivre NPTH' in v['description']]
        self.assertTrue(npth,violations)
        xs = {round(item['pos']['x']) for v in npth for item in v['items']}
        self.assertTrue(xs <= {8,10},npth)

    def test_annular_minima_per_layer(self):
        brd, pcb, _ = self.multilayer(4)
        tree = ET.parse(brd)
        values = dict(rlMinPadTop='.2mm', rlMinPadBottom='.3mm',
                      rlMinPadInner='.1mm', rlMinViaOuter='.6mm', rlMinViaInner='.15mm')
        for key, value in values.items():
            tree.find(f'.//designrules/param[@name="{key}"]').set('value', value)
        tree.write(brd)
        report = self.run_transfer(brd_path=brd, pcb_path=pcb)
        minima = {(r['object'], r['layer']):r['minimum'] for r in report['annular_minima']}
        self.assertEqual(minima, {('Pad','F.Cu'):.2, ('Pad','B.Cu'):.3,
                                 ('Pad','In1.Cu'):.1, ('Pad','In2.Cu'):.1,
                                 ('Via','F.Cu'):.6, ('Via','B.Cu'):.6,
                                 ('Via','In1.Cu'):.15, ('Via','In2.Cu'):.15})
        self.assertEqual(report['board_rules_after']['min_via_annular_width'], .1)

    def modern_board(self, rules):
        tree = ET.parse(self.brd)
        design = tree.find('./drawing/board/designrules')
        old = design.find('rules')
        if old is not None:
            design.remove(old)
        root = ET.SubElement(design, 'rules')
        ET.SubElement(root, 'rulecategory', type='Minimum Copper Width',
                      manualdrc='yes', livedrc='yes')
        for attrs in rules:
            ET.SubElement(root, 'rule', attrs)
        path = self.folder/'modern.brd'
        tree.write(path, encoding='utf-8')
        return path

    def width_rule(self, priority='0', scope='', minimum='0.5mm', preferred='0.7mm', **extra):
        return dict(type='Minimum Copper Width', name='width-'+priority, enabled='yes',
                    priority=priority, onescope=scope, value=minimum,
                    preferredvalue=preferred, check_polywidth='no', **extra)

    def test_modern_first_match_not_strictest_and_preferred_not_minimum(self):
        # Ordre XML inversé : priorité numérique, pas ordre du fichier ou maximum.
        path = self.modern_board([
            self.width_rule('1', 'classes=1', '0.8mm', '2mm'),
            self.width_rule('2', '', '6mil', '6mil'),
            self.width_rule('0', 'classes=1,2'),
            dict(type='Copper Clearance', name='distance', enabled='yes', value='0.9mm'),
        ])
        before = path.read_bytes()
        report = self.run_transfer(brd_path=path)
        classes = {c['class']: c for c in report['classes']}
        for name in ('BIG_POWER', 'POWER'):
            self.assertEqual(classes[name]['after']['track_width'], .7)
            self.assertEqual(classes[name]['track_width_minimum'], .5)
        self.assertEqual(classes['Default']['after']['track_width'], .1524)
        rules = report['modern_rules']['rules']
        self.assertEqual(rules[0]['status'], 'shadowed')
        self.assertEqual(rules[2]['applied_classes'], ['BIG_POWER', 'POWER'])
        self.assertEqual(rules[3]['status'], 'untranslated')
        self.assertIn('0.9mm', rules[3]['xml'])
        self.assertFalse(report['modern_rules']['complete'])
        self.assertIn('distance', '\n'.join(report['warnings']))
        dru = (self.folder/'out/test.kicad_dru').read_text(encoding='utf-8')
        self.assertIn('(constraint track_width (min 0.5mm) (opt 0.7mm))', dru)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual((self.folder/'out/test.kicad_pcb').read_bytes(), self.pcb.read_bytes())

    def test_singular_class_scope_preserves_priority_and_inventory(self):
        path = self.modern_board([self.width_rule('0', 'class=2', '.4mm', '.4mm'),
                                 self.width_rule('1', '', '6mil', '6mil')])
        before = path.read_bytes()
        report = self.run_transfer(brd_path=path)
        classes = {c['class']: c for c in report['classes']}
        self.assertEqual(classes['POWER']['track_width_minimum'], .4)
        self.assertEqual(classes['POWER']['after']['track_width'], .4)
        self.assertEqual(classes['Default']['after']['track_width'], .1524)
        self.assertEqual(report['modern_rules']['rules'][0]['source']['onescope'], 'class=2')
        self.assertEqual(path.read_bytes(), before)
        for scope in ('class=99', 'class=1,2', 'class=POWER', 'class=2 or class=3'):
            path = self.modern_board([self.width_rule(scope=scope)])
            with self.assertRaisesRegex(ValueError, 'non traduisible'):
                self.run_transfer(brd_path=path, output=self.folder/'refused')

    def test_modern_exception_can_lower_global_minimum(self):
        path = self.modern_board([self.width_rule('0', 'classes=1', '0.1mm', '0.12mm')])
        report = self.run_transfer(brd_path=path)
        self.assertEqual(report['board_rules_after']['min_track_width'], .1)
        classes = {c['class']: c for c in report['classes']}
        self.assertEqual(classes['POWER']['track_width_minimum'], .5)
        self.assertEqual(classes['BIG_POWER']['after']['track_width'], .12)

    def test_signal_priority_and_separate_minimum_preference(self):
        path = self.modern_board([self.width_rule('0', 'signal=GND', '.3mm', '.45mm'),
                                 self.width_rule('1', '', '.2mm', '.25mm')])
        report = self.run_transfer(brd_path=path)
        self.assertEqual(report['net_widths']['GND']['minimum'], .3)
        self.assertEqual(report['net_widths']['GND']['preferred'], .45)
        dru = (self.folder/'out/test.kicad_dru').read_text(encoding='utf-8')
        self.assertIn("A.NetName == 'GND'", dru)
        self.assertIn('(min 0.3mm) (opt 0.45mm)', dru)

    def test_empty_signal_ignored_but_unconnected_copper_rejected(self):
        tree = ET.parse(self.brd)
        signal = ET.SubElement(tree.find('.//signals'), 'signal', name='EMPTY')
        path = self.folder/'empty.brd'; tree.write(path)
        report = self.run_transfer(brd_path=path)
        self.assertIn('EMPTY', report['empty_signals'])
        ET.SubElement(signal, 'wire', layer='1')
        tree.write(path)
        with self.assertRaisesRegex(ValueError,'sans contacts'):
            self.run_transfer(brd_path=path, output=self.folder/'other')

    def test_unsupported_or_ambiguous_modern_width_refused_before_output(self):
        first = self.width_rule()
        variants = [dict(first, onescope='signals=VCC'), dict(first, otherscope='is_via'),
                    dict(first, onescope='classes=99'), dict(first, priority='-1'),
                    dict(first, preferredvalue='0.1mm'), dict(first, value='nan'),
                    dict(first, check_polywidth='yes'), dict(first, enabled='maybe')]
        for variant in variants:
            with self.subTest(variant=variant):
                path = self.modern_board([variant])
                with self.assertRaisesRegex(ValueError, 'moderne'):
                    self.run_transfer(brd_path=path)
                self.assertFalse((self.folder/'out').exists())
        path = self.modern_board([first, self.width_rule(scope='classes=1')])
        with self.assertRaisesRegex(ValueError, 'priorités égales'):
            self.run_transfer(brd_path=path)

    def test_disabled_modern_rules_and_unknown_content_reported(self):
        path = self.modern_board([dict(self.width_rule(), enabled='no', onescope='unknown')])
        tree = ET.parse(path)
        root = tree.find('./drawing/board/designrules/rules')
        ET.SubElement(root, 'future', value='preserve-me')
        tree.write(path, encoding='utf-8')
        report = self.run_transfer(brd_path=path)
        self.assertEqual(report['modern_rules']['rules'][0]['status'], 'disabled')
        self.assertIn('preserve-me', report['modern_rules']['other_nodes'][0])
        self.assertFalse(report['modern_rules']['complete'])
        self.assertEqual(next(c for c in report['classes'] if c['class']=='BIG_POWER')['after']['track_width'], .8)

    def test_modern_category_disabled_refused(self):
        path = self.modern_board([self.width_rule()])
        tree = ET.parse(path)
        tree.find('./drawing/board/designrules/rules/rulecategory').set('manualdrc', 'no')
        tree.write(path, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'activation DRC'):
            self.run_transfer(brd_path=path)

    def test_custom_rules_and_nonempty_destination_refused(self):
        dru = self.folder/'source.kicad_dru'
        dru.write_text('(version 1)\n(rule "custom" (constraint clearance (min 1mm)))')
        with self.assertRaisesRegex(ValueError,'personnalisées'):
            self.run_transfer(dru_path=dru)
        self.run_transfer()
        with self.assertRaisesRegex(ValueError,'vide'):
            self.run_transfer()

    def multilayer(self, count):
        ids = [1,2,15,16] if count == 4 else [1,2,3,14,15,16]
        tree = ET.parse(self.brd)
        tree.find('./drawing/board/designrules/param[@name="layerSetup"]').set('value','('+'*'.join(map(str,ids))+')')
        brd = self.folder/f'{count}.brd'; tree.write(brd,encoding='utf-8')
        text = connected_fixture(self.pcb.read_text(encoding='utf-8'))
        marker = '(layers\n'
        self.assertIn(marker,text)
        additions = ''.join(f'\t\t({2*i+2} "In{i}.Cu" signal)\n' for i in range(1,count-1))
        text = text.replace(marker,marker+additions,1)
        # Placer une piste sur une couche interne pour contrôler une vraie sortie.
        start = text.index('(segment')
        text = text[:start]+text[start:].replace('(layer "F.Cu")','(layer "In1.Cu")',1)
        pcb = self.folder/f'{count}.kicad_pcb'; pcb.write_text(text,encoding='utf-8')
        return brd, pcb, ids

    def test_four_and_six_layers_rules_and_return(self):
        for count in (4,6):
            with self.subTest(count=count):
                brd,pcb,ids = self.multilayer(count)
                report = self.run_transfer(brd_path=brd,pcb_path=pcb,output=self.folder/f'rules{count}')
                self.assertEqual(list(report['layers'].values()),ids)
                output = self.folder/f'return{count}'
                args = [sys.executable,'-X','utf8',str(ROOT/'tools/kicad_routage_vers_fusion.py'),str(pcb),str(brd),'--output',str(output),'--name','test','--prepare-only']
                result = subprocess.run(args,capture_output=True,text=True,encoding='utf-8')
                self.assertEqual(result.returncode,0,result.stderr)
                verify = subprocess.run([sys.executable,str(ROOT/'tools/verifier_script_routage.py'),str(output)],capture_output=True,text=True)
                self.assertEqual(verify.returncode,0,verify.stderr)
                code = (output/'test_pistes_vias.ulp').read_text()
                self.assertIn("LAYER 'Route2'",code)
                self.assertIn('layerFound != 1',code)
                self.assertIn('117 vias',code)

    def test_blind_via_and_mismatched_stack_refused(self):
        text = self.pcb.read_text(encoding='utf-8').replace('(via\n','(via blind\n',1)
        path = self.folder/'blind.kicad_pcb';path.write_text(text,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'traversants'):
            self.run_transfer(pcb_path=path)
        brd,pcb,_ = self.multilayer(4)
        with self.assertRaisesRegex(ValueError,'Empilements incompatibles'):
            self.run_transfer(brd_path=brd)

    def test_units_and_pairwise_majorant(self):
        self.assertEqual(mm('6mil'),.1524)
        self.assertEqual(mm('0.1inch'),2.54)
        for bad in ('nan','-1','1oops'):
            with self.assertRaises(ValueError): mm(bad)
        tree = ET.parse(self.brd)
        cls = tree.find('./drawing/board/classes/class[@number="1"]')
        ET.SubElement(cls,'clearance',{'class':'2','value':'0.7'})
        brd = self.folder/'pairs.brd';tree.write(brd,encoding='utf-8')
        report = self.run_transfer(brd_path=brd)
        values = {r['class']:r['after']['clearance'] for r in report['classes']}
        self.assertEqual(values['BIG_POWER'],.7)
        self.assertEqual(values['POWER'],.7)
        self.assertTrue(any('Matrice' in w for w in report['warnings']))

    def test_server_package_and_custom_rules_declaration(self):
        payload = {'name':'test','no_custom_rules':True}
        for key,path in [('brd',self.brd),('kicad',self.pcb),('project',self.pro)]:
            payload[key]={'name':path.name,'data':base64.b64encode(path.read_bytes()).decode()}
        result = transfer_rules(payload,self.folder/'jobs')
        self.assertEqual(len(result['downloads']),6)
        self.assertTrue((self.folder/'jobs'/result['id']/'ready.json').exists())
        payload['no_custom_rules']=False
        with self.assertRaisesRegex(ConversionError,'confirmez'):
            transfer_rules(payload,self.folder/'jobs')


if __name__ == '__main__': unittest.main()
