import copy
import itertools
import json
import unittest

from mathos.research.finite_algebra import (
    structure,certify,verify,cyclic_group,residue_ring,promote_field,regular_module,reduct,
)
from mathos.research.algebra_morphisms import (
    morphism,verify_morphism,compose,discover,direct_product,verify_product,factor,verify_factor,
)
from mathos.research.algebra_equations import (
    equation,certify_equation,verify_equation,transport,verify_transport,
)


def symmetric3():
    elements=list(itertools.permutations(range(3)))
    index={p:i for i,p in enumerate(elements)}
    mul=[index[tuple(a[b[i]] for i in range(3))] for a in elements for b in elements]
    inv=[index[tuple(a.index(i) for i in range(3))] for a in elements]
    return structure("group",{"G":6},{"one":[0],"mul":mul,"inv":inv})


def gf4():
    # F_2[t]/(t^2+t+1), coefficient bits encode 1,t.
    def mul(a,b):
        p=0
        for i in range(2):
            if b>>i&1:
                p^=a<<i
        if p&4:
            p^=7
        return p
    return structure("ring",{"R":4},{"zero":[0],"one":[1],
                     "add":[a^b for a in range(4) for b in range(4)],
                     "neg":list(range(4)),"mul":[mul(a,b) for a in range(4) for b in range(4)]})


def relabel_group(a,p):
    n=a["sizes"]["G"]
    q=[p.index(i) for i in range(n)]
    t=a["tables"]
    return structure("group",{"G":n},{"one":[p[t["one"][0]]],
                     "mul":[p[t["mul"][q[i]*n+q[j]]] for i in range(n) for j in range(n)],
                     "inv":[p[t["inv"][q[i]]] for i in range(n)]})


class AlgebraTests(unittest.TestCase):
    def test_hierarchy(self):
        for n in (1,2,3,4,6,11):
            r=residue_ring(n)
            self.assertEqual(certify(r)["status"],"valid")
            self.assertEqual(reduct(r,"additive_group"),cyclic_group(n))
            m=regular_module(r)
            self.assertEqual(certify(m)["status"],"valid")
            self.assertEqual(reduct(m,"ring"),r)
            self.assertEqual(reduct(m,"module_group"),cyclic_group(n))
            f=promote_field(r)
            self.assertEqual(f["status"],"field" if n in (2,3,11) else "not_field")
            if f["status"]=="field":
                self.assertTrue(verify(f["structure"],f["certificate"]))
                self.assertEqual(reduct(f["structure"],"ring"),r)
        f=promote_field(gf4())
        self.assertEqual(f["status"],"field")
        self.assertEqual(f["structure"]["tables"]["inv"],[0,1,3,2])

    def test_invalid_and_noncommutative(self):
        a=symmetric3()
        self.assertEqual(certify(a)["status"],"valid")
        broken=copy.deepcopy(a)
        broken["tables"]["mul"][0]=1
        c=certify(broken)
        self.assertEqual(c["status"],"invalid")
        self.assertIsNotNone(c["failure"])
        self.assertTrue(verify(broken,json.loads(json.dumps(c))))
        c["status"]="valid"
        self.assertFalse(verify(broken,c))
        with self.assertRaises(ValueError):
            structure("group",{"G":2},{"one":[False],"mul":[0,1,1,0],"inv":[0,1]})

    def test_morphisms_and_search(self):
        a,b=cyclic_group(4),cyclic_group(2)
        f=morphism(a,b,{"G":[0,1,0,1]})
        self.assertEqual(f["status"],"homomorphism")
        self.assertTrue(verify_morphism(a,b,f))
        self.assertEqual(len(list(discover(a,b))),2)
        self.assertEqual(list(discover(a,b,isomorphisms=True)),[])
        with self.assertRaises(ValueError):
            morphism(a,b,{"G":[1,0,1,0]})
        # C4 and C2 x C2 have the same order but are not isomorphic.
        p=direct_product(b,b)["structure"]
        self.assertEqual(list(discover(a,p,isomorphisms=True)),[])
        a=symmetric3()
        perm=[4,2,1,5,0,3]
        b=relabel_group(a,perm)
        iso=morphism(a,b,{"G":perm})
        self.assertEqual(iso["status"],"isomorphism")
        self.assertTrue(verify_morphism(a,b,iso))
        self.assertIsNotNone(next(discover(a,b,isomorphisms=True),None))
        inv=morphism(b,a,iso["inverse"])
        self.assertEqual(compose(a,b,a,iso,inv)["map"],{"G":list(range(6))})
        iso["inverse"]["G"][0]=5
        self.assertFalse(verify_morphism(a,b,iso))

    def test_products_and_universal_property(self):
        a,b=cyclic_group(2),cyclic_group(3)
        p=direct_product(a,b)
        self.assertTrue(verify_product(a,b,p))
        source=cyclic_group(6)
        f=morphism(source,a,{"G":[i%2 for i in range(6)]})
        g=morphism(source,b,{"G":[i%3 for i in range(6)]})
        h=factor(a,b,p,source,f,g)
        self.assertEqual(h["status"],"isomorphism")
        self.assertTrue(verify_factor(a,b,p,source,f,g,h))
        self.assertEqual(len(list(discover(source,p["structure"],isomorphisms=True))),2)
        h["map"]["G"][0]=5
        self.assertFalse(verify_factor(a,b,p,source,f,g,h))
        # Product of regular modules over varying rings.
        x,y=regular_module(residue_ring(2)),regular_module(residue_ring(3))
        m=direct_product(x,y)
        self.assertTrue(verify_product(x,y,m))
        self.assertEqual(m["structure"]["sizes"],{"R":6,"M":6})
        field=promote_field(residue_ring(2))["structure"]
        with self.assertRaises(ValueError):
            direct_product(field,field)

    def test_equations_and_transport(self):
        a=symmetric3()
        b=relabel_group(a,[4,2,1,5,0,3])
        f=next(discover(a,b,isomorphisms=True))
        nodes=[{"op":"var","index":0},{"op":"var","index":1},
               {"op":"mul","args":[0,1]},{"op":"mul","args":[1,0]}]
        e=equation("group",["G","G"],nodes,2,3)
        c=certify_equation(a,e)
        self.assertEqual(c["status"],"counterexample")
        out=transport(a,b,e,c,f)
        self.assertTrue(verify_transport(a,b,e,out))
        self.assertTrue(verify_equation(a,e,c))
        self.assertNotEqual(out["witness"]["left"],out["witness"]["right"])
        out["witness"]["left"]=out["witness"]["right"]
        self.assertFalse(verify_transport(a,b,e,out))
        e=equation("group",["G","G"],nodes,2,2)
        c=certify_equation(a,e)
        self.assertEqual(c["assignments_checked"],36)
        self.assertTrue(verify_transport(a,b,e,transport(a,b,e,c,f)))
        with self.assertRaises(ValueError):
            equation("module",["R","M"],[{"op":"var","index":0},{"op":"var","index":1},
                      {"op":"smul","args":[1,0]}],0,2)

    def test_large_finite_carrier_and_deep_terms(self):
        a=cyclic_group(33)
        c=certify(a)
        self.assertEqual(c["checks"][0]["assignments"],33**3)
        self.assertTrue(verify(a,c))
        nodes=[{"op":"var","index":0}]
        for i in range(1,401):
            nodes.append({"op":"inv","args":[i-1]})
        e=equation("group",["G"],nodes,0,400)
        self.assertEqual(certify_equation(a,e)["status"],"holds")


if __name__=="__main__":
    unittest.main()
