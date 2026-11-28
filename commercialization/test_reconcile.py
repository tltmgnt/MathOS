import json
import unittest
from pathlib import Path
from commercialization.reconcile import reconcile


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("ledger.synthetic.json").read_text())

    def test_example(self):
        r = reconcile(self.data)
        self.assertTrue(r["processor_balanced"])
        self.assertEqual(r["operating_surplus_after_reserve_cents"], 126180)
        self.assertEqual(r["bank_cash_surplus_after_reserve_cents"], 126180)
        self.assertEqual(r["self_funding"], "NOT_DEMONSTRATED")

    def test_unsettled_payout(self):
        self.data["payouts_cents"] -= 10000
        self.data["closing_processor_cents"] += 10000
        r = reconcile(self.data)
        self.assertTrue(r["processor_balanced"])
        self.assertEqual(r["bank_cash_surplus_after_reserve_cents"], 116180)

    def test_mismatch(self):
        self.data["closing_processor_cents"] = 1
        self.assertFalse(reconcile(self.data)["processor_balanced"])

    def test_duplicate(self):
        self.data["entries"].append(self.data["entries"][0])
        with self.assertRaises(ValueError):
            reconcile(self.data)

    def test_mixed_modes(self):
        self.data["entries"][0]["mode"] = "operator_reported_actual"
        with self.assertRaises(ValueError):
            reconcile(self.data)

    def test_invalid_amount(self):
        self.data["entries"][0]["amount_cents"] = True
        with self.assertRaises(ValueError):
            reconcile(self.data)

    def test_refund_and_dispute(self):
        for i, kind in enumerate(("refund", "dispute_debit", "dispute_credit")):
            self.data["entries"].append(dict(self.data["entries"][0], id="extra-"+str(i), kind=kind, amount_cents=1000))
        self.data["payouts_cents"] -= 1000
        r = reconcile(self.data)
        self.assertTrue(r["processor_balanced"])
        self.assertEqual(r["operating_surplus_after_reserve_cents"], 125180)


if __name__ == "__main__":
    unittest.main()
