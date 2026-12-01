import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory.case_research import CaseResearch
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.theorem_memory import TheoremMemory
from mathos.memory.universal_ir import obligation
from mathos.proof_analysis.tga_engine import Limits
from scripts.contextual_strategy_benchmark import eq,rule,TRUE
from scripts.contextual_strategy_evaluation import binary


def simulated_check(goal,**kwargs):
    return {**obligation(goal),"status":"kernel_checked"}


class CaseResearchTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"case.sqlite"
            mem=TheoremMemory(path)
            a,b,c=(eq(n) for n in (1,2,3))
            disj=binary("or",a,b)
            target=binary("or",b,a)
            try:
                bridge=rule(mem,TRUE,3)
                ctx=ContextualDiscovery(mem,[binary("arrow",c,disj)],target)
                agenda=CaseResearch(ctx,records=[bridge])
                self.assertEqual(agenda.step()["status"],"split")
                self.assertEqual(agenda.step()["status"],"branch_checked")
                before=agenda._state()
                self.assertEqual(before["nodes"]["L"]["status"],"checked")
                dump=list(mem.db.iterdump())
                left=agenda.gap_snapshot("L")
                right=agenda.gap_snapshot("R")
                self.assertEqual(left["branch_proof_status"],"kernel_checked")
                self.assertEqual(right["branch_proof_status"],"not_checked")
                self.assertEqual(left["scope_hypotheses"][-1],a)
                self.assertEqual(right["scope_hypotheses"][-1],b)
                self.assertEqual(list(mem.db.iterdump()),dump)
                self.assertEqual(agenda.step(limits=Limits(max_work=1))["status"],"deferred")
                self.assertEqual(agenda._state(),before)
                project=agenda.project
            finally:
                mem.close()
            mem=TheoremMemory(path)
            try:
                ctx=ContextualDiscovery(mem,[binary("arrow",c,disj)],target)
                agenda=CaseResearch(ctx,records=[bridge])
                self.assertEqual(agenda.project,project)
                self.assertEqual(agenda._state(),before)
                self.assertEqual(agenda.step()["status"],"branch_checked")
                joined=agenda.step()
                self.assertEqual(joined["status"],"joined",joined)
                result=agenda.step()
                self.assertEqual(result["status"],"kernel_checked",result)
                self.assertEqual(agenda.step()["proof"],result["proof"])
                state=agenda._state()
                self.assertIn(before["nodes"]["L"]["proof"],
                              mem.replay(joined["proof"])["record"]["dependencies"])
                self.assertIn(bridge,mem.replay(result["proof"])["record"]["dependencies"])
                for h in (a,b,c,disj,target):
                    self.assertEqual(list(mem.exact_candidates(h)),[])
                mem.quarantine(state["nodes"]["L"]["proof"],"withdraw branch")
                self.assertEqual(agenda.step()["status"],"deferred")
                with self.assertRaises(ValueError):
                    mem.replay(result["proof"])
            finally:
                mem.close()

    def test_simulated_restart_and_quarantine(self):
        with patch("mathos.memory.general_theorem.check",side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_kernel_restart_and_quarantine(self):
        self._lifecycle()

    def test_missing_branch_stays_unresolved(self):
        with patch("mathos.memory.general_theorem.check",side_effect=simulated_check):
            mem=TheoremMemory(":memory:")
            try:
                a,b=eq(1),eq(2)
                ctx=ContextualDiscovery(mem,[binary("or",a,b)],a)
                agenda=CaseResearch(ctx)
                self.assertEqual(agenda.step()["status"],"split")
                self.assertEqual(agenda.step()["status"],"branch_checked")
                self.assertEqual(agenda.step()["status"],"branch_unresolved")
                self.assertEqual(agenda.step()["status"],"unresolved")
                self.assertIsNone(agenda._state()["final"])
                self.assertEqual(list(mem.exact_candidates(a)),[])
                self.assertEqual(agenda.gap_snapshot("R")["gap"]["model_status"],
                                 "MODEL_ADDITIONAL_PROOFS")
            finally:
                mem.close()

    def test_peeled_goal_and_checkpoint_corruption(self):
        with patch("mathos.memory.general_theorem.check",side_effect=simulated_check):
            mem=TheoremMemory(":memory:")
            try:
                a,b=eq(1),eq(2)
                ctx=ContextualDiscovery(mem,[],binary("arrow",binary("or",a,b),binary("or",b,a)))
                agenda=CaseResearch(ctx)
                for expected in ("split","branch_checked","branch_checked","joined","kernel_checked"):
                    result=agenda.step()
                    self.assertEqual(result["status"],expected,result)
                self.assertEqual(mem.replay(result["proof"])["evidence"]["id"],ctx.goal_id)
                with mem.db:
                    mem.db.execute("UPDATE case_research_project SET checksum='bad' WHERE id=?",
                                   (agenda.project,))
                with self.assertRaises(ValueError):
                    agenda.step()
            finally:
                mem.close()


if __name__=="__main__":
    unittest.main()
