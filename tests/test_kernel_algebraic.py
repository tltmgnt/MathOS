import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory import kernel_algebraic as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research import semialgebraic_certificates as s


def t(power,coefficient=1):
    return {"powers":[power],"coefficient":str(coefficient)}


def block(indices,weight=1,monomial=0):
    return {"constraints":indices,"monomials":[[monomial]],"gram":[[weight]]}


def product_certificate():
    return s.certificate(1,[[t(1)],[t(0),t(1,-1)]],[],
                         [t(1),t(2,-1)],[block([0,1])],[])


def infeasible_certificate():
    return s.certificate(1,[[t(2,-1)]],[[t(2),t(0,-1)]],
                         [t(0,-1)],[block([0])],[[t(0)]])


def rational_certificate():
    # (x-1)^2/3 >= 0; non-diagonal Gram and nonintegral pivot.
    return s.certificate(1,[],[],[t(2,"1/3"),t(1,"-2/3"),t(0,"1/3")],
                         [{"constraints":[],"monomials":[[0],[1]],
                           "gram":[["1/3","-1/3"],["-1/3","1/3"]]}],[])


class KernelAlgebraicTests(unittest.TestCase):
    def test_translation_and_exact_binding(self):
        c=product_certificate()
        graph,proof=k.translate(c)
        self.assertIn("mul_nonneg",proof)
        self.assertIn("by ring",proof)
        self.assertIn("∀",ml.contract(graph)["goal"])
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",preordering=c)
        with self.assertRaises(ValueError):
            ml.check(graph,mathlib_root="unused",preordering=c,strategy="ring")
        c["blocks"][0]["gram"]=[["2"]]
        with self.assertRaises(ValueError):
            k.translate(c)

    def test_ideal_and_rational_translation(self):
        for c in (infeasible_certificate(),rational_certificate()):
            graph,proof=k.translate(c)
            self.assertIn("ring",proof)
            self.assertEqual(k.translate(json.loads(json.dumps(c))),(graph,proof))
            self.assertTrue(ml.contract(graph)["id"])
        self.assertIn("hh0",k.translate(infeasible_certificate())[1])

    def test_sturm_obligations(self):
        f=[t(2),t(0,-2)]
        graphs=k.sturm_identities(f)
        self.assertEqual(len(graphs),1)
        self.assertEqual(graphs[0]["nodes"][graphs[0]["root"]]["op"],"forall")
        endpoints=k.sturm_endpoint_goals(f,[-2,0,2])
        self.assertEqual(len(endpoints),9)
        for g in graphs+endpoints:
            ml.contract(g)
        with self.assertRaises(ValueError):
            k.sturm_identities([])

    def test_memory_rejects_non_kernel_and_wrong_goal(self):
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        c=product_certificate()
        g,_=k.translate(c)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                k.admit(m,c)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            m.admit(wrong,{"kind":"preordering","certificate":c},profile=ml.PROFILE)

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_translation_and_portability(self):
        root=os.environ["MATHOS_MATHLIB_ROOT"]
        m=TheoremMemory(":memory:",mathlib_root=root)
        other=TheoremMemory(":memory:",mathlib_root=root)
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        for c in (product_certificate(),infeasible_certificate(),rational_certificate(),
                  s.certificate(0,[],[],[],[],[])):
            rid=k.admit(m,c)
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        c=product_certificate()
        graph,_=k.translate(c)
        rid=next(m.exact_candidates(graph,profile=ml.PROFILE))
        packet=list(portable.export_records(m,rid))
        result=portable.import_records(other,packet,rid,graph,ml.PROFILE)
        self.assertEqual(result["evidence"]["status"],"kernel_checked")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_sturm_kernel_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        f=[t(2),t(0,-2)]
        ids=k.admit_sturm(m,f)+k.admit_sturm_endpoints(m,f,[0])
        self.assertEqual(len(ids),4)
        for rid in ids:
            self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
