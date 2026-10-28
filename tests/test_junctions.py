import unittest
import math
import json
from pathlib import Path
from tools.jonctions_fusion import normalize
from tools.cuivre_jonctions import contained, proof_geometries, ulp_pad_guard


class JunctionTests(unittest.TestCase):
    def wire(self,a,b,net='N',layer=1,width=.2):
        return dict(net=net,layer=layer,width=width,start=a,end=b)

    def test_contact_via_offset_and_unchanged_source(self):
        w=self.wire([.1,0],[2,0])
        a=dict(net='N',at=[0,0],radius=.3,layers=[1,16])
        result,links=normalize([w],[a])
        self.assertEqual(len(links),1)
        self.assertEqual(w['start'],[.1,0])
        self.assertEqual(links[0]['start'],[0,0])
        for p in (links[0]['start'],links[0]['end']):
            self.assertLessEqual(math.dist(p,a['at'])+links[0]['width']/2,a['radius'])

    def test_no_bridge_across_gap_net_or_layer(self):
        a=dict(net='N',at=[0,0],radius=.3,layers=[1])
        for w in (self.wire([.5,0],[1,0]),self.wire([.1,0],[1,0],net='OTHER'),self.wire([.1,0],[1,0],layer=16)):
            result,links=normalize([w],[a]);self.assertEqual(links,[])

    def test_crossing_split_on_both_axes(self):
        result,links=normalize([self.wire([-1,0],[1,0]),self.wire([0,-1],[0,1])],[])
        self.assertEqual(len(result),4)
        self.assertEqual(sum(math.dist(w['start'],w['end']) for w in result),4)
        self.assertTrue(all([0,0] in (w['start'],w['end']) for w in result))

    def test_via_center_on_midsegment_is_split_without_new_copper(self):
        result,links=normalize([self.wire([-1,0],[1,0])],[dict(net='N',at=[0,0],radius=.3,layers=[1])])
        self.assertEqual(len(result),2);self.assertEqual(links,[])

    def test_diagonal_via_and_narrower_union_link(self):
        a=dict(net='N',at=[0,0],radius=.3,layers=[1],min_width=.1524)
        for p in ([.2,.2],[.3,0]):
            result,links=normalize([self.wire(p,[2,2])],[a])
            self.assertTrue(links)
            self.assertGreaterEqual(links[0]['width'],.1524)

    def test_offset_track_endpoints(self):
        wires=[self.wire([0,0],[2,0],width=1.4),self.wire([2.001,.006],[3,.006],width=1.)]
        result,links=normalize(wires,[])
        self.assertTrue(links)

    def test_five_real_contacts_use_actual_copper_and_free_angles(self):
        cases = json.loads((Path(__file__).parent/'fixtures/jonctions_20261013.json').read_text())
        self.assertEqual(len(cases['resolved']), 5)
        for case in cases['resolved']:
            with self.subTest(net=case['net']):
                anchors = [case['anchor']]
                if 'endpoint_wire' in case:
                    wires = [case['endpoint_wire']]
                else:
                    b = case['second_anchor']; anchors.append(b)
                    p = b['at']
                    wires = [self.wire(p, [p[0]+.01,p[1]], case['net'], case['layer'], case['width'])]
                pending = []
                result, links = normalize(wires, anchors, pending)
                self.assertEqual(pending, [])
                self.assertTrue(links)
                for link in links:
                    if link['width'] < link['anchor']['min_width']:
                        self.assertTrue(link['covered_neckdown'])
                    self.assertTrue(contained(link, proof_geometries(link)))

    def test_two_real_contacts_refuse_added_copper(self):
        cases = json.loads((Path(__file__).parent/'fixtures/jonctions_20261013.json').read_text())
        self.assertEqual(len(cases['unresolved']), 2)
        for case in cases['unresolved']:
            with self.subTest(net=case['net']):
                with self.assertRaisesRegex(ValueError, 'sans jonction explicite'):
                    normalize([case['wire']], [case['anchor']],allow_covered_neckdown=False)
                pending = []
                result, links = normalize([case['wire']], [case['anchor']], pending,allow_covered_neckdown=False)
                self.assertEqual(len(pending), 1)
                self.assertEqual(links, [])

    def test_target_smaller_than_source_does_not_authorize_a_bridge(self):
        wire = self.wire([.8,.8],[2,.8])
        a = dict(net='N', at=[0,0], radius=.2, layers=[1], min_width=.2,
                 copper={'1':[dict(kind='rect',size=[2,2],at=[0,0]),
                              dict(kind='circle',diameter=.4,at=[0,0])]})
        result, links = normalize([wire],[a])
        self.assertEqual(links, [])

    def test_no_new_link_below_minimum_width(self):
        a = dict(net='N',at=[0,0],radius=.5,layers=[1],min_width=.3)
        result,links = normalize([self.wire([.1,0],[2,0],width=.1)],[a])
        self.assertTrue(links)
        self.assertTrue(all(w['width']>=.3 for w in links))

    def test_generated_guard_checks_actual_layer_and_pad_geometry(self):
        copper = {'16':[{},dict(kind='circle',diameter=1.4,at=[0,0])]}
        lines = '\n'.join(ulp_pad_guard([dict(component='TP1',pad='1',junction_copper=copper)],{16:'Bottom'}))
        self.assertIn('L.name=="Bottom"',lines)
        self.assertIn('C.pad.diameter[L.number]',lines)
        self.assertIn('PAD_SHAPE_ROUND',lines)


    def test_round_pad_guard_ignores_angle_but_preserves_size_and_shape(self):
        target=dict(kind='circle',diameter=1.65,at=[0,0],angle=90)
        code='\n'.join(ulp_pad_guard([dict(component='J3',pad='20',junction_copper={'16':[{},target]})],{16:'Bottom'}))
        self.assertNotIn('C.pad.angle',code)
        self.assertIn('C.pad.diameter[L.number])-1.650000000',code)
        self.assertIn('PAD_SHAPE_ROUND',code)

    def test_angular_guards_accept_symmetries_and_reject_different_shapes(self):
        import re
        for target,period in ((dict(kind='rect',diameter=2,angle=17),90),
                              (dict(kind='octagon',diameter=2,angle=17),45),
                              (dict(kind='rect',size=[4,1],angle=17),180)):
            code='\n'.join(ulp_pad_guard([dict(component='J',pad='1',junction_copper={'16':[{},target]})],{16:'Bottom'}))
            expected=[float(v) for v in re.findall(r'abs\(C\.(?:pad|smd)\.angle-([0-9.]+)\)',code)]
            self.assertEqual(len(expected),360//period)
            for angle in range(17,360,period):
                self.assertFalse(all(abs(angle-value)>0.0001 for value in expected))
            self.assertTrue(all(abs(18-value)>0.0001 for value in expected))
