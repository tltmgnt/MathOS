import copy
import json
import unittest

from mathos.research.finite_categories import (
    category,certify,verify,checked,poset,group_category,algebra_category,
    verify_algebra_category,functor,verify_functor,identity,compose,natural,
    verify_natural,discover_natural,discover_functors,equivalence,
    verify_equivalence,discover_equivalences,
)
from mathos.research.category_limits import cones,universal,verify_universal,discover_limits
from mathos.research.finite_algebra import cyclic_group


def discrete(n):
    return poset(n,[[i,i] for i in range(n)])


def thin_functor(j,c,objects):
    return functor(j,c,objects,[c["arrows"].index([objects[s],objects[t]])
                                for s,t in j["arrows"]])


def indiscrete(n):
    a=[[s,t] for s in range(n) for t in range(n)]
    return category(n,a,[i*n+i for i in range(n)],
                    [[s*n+w if t==v else None for s,t in a] for v,w in a])


def diamond():
    return poset(4,[[0,0],[1,1],[2,2],[3,3],[0,1],[0,2],[0,3],[1,3],[2,3]])


class CategoryTests(unittest.TestCase):
    def test_category_laws_and_tampering(self):
        c=group_category(cyclic_group(7))
        cert=certify(c)
        self.assertEqual(cert["status"],"valid")
        self.assertEqual(cert["associativity_checked"],343)
        self.assertTrue(verify(c,json.loads(json.dumps(cert))))
        bad=category(1,[[0,0]]*3,[0],[[0,1,2],[1,2,0],[2,2,0]])
        fail=certify(bad)
        self.assertEqual(fail["status"],"invalid")
        self.assertEqual(fail["failure"]["law"],"associativity")
        self.assertTrue(verify(bad,fail))
        fail["status"]="valid"
        self.assertFalse(verify(bad,fail))
        with self.assertRaises(ValueError):
            checked(bad)
        with self.assertRaises(ValueError):
            poset(3,[[0,0],[1,1],[2,2],[0,1],[1,2]])

    def test_functors_and_naturality(self):
        c=poset(2,[[0,0],[0,1],[1,1]])
        self.assertEqual(len(list(discover_functors(c,c))),3)
        f=thin_functor(c,c,[0,0])
        g=identity(c)
        h=thin_functor(c,c,[1,1])
        self.assertEqual(compose(c,c,c,f,h),h)
        self.assertTrue(verify_functor(c,c,f))
        a=next(discover_natural(c,c,f,g))
        self.assertEqual(a["status"],"natural_transformation")
        self.assertTrue(verify_natural(c,c,f,g,a))
        self.assertEqual(list(discover_natural(c,c,f,g,isomorphisms=True)),[])
        self.assertEqual(list(discover_natural(c,c,g,f)),[])
        # A noncommuting square in a one-object category.
        z=group_category(cyclic_group(3))
        trivial=functor(z,z,[0],[0,0,0])
        with self.assertRaises(ValueError):
            natural(z,z,trivial,identity(z),[0])
        self.assertEqual(len(list(discover_natural(z,z,identity(z),identity(z)))),3)

    def test_equivalence_not_object_bijection(self):
        c,d=indiscrete(2),discrete(1)
        e=next(discover_equivalences(c,d))
        self.assertTrue(verify_equivalence(c,d,e))
        self.assertEqual(e["unit"]["status"],"natural_isomorphism")
        self.assertNotEqual(c["objects"],d["objects"])
        e["unit"]["inverse"][0]=99
        self.assertFalse(verify_equivalence(c,d,e))
        self.assertEqual(list(discover_equivalences(discrete(2),d)),[])

    def test_products_coproducts_and_empty_diagram(self):
        c=diamond()
        j=discrete(2)
        d=thin_functor(j,c,[1,2])
        p=list(discover_limits(j,c,d))
        q=list(discover_limits(j,c,d,dual=True))
        self.assertEqual([r["cone"]["apex"] for r in p],[0])
        self.assertEqual([r["cone"]["apex"] for r in q],[3])
        self.assertTrue(verify_universal(j,c,d,p[0]))
        self.assertTrue(verify_universal(j,c,d,q[0]))
        p[0]["witnesses"][0]["mediator"]=99
        self.assertFalse(verify_universal(j,c,d,p[0]))
        empty=discrete(0)
        d=functor(empty,c,[],[])
        self.assertEqual(next(discover_limits(empty,c,d))["cone"]["apex"],3)
        self.assertEqual(next(discover_limits(empty,c,d,dual=True))["cone"]["apex"],0)
        group=group_category(cyclic_group(3))
        diagram=functor(empty,group,[],[])
        failed=universal(empty,group,diagram,0,[])
        self.assertEqual(failed["status"],"not_universal")
        self.assertEqual(len(failed["failure"]["mediators"]),3)
        self.assertTrue(verify_universal(empty,group,diagram,failed))

    def test_non_discrete_diagram(self):
        c=diamond()
        j=poset(3,[[0,0],[1,1],[2,2],[0,2],[1,2]])
        d=thin_functor(j,c,[1,2,3])
        p=next(discover_limits(j,c,d))
        self.assertEqual(p["cone"]["apex"],0)
        self.assertTrue(verify_universal(j,c,d,p))
        self.assertEqual(len(list(cones(j,c,d))),1)
        j=poset(3,[[0,0],[1,1],[2,2],[0,1],[0,2]])
        d=thin_functor(j,c,[0,1,2])
        self.assertEqual(next(discover_limits(j,c,d,dual=True))["cone"]["apex"],3)
        # Discrete two-object category lacks a product of distinct objects.
        j=c=discrete(2)
        self.assertEqual(list(discover_limits(j,c,identity(c))),[])

    def test_algebra_bridge_and_large_carriers(self):
        a=[cyclic_group(1),cyclic_group(2)]
        package=algebra_category(a)
        self.assertTrue(verify_algebra_category(a,package))
        c=package["category"]
        self.assertEqual(len(c["arrows"]),5)
        j=discrete(0)
        d=functor(j,c,[],[])
        self.assertEqual(next(discover_limits(j,c,d))["cone"]["apex"],0)
        self.assertEqual(next(discover_limits(j,c,d,dual=True))["cone"]["apex"],0)
        package["maps"][0]["G"][0]=99
        self.assertFalse(verify_algebra_category(a,package))
        c=discrete(70)
        self.assertEqual(certify(c)["associativity_checked"],70)
        self.assertTrue(verify_functor(c,c,identity(c)))


if __name__=="__main__":
    unittest.main()
