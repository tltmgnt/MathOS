"""Offline security controls and optional pinned-kernel competitive trials."""
import copy
import os
import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import INIT_PROFILE, TheoremMemory, _digest
from mathos.research import authenticated_exchange as auth
from mathos.research import external_prover as ext
from mathos.research import theorem_benchmark as bench


TRUE = {"nodes": [{"op": "const", "name": "True"}], "root": 0}
TERM = {"nodes": [{"op": "const", "name": "True.intro"}], "root": 0}
KEY = bytes(range(32))


def proposal(request):
    return {"request_id": request["request_id"],
            "recipe": {"kind": "term", "term": TERM}}


class ProposalTests(unittest.TestCase):
    def test_request_and_recipe(self):
        req = ext.request_for(TRUE, INIT_PROFILE, 0)
        self.assertNotIn("expected", req)
        self.assertEqual(ext.recipe_for(req, proposal(req))["term"], TERM)
        wrong = proposal(req)
        wrong["request_id"] = "wrong"
        with self.assertRaises(ValueError):
            ext.recipe_for(req, wrong)
        for recipe in (
                {"kind": "strategy", "strategy": "run_tac evil"},
                {"kind": "source", "source": "by sorry"},
                {"kind": "term", "term": {"nodes": [{"op": "const",
                    "name": "sorryAx"}], "root": 0}}):
            with self.assertRaises(ValueError):
                ext.recipe_for(req, {"request_id": req["request_id"], "recipe": recipe})

    def test_expanding_graph_rejected(self):
        req = ext.request_for(TRUE, INIT_PROFILE, 0)
        nodes = [{"op": "const", "name": "True"}]
        for i in range(1, 30):
            nodes.append({"op": "and", "left": i-1, "right": i-1})
        with self.assertRaises(ValueError):
            ext.recipe_for(req, {"request_id": req["request_id"], "recipe":
                {"kind": "term", "term": {"nodes": nodes, "root": len(nodes)-1}}})

    def test_provider_configuration(self):
        for url in ("http://example.com/v1", "https://user:pass@example.com/v1",
                    "https://example.com/v1?key=secret"):
            with self.assertRaises(ValueError):
                ext.HTTPSProposer(url, "model")
        with self.assertRaises(ValueError):
            ext.HTTPSProposer("https://example.com/v1", "model", timeout=float("nan"))

    def test_inventory_coverage(self):
        from mathos.research.benchmark_coverage import audit
        manifest = {"version": "external-benchmark-inventory/v1", "dataset": "control",
                    "revision": "authored-control", "url": "https://github.com/tltmgnt/MathOS",
                    "test_symbols": ["True", "Missing"]}
        report = audit(manifest, self.corpus())
        self.assertEqual(report["missing"], ["Missing"])
        self.assertFalse(report["exact_inventory_coverage"])
        manifest["test_symbols"].pop()
        report = audit(manifest, self.corpus())
        self.assertTrue(report["exact_inventory_coverage"])
        self.assertEqual(report["semantic_fidelity"], "not_reviewed")

    def test_read_only_workbench(self):
        from mathos.research.local_workbench import snapshot
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "research.sqlite"
            m = TheoremMemory(path)
            m.close()
            report = snapshot(path)
            self.assertEqual(report["counts"]["stored_theorem_records"], 0)
            self.assertIsNone(report["counts"]["typed_gap_tasks"])
            self.assertFalse(report["fresh_kernel_replay"])
            with self.assertRaises(FileNotFoundError):
                snapshot(Path(directory) / "missing.sqlite")

    def test_policy_requires_explicit_opt_in(self):
        corpus = self.corpus()
        with self.assertRaises(ValueError):
            bench.run(corpus, bench.validate_corpus(corpus), actions=2, timeout=10,
                      policies=["external_proposer"])

    @staticmethod
    def corpus():
        return {"version": "theorem-benchmark/v1", "name": "authored smoke test",
                "cases": [{"id": "true", "split": "test", "family": "logic",
                           "profile": INIT_PROFILE, "graph": TRUE,
                           "expected": "prove", "source": {
                               "url": "https://github.com/tltmgnt/MathOS",
                               "revision": "authored-control", "symbol": "True",
                               "mapping": "external"}}]}

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_benchmark_and_wrong_term(self):
        corpus = self.corpus()
        digest = bench.validate_corpus(corpus)
        result = bench.run(corpus, digest, actions=2, timeout=60,
                           policies=["external_proposer"], proposer=proposal)
        self.assertEqual(result["results"][0]["score"], "matched")
        self.assertTrue(bench.verify_package(corpus, digest, result))
        tampered = copy.deepcopy(result)
        tampered["results"][0]["score"] = "unresolved"
        self.assertFalse(bench.verify_package(corpus, digest, tampered))
        m = TheoremMemory(":memory:", timeout=60)
        try:
            false = {"nodes": [{"op": "const", "name": "False"}], "root": 0}
            rejected = ext.search(false, INIT_PROFILE, m, proposal, actions=2)
            self.assertEqual(rejected["direction"], "unresolved")
        finally:
            m.close()


class _Agenda:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        body = {"profile": INIT_PROFILE, "graph": TRUE}
        self.req = {"job": _digest(body), "body": body}
        self.accepted = []

    def request(self, job):
        if job != self.req["job"]:
            raise ValueError("unknown job")
        return self.req

    def accept(self, job, packet):
        self.accepted.append((job, packet))
        return "subgoal_checked"


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.agenda = _Agenda()
        self.job = self.agenda.req["job"]

    def tearDown(self):
        self.agenda.db.close()

    def test_signed_single_use_and_tampering(self):
        req = auth.issue(self.agenda, self.job, "worker-a", KEY, now=100)
        with patch.object(auth, "solve_request", return_value={"portable": True}):
            response = auth.respond(None, req, "worker-a", KEY, actions=1, now=101)
        corrupted = copy.deepcopy(response)
        corrupted["body"]["packet"]["portable"] = False
        with self.assertRaises(ValueError):
            auth.accept(self.agenda, req, corrupted, "worker-a", KEY, now=102)
        with self.assertRaises(ValueError):
            auth.accept(self.agenda, req, response, "worker-b", KEY, now=102)
        self.assertEqual(auth.accept(self.agenda, req, response, "worker-a", KEY, now=102),
                         "subgoal_checked")
        with self.assertRaises(ValueError):
            auth.accept(self.agenda, req, response, "worker-a", KEY, now=103)
        self.assertEqual(len(self.agenda.accepted), 1)

    def test_expiry_and_wrong_key(self):
        req = auth.issue(self.agenda, self.job, "worker-a", KEY, lifetime=2, now=100)
        with patch.object(auth, "solve_request") as solve:
            with self.assertRaises(ValueError):
                auth.respond(None, req, "worker-a", KEY, actions=1, now=102)
            with self.assertRaises(ValueError):
                auth.respond(None, req, "worker-a", b"x"*32, actions=1, now=101)
            solve.assert_not_called()

    def test_response_bound_to_nonce(self):
        a = auth.issue(self.agenda, self.job, "worker-a", KEY, now=100)
        b = auth.issue(self.agenda, self.job, "worker-a", KEY, now=100)
        with patch.object(auth, "solve_request", return_value={"portable": True}):
            response = auth.respond(None, a, "worker-a", KEY, actions=1, now=101)
        with self.assertRaises(ValueError):
            auth.accept(self.agenda, b, response, "worker-a", KEY, now=101)


if __name__ == "__main__":
    unittest.main()
