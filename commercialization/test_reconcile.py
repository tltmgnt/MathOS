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


class SustainabilityTests(unittest.TestCase):
    def setUp(self):
        from commercialization.sustainability import assess
        self.assess = assess
        self.data = json.loads(Path(__file__).with_name("sustainability.synthetic.json").read_text())

    def test_synthetic_only_even_when_policy_passes(self):
        r = self.assess(self.data)
        self.assertTrue(r["policy_pass"])
        self.assertEqual(r["self_funding"], "SYNTHETIC_ONLY")
        self.assertEqual(r["three_month_receipts_cents"], 900000)
        self.assertEqual(r["three_month_operating_surplus_cents"], 378540)
        self.assertEqual(r["required_reserve_cents"], 347640)
        self.assertEqual(r["cash_above_reserve_cents"], 30900)
        self.assertFalse(r["distribution_authorized"])

    def test_compute_budget_and_external_funding(self):
        self.data["months"][0]["compute_budget_cents"] = 9999
        self.data["months"][1]["external_funding_cents"] = 100
        r = self.assess(self.data)
        self.assertFalse(r["policy_pass"])
        self.assertIn("2026-08:compute_within_budget", r["blockers"])
        self.assertIn("2026-09:no_external_funding", r["blockers"])

    def test_cash_mismatch_and_reserve(self):
        self.data["months"][2]["closing_available_cash_cents"] = 0
        r = self.assess(self.data)
        self.assertIn("2026-10:available_cash_balanced", r["blockers"])
        self.assertIn("reserve_shortfall", r["blockers"])

    def test_recent_completed_months_required(self):
        self.data["as_of"] = "2026-12-01"
        with self.assertRaises(ValueError):
            self.assess(self.data)

    def test_mixed_modes_and_duplicate_entries(self):
        self.data["months"][1]["ledger"]["mode"] = "operator_reported_actual"
        with self.assertRaises(ValueError):
            self.assess(self.data)
        self.data["months"][1]["ledger"]["mode"] = "synthetic"
        self.data["months"][1]["ledger"]["entries"][0]["id"] = self.data["months"][0]["ledger"]["entries"][0]["id"]
        with self.assertRaises(ValueError):
            self.assess(self.data)

    def test_operator_reported_not_audited(self):
        self.data["mode"] = "operator_reported_actual"
        for m in self.data["months"]:
            m["ledger"]["mode"] = self.data["mode"]
            for row in m["ledger"]["entries"]:
                row["mode"] = self.data["mode"]
        r = self.assess(self.data)
        self.assertEqual(r["self_funding"], "OPERATOR_REPORTED_CRITERIA_MET_NOT_AUDITED")
        self.assertFalse(r["distribution_authorized"])


class AllocationTests(unittest.TestCase):
    def setUp(self):
        from commercialization.allocation import propose
        self.propose = propose
        root = Path(__file__).parent
        self.data = json.loads((root / "sustainability.synthetic.json").read_text())
        self.policy = json.loads((root / "allocation.synthetic.json").read_text())

    def test_synthetic_proposal(self):
        r = self.propose(self.data, self.policy)
        self.assertEqual(r["status"], "SYNTHETIC_PLAN_ONLY")
        self.assertEqual(r["proposed_envelope_cents"], 30900)
        self.assertEqual(r["proposed_buckets_cents"]["retained_buffer"], 9270)
        self.assertEqual(r["proposed_discretionary_spend_cents"], 21630)
        self.assertFalse(r["distribution_authorized"])
        self.assertFalse(r["transfers_performed"])

    def test_failed_policy_blocks_allocation(self):
        self.data["months"][0]["compute_budget_cents"] = 0
        r = self.propose(self.data, self.policy)
        self.assertEqual(r["proposed_envelope_cents"], 0)

    def test_commitments_and_existing_reservations(self):
        self.policy["additional_commitments_cents"] = 10000
        self.policy["prior_reserved_allocations_cents"] = 10000
        self.assertEqual(self.propose(self.data, self.policy)["proposed_envelope_cents"], 10900)
        self.policy["current_available_cash_cents"] = 350000
        self.assertEqual(self.propose(self.data, self.policy)["proposed_envelope_cents"], 0)

    def test_rounding_conserves_cash(self):
        self.policy["max_allocation_cents"] = 101
        r = self.propose(self.data, self.policy)
        self.assertEqual(sum(r["proposed_buckets_cents"].values()), 101)

    def test_invalid_weights_and_retention(self):
        self.policy["weights_bps"]["retained_buffer"] = 1000
        with self.assertRaises(ValueError):
            self.propose(self.data, self.policy)
        self.policy["weights_bps"]["research"] += 2000
        with self.assertRaises(ValueError):
            self.propose(self.data, self.policy)

    def test_date_mismatch(self):
        self.policy["as_of"] = "2026-11-29"
        with self.assertRaises(ValueError):
            self.propose(self.data, self.policy)


