"""Régressions : cuivre inchangé, exceptions couvertes et minima modernes."""
import copy
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from tools.jonctions_fusion import normalize
from tools.cuivre_jonctions import contained, proof_geometries
from tools.regles_fusion_kicad import effective_widths, ulp_class_guard
from tools.kicad_routage_vers_fusion import main, fmt, quoted, point
from tools.verifier_script_routage import check, verify_conservation

ROOT = Path(__file__).resolve().parents[1]


class NeckdownTests(unittest.TestCase):
    def wire(self, a, b, width=.6):
        return dict(net='N',layer=1,width=width,start=a,end=b)

    def test_three_historical_contacts_get_covered_links_without_source_mutation(self):
        # Géométries des trois contacts traduites à l'origine : pas de
        # dépendance à un résultat utilisateur non suivi dans Git.
        pad=dict(kind='rect',size=[.4572,.6096],at=[0,0],angle=90)
        cases=[dict(anchor=dict(net='N',at=[0,0],radius=.2286,layers=[1],
                                copper={'1':[pad,copy.deepcopy(pad)]},source='pad',min_width=.6),
                    wire=self.wire([3.21,.0274],[.01,.0274]))]
        cases += [dict(anchor=dict(net='N',at=[0,0],radius=.3,layers=[1,16],
                                   source='via',min_width=.6),
                       wire=self.wire([.2,offset],[79.9,offset])) for offset in (-.2,.2)]
        for case in cases:
            with self.subTest(anchor=case['anchor']['source']):
                wire,anchor = copy.deepcopy(case['wire']),copy.deepcopy(case['anchor'])
                before = copy.deepcopy((wire,anchor))
                pending=[]
                delivered,links=normalize([wire],[anchor],pending)
                self.assertEqual(pending,[])
                self.assertEqual((wire,anchor),before)
                self.assertEqual(len(links),1)
                link=links[0]
                self.assertTrue(link['covered_neckdown'])
                self.assertGreater(link['width'],.5)
                self.assertLess(link['width'],.6)
                self.assertTrue(contained(link,proof_geometries(link)))
                for actual,expected in zip(link['start'],anchor['at']):
                    self.assertAlmostEqual(actual,expected,places=6)
                self.assertTrue(all(w['width']==.6 for w in delivered[:-1]))
                verify_conservation([wire],delivered,links)

    def test_overlap_midsegments_warns_even_without_pads(self):
        # Extrémités hors du cuivre voisin, axes disjoints, contact au milieu.
        wires=[self.wire([-2,0],[2,0],.2),self.wire([0,-2],[0,2],.2)]
        # Deux segments croisés doivent être découpés, sans avertissement.
        pending=[]; normalize(wires,[],pending)
        self.assertEqual(pending,[])
        wires=[self.wire([-1,0],[1,0],.2),self.wire([-2,.15],[2,.15],.2)]
        pending=[]; normalize(wires,[],pending,allow_covered_neckdown=False)
        self.assertTrue(any('second_wire' in p for p in pending))

    def test_no_bridge_over_gap_or_foreign_layer_or_net(self):
        a=dict(net='N',at=[0,0],radius=.3,layers=[1],min_width=.6)
        for w in (self.wire([.61,0],[2,0]),dict(self.wire([.1,0],[2,0]),net='OTHER'),
                  dict(self.wire([.1,0],[2,0]),layer=16)):
            _,links=normalize([w],[a],[])
            self.assertEqual(links,[])

    def test_conservation_accepts_splits_and_refuses_losses_or_extra_copper(self):
        source=[self.wire([0,0],[2,0])]
        split=[self.wire([0,0],[1,0]),self.wire([1,0],[2,0])]
        verify_conservation(source,split,[])
        for changed in (split[:1],split+[self.wire([2,0],[3,0])],
                        [self.wire([0,0],[2,0],.5)]):
            with self.assertRaises(AssertionError): verify_conservation(source,changed,[])

    def test_modern_net_minimum_overrides_legacy_in_both_directions(self):
        board=ET.parse(ROOT/'inputs/cube_pcb1/original.brd').find('./drawing/board')
        design=board.find('designrules')
        old=design.find('rules')
        if old is not None: design.remove(old)
        rules=ET.SubElement(design,'rules')
        ET.SubElement(rules,'rulecategory',type='Minimum Copper Width',manualdrc='yes',livedrc='yes')
        for priority,scope,minimum in [('0','signal=+24V','.3mm'),('1','','.8mm')]:
            ET.SubElement(rules,'rule',type='Minimum Copper Width',name=priority,
                          enabled='yes',priority=priority,onescope=scope,value=minimum,
                          preferredvalue='1mm',check_polywidth='no')
        result,_=effective_widths(board)
        self.assertEqual(result['+24V']['minimum'],.3)
        self.assertEqual(result['GND']['minimum'],.8)

    def test_correlated_loss_in_report_and_ulp_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                main([str(ROOT/'inputs/cube_pcb1/route.kicad_pcb'),str(ROOT/'inputs/cube_pcb1/original.brd'),
                      '--output',str(folder),'--name','test','--prepare-only'])
                check(folder)
            report_path=folder/'rapport_conversion.json'
            report=json.loads(report_path.read_text(encoding='utf-8'))
            ulp=folder/report['ulp_filename']; code=ulp.read_text(encoding='ascii')
            for i,w in enumerate(report['fusion_segments']):
                command=f"LINE {quoted(w['net'])} {fmt(w['width'])} {point(w['start'])} {point(w['end'])};\n"
                line='  printf("%s", '+json.dumps(command,ensure_ascii=True)+');'
                if line in code and w not in report['junctions']:
                    report['fusion_segments'].pop(i)
                    code=code.replace(line+'\n','',1)
                    break
            else: self.fail('Aucun segment source trouvé')
            report_path.write_text(json.dumps(report),encoding='utf-8')
            ulp.write_text(code,encoding='ascii')
            with self.assertRaisesRegex(AssertionError,'Cuivre source|Groupes cuivre'):
                check(folder)

    def test_class_guard_checks_source_names_counts_and_widths(self):
        board=ET.parse(ROOT/'inputs/cube_pcb1/original.brd').find('./drawing/board')
        guard='\n'.join(ulp_class_guard(board))
        self.assertIn('B.classes(C)',guard)
        self.assertIn('C.width',guard)
        self.assertIn('C.name',guard)
        self.assertIn('classCount!=',guard)

    def test_undefined_class_slots_do_not_change_expected_definitions(self):
        board=ET.parse(ROOT/'inputs/cube_pcb1/original.brd').find('./drawing/board')
        expected=ulp_class_guard(board)
        # Des emplacements vides peuvent apparaitre dans le XML comme dans
        # B.classes ; ils ne doivent devenir ni exigences ni classes inconnues.
        classes=board.find('classes')
        for number in range(4,16):
            ET.SubElement(classes,'class',number=str(number),name='',width='0',drill='0')
        self.assertEqual(ulp_class_guard(board),expected)
        self.assertIn('if (C.name!="") { classCount++;',expected[0])

    def test_failure_keeps_diagnostic_folder_without_enabling_old_result(self):
        # Le service peut échouer après avoir créé des rapports : le dossier
        # reste accessible, mais aucune ancienne commande RUN n'est réutilisée.
        from unittest.mock import MagicMock,patch
        from tests.test_plugin_integration import PluginIntegrationTests
        helper=PluginIntegrationTests()
        with tempfile.TemporaryDirectory() as tmp:
            helper.service(Path(tmp))
            import importlib
            action=importlib.import_module('passerelle_fusion.action')
            dialog=MagicMock();dialog.process=None
            dialog.brd.GetPath.return_value=str(ROOT/'inputs/cube_pcb1/original.brd')
            job=Path(tmp)/'diagnostic';job.mkdir()
            def fail(*args):
                action.run.last_job=job
                raise ValueError('Erreur avec rapport')
            with patch.object(action.wx,'BusyCursor',side_effect=contextlib.nullcontext),patch.object(action,'run',side_effect=fail),patch.object(action,'print',create=True):
                action.BridgeDialog.prepare(dialog,None,'from_kicad')
            self.assertEqual(dialog.diagnostic_folder,job)
            self.assertIn(str(job),dialog.result.SetValue.call_args.args[0])
            dialog.open.Enable.assert_not_called()
            dialog.copy.Enable.assert_not_called()
        helper.doCleanups()
