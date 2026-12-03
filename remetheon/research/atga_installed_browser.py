"""Installed workspace browser observations, distinct from historical synthesis."""
from remetheon.research import atga_execute as ex
from remetheon.research import atga_native_browser as native
from remetheon.research import atga_repair as planner

CASES = ("native-math", "unsupported-input", "keyboard-controls", "responsive-layout",
         "page-history-isolation", "clear-inflight", "interaction-timing", "editable-notation",
         "image-confirmation", "scratchpad-region", "voice-confirmation", "contextual-tutor",
         "step-verification", "adaptive-practice", "privacy-accessibility", "research-evidence")
SCHEMA = "remetheon.installed-browser/1"


def report(subject, version, rows, timings):
    passed = (len(rows) == len(CASES) and
              [row["case"] for row in rows] == list(CASES) and
              all(row["status"] == "PASS" for row in rows))
    body = {"schema": SCHEMA, "subject": subject,
            "browser": {"engine": "chromium", "version": version,
                        "playwright": native.PLAYWRIGHT_VERSION, "sandbox_requested": True},
            "cases": rows, "interaction_timings": timings,
            "status": "PASS" if passed else "FAIL", "verified_gate_count": 0,
            "release_disposition": "HOLD", "execution_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


def check_summary(packet, subject, expected_digest):
    if (type(packet) is not dict or set(packet) != {"body", "digest"}
            or not ex.valid_sha(expected_digest) or packet["digest"] != expected_digest
            or ex.fingerprint(packet["body"]) != expected_digest):
        raise ValueError("Installed browser report identity mismatch")
    b = packet["body"]
    if (type(b) is not dict or set(b) != {"schema", "subject", "browser", "cases",
            "interaction_timings", "status", "verified_gate_count", "release_disposition",
            "execution_authorized"} or b["schema"] != SCHEMA or b["subject"] != subject
            or b["status"] != "PASS" or b["release_disposition"] != "HOLD"
            or b["execution_authorized"] is not False
            or type(b["verified_gate_count"]) is not int or b["verified_gate_count"] != 0):
        raise ValueError("Installed browser report scope mismatch")
    runtime = b["browser"]
    if (type(runtime) is not dict or runtime.get("engine") != "chromium"
            or runtime.get("playwright") != native.PLAYWRIGHT_VERSION
            or runtime.get("sandbox_requested") is not True
            or type(runtime.get("version")) is not str or not runtime["version"]):
        raise ValueError("Unexpected browser runtime")
    rows = b["cases"]
    if type(rows) is not list or [r.get("case") for r in rows] != list(CASES):
        raise ValueError("Missing installed browser scenario")
    for row in rows:
        if (set(row) != {"case", "status", "elapsed_ms"} or row["status"] != "PASS"
                or type(row["elapsed_ms"]) is not int or row["elapsed_ms"] < 0):
            raise ValueError("Installed browser scenario failed")
    timing = b["interaction_timings"]
    if planner.canonical(native.timing_summary(timing["samples_ms"])) != planner.canonical(timing):
        raise ValueError("Inconsistent interaction timing")
    return {"digest": expected_digest, "cases": len(CASES), "timing_trials": native.TRIALS,
            "status": "installed-browser-summary-consistent-not-attested"}