class SponsorshipTests(unittest.TestCase):
    def setUp(self):
        from commercialization.sponsorship import assess
        self.assess = assess
        self.data = json.loads(Path(__file__).with_name("sponsorship.synthetic.json").read_text())

    def test_synthetic_close_and_discount_separation(self):
        r = self.assess(self.data)
        self.assertTrue(r["policy_pass"])
        self.assertEqual(r["status"], "SYNTHETIC_ONLY")
        self.assertEqual(r["net_processor_receipts_cents"], 95000)
        self.assertEqual(r["resource_totals"]["gross_cents"], 18000)
        self.assertEqual(r["resource_totals"]["discount_cents"], 17000)
        self.assertEqual(r["resource_totals"]["cash_paid_cents"], 1000)
        self.assertEqual(r["cash_after_reported_research_expenses_cents"], 62000)
        self.assertFalse(r["publication_authorized"])
        self.assertFalse(r["distribution_authorized"])

    def test_payout_transit_and_processor_mismatch(self):
        self.data["closing_processor_cents"] = 0
        self.data["closing_in_transit_cents"] = 0
        r = self.assess(self.data)
        self.assertIn("processor_balance_mismatch", r["blockers"])
        self.assertIn("payout_transit_mismatch", r["blockers"])

    def test_budget_overrun_and_missing_coverage(self):
        self.data["repository_budgets"]["MathOS"]["gross_cents"] = 7999
        self.data["repository_usage"].pop()
        self.data["coverage_complete"] = False
        r = self.assess(self.data)
        self.assertIn("budget_exceeded:MathOS:gross_cents", r["blockers"])
        self.assertIn("missing_usage:TruthAI-Benchmark-Lab", r["blockers"])
        self.assertIn("scope_not_confirmed_complete", r["blockers"])
        self.assertFalse(r["policy_pass"])

    def test_billing_arithmetic(self):
        self.data["repository_usage"][0]["discount_cents"] += 1
        with self.assertRaises(ValueError):
            self.assess(self.data)

    def test_mixed_channel_and_duplicate(self):
        self.data["entries"][0]["channel"] = "commercial"
        with self.assertRaises(ValueError):
            self.assess(self.data)
        self.data["entries"][0]["channel"] = "github_sponsors"
        self.data["entries"].append(self.data["entries"][0])
        with self.assertRaises(ValueError):
            self.assess(self.data)

    def test_cash_payment_timing_separate_from_billed_usage(self):
        self.data["repository_usage"][0]["cash_paid_cents"] = 700
        r = self.assess(self.data)
        self.assertEqual(r["resource_totals"]["billed_cents"], 1000)
        self.assertEqual(r["resource_totals"]["cash_paid_cents"], 1200)

    def test_operator_reported_never_audited(self):
        self.data["mode"] = "operator_reported_actual"
        for row in self.data["entries"] + self.data["repository_usage"]:
            row["mode"] = self.data["mode"]
        r = self.assess(self.data)
        self.assertEqual(r["status"], "OPERATOR_REPORTED_NOT_AUDITED")
        self.assertEqual(r["self_funding"], "NOT_DEMONSTRATED")
        self.assertFalse(r["publication_authorized"])


