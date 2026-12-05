import json
import unittest
from pathlib import Path
from commercialization.acquisition.pipeline import summarize


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("pipeline.synthetic.json").read_text())

    def test_example(self):
        r = summarize(self.data)
        self.assertEqual(r["open_pipeline_quote_cents"], 225000)
        self.assertEqual(r["follow_up_due_ids"], ["demo-001"])
        self.assertIsNone(r["actual_revenue_cents"])
        self.assertEqual(r["stage_counts"]["paid"], 0)

    def test_duplicate(self):
        self.data["opportunities"].append(self.data["opportunities"][0])
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_mixed_modes(self):
        self.data["opportunities"][0]["mode"] = "operator_reported"
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_paid_requires_prior_evidence(self):
        row = self.data["opportunities"][0]
        row["stage"] = "paid"
        row["evidence"]["payment_ref"] = "synthetic receipt"
        with self.assertRaises(ValueError):
            summarize(self.data)
        row["evidence"].update(fit_ref="fit", scope_ref="scope", agreement_ref="agreement")
        result = summarize(self.data)
        self.assertEqual(result["stage_counts"]["paid"], 1)
        self.assertIsNone(result["actual_revenue_cents"])

    def test_negative_quote(self):
        self.data["opportunities"][0]["quoted_cents"] = -1
        with self.assertRaises(ValueError):
            summarize(self.data)


if __name__ == "__main__":
    unittest.main()
