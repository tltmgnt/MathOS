import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research import semialgebraic_certificates as s


def t(k,c=1):
    return {"powers":list(k),"coefficient":str(c)}


def cert(o,indices=(),multipliers=None):
    n=o["dimension"]
    blocks=[{"constraints":list(indices),"monomials":[[0]*n],"gram":[[1]]}] if indices else []
    c=s.certificate(n,o["inequalities"],o["equalities"],o["target"],blocks,
                    multipliers if multipliers is not None else [[t([0]*n)]])
    assert c["status"]=="infeasible"
    return c


def multiplication():
    r={"mode":"implication","dimension":2,
       "polynomials":[[t((1,0))],[t((0,1))],[t((1,1))]],
       "antecedent":[[[0,">="],[1,">="]]],"consequent":[[[2,">="]]]}
    o,=k.obligations(**{x:v for x,v in r.items() if x!="mode"})
    r["certificates"]=[cert(o,[0,1,3])]
    return r


def witness():
    r={"mode":"witness_equivalence","free":1,"bound":1,
       "polynomials":[[t((0,1)),t((1,0),-1),t((0,0),-1)],[t((1,0))]],
       "formula":[[[0,"="],[1,">="]]],
       "guards":[[t((1,))]],"guard_formula":[[[0,">="]]],
       "witnesses":[[[t((1,)),t((0,))]]]}
    tasks=k.witness_obligations(**{x:v for x,v in r.items() if x!="mode"})
    o,=k.obligations(**tasks["forward"])
    r["forward"]=[cert(o,[0,2],[[],[t((0,0,0))]])]
    a,b=k.obligations(**tasks["backward"][0])
    r["backward"]=[[cert(a),cert(b,[0,2])]]
    return r


def strict():
    r={"mode":"implication","dimension":1,"polynomials":[[t((1,))]],
       "antecedent":[[[0,">"]]],"consequent":[[[0,"!="]]]}
    o,=k.obligations(**{x:v for x,v in r.items() if x!="mode"})
    r["certificates"]=[cert(o,multipliers=[[t((0,0))],[t((0,1),-1)]])]
    return r


class KernelParameterWitnessTests(unittest.TestCase):
    def test_multivariate_product(self):
        r=multiplication()
        g,proof=k.translate(r)
        self.assertIn("field_simp",proof)
        self.assertIn("tauto",proof)
        self.assertTrue(ml.contract(g)["id"])
        self.assertEqual(k.translate(json.loads(json.dumps(r))),(g,proof))

    def test_parameter_equivalence(self):
        r=witness()
        g,proof=k.translate(r)
        self.assertEqual(g["nodes"][g["root"]]["op"],"forall")
        self.assertIn("have reverse0",proof)
        self.assertIn("by ring",proof)
        self.assertIn("∃",ml.contract(g)["goal"])
        r["witnesses"]=[[[t((1,))]]]
        with self.assertRaises(ValueError):
            k.translate(r)

    def test_strict_and_boolean_boundary_cases(self):
        k.translate(strict())
        for A,B in (([],[]),([[]],[[]]),([], [[]])):
            g,_=k.implication(0,[],A,B,[])
            self.assertTrue(ml.contract(g)["id"])
        # Empty consequent creates one contradiction branch per input clause.
        o,=k.obligations(0,[[t((),-1)]],[[[0,">="]]],[])
        self.assertEqual(o["failed_atoms"],[])
        c=cert(o,[0],[])
        k.implication(0,[[t((),-1)]],[[[0,">="]]],[],[c])

    def test_tamper_and_deferred(self):
        r=multiplication()
        g,_=k.translate(r)
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",polynomial_witness=r)
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                k.admit(m,r)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])
        r["certificates"]=[]
        with self.assertRaises(ValueError):
            k.translate(r)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_and_portability(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        other=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        for r in (multiplication(),strict(),witness()):
            rid=k.admit(m,r)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        g,_=k.translate(r)
        packet=list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,g,ml.PROFILE)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
