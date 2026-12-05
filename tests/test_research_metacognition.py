import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.research_frontier import explore_frontier
from remetheon.memory.frontier_journal import FrontierJournal
from remetheon.memory.research_metacognition import (
    MetacognitiveOptimizer, work_proxy, summarize_attempts, problem_orbit, audit_split,
)
from remetheon.memory.metacognition_benchmark import run, corpus
from remetheon.memory.xor_transfer import PROVED


class ResearchMetacognition(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)

    def test_cost_aware_order_and_freeze(self):
        engine = MetacognitiveOptimizer(self.k)
        c = "3:3:2"
        engine._observe(c, "exact-plan", {"status": PROVED, "rule_checks": 100})
        engine._observe(c, "renamed-plan", {"status": PROVED, "mapping_attempts": 2})
        engine._observe(c, "gap-plan", {"mode": "unavailable", "pair_checks": 20})
        self.assertEqual(engine._order(c)[0], "renamed-plan")
        snapshot = engine.cost_history(c)
        engine.learn = False
        engine._observe(c, "renamed-plan", {"mode": "unavailable"})
        self.assertEqual(snapshot, engine.cost_history(c))
        self.assertEqual(engine.cost_history("other")["renamed-plan"], (0, 0, 0))

    def test_persistence_and_decay(self):
        with TemporaryDirectory() as d:
            path = str(Path(d) / "memory.db")
            k = Knowledge(path)
            try:
                engine = MetacognitiveOptimizer(k, persistent_feedback=True)
                c = "3:3:2"
                for _ in range(1025):
                    engine._observe(c, "exact-plan", {"status": PROVED, "rule_checks": 1})
                self.assertEqual(engine.cost_history(c)["exact-plan"], (513, 513, 1026))
            finally:
                k.close()
            k = Knowledge(path)
            try:
                engine = MetacognitiveOptimizer(k, persistent_feedback=True, learn=False)
                self.assertEqual(engine.cost_history(c)["exact-plan"], (513, 513, 1026))
            finally:
                k.close()

    def test_bottleneck_diagnostics_and_invalid_metrics(self):
        report = summarize_attempts([{"status": PROVED, "search_calls": 0,
            "route_attempts": [
                {"route": "exact-plan", "hit": False, "rule_checks": 5, "reason": "unresolved"},
                {"route": "renamed-plan", "hit": False, "mapping_attempts": 50, "reason": "budget"},
                {"route": "gap-plan", "hit": True, "pair_checks": 2}]}])
        self.assertEqual(report["route_work"], 60)
        self.assertEqual(report["failed_route_work"], 57)
        self.assertEqual(report["largest_failed_work_route"], "renamed-plan")
        self.assertEqual(report["routes"]["renamed-plan"]["failure_reasons"], {"budget": 1})
        for bad in (-1, True, 32768):
            with self.assertRaises(ValueError):
                work_proxy({"rule_checks": bad})

    def test_orbit_audit(self):
        p = problem("one", [eq("ab", 0), eq("bc", 1)], eq("ac", 1))
        q = problem("two", [eq("yz", 1), eq("xy", 0)], eq("xz", 1))
        self.assertEqual(problem_orbit(p), problem_orbit(q))
        with self.assertRaises(ValueError):
            audit_split([p], [], [q])
        with self.assertRaises(ValueError):
            audit_split([p, q], [], [])
        self.assertEqual(audit_split(*corpus()), {"training": 2, "calibration": 4, "evaluation": 5})

    def test_frontier_integration(self):
        p = problem("frontier", [eq("a", 1), eq("b", 0), eq("c", 1)], eq("abc", 0))
        before = self.k.memory.export()
        report = explore_frontier(self.k, [p], max_evaluations=2, metacognition=True)
        self.assertEqual(report["summary"]["verified"], 2)
        for row in report["records"]:
            self.assertEqual(row["result"]["status"], oracle(row["problem"]))
            self.assertTrue(_check_result(row["problem"], row["result"]))
        self.assertEqual(before, self.k.memory.export())

    def test_journal_restart_and_report_integrity(self):
        p = problem("job", [eq("a", 1), eq("b", 0)], eq("ab", 1))
        with TemporaryDirectory() as d:
            path = str(Path(d) / "memory.db")
            k = Knowledge(path)
            try:
                journal = FrontierJournal(k)
                jid = journal.enqueue([p], max_evaluations=1)
                self.assertEqual(jid, journal.enqueue([p], max_evaluations=1))
                self.assertEqual(journal.jobs(), [{"id": jid, "status": "queued"}])
            finally:
                k.close()
            k = Knowledge(path)
            try:
                journal = FrontierJournal(k)
                before = k.memory.export()
                self.assertEqual(journal.run_next()["id"], jid)
                self.assertIsNone(journal.run_next())
                self.assertEqual(journal.read_report(jid)["summary"]["verified"], 1)
                self.assertEqual(k.memory.export(), before)
            finally:
                k.close()
            k = Knowledge(path)
            try:
                journal = FrontierJournal(k)
                self.assertEqual(journal.jobs(), [{"id": jid, "status": "complete"}])
                self.assertIsNotNone(journal.read_report(jid))
                with k.memory.db:
                    k.memory.db.execute("UPDATE xor_frontier_job_v1 SET report='{}' WHERE id=?", (jid,))
                with self.assertRaises(ValueError):
                    journal.read_report(jid)
            finally:
                k.close()

    def test_frozen_paired_benchmark(self):
        report = run()
        self.assertTrue(report["orbit_disjoint"])
        self.assertTrue(report["all_results_oracle_checked"])
        self.assertEqual(len(report["calibration"]), 4)
        self.assertEqual(len(report["evaluation"]), 5)
        for name in ("baseline", "cost_aware"):
            self.assertEqual(report["summary"][name]["totals"]["problems"], 5)
        self.assertEqual(report, run())


if __name__ == "__main__":
    unittest.main()
