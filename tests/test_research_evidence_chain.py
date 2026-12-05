import copy
import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory import general_theorem
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.research_session_log import ResearchSessionLog
from remetheon.memory.research_evidence_chain import (
    export_evidence_chain, validate_evidence_chain, replay_evidence_chain,
)
from remetheon.memory.theorem_memory import TheoremMemory, _digest
from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_benchmark import TRUE


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ResearchEvidenceChainTests(unittest.TestCase):
    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            ctx = ContextualDiscovery(mem, [], TRUE)
            root = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
            log = ResearchSessionLog(ctx, name="export", check_cap=10, work_cap=10000)
            log.advance(check_cap=4, work_cap=2000, replay_checks=2,
                        replay_work=1000, rounds=0)
            first = export_evidence_chain(log)
            log.advance(check_cap=4, work_cap=2000, replay_checks=2,
                        replay_work=1000, rounds=0)
            bundle = json.loads(json.dumps(export_evidence_chain(log)))
            head = bundle["chain_head"]
            state = validate_evidence_chain(bundle, expected_head=head)
            self.assertTrue(state["anchor_matched"])
            self.assertEqual(state["charged_checks"], 4)
            self.assertEqual(state["remaining_checks"], 6)
            self.assertFalse(state["current_proofs_verified"])
            with self.assertRaises(ValueError):
                validate_evidence_chain(first, expected_head=head)
            self.assertTrue(replay_evidence_chain(ctx, bundle, expected_head=head)
                            ["current_proofs_verified"])
            mem.quarantine(root, "controlled withdrawal")
            result = replay_evidence_chain(ctx, bundle, expected_head=head)
            self.assertFalse(result["current_proofs_verified"])
            self.assertEqual(result["replay"]["status"], "stale_portfolio")
            self.assertEqual(validate_evidence_chain(bundle)["charged_checks"], 4)
        finally:
            mem.close()

    def test_simulated_chain_replay(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_chain_replay(self):
        self._lifecycle()

    def test_pending_and_tamper(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx = ContextualDiscovery(mem, [], TRUE)
                log = ResearchSessionLog(ctx, name="pending", check_cap=5, work_cap=5000)
                with patch("remetheon.memory.research_session_log.run_governed_session",
                           side_effect=RuntimeError("interruption")):
                    with self.assertRaises(RuntimeError):
                        log.advance(check_cap=2, work_cap=1000, replay_checks=1,
                                    replay_work=500)
                bundle = export_evidence_chain(log)
                result = replay_evidence_chain(ctx, bundle)
                self.assertTrue(result["trailing_incomplete"])
                self.assertIsNone(result["replay"])
                self.assertFalse(result["current_proofs_verified"])
                self.assertEqual(validate_evidence_chain(bundle)["charged_checks"], 2)
                changed = copy.deepcopy(bundle)
                changed["sessions"][0]["request"]["check_cap"] = 1
                changed["export_id"] = _digest({k: v for k, v in changed.items()
                                                if k != "export_id"})
                with self.assertRaises(ValueError):
                    validate_evidence_chain(changed)
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
