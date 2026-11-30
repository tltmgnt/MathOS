import copy
import itertools
import tempfile
import unittest
from pathlib import Path

from mathos.memory import exact_simplicial_homology as h
from mathos.memory import exact_cohomology_rings as r


RP2 = [(0,1,2),(0,1,3),(0,2,4),(0,3,5),(0,4,5),
       (1,2,5),(1,3,4),(1,4,5),(2,3,4),(2,3,5)]


class CohomologyRingTests(unittest.TestCase):
    def test_projective_plane_nontrivial_square(self):
        faces = h.complex_from_facets(RP2)
        packet = r.ring(faces)
        self.assertEqual([len(b) for b in packet["basis"]],[1,1,1])
        self.assertEqual(packet["products"][1][1][0][0]["coordinates"],1)
        self.assertEqual(r.verify_ring(faces,packet),packet)

    def test_wedge_same_betti_different_product(self):
        wedge = [(0,1),(1,2),(0,2)]+list(itertools.combinations([0,3,4,5],3))
        packet = r.ring(h.complex_from_facets(wedge))
        self.assertEqual([len(b) for b in packet["basis"]],[1,1,1])
        self.assertEqual(packet["products"][1][1][0][0]["coordinates"],0)

    def test_empty_disconnected_and_contractible(self):
        empty = r.ring(())
        self.assertEqual(empty["basis"],[])
        self.assertEqual(empty["unit"]["coordinates"],0)
        discrete = r.ring(h.complex_from_facets([(0,),(1,)]))
        self.assertEqual(discrete["unit"]["coordinates"],3)
        self.assertEqual(r._multiply(discrete,0,1,0,2),0)
        disk = r.ring(h.complex_from_facets([(0,1,2)]))
        self.assertEqual([len(b) for b in disk["basis"]],[1,0,0])

    def test_ordered_pullbacks_and_degeneracy(self):
        circle = h.complex_from_facets([(0,1),(1,2),(0,2)])
        point = h.complex_from_facets([(0,)])
        identity = r.pullback(circle,circle,{i:i for i in range(3)})
        self.assertEqual([[w["coordinates"] for w in d] for d in identity["degrees"]],[[1],[1]])
        collapse = r.pullback(circle,point,{i:0 for i in range(3)})
        self.assertEqual(collapse["degrees"][0][0]["coordinates"],1)
        self.assertEqual(collapse["degrees"][1],[])
        with self.assertRaises(ValueError):
            r.pullback(circle,circle,{0:2,1:1,2:0})
        self.assertEqual(r.pullback((),point,{})["degrees"][0][0]["coordinates"],0)

    def test_persistent_ring_maps(self):
        disk = h.complex_from_facets([(0,1,2)])
        entries = [(f,len(f)-1) for f in disk]
        packet = r.persistent_ring_map(entries,1,2)
        self.assertEqual(packet["degrees"][1],[])
        same = r.persistent_ring_map(entries,1,1)
        self.assertEqual(same["degrees"][1][0]["coordinates"],1)
        r.persistent_ring_map(entries,-1,2)

    def test_tamper_and_restart(self):
        faces = h.complex_from_facets(RP2)
        packet = r.ring(faces)
        bad = copy.deepcopy(packet)
        bad["products"][1][1][0][0]["coordinates"] = 0
        with self.assertRaises(ValueError):
            r.verify_ring(faces,bad)
        identity = r.pullback(faces,faces,{i:i for i in range(6)})
        bad = copy.deepcopy(identity)
        bad["degrees"][1][0]["coordinates"] = 0
        with self.assertRaises(ValueError):
            r.verify_pullback(faces,faces,{i:i for i in range(6)},bad)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"rings.sqlite"
            lab = r.RingLab(path)
            rid = lab.submit(RP2)
            self.assertEqual(rid,lab.submit(reversed(RP2)))
            lab.close()
            lab = r.RingLab(path)
            try:
                self.assertEqual(lab.step(),rid)
                self.assertEqual(lab.result(rid),packet)
                self.assertIsNone(lab.step())
                with lab.db:
                    lab.db.execute("UPDATE ring_task SET packet='{}' WHERE id=?",(rid,))
                with self.assertRaises(ValueError):
                    lab.result(rid)
            finally:
                lab.close()


if __name__=="__main__":
    unittest.main()
