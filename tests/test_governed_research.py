import copy
import os
import unittest
from unittest.mock import patch

from remetheon.memory import general_theorem
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.governed_research import run_governed_session, replay_session_receipt
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_benchmark import TRUE, eq, rule


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class GovernedResearchTests(unittest.TestCase):
    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            target = eq(71)
            ctx = ContextualDiscovery(mem, [], target)
            direct = mem.admit(target, {"kind": "term", "term": primitive(target, ctx.profile)})
            seed = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
            source = rule(mem, TRUE, 71)
            report = run_governed_session(ctx, rounds=1, check_cap=512,
                                          replay_checks=128, allocation_policy="pareto")
            self.assertEqual(report["final_status"], "kernel_checked", report)
            self.assertEqual(len(report["new_verified_roots"]), 1)
            proof = report["new_verified_roots"][0]
            self.assertEqual(set(report["final"]["supports"][proof]), {proof, source, seed})
            self.assertEqual(report["final"]["minimum_withdrawal_count"], 2)
            for field in ("checker_calls", "charged_work_units"):
                self.assertEqual(report["usage"][field],
                                 report["search_usage"][field] + report["replay_usage"][field])
            self.assertEqual(replay_session_receipt(ctx, report)["status"],
                             "matched_checked_portfolio")
            changed = copy.deepcopy(report)
            changed["usage"]["checker_calls"] += 1
            with self.assertRaises(ValueError):
                replay_session_receipt(ctx, changed)
            mem.quarantine(direct, "controlled withdrawal")
            self.assertEqual(replay_session_receipt(ctx, report)["status"], "stale_portfolio")
        finally:
            mem.close()

    def test_simulated_session_lifecycle(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_session_lifecycle(self):
        self._lifecycle()

    def test_reserved_final_replay_and_zero_reserve(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx = ContextualDiscovery(mem, [], TRUE)
                root = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
                # Search cannot consume the final replay reservation.
                report = run_governed_session(ctx, check_cap=1, replay_checks=1, rounds=1)
                self.assertEqual(report["search_status"], "resource_deferred")
                self.assertIsNone(report["initial"])
                self.assertIsNone(report["new_verified_roots"])
                self.assertEqual(report["final_status"], "kernel_checked")
                self.assertIn(root, report["final"]["supports"])
                self.assertEqual(report["usage"]["checker_calls"], 1)
                self.assertEqual(report["search_usage"]["checker_calls"], 0)
                self.assertEqual(report["replay_usage"]["checker_calls"], 1)
                report = run_governed_session(ctx, check_cap=1, replay_checks=0, rounds=0)
                self.assertEqual(report["final_status"], "replay_deferred")
                self.assertIsNone(report["new_verified_roots"])
                self.assertEqual(replay_session_receipt(ctx, report)["status"], "no_recorded_final")
                with self.assertRaises(ValueError):
                    run_governed_session(ctx, check_cap=1, replay_checks=2)
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
