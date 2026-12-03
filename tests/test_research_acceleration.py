import copy
import os
import tempfile
from pathlib import Path
import unittest

from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure, MATHLIB_PROFILE
from mathos.research import research_acceleration as r
from mathos.research import research_review as review
from mathos.research.theorem_benchmark import validate_corpus
from mathos.research.weak_compactness import compactness


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


TRUE = graph({"op": "const", "name": "True"})
FALSE = graph({"op": "const", "name": "False"})
TERM = graph({"op": "const", "name": "True.intro"})
AND = graph({"op": "const", "name": "True"}, {"op": "and", "left": 0, "right": 0})
RULE = graph(*AND["nodes"], {"op": "arrow", "left": 0, "right": 1})
RULE_TERM = graph({"op": "const", "name": "True"}, {"op": "var", "binder": 0},
                  {"op": "const", "name": "And.intro"},
                  {"op": "app", "fn": 2, "args": [1, 1]},
                  {"op": "lambda", "binder": 0, "domain": 0, "body": 3})
NAT_ID = graph({"op": "const", "name": "Nat"}, {"op": "nat", "value": 0},
               {"op": "const", "name": "Nat.add"}, {"op": "var", "binder": 0},
               {"op": "app", "fn": 2, "args": [1, 3]},
               {"op": "eq", "left": 4, "right": 3},
               {"op": "forall", "binder": 0, "domain": 0, "body": 5})


class AccelerationTests(unittest.TestCase):
    def test_exact_refinement_translation_and_tamper(self):
        c = compactness("3/7", 2, "1/3")
        goal = r.compactness_goal("3/7", 2, "1/3", c)
        from remetheon.memory.universal_ir import render
        self.assertIn("Nat", render(goal))
        bad = copy.deepcopy(c)
        bad["dimension"] += 1
        with self.assertRaises(ValueError):
            r.compactness_goal("3/7", 2, "1/3", bad)
        self.assertEqual(r.compactness_goal(0, 3, 1, compactness(0, 3, 1))["root"], 8)

    def test_gap_restart_and_request_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"research.sqlite"
            m = TheoremMemory(path)
            a = r.GapAgenda(m)
            first = a.submit("Navier-Stokes", "weak_compactness", TRUE)
            second = a.submit("Yang-Mills", "weak_compactness", TRUE, dependencies=[first])
            self.assertEqual(a.status(first), "open")
            self.assertEqual(a.status(second), "blocked")
            with self.assertRaises(ValueError):
                a.request(second)
            with self.assertRaises(ValueError):
                a.submit("Navier-Stokes", "complexity", TRUE)
            m.close()
            m = TheoremMemory(path)
            a = r.GapAgenda(m)
            self.assertEqual(a.request(first)["job"], first)
            self.assertEqual(a.status(second), "blocked")
            m.close()

    def test_review_handoff_never_promotes_unresolved(self):
        corpus = {"version": "theorem-benchmark/v1", "name": "control", "cases": [
            {"id": "a", "split": "test", "family": "truth", "profile": r.INIT_PROFILE,
             "graph": TRUE, "expected": "prove",
             "source": {"url": "https://github.com/tltmgnt/MathOS", "revision": "control",
                        "symbol": "True", "mapping": "external"}}]}
        digest = validate_corpus(corpus)
        package = {"version": "theorem-benchmark-evidence/v1", "corpus_sha256": digest,
                   "configuration": {"actions": 1, "timeout": 1, "policies": ["fixed_tactics"]},
                   "training": [], "results": [{"case": "a", "policy": "fixed_tactics",
                        "direction": "unresolved", "root": None, "records": [],
                        "attempts": [], "elapsed": 0, "score": "unresolved"}]}
        packet = review.review_packet(corpus, digest, package, revision="test")
        self.assertTrue(review.verify_review_packet(packet))
        self.assertEqual(packet["body"]["summary"]["fixed_tactics"]["unresolved"], 1)
        packet["body"]["review"]["novelty"] = "established"
        packet["digest"] = r._digest(packet["body"])
        self.assertFalse(review.verify_review_packet(packet))
        with self.assertRaises(ValueError):
            review.run_trial(corpus, "wrong", actions=1, timeout=1, wall_seconds=1)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_refinement_bridge_and_remote_admission(self):
        central, worker = TheoremMemory(":memory:"), TheoremMemory(":memory:")
        try:
            c = compactness("3/7", 2, "1/3")
            refinement = r.refine_compactness(central, "3/7", 2, "1/3", c)
            r.replay_compactness(central, "3/7", 2, "1/3", c, refinement)
            fact = worker.admit(TRUE, {"kind": "term", "term": TERM})
            rule = worker.admit(RULE, {"kind": "term", "term": RULE_TERM})
            events = list(r.discover_stored_bridges(worker, [fact], scan_budget=4, budget=4))
            self.assertEqual(list(r.discover_stored_bridges(worker, [fact], scan_budget=0, budget=4)), [])
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["status"], "kernel_checked")
            agenda = r.GapAgenda(central)
            j = agenda.submit("Navier-Stokes", "weak_compactness", events[0]["goal"])
            packet = r.worker_packet(worker, agenda.request(j), events[0]["proof"])
            bad = copy.deepcopy(packet)
            bad["records"][-1]["body"]["graph"] = FALSE
            bad["digest"] = r._digest({k: bad[k] for k in ("job", "root", "records")})
            with self.assertRaises((ValueError, ReplayFailure)):
                agenda.accept(j, bad)
            self.assertEqual(agenda.status(j), "open")
            self.assertEqual(agenda.accept(j, packet), "subgoal_checked")
            self.assertEqual(agenda.status(j), "subgoal_checked")
            next_job = agenda.submit("Yang-Mills", "weak_compactness", events[0]["goal"], dependencies=[j])
            self.assertEqual(agenda.step(actions=1)["status"], "subgoal_checked")
            self.assertEqual(agenda.status(next_job), "subgoal_checked")
            central.quarantine(fact, "test dependency revocation")
            self.assertEqual(agenda.status(j), "stale")
            self.assertEqual(agenda.status(next_job), "blocked")
        finally:
            central.close()
            worker.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"), "requires pinned Mathlib")
    def test_actual_induction(self):
        m = TheoremMemory(":memory:", mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            try:
                rid = m.admit(NAT_ID, {"kind": "strategy", "strategy": "nat_induction"},
                              profile=MATHLIB_PROFILE)
            except ReplayFailure as exc:
                self.fail(str(exc.report))
            r.exact_replay(m, rid, NAT_ID, MATHLIB_PROFILE)
        finally:
            m.close()


if __name__ == "__main__":
    unittest.main()
