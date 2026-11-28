import copy
import json
import unittest
from pathlib import Path
from commercialization.readiness import analyze, ROUTES


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())

    def test_baseline(self):
        result = analyze(self.data)
        self.assertEqual(result["gross_revenue_cents"], 300000)
        self.assertEqual(result["surplus_after_modeled_reserve_cents"], 126180)
        self.assertEqual(result["break_even_projects"], 2)
        self.assertEqual(result["self_funding"], "NOT_DEMONSTRATED")
        self.assertEqual(len(result["minimal_completion_sets"]), 3)
        self.assertIn(["buyer"], result["minimal_blocking_sets"])

    def test_documented_route_still_not_proof(self):
        for gate in ROUTES["paid_pilot"]:
            self.data["gates"][gate] = {"status": "documented", "evidence_ref": "operator-held reference"}
        result = analyze(self.data)
        self.assertEqual(result["minimal_completion_sets"], [[]])
        self.assertEqual(result["minimal_blocking_sets"], [])
        self.assertIn("paid_pilot", result["documented_routes"])
        self.assertEqual(result["self_funding"], "NOT_DEMONSTRATED")

    def test_missing_evidence_rejected(self):
        self.data["gates"]["buyer"]["status"] = "documented"
        with self.assertRaises(ValueError):
            analyze(self.data)

    def test_invalid_amounts_and_actual(self):
        for bad in (-1, True, 1.2):
            data = copy.deepcopy(self.data)
            data["financial_model"]["projects"] = bad
            with self.assertRaises(ValueError):
                analyze(data)
        self.data["financial_model"]["mode"] = "operator_reported_actual"
        with self.assertRaises(ValueError):
            analyze(self.data)

    def test_negative_contribution(self):
        self.data["financial_model"]["price_cents"] = 100
        self.assertIsNone(analyze(self.data)["break_even_projects"])


if __name__ == "__main__":
    unittest.main()
