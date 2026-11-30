import copy
import itertools
import math
import tempfile
from pathlib import Path
import unittest

from mathos.memory import exact_integral_homology as h
from mathos.memory import exact_simplicial_homology as s


class IntegralHomologyTests(unittest.TestCase):
    def test_smith_against_determinantal_divisors(self):
        for a,b,c,d in itertools.product(range(-2,3),repeat=4):
            rows = [[a,b],[c,d]]
            packet = h.smith(rows,2,2)
            diag,_ = h.verify_smith(rows,2,2,packet)
            first = math.gcd(a,b,c,d)
            det = abs(a*d-b*c)
            self.assertEqual(diag,[first,det//first if first else 0])
            self.assertEqual(sum(x!=0 for x in diag),h.rational_rank(rows,2,2))
        for rows,m,n in (([],0,3),([[],[]],2,0),([[4,6,10]],1,3)):
            packet = h.smith(rows,m,n)
            diag,_ = h.verify_smith(rows,m,n,packet)
            self.assertEqual(sum(x!=0 for x in diag),h.rational_rank(rows,m,n))

    def test_rectangular_smith_and_transport(self):
        rows = [[2,4,6],[-1,3,5]]
        packet = h.smith(rows,2,3)
        diag,transported = h.verify_smith(rows,2,3,packet,[[1],[-8],[5]],1)
        self.assertEqual(diag,[1,2])
        self.assertEqual(transported[:2],[[0],[0]])
        self.assertEqual(abs(transported[2][0]),1)

    def test_integral_kernel_lattice_not_rational_nullspace(self):
        dims = [1,2,1]
        boundaries = [[],[[2,4]],[[-6],[3]]]
        packet = h.integral_homology(dims,boundaries)
        inv = h.verify_integral_homology(dims,boundaries,packet)
        self.assertEqual(inv["rational_betti"],[0,0,0])
        self.assertEqual([g["torsion"] for g in inv["groups"]],[[2],[3],[]])
        self.assertEqual(h.coefficient_check(dims,boundaries,packet,2)["betti"],[1,1,0])
        self.assertEqual(h.coefficient_check(dims,boundaries,packet,3)["betti"],[0,1,1])
        self.assertEqual(h.coefficient_check(dims,boundaries,packet,5)["betti"],[0,0,0])

    def test_invariant_factors_and_mixed_groups(self):
        dims = [3,3]
        boundaries = [[],[[2,0,0],[0,3,0],[0,0,0]]]
        packet = h.integral_homology(dims,boundaries)
        inv = h.verify_integral_homology(dims,boundaries,packet)
        self.assertEqual(inv["rational_betti"],[1,1])
        self.assertEqual([g["torsion"] for g in inv["groups"]],[[6],[]])
        self.assertEqual(h.coefficient_check(dims,boundaries,packet,2)["betti"],[2,2])
        self.assertEqual(h.coefficient_check(dims,boundaries,packet,3)["betti"],[2,2])

    def test_simplicial_spaces(self):
        rp2 = [(0,1,2),(0,1,3),(0,2,4),(0,3,5),(0,4,5),
               (1,2,5),(1,3,4),(1,4,5),(2,3,4),(2,3,5)]
        examples = [
            ([],[],[]),
            ([(0,1,2)],[1,0,0],[[],[],[]]),
            ([(0,1),(1,2),(0,2)],[1,1],[[],[]]),
            (list(itertools.combinations(range(4),3)),[1,0,1],[[],[],[]]),
            (rp2,[1,0,0],[[],[2],[]]),
        ]
        for facets,betti,torsion in examples:
            with self.subTest(facets=facets):
                faces = s.complex_from_facets(facets)
                packet = h.analyze_simplicial(faces)
                result = h.verify_simplicial(faces,packet)
                self.assertEqual(result["rational_betti"],betti)
                self.assertEqual([g["torsion"] for g in result["groups"]],torsion)

    def test_malformed_and_tampered_certificates(self):
        dims = [1,2,1]
        boundaries = [[],[[2,4]],[[-6],[3]]]
        packet = h.integral_homology(dims,boundaries)
        for field in ("diagonal","operations"):
            bad = copy.deepcopy(packet)
            target = bad["degrees"][1]["outgoing"]
            if field=="diagonal":
                target[field][0] += 1
            else:
                target[field].append(["c","add",0,0,2])
            with self.assertRaises(ValueError):
                h.verify_integral_homology(dims,boundaries,bad)
        bad = copy.deepcopy(packet)
        bad["invariants"]["groups"][1]["torsion"] = []
        with self.assertRaises(ValueError):
            h.verify_integral_homology(dims,boundaries,bad)
        with self.assertRaises(ValueError):
            h.integral_homology(dims,[[],[[2,4]],[[1],[1]]])
        with self.assertRaises(ValueError):
            h.smith([[True]],1,1)
        with self.assertRaises(ValueError):
            h.verify_smith([[2,0],[0,3]],2,2,{"operations":[],"diagonal":[2,3]})
        with self.assertRaises(ValueError):
            h.coefficient_check(dims,boundaries,packet,4)

    def test_durable_torsion_search_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"integral.sqlite"
            lab = h.IntegralLab(path)
            first = lab.expand()
            self.assertEqual(first,lab.submit([0,1,1],[[],[],[[2]]]))
            self.assertEqual(lab.step()["id"],first)
            self.assertEqual(lab.result(first)["groups"][1]["torsion"],[2])
            second = lab.expand()
            lab.close()
            lab = h.IntegralLab(path)
            try:
                self.assertEqual(lab.step()["id"],second)
                self.assertEqual(lab.result(second)["groups"][1]["torsion"],[3])
                rid = lab.submit_facets([(0,1),(1,2),(0,2)])
                self.assertEqual(lab.step()["id"],rid)
                self.assertEqual(lab.result(rid)["rational_betti"],[1,1])
                with lab.db:
                    lab.db.execute("UPDATE integral_task SET packet='{}' WHERE id=?",(first,))
                with self.assertRaises(ValueError):
                    lab.result(first)
            finally:
                lab.close()


if __name__=="__main__":
    unittest.main()
