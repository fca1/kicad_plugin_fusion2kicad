import unittest
import math
from tools.jonctions_fusion import normalize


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
