import json
import os
import unittest
from itertools import islice
from unittest.mock import patch

from remetheon.memory import kernel_dependent_strategies as d
from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research import semialgebraic_certificates as s


def t(k,c=1):
    return {"powers":list(k),"coefficient":str(c)}


def positive():
    # forall x exists y forall z exists w: y=x and w=x+z
    return dict(free=0,quantifiers=["forall","exists","forall","exists"],
                polynomials=[[t((0,1,0,0)),t((1,0,0,0),-1)],
                             [t((0,0,0,1)),t((1,0,0,0),-1),t((0,0,1,0),-1)]],
                formula=[[[0,"="],[1,"="]]],guards=[],guard_formula=[[]],truth=True)


def negative():
    # not (exists x forall y: y=x); respond with y=x+1.
    return dict(free=0,quantifiers=["exists","forall"],
                polynomials=[[t((0,1)),t((1,0),-1)]],
                formula=[[[0,"="]]],guards=[],guard_formula=[[]],truth=False)


def fill(data,w):
    tasks=d.obligations(**data,witnesses=w)
    certs=[]
    for task in tasks:
        group=[]
        for o in k.obligations(**task):
            n=o["dimension"]
            hs=o["equalities"]
            # These fixtures reduce to an impossible constant equality.
            i=next(i for i,f in enumerate(hs) if len(f)==1 and f[0]["powers"]==[0]*n)
            from fractions import Fraction
            a=Fraction(hs[i][0]["coefficient"])
            multipliers=[[] for _ in hs]
            multipliers[i]=[t((0,)*n,-1/a)]
            c=s.certificate(n,o["inequalities"],hs,o["target"],[],multipliers)
            assert c["status"]=="infeasible"
            group.append(c)
        certs.append(group)
    return {"version":"dependent-polynomial-strategy/v1",**data,"witnesses":w,"certificates":certs}


class DependentStrategyTests(unittest.TestCase):
    def test_automatic_equation_hints_and_alternation(self):
        data=positive()
        w=next(d.candidates(**data))
        self.assertEqual(w,[[[t((1,))],[t((0,1)),t((1,0))]]])
        r=fill(data,w)
        g,proof=d.translate(r)
        self.assertIn("intro opponent0",proof)
        self.assertIn("intro opponent2",proof)
        self.assertIn("subst_eq1",proof)
        self.assertIn("∃",ml.contract(g)["goal"])
        self.assertEqual(d.translate(json.loads(json.dumps(r))),(g,proof))

    def test_counterstrategy(self):
        data=negative()
        r=fill(data,[[[t((0,)),t((1,))]]])
        g,proof=d.translate(r)
        self.assertIn("obtain ⟨opponent0, game0⟩",proof)
        self.assertIn("have game1 := game0",proof)
        self.assertIn("¬",ml.contract(g)["goal"])

    def test_causality_and_parameter_guard(self):
        data=positive()
        with self.assertRaises(ValueError):
            d.obligations(**data,witnesses=[[[t((0,1))],[t((1,0))]]])
        data=dict(free=1,quantifiers=["exists"],polynomials=[[t((0,1)),t((1,0),-1)]],
                  formula=[[[0,"="]]],guards=[[t((1,))]],
                  guard_formula=[[[0,">="]],[[0,"<"]]],truth=True)
        r=fill(data,[[[t((1,))]],[[t((1,))]]])
        g,proof=d.translate(r)
        self.assertIn("have leaf1",proof)
        self.assertTrue(ml.contract(g)["id"])

    def test_fair_search_and_constants(self):
        data=dict(free=0,quantifiers=["forall","exists"],
                  polynomials=[[t((0,1)),t((1,0),-1)]],
                  formula=[[[0,"="]]],guards=[],guard_formula=[[]],truth=True)
        found=next((v["recipe"] for v in islice(d.discover(**data),40)
                    if v["status"]=="recipe_found"),None)
        self.assertIsNotNone(found)
        d.translate(found)
        data=dict(free=0,quantifiers=["forall","exists"]*12,polynomials=[],
                  formula=[[]],guards=[],guard_formula=[[]],truth=True)
        w=[[[] for _ in range(12)]]
        r=fill(data,w)
        self.assertTrue(ml.contract(d.translate(r)[0])["id"])

    def test_binding_and_rejected_admission(self):
        r=fill(positive(),next(d.candidates(**positive())))
        g,_=d.translate(r)
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",dependent_strategy=r)
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                d.admit(m,r)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])
        r["witnesses"][0][0]=[]
        with self.assertRaises(ValueError):
            d.translate(r)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_and_portability(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        other=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        for r in (fill(positive(),next(d.candidates(**positive()))),
                  fill(negative(),[[[t((0,)),t((1,))]]])):
            rid=d.admit(m,r)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        g,_=d.translate(r)
        packet=list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,g,ml.PROFILE)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