class FundingDashboardTests(unittest.TestCase):
    def setUp(self):
        from commercialization.funding_dashboard import build, render
        self.build, self.render = build, render
        root = Path(__file__).parent
        self.s = json.loads((root / "sponsorship.synthetic.json").read_text())
        self.c = json.loads((root / "dashboard-commercial.synthetic.json").read_text())
        self.r = json.loads((root / "sustainability.synthetic.json").read_text())

    def test_separate_channels(self):
        report = self.build(self.s, self.c, self.r)
        self.assertEqual(report["sponsorship"]["bank_deposits_cents"], 88000)
        self.assertEqual(report["commercial"]["gross_receipts_cents"], 300000)
        self.assertEqual(report["commercial_sustainability"]["required_reserve_cents"], 347640)
        self.assertIsNone(report["combined_surplus_cents"])
        self.assertIsNone(report["charitable"]["receipts_cents"])
        self.assertFalse(report["publication_authorized"])
        self.assertFalse(report["distribution_authorized"])
        self.assertIn("SYNTHETIC_ONLY", self.render(report))

    def test_period_mismatch(self):
        self.c["ledger"]["month"] = "2026-11"
        for entry in self.c["ledger"]["entries"]:
            entry["date"] = "2026-11-15"
        with self.assertRaises(ValueError):
            self.build(self.s, self.c)

    def test_wrong_channel(self):
        self.c["channel"] = "github_sponsors"
        with self.assertRaises(ValueError):
            self.build(self.s, self.c)

    def test_render_escapes_repository_names(self):
        name = "<script>alert(1)</script>"
        self.s["repository_usage"][0]["repository"] = name
        self.s["repository_budgets"][name] = self.s["repository_budgets"].pop("MathOS")
        markup = self.render(self.build(self.s, self.c))
        self.assertNotIn(name, markup)
        self.assertIn("&lt;script&gt;", markup)

    def test_missing_usage_visible(self):
        self.s["repository_usage"].pop()
        self.assertIn("Missing usage (not zero)", self.render(self.build(self.s, self.c)))

    def test_mismatched_sustainability_ledger(self):
        self.c["ledger"]["entries"][0]["evidence_ref"] = "different ledger"
        with self.assertRaises(ValueError):
            self.build(self.s, self.c, self.r)


class ResearchOptimizationTests(unittest.TestCase):
    def setUp(self):
        from commercialization.research_optimization import optimize
        self.optimize = optimize
        root = Path(__file__).parent
        self.s = json.loads((root / "sponsorship.synthetic.json").read_text())
        self.p = json.loads((root / "research-optimization.synthetic.json").read_text())

    def test_exact_synthetic_selection(self):
        r = self.optimize(self.s, self.p)
        self.assertEqual(r["selected_ids"], ["math-replay", "quantum-check", "research-lineage"])
        self.assertEqual(r["value_points"], 24)
        self.assertEqual(r["proposed_cash_cents"], 950)
        self.assertEqual(r["proposed_runner_minutes"], 2200)
        self.assertEqual(r["subsets_evaluated"], 64)
        self.assertFalse(r["spending_authorized"])
        self.assertFalse(r["jobs_scheduled"])

    def test_budget_and_reserve_block(self):
        self.p["current_unrestricted_cash_cents"] = 59000
        r = self.optimize(self.s, self.p)
        self.assertIn("protected_cash_shortfall", r["blockers"])
        self.assertEqual(r["selected_ids"], [])
        self.p["current_unrestricted_cash_cents"] = 62000
        self.s["closing_processor_cents"] = 0
        self.assertEqual(self.optimize(self.s, self.p)["status"], "BLOCKED")

    def test_dependencies_and_review(self):
        self.p["tasks"][0]["reviewed"] = False
        r = self.optimize(self.s, self.p)
        self.assertNotIn("math-replay", r["selected_ids"])
        self.assertNotIn("research-lineage", r["selected_ids"])

    def test_no_future_discount_assumed(self):
        self.p["tasks"][0]["cost"]["billed_cents"] = 0
        with self.assertRaises(ValueError):
            self.optimize(self.s, self.p)

    def test_cycle_and_mode(self):
        self.p["tasks"][0]["requires"] = ["research-lineage"]
        with self.assertRaises(ValueError):
            self.optimize(self.s, self.p)
        self.p["tasks"][0]["requires"] = []
        self.p["mode"] = "operator_reported_actual"
        with self.assertRaises(ValueError):
            self.optimize(self.s, self.p)

    def test_bounded_and_deterministic(self):
        r = self.optimize(self.s, self.p)
        self.p["tasks"].reverse()
        self.assertEqual(self.optimize(self.s, self.p)["selected_ids"], r["selected_ids"])
        self.p["tasks"] *= 3
        with self.assertRaises(ValueError):
            self.optimize(self.s, self.p)

    def test_repository_headroom(self):
        self.s["repository_budgets"]["MathOS"]["billed_cents"] = 500
        r = self.optimize(self.s, self.p)
        self.assertNotIn("math-replay", r["selected_ids"])
        self.assertNotIn("research-lineage", r["selected_ids"])


