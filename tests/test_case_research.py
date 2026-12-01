import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory.case_research import CaseResearch, aggregate_completion_families
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.memory.universal_ir import obligation
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError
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


    def test_aggregate_family_exhaustive_coverage(self):
        a, b = ("independent:formula:" + x for x in ("a", "b"))
        subsets = [[], [a], [b], [a, b]]
        families = [[s for i, s in enumerate(subsets) if mask & (1 << i)]
                    for mask in range(16)]
        for left in families:
            for right in families:
                result = aggregate_completion_families({"L": left, "R": right})
                joined = result["remaining_independent_sets"]
                for availability in subsets:
                    covers = lambda family: any(set(s) <= set(availability) for s in family)
                    self.assertEqual(covers(joined), covers(left) and covers(right))
                self.assertFalse(any(set(x) < set(y) for x in joined for y in joined))
        self.assertEqual(aggregate_completion_families({})["remaining_independent_sets"], [[]])

    def test_shared_obligation_impact_and_limits(self):
        a, b, c = ("independent:formula:" + x for x in ("a", "b", "c"))
        result = aggregate_completion_families({"L": [[a], [b]], "R": [[a], [c]]})
        self.assertEqual(result["remaining_independent_sets"], [[a], [b, c]])
        self.assertEqual(result["obligation_impacts"][0],
                         {"obligation": a, "branches": ["L", "R"],
                          "singleton_closes": ["L", "R"]})
        with self.assertRaises(ValueError):
            aggregate_completion_families({"L": [["context:formula:a"]]})
        with self.assertRaises(ResourceLimitError):
            aggregate_completion_families({"L": [[a], [b]]}, limits=Limits(max_work=1))

    def test_aggregate_scoped_snapshot_and_adaptive_step(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b = eq(1), eq(2)
                ctx = ContextualDiscovery(mem, [binary("or", b, a)], a)
                agenda = CaseResearch(ctx)
                self.assertEqual(agenda.step()["status"], "split")
                before = agenda._state()
                dump = list(mem.db.iterdump())
                report = agenda.aggregate_gap_snapshot()
                self.assertEqual(report["branch_families"]["R"], [[]])
                self.assertNotEqual(report["branch_families"]["L"], [[]])
                self.assertEqual(report["branch_priority"][0], "R")
                self.assertEqual(report["mathematical_certification"], "NOT_CERTIFIED")
                self.assertEqual(list(mem.db.iterdump()), dump)
                with self.assertRaises(ResourceLimitError):
                    agenda.aggregate_gap_snapshot(max_diagnostics=1)
                self.assertEqual(agenda.step(scheduling="gap", max_diagnostics=1)["status"],
                                 "deferred")
                self.assertEqual(agenda._state(), before)
                result = agenda.step(scheduling="gap")
                self.assertEqual((result["status"], result["path"]), ("branch_checked", "R"))
                remaining = agenda.aggregate_gap_snapshot()
                self.assertEqual(set(remaining["branch_families"]), {"L"})
                self.assertEqual(remaining["remaining_independent_sets"],
                                 report["remaining_independent_sets"])
                mem.quarantine(result["proof"], "withdraw checked branch")
                with self.assertRaises((ValueError, ReplayFailure)):
                    agenda.aggregate_gap_snapshot()
                self.assertIsNone(agenda._state()["final"])
            finally:
                mem.close()

if __name__=="__main__":
    unittest.main()
