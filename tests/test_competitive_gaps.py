import copy
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import INIT_PROFILE, _digest
from mathos.research import competitive_gaps as gaps
from mathos.research import theorem_benchmark as bench

TRUE = {"nodes": [{"op": "const", "name": "True"}], "root": 0}
TERM = {"nodes": [{"op": "const", "name": "True.intro"}], "root": 0}


def evidence():
    return {"manifest": {"version": "external-benchmark-inventory/v1",
                         "dataset": "authored regression", "revision": "control",
                         "url": "https://github.com/tltmgnt/MathOS", "test_symbols": ["True"]},
            "corpus": {"version": "theorem-benchmark/v1", "name": "control", "cases": [
                {"id": "truth", "split": "test", "family": "logic",
                 "profile": INIT_PROFILE, "graph": TRUE, "expected": "prove",
                 "source": {"url": "https://github.com/tltmgnt/MathOS", "revision": "control",
                            "symbol": "True", "mapping": "external"}}]},
            "package": None}


class CompetitiveGapTests(unittest.TestCase):
    def test_baseline_and_priority(self):
        packet = gaps.analyze()
        b = packet["body"]
        self.assertEqual(b["gate_count"], 10)
        self.assertEqual(b["verified_gate_count"], 0)
        self.assertEqual(b["frontier"][0]["gate"], "consolidation")
        self.assertEqual(b["reports"]["excellence"]["minimal_completion_sets"],
                         [sorted(gaps.GATES)])
        self.assertEqual(b["reports"]["excellence"]["finite_oracle"]["status"], "PASS")
        self.assertEqual(b["canonical_claim_promotions"], 0)
        self.assertEqual(b["competitive_rating"], "not_measured")
        self.assertTrue(gaps.verify(packet))

    def test_inventory_check_and_missing_case(self):
        bundle = evidence()
        packet = gaps.analyze(bundle)
        self.assertEqual(set(packet["body"]["evidence"]), {"inventory"})
        self.assertTrue(gaps.verify(packet, bundle))
        self.assertFalse(gaps.verify(packet))
        bundle["manifest"]["test_symbols"].append("missing")
        self.assertEqual(gaps.analyze(bundle)["body"]["verified_gate_count"], 0)
        self.assertFalse(gaps.verify(packet, bundle))

    def test_rehashed_claim_cannot_close_gate(self):
        bundle = evidence()
        packet = gaps.analyze(bundle)
        packet["body"]["verified_gate_count"] = 10
        packet["body"]["open_gates"] = []
        packet["digest"] = _digest(packet["body"])
        self.assertFalse(gaps.verify(packet, bundle))
        bundle["live_provider"] = True
        with self.assertRaises(ValueError):
            gaps.analyze(bundle)

    def test_invalid_proof_package(self):
        bundle = evidence()
        bundle["package"] = {"version": "fake"}
        with self.assertRaises(ValueError):
            gaps.analyze(bundle)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_proof_evidence_does_not_establish_live_model(self):
        bundle = evidence()
        corpus = bundle["corpus"]

        def proposer(request):
            return {"request_id": request["request_id"],
                    "recipe": {"kind": "term", "term": TERM}}

        bundle["package"] = bench.run(corpus, bench.validate_corpus(corpus),
                                      actions=2, timeout=60,
                                      policies=["external_proposer"], proposer=proposer)
        packet = gaps.analyze(bundle)
        self.assertEqual(set(packet["body"]["evidence"]), {"inventory", "proof_replay"})
        self.assertIn("live_provider", packet["body"]["open_gates"])
        self.assertTrue(gaps.verify(packet, bundle))
        forged = copy.deepcopy(bundle)
        forged["package"]["results"][0]["root"] = "0"*64
        self.assertFalse(gaps.verify(packet, forged))


class RepeatedTrialTests(unittest.TestCase):
    def test_timeouts_in_denominator_and_tamper(self):
        from mathos.research import competitive_trials as trials
        corpus = evidence()["corpus"]
        digest = bench.validate_corpus(corpus)
        with patch.object(trials.research_review, "run_trial",
                          return_value={"status": "trial_timeout", "package": None}):
            packet = trials.run(corpus, digest, policies=["fixed_tactics", "cold_adaptive"],
                                actions=1, timeout=1, wall_seconds=2, repetitions=2,
                                revision="control")
        self.assertTrue(trials.verify(corpus, digest, packet))
        for row in packet["body"]["summary"].values():
            self.assertEqual(row["test_case_trials"], 2)
            self.assertEqual(row["incomplete_trial_cases"], 2)
            self.assertEqual(row["matched"], 0)
        forged = copy.deepcopy(packet)
        forged["body"]["trials"].pop()
        forged["digest"] = _digest(forged["body"])
        self.assertFalse(trials.verify(corpus, digest, forged))

    def test_unresolved_completed_trial(self):
        from mathos.research import competitive_trials as trials
        corpus = evidence()["corpus"]
        digest = bench.validate_corpus(corpus)
        package = {"version": "theorem-benchmark-evidence/v1", "corpus_sha256": digest,
                   "configuration": {"actions": 1, "timeout": 1, "policies": ["fixed_tactics"]},
                   "training": [], "results": [{"case": "truth", "policy": "fixed_tactics",
                        "direction": "unresolved", "root": None, "records": [],
                        "attempts": [], "elapsed": 0, "score": "unresolved"}]}
        with patch.object(trials.research_review, "run_trial",
                          return_value={"status": "trial_completed", "package": package}):
            packet = trials.run(corpus, digest, policies=["fixed_tactics"],
                                actions=1, timeout=1, wall_seconds=2, repetitions=2,
                                revision="control")
        self.assertTrue(trials.verify(corpus, digest, packet))
        row = packet["body"]["summary"]["fixed_tactics"]
        self.assertEqual(row["unresolved"], 2)
        self.assertEqual(row["completed_trials"], 2)
        self.assertEqual(row["incomplete_trial_cases"], 0)


if __name__ == "__main__":
    unittest.main()
