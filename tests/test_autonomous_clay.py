"""Offline checks for the autonomous publication boundary."""
import copy
import unittest

from mathos.research.agentic_clay import OfflineBackend, run_agent
from mathos.research.autonomous_clay import validate_publication


class MockLiveBackend(OfflineBackend):
    name = "openai_responses"
    is_ai = True


class AutonomousPublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run_agent(MockLiveBackend(), track="Hodge",
                               rounds=1, max_model_calls=4)

    def test_accept_current_unverified_single_track(self):
        self.assertTrue(validate_publication(self.report, "Hodge"))

    def test_reject_wrong_track_offline_and_stale_sources(self):
        for mutation in (
            {"selected_tracks": ["Riemann"]},
            {"ai_generated": False},
            {"source_sha256": {}},
            {"max_model_calls": 56},
            {"proof_promotion": "PROVED"},
        ):
            with self.subTest(mutation=mutation):
                with self.assertRaises(ValueError):
                    validate_publication({**self.report, **mutation}, "Hodge")

    def test_reject_forged_proof_and_call_count(self):
        report = copy.deepcopy(self.report)
        report["packets"][0]["iterations"][0]["formal_proof_checked"] = True
        with self.assertRaises(ValueError):
            validate_publication(report, "Hodge")
        with self.assertRaises(ValueError):
            validate_publication({**self.report, "bounded_model_calls": 3}, "Hodge")


if __name__ == "__main__":
    unittest.main()