class ExpenditureGovernanceTests(unittest.TestCase):
    def setUp(self):
        from commercialization.expenditure_governance import assess, template, compare
        self.assess, self.template, self.compare = assess, template, compare
        root = Path(__file__).parent
        self.s = json.loads((root / "sponsorship.synthetic.json").read_text())
        self.p = json.loads((root / "research-optimization.synthetic.json").read_text())
        self.r = template(self.s, self.p)

    def fill(self):
        self.r.update(cash_and_commitments_reviewed=True, finance_review_ref="synthetic",
                      finance_reviewer="finance role")
        for row in self.r["milestones"]:
            row.update(objective="bounded replay", acceptance_criteria="retained evidence",
                       required_checks=["replay", "negative-control"], required_checks_reviewed=True,
                       alternatives_reviewed=True, review_ref="synthetic",
                       technical_reviewer="technical role", decision="reviewed")

    def comparison(self):
        before = dict(workload_digest="workload", environment_digest="environment",
                      evidence_ref="synthetic before", required_checks=["replay"],
                      passed_checks=["replay"], gross_cents=500, billed_cents=100,
                      cash_paid_cents=100, runner_minutes=800)
        after = dict(before, evidence_ref="synthetic after", gross_cents=400,
                     billed_cents=100, cash_paid_cents=100, runner_minutes=650)
        return dict(mode="synthetic", comparison_id="one", repository="MathOS",
                    review_ref="synthetic", cash_attribution_reviewed=True,
                    before=before, after=after)

    def test_template_blocks(self):
        r = self.assess(self.s, self.p, self.r)
        self.assertFalse(r["review_complete"])
        self.assertIn("finance_review_missing", r["blockers"])

    def test_complete_synthetic_review_never_authorizes(self):
        self.fill()
        r = self.assess(self.s, self.p, self.r)
        self.assertTrue(r["review_complete"])
        self.assertEqual(r["status"], "SYNTHETIC_REVIEW_COMPLETE")
        self.assertFalse(r["spending_authorized"])
        self.assertFalse(r["workflow_changes_authorized"])

    def test_changed_input_invalidates_review(self):
        self.fill()
        self.p["priority_review_ref"] = "changed"
        self.assertIn("proposal_changed_review_required",
                      self.assess(self.s, self.p, self.r)["blockers"])

    def test_missing_milestone_and_same_reviewer(self):
        self.fill()
        removed = self.r["milestones"].pop()["task_id"]
        self.r["milestones"][0]["technical_reviewer"] = " Finance Role "
        r = self.assess(self.s, self.p, self.r)
        self.assertIn(removed + ":milestone_missing", r["blockers"])
        self.assertIn(self.r["milestones"][0]["task_id"] + ":separate_reviewers_required", r["blockers"])

    def test_comparable_usage_not_cash_savings(self):
        row = self.comparison()
        self.r["comparisons"] = [row]
        r = self.assess(self.s, self.p, self.r)["comparisons"][0]
        self.assertEqual(r["before_minus_after"]["runner_minutes"], 150)
        self.assertEqual(r["before_minus_after"]["cash_paid_cents"], 0)
        self.assertFalse(r["verified_savings"])

    def test_comparison_invalid_if_checks_or_workload_change(self):
        row = self.comparison()
        row["after"]["required_checks"] = ["different"]
        row["after"]["workload_digest"] = "different"
        r = self.compare(row, "synthetic")
        self.assertEqual(r["status"], "INCOMPARABLE")
        self.assertIsNone(r["before_minus_after"])
        self.assertIn("required_check_set_changed", r["blockers"])

    def test_actual_review_still_not_authorized(self):
        self.s["mode"] = self.p["mode"] = "operator_reported_actual"
        for row in self.s["entries"] + self.s["repository_usage"]:
            row["mode"] = self.s["mode"]
        self.r = self.template(self.s, self.p)
        self.fill()
        r = self.assess(self.s, self.p, self.r)
        self.assertEqual(r["status"], "OPERATOR_REPORTED_REVIEW_COMPLETE_NOT_AUTHORIZED")
        self.assertFalse(r["spending_authorized"])


if __name__ == "__main__":
    unittest.main()
