import itertools
import json
import unittest

from mathos.research.poincare_engine import (
    manifold,verify_manifold,presentation,simplify_group,verify_group,
    verify_cyclic_quotient,sphere_certificate,verify_sphere,transform,verify_transform,
)
from mathos.research.rational_cohomology import simplicial_cochains,cohomology,verify_cohomology


def boundary4(vertices=range(5)):
    return [list(t) for t in itertools.combinations(vertices,4)]


class PoincareTests(unittest.TestCase):
    def test_known_sphere(self):
        f=boundary4()
        c=sphere_certificate(f)
        self.assertEqual(c["manifold"]["f_vector"],[5,10,10,5])
        self.assertIsNotNone(c["manifold"]["orientation"])
        self.assertEqual(c["status"],"sphere_via_known_poincare")
        self.assertTrue(verify_sphere(f,json.loads(json.dumps(c))))
        c["group"]["steps"][0]["generator"]=999
        self.assertFalse(verify_sphere(f,c))
        dims,d=simplicial_cochains(f)
        h=cohomology(dims,d)
        self.assertEqual([r["betti"] for r in h["degrees"]],[1,0,0,1])
        self.assertTrue(verify_cohomology(dims,d,h))

    def test_invalid_manifolds(self):
        for f in [boundary4()[:-1],boundary4()+boundary4(range(5,10)),
                  boundary4()+boundary4([0,5,6,7,8]),boundary4()+[boundary4()[0]]]:
            with self.assertRaises(ValueError):
                manifold(f)
        c=manifold(boundary4())
        c["vertex_links"][0]["f_vector"]=[1,2,3]
        self.assertFalse(verify_manifold(boundary4(),c))

    def test_tietze_and_cyclic_quotient(self):
        p={"tree":[],"generators":[[0,1],[1,2]],"relators":[[1,2,-1],[2,1]]}
        c=simplify_group(p)
        self.assertEqual(c["status"],"trivial")
        self.assertTrue(verify_group(p,c))
        self.assertFalse(verify_cyclic_quotient(p,2,[1,0]))
        q={"tree":[],"generators":[[0,1]],"relators":[[1,1]]}
        c=simplify_group(q)
        self.assertEqual(c["status"],"unresolved")
        self.assertTrue(verify_group(q,c))
        self.assertTrue(verify_cyclic_quotient(q,2,[1]))
        self.assertFalse(verify_cyclic_quotient(q,3,[1]))
        self.assertFalse(verify_cyclic_quotient(q,2,[0]))
        c["status"]="trivial"
        self.assertFalse(verify_group(q,c))

    def test_bistellar_moves_and_reverse(self):
        f=boundary4()
        a={"kind":"1-4","simplex":[0,1,2,3],"opposite":[5]}
        b={"kind":"2-3","simplex":[0,1,2],"opposite":[4,5]}
        c={"kind":"3-2","simplex":[4,5],"opposite":[0,1,2]}
        d={"kind":"4-1","simplex":[5],"opposite":[0,1,2,3]}
        cert=transform(f,[a,b,c,d])
        self.assertEqual([r["f_vector"][3] for r in cert["steps"]],[8,9,8,5])
        self.assertTrue(verify_transform(f,f,json.loads(json.dumps(cert))))
        g=transform(f,[a,b])["end"]
        self.assertTrue(verify_transform(f,g,transform(f,[a,b])))
        self.assertTrue(verify_sphere(g,sphere_certificate(g)))
        with self.assertRaises(ValueError):
            transform(f,[b])
        with self.assertRaises(ValueError):
            transform(f,[{"kind":"1-4","simplex":[0,1,2,3],"opposite":[4]}])
        cert["steps"][1]["f_vector"][3]=99
        self.assertFalse(verify_transform(f,f,cert))

    def test_long_chain_without_fixed_ceiling(self):
        f=boundary4()
        moves=[]
        simplex=[0,1,2,3]
        for v in range(5,45):
            moves.append({"kind":"1-4","simplex":simplex[:],"opposite":[v]})
            simplex=[0,1,2,v]
        c=transform(f,moves)
        self.assertEqual(len(c["end"]),125)
        self.assertTrue(verify_transform(f,c["end"],c))
        self.assertEqual(sphere_certificate(c["end"])["status"],"sphere_via_known_poincare")


if __name__=="__main__":
    unittest.main()
