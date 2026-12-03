import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import general_theorem
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.governed_research import replay_session_receipt
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.research_session_log import ResearchSessionLog
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_benchmark import TRUE


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


def project(mem):
    return ResearchSessionLog(ContextualDiscovery(mem, [], TRUE), name="test",
                              check_cap=10, work_cap=10000, max_sessions=4)


class ResearchSessionLogTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"research.sqlite"
            mem = TheoremMemory(path)
            try:
                ctx = ContextualDiscovery(mem, [], TRUE)
                root = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
                log = project(mem)
                state = log.advance(check_cap=4, work_cap=2000,
                                    replay_checks=2, replay_work=1000, rounds=0,
                                    allocation_policy="pareto")
                self.assertEqual(state["charged_checks"], 2)
                self.assertEqual(state["remaining_checks"], 8)
                receipt = state["sessions"][0]["receipt"]
                self.assertEqual(receipt["final_status"], "kernel_checked")
                self.assertEqual(receipt["contract"]["allocation_policy"], "pareto")
                with patch("remetheon.memory.research_session_log.run_governed_session",
                           side_effect=RuntimeError("interrupted")):
                    with self.assertRaises(RuntimeError):
                        log.advance(check_cap=5, work_cap=2000,
                                    replay_checks=2, replay_work=1000)
                self.assertEqual(log.snapshot()["pending"], 2)
            finally:
                mem.close()
            mem = TheoremMemory(path)
            try:
                log = project(mem)
                state = log.snapshot()
                self.assertEqual(state["charged_checks"], 7)
                self.assertEqual(state["pending"], 2)
                with self.assertRaises(ValueError):
                    log.advance(check_cap=1, work_cap=100,
                                replay_checks=1, replay_work=100)
                state = log.abandon_pending()
                self.assertIsNone(state["pending"])
                self.assertEqual(state["sessions"][1]["status"], "abandoned")
                self.assertIsNone(state["sessions"][1]["receipt"])
                self.assertEqual(state["charged_checks"], 7)
                with self.assertRaises(ValueError):
                    log.advance(check_cap=4, work_cap=100,
                                replay_checks=1, replay_work=100)
                state = log.advance(check_cap=2, work_cap=2000,
                                    replay_checks=1, replay_work=1000, rounds=0)
                self.assertEqual(state["charged_checks"], 9)
                self.assertEqual(state["sessions"][2]["previous"], state["sessions"][1]["checksum"])
                self.assertEqual(replay_session_receipt(log.context, receipt)["status"],
                                 "matched_checked_portfolio")
                mem.quarantine(root, "controlled withdrawal")
                self.assertEqual(replay_session_receipt(log.context, receipt)["status"],
                                 "stale_portfolio")
                self.assertEqual(log.snapshot()["charged_checks"], 9)
            finally:
                mem.close()

    def test_simulated_restart_and_abandonment(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_restart_and_abandonment(self):
        self._lifecycle()

    def test_chain_tampering_and_invalid_request(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                log = project(mem)
                with self.assertRaises(ValueError):
                    log.advance(check_cap=0, work_cap=100,
                                replay_checks=1, replay_work=100)
                self.assertEqual(log.snapshot()["sessions"], [])
                with self.assertRaises(ValueError):
                    log.abandon_pending()
                log.advance(check_cap=0, work_cap=1000,
                            replay_checks=0, replay_work=500, rounds=0)
                with mem.db:
                    mem.db.execute("UPDATE governed_research_session SET checksum=?",
                                   ("0"*64,))
                with self.assertRaises(ValueError):
                    log.snapshot()
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
