import copy
import itertools
import tempfile
import unittest
from pathlib import Path

from mathos.memory import exact_simplicial_homology as h


def betti(facets):
    faces = h.complex_from_facets(facets)
    packet = h.homology(faces)
    return h.verify_homology(faces,packet)["betti"]


class ExactSimplicialTests(unittest.TestCase):
    def test_standard_spaces_and_integral_orientation(self):
        self.assertEqual(betti([]),[])
        self.assertEqual(betti([(0,),(1,)]),[2])
        self.assertEqual(betti([(0,1,2)]),[1,0,0])
        self.assertEqual(betti([(0,1),(1,2),(0,2)]),[1,1])
        sphere = list(itertools.combinations(range(4),3))
        self.assertEqual(betti(sphere),[1,0,1])
        self.assertEqual(h.signed_boundary((0,1,2)),{(1,2):1,(0,2):-1,(0,1):1})
        self.assertTrue(h.verify_square_zero(h.complex_from_facets(sphere)))
        # Six-vertex triangulation of the real projective plane: F2 sees torsion.
        rp2 = [(0,1,2),(0,1,3),(0,2,4),(0,3,5),(0,4,5),
               (1,2,5),(1,3,4),(1,4,5),(2,3,4),(2,3,5)]
        self.assertEqual(betti(rp2),[1,1,1])

    def test_rank_certificates_against_exhaustive_span(self):
        for cols in itertools.product(range(4),repeat=3):
            cert = h.reduction(cols)
            rank = h.verify_reduction(cols,cert)
            span = {h._xor(cols,mask) for mask in range(1<<len(cols))}
            self.assertEqual(len(span),1<<rank)
        cert = h.reduction([3,1,2])
        for key,value in (("reduced",1),("change",1),("steps",[2])):
            bad = copy.deepcopy(cert)
            bad[key][-1] = value
            with self.assertRaises(ValueError):
                h.verify_reduction([3,1,2],bad)

    def test_homology_representatives_and_tampering(self):
        faces = h.complex_from_facets([(0,1),(1,2),(2,0)])
        packet = h.homology(faces)
        inv = h.verify_homology(faces,packet)
        self.assertEqual(inv["euler"],0)
        self.assertEqual(inv["cohomology_dimensions"],[1,1])
        self.assertEqual(inv["cycle_representatives"][1],[7])
        bad = copy.deepcopy(packet)
        bad["invariants"]["betti"][1] = 0
        with self.assertRaises(ValueError):
            h.verify_homology(faces,bad)
        with self.assertRaises(ValueError):
            h.verify_homology(h.complex_from_facets([(0,1,2)]),packet)
        with self.assertRaises(ValueError):
            h.homology([(0,1)])
        with self.assertRaises(ValueError):
            h.complex_from_facets([(0,0)])

    def test_persistence_against_prefix_homology(self):
        entries = [((0,),0),((1,),0),((2,),0),
                   ((0,1),1),((1,2),1),((0,2),2),((0,1,2),4)]
        packet = h.persistence(entries)
        intervals = h.verify_persistence(entries,packet)
        self.assertIn((1,2,4),[(b["dimension"],b["birth"],b["death"]) for b in intervals])
        for t in range(6):
            faces = h.complex_from_facets([f for f,b in entries if b<=t])
            dimensions = h.homology(faces)["invariants"]["betti"]
            for d,n in enumerate(dimensions):
                self.assertEqual(n,sum(b["dimension"]==d and b["birth"]<=t and
                    (b["death"] is None or t<b["death"]) for b in intervals))
        bad = copy.deepcopy(packet)
        bad["intervals"][0]["death"] = 99
        with self.assertRaises(ValueError):
            h.verify_persistence(entries,bad)
        with self.assertRaises(ValueError):
            h.persistence([((0,),2),((1,),0),((0,1),1)])

    def test_simplicial_maps_and_degeneracies(self):
        source = h.complex_from_facets([(0,1,2)])
        target = h.complex_from_facets([(3,4)])
        self.assertTrue(h.verify_simplicial_map(source,target,{0:3,1:3,2:4}))
        self.assertTrue(h.verify_simplicial_map(source,source,{0:2,1:0,2:1}))
        with self.assertRaises(ValueError):
            h.verify_simplicial_map(source,h.complex_from_facets([(3,),(4,)]),{0:3,1:3,2:4})
        with self.assertRaises(ValueError):
            h.verify_simplicial_map(source,target,{0:3,1:3})

    def test_restart_dedup_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"topology.sqlite"
            lab = h.TopologyLab(path)
            rid = lab.submit([(1,0)])
            self.assertEqual(rid,lab.submit([(0,1),(1,)]))
            self.assertEqual(lab.step()["id"],rid)
            fid = lab.submit_filtration([((0,),0),((1,),1),((0,1),2)])
            lab.close()
            lab = h.TopologyLab(path)
            try:
                self.assertEqual(lab.result(rid)["betti"],[1,0])
                self.assertEqual(lab.step()["id"],fid)
                self.assertTrue(lab.result(fid))
                for _ in range(6):
                    lab.expand()
                while lab.step()["status"]!="idle":
                    pass
                with lab.db:
                    lab.db.execute("UPDATE topology_task SET packet='{}' WHERE id=?",(rid,))
                with self.assertRaises(ValueError):
                    lab.result(rid)
            finally:
                lab.close()


if __name__=="__main__":
    unittest.main()
