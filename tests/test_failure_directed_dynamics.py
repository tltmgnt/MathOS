"""Synthetic diagnosis controls; no historical execution claims."""
import copy
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import _digest
from mathos.research import bounded_dynamics_evaluation as e
from mathos.research import failure_directed_dynamics as f
from mathos.research import unified_dynamics as u


def empty_row(case,arm,p):
    roster=case["seeded"] if arm=="static_seeded" else case["roots"]
    return {"case":case["name"],"arm":arm,"dispatches":p["dispatches_per_arm"],
            "events":{"native:idle":p["dispatches_per_arm"]},
            "charged_search_work":0,"checker_calls":0,"denied_work_charges":0,
            "charged_verification_work":0,
            "jobs":[{"id":_digest(j),"job":j,"root":True} for j in roster],
            "edges":[],"certificates":[],"hits":[],"target_hits":[],
            "unresolved_targets":sorted(case["targets"]),"negative_control_hits":[],
            "candidate_statuses":{}}


def refresh(report):
    p=report["payload"]["protocol"]
    report["payload"]["summary"]=e.summarize(p,report["payload"]["rows"])
    report["digest"]=_digest(report["payload"])


def synthetic():
    p=e.protocol()
    payload={"version":"bounded-dynamics-results/v1","protocol":p,
             "protocol_digest":_digest(p),"scope":"public_developer_fixtures_exact_not_kernel",
             "rows":[empty_row(c,arm,p) for c in p["cases"] for arm in p["arms"]],
             "summary":{}}
    report={"payload":payload,"digest":"","python":"synthetic-test"}
    refresh(report)
    return report


def select(report,case,arm="autonomous"):
    return next(row for row in report["payload"]["rows"]
                if row["case"]==case and row["arm"]==arm)


def add_lyapunov(row,case):
    j=case["roots"][0]
    base=next(j["inputs"]["lyapunov"] for j in case["seeded"]
              if j["kind"]=="strict_stability")
    wrapped=u.envelope(j,base)
    row["certificates"]=[{"job":_digest(j),"candidate":_digest(wrapped),
        "kind":"lyapunov","label":"lyapunov","status":"exact_reproduced",
        "certificate":wrapped}]
    row["candidate_statuses"]={"exact_reproduced":1}
    row["hits"]=row["target_hits"]=["lyapunov"]
    row["unresolved_targets"]=sorted(set(case["targets"])-{"lyapunov"})


class FailureDirectedTests(unittest.TestCase):
    def test_fixed_policy_and_expected_negative_controls(self):
        report=synthetic()
        row=select(report,"nonlinear_energy")
        row["denied_work_charges"]=1
        row=select(report,"cubic_dissipation")
        row["events"]={"theory:capacity_reached":1,"native:idle":99}
        refresh(report)
        result=f.diagnose(report)
        entries={(r["case"],r["arm"]):r for r in result["rows"]}
        self.assertEqual(entries[("nonlinear_energy","autonomous")]["retry"],
                         {"parameter":"work_cap_per_dispatch","from":100000,"to":200000})
        self.assertEqual(entries[("cubic_dissipation","autonomous")]["retry"]["parameter"],
                         "max_jobs")
        self.assertEqual(entries[("conservative_oscillator","autonomous")]["retry"]["parameter"],
                         "dispatches_per_arm")
        self.assertIsNone(entries[("unstable_linear","autonomous")]["retry"])
        self.assertIsNone(entries[("nonlinear_energy","static_roots")]["retry"])

    def test_rehashed_false_hit_and_missing_rows(self):
        report=synthetic()
        row=select(report,"nonlinear_energy")
        row["hits"]=row["target_hits"]=["lyapunov"]
        row["unresolved_targets"]=["energy_relation","strict_power_1"]
        refresh(report)
        entry=next(r for r in f.diagnose(report)["rows"]
                   if r["case"]=="nonlinear_energy" and r["arm"]=="autonomous")
        self.assertEqual(entry["classification"],"integrity_review_required")
        self.assertEqual(entry["rechecked"]["target_hits"],[])
        self.assertIsNone(entry["retry"])
        report["payload"]["rows"].pop()
        refresh(report)
        with self.assertRaises(ValueError):
            f.diagnose(report)

    def test_fresh_certificate_recheck_and_forgery(self):
        report=synthetic()
        p=e.protocol()
        case=p["cases"][0]
        row=select(report,case["name"])
        add_lyapunov(row,case)
        refresh(report)
        checked=f._check_row(row,case,p)
        self.assertEqual(checked["target_hits"],["lyapunov"])
        self.assertEqual(checked["issues"],[])
        row["certificates"][0]["certificate"]["native"]["decay"][0]["weight"]="3"
        row["certificates"][0]["candidate"]=_digest(row["certificates"][0]["certificate"])
        refresh(report)
        checked=f._check_row(row,case,p)
        self.assertEqual(checked["target_hits"],[])
        self.assertIn("candidate_not_reproduced",checked["issues"])

    def test_adaptation_uses_fresh_recheck_not_reported_gain(self):
        report=synthetic()
        def simulated_retry(case,arm,p):
            row=empty_row(case,arm,p)
            if case["name"]=="nonlinear_energy":
                add_lyapunov(row,case)
            return row
        with patch.object(e,"_run_arm",side_effect=simulated_retry) as run:
            result=f.adapt(report)
        self.assertEqual(run.call_count,3)
        entries={r["case"]:r for r in result["retries"]}
        self.assertEqual(entries["nonlinear_energy"]["status"],"verified_target_gain")
        self.assertEqual(entries["nonlinear_energy"]["gained"],["lyapunov"])
        self.assertEqual(entries["cubic_dissipation"]["status"],"no_verified_gain")

    def test_errors_without_positive_target_are_not_hidden(self):
        report=synthetic()
        row=select(report,"unstable_linear")
        row["events"]={"native:rejected":1,"native:idle":99}
        refresh(report)
        result=f.diagnose(report)
        entry=next(r for r in result["rows"]
                   if r["case"]=="unstable_linear" and r["arm"]=="autonomous")
        self.assertEqual(entry["classification"],"engine_or_dependency_review_required")
        self.assertIsNone(entry["retry"])


if __name__=="__main__":
    unittest.main()
