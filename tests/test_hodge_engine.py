import json
import unittest
from fractions import Fraction

from mathos.research.rational_cohomology import (
    matrix,rank_certificate,verify_rank,cohomology,verify_cohomology,simplicial_cochains,
)
from mathos.research.rational_ideals import (
    groebner,verify_groebner,membership,verify_membership,
)
from mathos.research.projective_hodge import (
    hodge_numbers,cycle_basis,cycle_certificate,verify_cycles,
)


class HodgeTests(unittest.TestCase):
    def test_row_certificate(self):
        a=matrix(3,3,[[0,2,1],[1,3,4],[2,6,8]])
        cert=rank_certificate(a)
        self.assertEqual(cert["pivots"],[0,1])
        self.assertTrue(verify_rank(a,json.loads(json.dumps(cert))))
        cert["operations"].append(["scale",0,["0","1"]])
        self.assertFalse(verify_rank(a,cert))

    def test_cohomology_examples(self):
        cases=[
            ([],[0]),
            ([[0],[1]],[2]),
            ([[0,1],[1,2],[0,2]],[1,1]),
            ([[0,1,2]],[1,0,0]),
            ([[0,1,2],[0,1,3],[0,2,3],[1,2,3]],[1,0,1]),
        ]
        for facets,expected in cases:
            dims,d=simplicial_cochains(facets)
            c=cohomology(dims,d)
            self.assertEqual([r["betti"] for r in c["degrees"]],expected)
            self.assertTrue(verify_cohomology(dims,d,json.loads(json.dumps(c))))
            c["degrees"][0]["betti"]+=1
            self.assertFalse(verify_cohomology(dims,d,c))

    def test_exact_harmonic_basis_and_invalid_complex(self):
        dims=[1,3,1]
        d=[matrix(3,1,[[1],[1],[0]]),matrix(1,3,[[1,-1,0]])]
        c=cohomology(dims,d)
        self.assertEqual([r["betti"] for r in c["degrees"]],[0,1,0])
        self.assertEqual(c["degrees"][1]["harmonic_basis"]["entries"],
                         [[["0","1"]],[["0","1"]],[["1","1"]]])
        self.assertTrue(verify_cohomology(dims,d,c))
        with self.assertRaises(ValueError):
            cohomology([1,1,1],[matrix(1,1,[[1]]),matrix(1,1,[[1]])])
        with self.assertRaises(ValueError):
            matrix(1,1,[[0.5]])

    def test_large_cycle_and_high_degree_complex(self):
        n=65
        dims,d=simplicial_cochains([[i,(i+1)%n] for i in range(n)])
        c=cohomology(dims,d)
        self.assertEqual([r["betti"] for r in c["degrees"]],[1,1])
        self.assertTrue(verify_cohomology(dims,d,c))
        dims=[0]*151+[1]
        d=[matrix(b,a,[[] for _ in range(b)]) for a,b in zip(dims,dims[1:])]
        c=cohomology(dims,d)
        self.assertEqual(c["degrees"][-1]["betti"],1)
        self.assertTrue(verify_cohomology(dims,d,c))

    def test_groebner_and_membership(self):
        # I=(x^2-y, xy-1); elimination yields y^3-1.
        gens=[[[[2,0],1],[[0,1],-1]],[[[1,1],1],[[0,0],-1]]]
        c=groebner(2,gens)
        self.assertTrue(verify_groebner(2,gens,json.loads(json.dumps(c))))
        self.assertGreater(len(c["basis"]),2)
        for target,status in [
            ([[[0,3],1],[[0,0],-1]],"member"),
            ([[[3,0],1],[[0,0],-1]],"member"),
            ([[[1,0],1]],"not_member"),
        ]:
            result=membership(2,gens,target,c)
            self.assertEqual(result["status"],status)
            self.assertTrue(verify_membership(2,gens,target,c,result))
            result["status"]="member" if status=="not_member" else "not_member"
            self.assertFalse(verify_membership(2,gens,target,c,result))
        c["provenance"][0]=[[],[]]
        self.assertFalse(verify_groebner(2,gens,c))

    def test_zero_unit_and_large_exponents(self):
        for gens in [[],[[]],[[[[],2]]]]:
            c=groebner(0,gens)
            self.assertTrue(verify_groebner(0,gens,c))
            r=membership(0,gens,[[[],1]],c)
            self.assertEqual(r["status"],"member" if gens==[[[[],2]]] else "not_member")
        gens=[[[[1000],1]]]
        c=groebner(1,gens)
        target=[[[1001],Fraction(2,3)]]
        r=membership(1,gens,target,c)
        self.assertTrue(verify_membership(1,gens,target,c,r))
        self.assertEqual(r["status"],"member")

    def test_projective_product_hodge_model(self):
        self.assertEqual(hodge_numbers([2,1]),{"diagonal":[1,2,2,1],
                         "betti":[1,0,2,0,2,0,1],"euler":6})
        self.assertEqual(list(cycle_basis([2,1],2)),[[1,1],[2,0]])
        terms=[[[2,0],"1/2"],[[1,1],-3],[[0,2],5]]
        c=cycle_certificate([2,1],2,terms)
        self.assertEqual(len(c["cycles"]),2)
        self.assertTrue(verify_cycles([2,1],2,terms,c))
        c["cycles"]=[]
        self.assertFalse(verify_cycles([2,1],2,terms,c))
        self.assertEqual(hodge_numbers([1]*100)["euler"],2**100)
        with self.assertRaises(ValueError):
            cycle_certificate([2,1],1,terms)


if __name__=="__main__":
    unittest.main()
