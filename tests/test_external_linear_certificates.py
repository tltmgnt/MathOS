import copy
import importlib.util
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.mathlib_adapter import contract
from mathos.research.external_linear_certificates import problem,certificate,verify,prove,smtlib,z3_candidate


class ExternalLinearCertificateTests(unittest.TestCase):
    def setUp(self):
        self.sat=problem(2,[{"a":["1","1"],"b":"1"},
                            {"a":["-1","0"],"b":"-1/3"},
                            {"a":["0","-1"],"b":"-2/3"}])
        self.unsat=problem(2,[{"a":["1/2","1"],"b":"0"},
                              {"a":["-1","-2"],"b":"-1"}])
        self.point=certificate(self.sat,"sat",["1/3","2/3"])
        self.dual=certificate(self.unsat,"unsat",["2","1"])

    def test_exact_feasibility_and_farkas(self):
        for p,c in ((self.sat,self.point),(self.unsat,self.dual)):
            checked=verify(p,c,work_cap=10000)
            self.assertEqual(checked["status"],"certificate_checked",checked)
            self.assertEqual(checked["decision"],c["decision"])
            self.assertEqual(checked["assurance"],"exact_rational_replay_not_kernel")
            self.assertEqual(verify(p,c,work_cap=0)["status"],"deferred")
        for p,c in ((self.sat,certificate(self.sat,"sat",["1/2","2/3"])),
                    (self.unsat,certificate(self.unsat,"unsat",["1","1"])),
                    (self.unsat,certificate(self.unsat,"unsat",["-2","-1"])),
                    (self.unsat,certificate(self.unsat,"unsat",["0","0"])),
                    (self.sat,self.dual)):
            self.assertEqual(verify(p,c,work_cap=10000)["status"],"rejected")
        forged=copy.deepcopy(self.dual)
        forged["version"]="other"
        self.assertEqual(verify(self.unsat,forged,work_cap=10000)["decision"],"unknown")

    def test_exact_input_and_empty_systems(self):
        for x in (0.5,True,"0.5","2/4","1/0","-0","01","1e3"):
            with self.assertRaises(ValueError):
                problem(1,[{"a":[x],"b":"0"}])
        with self.assertRaises(ValueError):
            certificate(self.sat,"unknown",[])
        p=problem(0,[])
        self.assertEqual(verify(p,certificate(p,"sat",[]),work_cap=100)["decision"],"sat")
        p=problem(0,[{"a":[],"b":"-1"}])
        self.assertEqual(verify(p,certificate(p,"unsat",["1"]),work_cap=100)["decision"],"unsat")

    def test_smtlib_exact_export(self):
        s=smtlib(self.unsat)
        self.assertIn("(set-logic QF_LRA)",s)
        self.assertIn("(declare-fun x0 () Real)",s)
        self.assertIn("(assert (<= (+ (* (/ 1 2) x0) (* 1 x1)) 0))",s)
        self.assertIn("(assert (<= (+ (* (- 1) x0) (* (- 2) x1)) (- 1)))",s)
        self.assertTrue(s.endswith("(check-sat)\n"))

    @unittest.skipUnless(importlib.util.find_spec("z3"),"optional Z3 producer")
    def test_actual_external_producer(self):
        for p,d in ((self.sat,"sat"),(self.unsat,"unsat"),
                    (problem(0,[]),"sat"),(problem(0,[{"a":[],"b":"-1"}]),"unsat")):
            candidate=z3_candidate(p,timeout_ms=10000)
            self.assertEqual(candidate["status"],"candidate",candidate)
            self.assertEqual(candidate["decision"],d)
            result=verify(p,candidate["certificate"],work_cap=10000)
            self.assertEqual(result["status"],"certificate_checked",result)
            self.assertEqual(result["decision"],d)
        with self.assertRaises(ValueError):
            z3_candidate(self.sat,timeout_ms=0)

    def _kernel(self,root):
        m=TheoremMemory(":memory:",mathlib_root=root)
        try:
            for p,c in ((self.sat,self.point),(self.unsat,self.dual)):
                self.assertEqual(prove(m,p,c,work_cap=10000,check_cap=0)["status"],"deferred")
                result=prove(m,p,c,work_cap=10000,check_cap=2)
                self.assertEqual(result["status"],"kernel_checked_linear_goal",result)
                self.assertEqual(m.replay(result["proof"])["evidence"]["id"],result["goal"])
                m.quarantine(result["proof"],"withdrawn")
                self.assertNotEqual(prove(m,p,c,work_cap=10000,check_cap=2)["status"],
                                    "kernel_checked_linear_goal")
        finally:
            m.close()

    def test_simulated_kernel(self):
        with patch("remetheon.memory.mathlib_adapter.check",
                   side_effect=lambda g,**kw:{**contract(g),"status":"kernel_checked"}):
            self._kernel("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel(self):
        self._kernel(os.environ["MATHOS_MATHLIB_ROOT"])


if __name__=="__main__":
    unittest.main()
