import copy
import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.memory.proof_dependency_audit import audit, impacted


def graph(*nodes):
    return {"nodes":list(nodes),"root":len(nodes)-1}


TRUE=graph({"op":"const","name":"True"})
TERM=graph({"op":"const","name":"True.intro"})
ARROW=graph({"op":"const","name":"True"},{"op":"arrow","left":0,"right":0})
IDENTITY=graph({"op":"const","name":"True"},{"op":"var","binder":0},
               {"op":"lambda","binder":0,"domain":0,"body":1})


def fixture(m):
    leaf=m.admit(TRUE,{"kind":"term","term":TERM})
    fn=m.admit(ARROW,{"kind":"term","term":IDENTITY})
    middle=m.compose(TRUE,fn,[leaf])
    root=m.compose(TRUE,fn,[middle])
    return leaf,fn,middle,root


def simulated(goal,**kwargs):
    # Storage/dispatch tests only; not actual kernel evidence.
    return {**obligation(goal),"status":"kernel_checked"}


class ProofDependencyAuditTests(unittest.TestCase):
    def setUp(self):
        self.m=TheoremMemory(":memory:")
        self.addCleanup(self.m.close)
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated):
            self.leaf,self.fn,self.middle,self.root=fixture(self.m)

    def test_structure_budget_and_fresh_replay(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated) as checker:
            report=audit(self.m,[self.root,self.fn],work_cap=100000,check_cap=0)
            self.assertEqual([r["status"] for r in report["reports"]],
                             ["structural_only","structural_only"])
            self.assertEqual(checker.call_count,0)
            self.assertEqual(impacted(report,self.leaf),[self.root])
            self.assertEqual(impacted(report,self.fn),[self.root,self.fn])
            self.assertEqual(report["reports"][0]["reachable"][-1],self.root)
            self.assertEqual(len(report["records"]),4)
            tiny=audit(self.m,[self.root],work_cap=0,check_cap=10)
            self.assertEqual(tiny["reports"][0]["status"],"deferred")
            self.assertEqual(checker.call_count,0)
            report=audit(self.m,[self.root,self.fn],work_cap=100000,check_cap=5)
            self.assertEqual([r["status"] for r in report["reports"]],
                             ["kernel_checked","kernel_checked"])
            self.assertEqual(checker.call_count,5)
            self.assertEqual(report["usage"]["checker_calls"],5)
            short=audit(self.m,[self.root],work_cap=100000,check_cap=1)
            self.assertEqual(short["reports"][0]["status"],"deferred")
            corrupt=copy.deepcopy(report)
            corrupt["reports"][0]["status"]="structural_only"
            with self.assertRaises(ValueError):
                impacted(corrupt,self.leaf)

    def test_quarantine_propagates_even_with_missing_index(self):
        self.m.quarantine(self.leaf,"review withdrawn")
        with self.m.db:
            self.m.db.execute("DELETE FROM theorem_dependency WHERE parent=? AND child=?",
                              (self.middle,self.leaf))
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated) as checker:
            report=audit(self.m,[self.root,self.middle,self.leaf,self.fn],
                         work_cap=100000,check_cap=10)
            self.assertEqual([r["status"] for r in report["reports"]],
                ["quarantine_blocked","quarantine_blocked","quarantine_blocked","kernel_checked"])
            self.assertEqual(impacted(report,self.leaf),[self.root,self.middle,self.leaf])
            self.assertEqual(checker.call_count,1)
            node=next(n for n in report["records"] if n["id"]==self.middle)
            self.assertEqual(node["missing_index_edges"],[self.leaf])

    def test_index_only_anomaly_and_recipe_tamper(self):
        with self.m.db:
            self.m.db.execute("INSERT INTO theorem_dependency VALUES (?,?)",(self.root,self.leaf))
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated) as checker:
            report=audit(self.m,[self.root],work_cap=100000,check_cap=10)
            self.assertEqual(report["reports"][0]["status"],"index_inconsistent")
            self.assertEqual(checker.call_count,0)
            node=next(n for n in report["records"] if n["id"]==self.root)
            self.assertEqual(node["extra_index_edges"],[self.leaf])
            raw=self.m.db.execute("SELECT body FROM theorem_record WHERE id=?",
                                  (self.middle,)).fetchone()[0]
            body=json.loads(raw)
            body["dependencies"]=[]
            with self.m.db:
                self.m.db.execute("UPDATE theorem_record SET body=? WHERE id=?",
                                  (json.dumps(body),self.middle))
            report=audit(self.m,[self.root],work_cap=100000,check_cap=10)
            self.assertEqual(report["reports"][0]["status"],"structural_error")
            self.assertEqual(impacted(report,self.middle),[self.root])
            self.assertEqual(checker.call_count,0)

    def test_unavailable_and_wrong_goal_not_falsity(self):
        with patch("remetheon.memory.general_theorem.check",return_value={"status":"unavailable"}):
            report=audit(self.m,[self.root],work_cap=100000,check_cap=10)
            self.assertEqual(report["reports"][0]["status"],"replay_unconfirmed")
            self.assertEqual(report["reports"][0]["checker_status"],"unavailable")
        with patch("remetheon.memory.general_theorem.check",
                   return_value={**obligation(ARROW),"status":"kernel_checked"}):
            report=audit(self.m,[self.leaf],work_cap=100000,check_cap=10)
            self.assertEqual(report["reports"][0]["status"],"replay_unconfirmed")
        report=audit(self.m,["0"*64],work_cap=100000,check_cap=0)
        self.assertEqual(report["reports"][0]["status"],"structural_error")
        with self.assertRaises(ValueError):
            audit(self.m,[self.root,self.root],work_cap=100000,check_cap=0)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_kernel_and_quarantine(self):
        m=TheoremMemory(":memory:")
        try:
            leaf,fn,middle,root=fixture(m)
            report=audit(m,[root],work_cap=100000,check_cap=10)
            self.assertEqual(report["reports"][0]["status"],"kernel_checked")
            m.quarantine(leaf,"withdrawn")
            report=audit(m,[root,fn],work_cap=100000,check_cap=10)
            self.assertEqual([r["status"] for r in report["reports"]],
                             ["quarantine_blocked","kernel_checked"])
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_mathlib_composed_dynamics(self):
        from fractions import Fraction
        from mathos.research import lyapunov_synthesis as l
        from mathos.research.continuous_invariants import vector_field
        from mathos.research.operator_algebra import _encode
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            x=_encode({(1,):Fraction(1)})
            v=_encode({(2,):Fraction(1)})
            f=vector_field(1,[_encode({(1,):Fraction(-1)})])
            cert=l.certificate(f,v,[],[{"weight":"2","polynomial":x}])
            proof=l.prove(m,f,cert,work_cap=100000,check_cap=40)
            self.assertEqual(proof["status"],"kernel_checked_identities",proof)
            root=proof["proof"]
            dep=proof["component_proofs"][0]
            result=audit(m,[root],work_cap=100000,check_cap=40)
            self.assertEqual(result["reports"][0]["status"],"kernel_checked",result)
            self.assertIn(dep,result["reports"][0]["reachable"])
            m.quarantine(dep,"withdrawn")
            result=audit(m,[root],work_cap=100000,check_cap=40)
            self.assertEqual(result["reports"][0]["status"],"quarantine_blocked")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
