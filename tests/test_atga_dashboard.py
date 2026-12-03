import base64
import copy
import hashlib
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from remetheon.research import atga_dashboard as dash
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import interface_gaps as gaps


def packet(body):
    return {"body": body, "digest": ex.fingerprint(body)}


def execution(patch):
    evidence = {"schema": 3, "execution_mode": "bubblewrap-required",
                "execution_authorized": False, "status": "candidate-review-required",
                "results": {k: {"status": "passed"} for k in ex.STEPS},
                "patch": patch, "patch_sha256": ex.sha(patch.encode()),
                "candidate_sha256": "a" * 64}
    return packet({"schema": "mathos.atga-execution/1", "release_disposition": "HOLD",
                   "execution_authorized": False, "selected_index": 0,
                   "status": "candidate-review-required",
                   "attempts": [{"index": 0, "evidence": {
                       "report": evidence, "sha256": ex.fingerprint(evidence)}}]})


def plan():
    keys = sorted(gaps.GATES)
    route = {"completion_set": keys, "scheduled_set": keys, "cost": 10,
             "impact_count": 10, "score": 20,
             "advisory": {"report": {"affected": keys}}}
    return packet({"schema": "mathos.atga-repair-plan/1", "target": "unified",
                   "release_disposition": "HOLD", "execution_authorized": False,
                   "open_gates": keys, "costs": dict.fromkeys(keys, 1),
                   "risk_weight": 1, "routes": [route], "selected": route})


class DashboardTests(unittest.TestCase):
    def test_baseline_and_route(self):
        baseline = dash.model()
        self.assertEqual(len(baseline["gates"]), 10)
        self.assertEqual(set(baseline["plan"]["frontier"]), {"workspace", "privacy"})
        self.assertEqual(baseline["plan"]["accepted"], [])
        view = dash.model(plan())
        self.assertEqual(view["plan"]["routes"][0]["score"], 20)
        self.assertIn("Imported report", view["plan"]["origin"])

    def test_digest_and_score_rejection(self):
        value = plan()
        value["body"]["risk_weight"] = 9
        with self.assertRaises(ValueError):
            dash.model(value)
        value["digest"] = ex.fingerprint(value["body"])
        with self.assertRaises(ValueError):
            dash.model(value)

    def test_patch_opt_in_and_inert_embedding(self):
        text = "</script><img src=x onerror=alert(1)> & unique-patch-secret-fixture"
        value = execution(text)
        private = dash.model(history=[value])
        self.assertIsNone(private["history"][0]["attempts"][0]["patch"])
        self.assertFalse(private["patches_included"])
        self.assertNotIn("unique-patch-secret-fixture", json.dumps(private))
        public = dash.model(history=[value], include_patches=True)
        html = dash.render(public)
        self.assertNotIn(text, html)
        payload = re.search(r'<script type="application/json" id="report">(.*?)</script>', html, re.S)[1]
        self.assertEqual(json.loads(payload)["history"][0]["attempts"][0]["patch"], text)
        script = re.search(r'<script id="app">(.*?)</script>', html, re.S)[1]
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("sha256-" + digest, html)
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("innerHTML", script)

    def test_invalid_history_and_revocation(self):
        value = execution("patch")
        value["body"]["selected_index"] = True
        value["digest"] = ex.fingerprint(value["body"])
        with self.assertRaises(ValueError):
            dash.model(history=[value])
        value = plan()
        value["body"]["accepted_reviews"] = {"notation": "a" * 64}
        value["body"]["open_gates"].remove("notation")
        value["digest"] = ex.fingerprint(value["body"])
        with self.assertRaises(ValueError):
            dash.model(value)

    @unittest.skipUnless(os.environ.get("ATGA_TRU_CHECKOUT"), "pinned planner required")
    def test_actual_planner_report(self):
        view = dash.model(planner.plan(os.environ["ATGA_TRU_CHECKOUT"], "accessible_entry"))
        self.assertEqual(len(view["plan"]["routes"]), 2)
        self.assertEqual(set(view["plan"]["frontier"]), {"workspace", "privacy"})

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text('{"body": {}, "body": {}}')
            with self.assertRaises(ValueError):
                dash.read_packet(path)


if __name__ == "__main__":
    unittest.main()
