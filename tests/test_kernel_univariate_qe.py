import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory import kernel_univariate_qe as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure


def t(power,coefficient=1):
    return {"powers":[power],"coefficient":str(coefficient)}


class KernelUnivariateQETests(unittest.TestCase):
    def cases(self):
        f=[t(2),t(0,-2)]
        x=[t(1)]
        yield [f,x],[[[0,"="],[1,">"]]],"exists",True
        yield [f,x],[[[0,"!="]],[[1,"<"]]],"forall",False
        yield [[t(2)]],[[[0,">="]]],"forall",True
        yield [[t(2),t(0,1)]],[[[0,"<="]]],"exists",False
        yield [[t(2),t(0,-1)],[t(1),t(0,-1)]],[[[0,"!="]],[[1,"="]],[[1,"<"]]],"forall",True
        yield [[],[t(0,-3)]],[[[0,"="],[1,"<"]]],"forall",True
        yield [],[[]],"exists",True
        yield [],[],"forall",False

    def test_all_quantifier_outcomes(self):
        for fs,phi,q,truth in self.cases():
            with self.subTest(q=q,truth=truth,fs=fs):
                c=k.discover(fs,phi,q,3)
                self.assertEqual(c["table"]["truth"],truth)
                g,proof=k.translate(c)
                self.assertIn("segment_sign",proof)
                self.assertTrue(ml.contract(g)["id"])
                self.assertEqual(k.translate(json.loads(json.dumps(c))),(g,proof))

    def test_shared_and_repeated_roots(self):
        fs=[[t(4),t(2,-4),t(0,4)],[t(2),t(0,-2)]]
        phi=[[[0,">"]],[[1,"="]]]
        c=k.discover(fs,phi,"forall",3)
        self.assertTrue(c["table"]["truth"])
        self.assertEqual(len(c["root_data"]),2)
        self.assertTrue(all(r["kind"]=="factor" for row in c["root_data"] for r in row))
        self.assertEqual(c["factors"][0]["power"],2)
        self.assertIn("resolve_right",k.translate(c)[1])

    def test_exact_goal_and_tamper(self):
        fs=[[t(2),t(0,-2)],[t(1)]]
        phi=[[[0,"="],[1,">"]]]
        c=k.discover(fs,phi,"exists",3)
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",univariate_qe=c)
        for mutate in (
            lambda c:c["table"].update(truth=False),
            lambda c:c["root_data"][0][0].update(sign=1),
            lambda c:c["factors"][0].update(quotient=[]),
            lambda c:c["cover"]["intervals"].pop(),
        ):
            bad=json.loads(json.dumps(c))
            mutate(bad)
            with self.assertRaises(ValueError):
                k.translate(bad)

    def test_failed_admission(self):
        c=k.discover([[t(2)]],[[[0,">="]]],"forall",3)
        g,_=k.translate(c)
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                k.admit(m,c)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_and_portable_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        for fs,phi,q,truth in self.cases():
            with self.subTest(q=q,truth=truth,fs=fs):
                c=k.discover(fs,phi,q,3)
                rid=k.admit(m,c)
                self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        g,_=k.translate(c)
        other=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(other.close)
        packet=list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,g,ml.PROFILE)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
