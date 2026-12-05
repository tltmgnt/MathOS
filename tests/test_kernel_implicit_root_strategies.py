import json
import os
import unittest
from itertools import islice
from unittest.mock import patch

from remetheon.memory import kernel_implicit_root_strategies as r
from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure


def t(k,c=1):
    return {"powers":list(k),"coefficient":str(c)}


def sqrt_data():
    # x>=0 => exists y exists z, y²=x and z²=y.
    return dict(free=1,quantifiers=["exists","exists"],
                polynomials=[[t((0,2,0)),t((1,0,0),-1)],
                             [t((0,0,2)),t((0,1,0),-1)]],
                formula=[[[0,"="],[1,"="]]],guards=[[t((1,))]],
                guard_formula=[[[0,">="]]],truth=True)


def cube_data():
    return dict(free=0,quantifiers=["exists"],polynomials=[[t((3,)),t((0,),-2)]],
                formula=[[[0,"="]]],guards=[],guard_formula=[[]],truth=True)


def counter_data():
    # For x>=0 refute forall y, y² != x.
    return dict(free=1,quantifiers=["forall"],polynomials=[[t((0,2)),t((1,0),-1)]],
                formula=[[[0,"!="]]],guards=[[t((1,))]],
                guard_formula=[[[0,">="]]],truth=False)


def fill(data,moves):
    groups=r.obligations(**data,moves=moves)
    certs=[]
    for tasks in groups:
        row=[]
        for task in tasks:
            cs=[r.quick_refutation(o) for o in k.obligations(**task)]
            assert all(c is not None for c in cs),task
            row.append(cs)
        certs.append(row)
    return {"version":"implicit-root-strategy/v1",**data,"moves":moves,"certificates":certs}


def cube_recipe():
    return fill(cube_data(),[[{"kind":"root","polynomial":[t((3,)),t((0,),-2)],
                              "lower":[t(())],"upper":[t((),2)]}]])


class ImplicitRootStrategyTests(unittest.TestCase):
    def test_nested_algebraic_moves_and_discovery(self):
        data=sqrt_data()
        w=next(r.candidates(**data))
        self.assertEqual(w,[[{"kind":"sqrt","radicand":[t((1,))]},
                             {"kind":"sqrt","radicand":[t((0,1))]}]])
        recipe=fill(data,w)
        g,proof=r.translate(recipe)
        self.assertIn("Real.sq_sqrt",proof)
        self.assertIn("Real.sqrt",proof)
        self.assertIn("move0",proof)
        self.assertEqual(r.translate(json.loads(json.dumps(recipe))),(g,proof))
        self.assertTrue(ml.contract(g)["id"])
        event=next((x for x in islice(r.discover(**data),100)
                    if x["status"]=="recipe_found"),None)
        self.assertIsNotNone(event)
        self.assertEqual(r.translate(event["recipe"])[0],g)

    def test_bracketed_irrational_root(self):
        recipe=cube_recipe()
        g,proof=r.translate(recipe)
        self.assertIn("intermediate_value_Icc",proof)
        self.assertIn("Continuous",proof)
        self.assertIn("∃",ml.contract(g)["goal"])
        recipe["moves"][0][0]["upper"]=[t((),1)]
        with self.assertRaises(ValueError):
            r.translate(recipe)

    def test_counterstrategy_and_future_rejection(self):
        data=counter_data()
        recipe=fill(data,[[{"kind":"sqrt","radicand":[t((1,))]}]])
        g,proof=r.translate(recipe)
        self.assertIn("have game0 := hgame move0",proof)
        self.assertIn("¬",ml.contract(g)["goal"])
        with self.assertRaises(ValueError):
            r.obligations(**data,moves=[[{"kind":"sqrt","radicand":[t((0,1))]}]])

    def test_parameter_regions_are_only_hints(self):
        data=counter_data()
        result=r.propose_regions(data["polynomials"],data["formula"],1,["forall"],3)
        self.assertEqual(result["assurance"],"domain_replayed_not_kernel")
        self.assertTrue(result["positive"])
        self.assertTrue(result["negative"])

    def test_exact_binding_and_deferred(self):
        recipe=cube_recipe()
        g,_=r.translate(recipe)
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",implicit_root_strategy=recipe)
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                r.admit(m,recipe)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])
        recipe["certificates"][0].pop()
        with self.assertRaises(ValueError):
            r.translate(recipe)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_and_portability(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        other=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        data=sqrt_data()
        for recipe in (fill(data,next(r.candidates(**data))),cube_recipe(),
                       fill(counter_data(),[[{"kind":"sqrt","radicand":[t((1,))]}]])):
            rid=r.admit(m,recipe)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        graph,_=r.translate(recipe)
        packet=list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,graph,ml.PROFILE)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
