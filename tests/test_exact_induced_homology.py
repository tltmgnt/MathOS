import copy
import itertools
import unittest

from mathos.memory import exact_simplicial_homology as h
from mathos.memory import exact_induced_homology as m


class InducedHomologyTests(unittest.TestCase):
    def setUp(self):
        self.circle = h.complex_from_facets([(0,1),(1,2),(0,2)])
        self.disk = h.complex_from_facets([(0,1,2)])
        self.point = h.complex_from_facets([(0,)])

    def test_identity_and_collapse(self):
        identity = m.induced_map(self.circle,self.circle,{i:i for i in range(3)})
        self.assertEqual([d["matrix"] for d in identity["degrees"]],[[1],[1]])
        collapse = m.induced_map(self.circle,self.point,{i:0 for i in range(3)})
        self.assertEqual([d["rank"] for d in collapse["degrees"]],[1,0])
        self.assertEqual(collapse["degrees"][1]["kernel_dimension"],1)

    def test_filling_boundary_witness(self):
        f = {i:i for i in range(3)}
        packet = m.induced_map(self.circle,self.disk,f)
        self.assertEqual(packet["degrees"][1]["matrix"],[0])
        self.assertEqual(packet["degrees"][1]["boundary_witnesses"],[1])
        for key,value in (("matrix",[1]),("boundary_witnesses",[0]),("rank",1)):
            bad = copy.deepcopy(packet)
            bad["degrees"][1][key] = value
            with self.assertRaises(ValueError):
                m.verify_induced_map(self.circle,self.disk,f,bad)
        with self.assertRaises(ValueError):
            m.verify_induced_map(self.circle,self.disk,{0:1,1:0,2:2},packet)

    def test_composition_and_permutations(self):
        for perm in itertools.permutations(range(3)):
            f = dict(enumerate(perm))
            g = {w:v for v,w in f.items()}
            packet = m.composition(self.circle,self.circle,self.circle,f,g)
            self.assertEqual([d["matrix"] for d in packet["degrees"]],[[1],[1]])
        packet = m.composition(self.circle,self.disk,self.point,
                               {i:i for i in range(3)},{i:0 for i in range(3)})
        self.assertEqual(packet["degrees"][1]["rank"],0)

    def test_persistent_ranks(self):
        entries = [(f,0 if len(f)==1 else 1 if len(f)==2 else 3) for f in self.disk]
        for a,b in itertools.combinations_with_replacement(range(-1,5),2):
            self.assertEqual(m.persistence_rank(entries,a,b,1),int(1<=a<=b<3))
        self.assertEqual(m.persistence_rank(entries,0,3,0),1)

    def test_discovery_and_empty_complex(self):
        results = list(m.discover_maps(self.circle,self.circle))
        self.assertEqual(len(results),27)
        self.assertEqual(sum(iso for _,_,iso in results),6)
        self.assertEqual(list(m.discover_maps(self.point,())),[])
        self.assertTrue(list(m.discover_maps((),()))[0][2])
        self.assertFalse(list(m.discover_maps((),self.point))[0][2])

    def test_disconnected_rank_and_invalid_map(self):
        discrete = h.complex_from_facets([(0,),(1,)])
        packet = m.induced_map(discrete,self.point,{0:0,1:0})
        self.assertEqual(packet["degrees"][0]["matrix"],[1,1])
        self.assertEqual(packet["degrees"][0]["kernel_dimension"],1)
        with self.assertRaises(ValueError):
            m.induced_map(self.circle,discrete,{0:0,1:1,2:0})


if __name__=="__main__":
    unittest.main()
