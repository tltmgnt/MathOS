import json
import os
import unittest
from fractions import Fraction as Q
from unittest.mock import patch

from remetheon.memory import kernel_root_cover as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import unpack


def t(power,coefficient=1):
    return {"powers":[power],"coefficient":str(coefficient)}


class KernelRootCoverTests(unittest.TestCase):
    def test_bernstein_identity(self):
        f={(0,0):Q(3),(1,0):Q(-1),(1,1):Q(2),(0,2):Q(1)}
        box=[(Q(0),Q(1)),(Q(0),Q(2))]
        c=k._positive_box(f,box,1)
        self.assertIsNotNone(c)
        rhs={(0,0):unpack(c["margin"])}
        for row in c["terms"]:
            term={(0,0):unpack(row["weight"])}
            for i,(l,r) in enumerate(box):
                key=tuple(int(i==j) for j in range(2))
                term=p.mul(term,p.power({key:Q(1),(0,0):-l} if l else {key:Q(1)},row["powers"][i],2))
                term=p.mul(term,p.power({key:Q(-1),(0,0):r},c["degrees"][i]-row["powers"][i],2))
            rhs=p.add(rhs,term)
        self.assertEqual(rhs,f)

    def test_repeated_irrational_roots_and_binding(self):
        f=[t(4),t(2,-4),t(0,4)]
        c=k.discover(f,5)
        self.assertEqual(c["power"],2)
        self.assertEqual(len(c["intervals"]),2)
        self.assertEqual(c["squarefree"],[t(0,-2),t(2)])
        for l,r in map(lambda row:tuple(map(unpack,row)),c["intervals"]):
            self.assertLessEqual(r-l,Q(1,32))
        g,proof=k.translate(c)
        self.assertIn("intermediate_value_Icc",proof)
        self.assertIn("pow_ne_zero",proof)
        self.assertIn("mul_eq_zero",proof)
        self.assertEqual(k.translate(json.loads(json.dumps(c))),(g,proof))
        self.assertIn("∀",ml.contract(g)["goal"])
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",root_cover={"certificate":c,"decision":False})

    def test_rootless_and_constant_decision(self):
        for f in ([t(2),t(0)],[t(0,-3)]):
            c=k.discover(f,4)
            self.assertEqual(c["intervals"],[])
            g,proof=k.translate(c,True)
            self.assertEqual(g["nodes"][g["root"]]["op"],"not")
            self.assertIn("exact coverage x hx",proof)
        with self.assertRaises(ValueError):
            k.discover([])

    def test_missing_root_and_tamper(self):
        f=[t(2),t(0,-2)]
        c=k.discover(f,4)
        c["intervals"].pop()
        with self.assertRaises(ValueError):
            k.translate(c)
        c=k.discover(f,4)
        c["differences"][0]["margin"]=["0","1"]
        with self.assertRaises(ValueError):
            k.translate(c)
        c=k.discover(f,4)
        c["reverse_factor"]=[]
        with self.assertRaises(ValueError):
            k.translate(c)

    def test_deferred_is_not_admitted(self):
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        c=k.discover([t(1),t(0,-1)],3)
        g,_=k.translate(c,True)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                k.admit(m,c,decision=True)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_root_cover_and_decision(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        c=k.discover([t(4),t(2,-4),t(0,4)],3)
        rid=k.admit(m,c)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        rootless=k.discover([t(2),t(0)],3)
        rid=k.admit(m,rootless,decision=True)
        g,_=k.translate(rootless,True)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        other=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(other.close)
        packet=list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,g,ml.PROFILE)["evidence"]["status"],"kernel_checked")
        rid=k.admit(m,k.discover([t(1),t(0,-1)],3),decision=True)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
