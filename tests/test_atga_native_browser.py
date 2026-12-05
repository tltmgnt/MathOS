import copy
import unittest
from unittest.mock import patch

from remetheon.research import atga_native_browser as native
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner

SUBJECT = {"commit": "a" * 40, "tree": "b" * 40}


def report():
    body = {"schema": "mathos.atga-native-browser/1", "subject": SUBJECT,
            "candidate_digest": "c" * 64, "campaign_sha256": "d" * 64,
            "tru_commit": planner.TRU_COMMIT,
            "browser": {"engine": "chromium", "version": "fixture", "playwright": native.PLAYWRIGHT_VERSION,
                        "sandbox_requested": True},
            "cases": [{"case": k, "status": "PASS", "elapsed_ms": 1} for k in native.CASES],
            "interaction_timings": native.timing_summary(list(range(native.TRIALS))),
            "status": "PASS", "verified_gate_count": 0, "release_disposition": "HOLD",
            "execution_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


class NativeBrowserTests(unittest.TestCase):
    def test_request_policy(self):
        origin = "http://127.0.0.1:8001"
        for method, path in (("GET", "/"), ("GET", "/workspace.js"), ("POST", "/api/solve")):
            self.assertTrue(native.allowed_request(origin + path, method, origin))
        for url, method in ((origin + "/api/solve?secret=x", "POST"),
                            (origin + "/private", "GET"), ("https://example.invalid/", "GET"),
                            ("http://127.0.0.1:8002/", "GET"), (origin + "/", "POST")):
            self.assertFalse(native.allowed_request(url, method, origin))

    def test_timing_summary(self):
        result = native.timing_summary(list(range(12)))
        self.assertEqual(result["median_ms"], 5.5)
        self.assertEqual(result["p95_ms"], 11)
        self.assertEqual(result["max_ms"], 11)
        for values in ([1] * 11, [True] * 12, [-1] * 12):
            with self.assertRaises(ValueError):
                native.timing_summary(values)

    def test_summary_exact_scope(self):
        packet = report()
        self.assertEqual(native.check_summary(packet, SUBJECT, packet["digest"])["cases"], 7)
        with self.assertRaises(ValueError):
            native.check_summary(packet, SUBJECT, "0" * 64)
        for change in ({"cases": packet["body"]["cases"][:-1]},
                       {"verified_gate_count": 1}, {"status": "FAIL"},
                       {"interaction_timings": dict(packet["body"]["interaction_timings"], p95_ms=0)},
                       {"browser": dict(packet["body"]["browser"], sandbox_requested=False)}):
            forged = copy.deepcopy(packet)
            forged["body"].update(change)
            forged["digest"] = ex.fingerprint(forged["body"])
            with self.assertRaises(ValueError):
                native.check_summary(forged, SUBJECT, forged["digest"])

    def test_explicit_opt_in_and_nonroot(self):
        with self.assertRaises(ValueError):
            native.benchmark("missing", "missing")
        with patch.object(native.os, "geteuid", return_value=0), self.assertRaises(ValueError):
            native.benchmark("missing", "missing", allow_run=True)


if __name__ == "__main__":
    unittest.main()
