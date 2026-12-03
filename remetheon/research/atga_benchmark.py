"""ATGA-R cross-repository engineering benchmark; not production certification."""
import argparse
import io
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest
from unittest.mock import patch

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_advisory as adv
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import interface_gaps as gaps

SUITES = {
    "test_interface_gaps.py": 3,
    "test_atga_repair.py": 7,
    "test_atga_execute.py": 7,
    "test_atga_acceptance.py": 6,
    "test_atga_cycle.py": 8,
    "test_atga_dashboard.py": 6,
    "test_atga_advisory.py": 6,
    "test_atga_synthesis.py": 4,
    "test_atga_feature_execute.py": 6,
    "test_atga_model_candidates.py": 6,
    "test_atga_feature_cycle.py": 8,
    "test_atga_native_browser.py": 4,
    "test_atga_production.py": 6,
}
REPETITIONS = 3
SCOPE = "Synthetic engineering fixtures and actual pinned planning/isolation; no live feature repair or production acceptance"


def ms(start):
    return round((time.perf_counter() - start) * 1000)


def suite_result(directory, name, expected):
    start = time.perf_counter()
    # Discover with a new loader; no test selection from an external report.
    suite = unittest.TestLoader().discover(str(directory), pattern=name)
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    # Report fixture identifiers, not traceback text or private payloads.
    for test, _ in result.failures + result.errors:
        print(f"Benchmark fixture failed: {test.id()}", file=sys.stderr)
    unexpected = len(result.unexpectedSuccesses)
    passed = (result.testsRun == expected and result.wasSuccessful()
              and not result.skipped and not result.expectedFailures and not unexpected)
    return {"suite": name, "expected": expected, "executed": result.testsRun,
            "failures": len(result.failures), "errors": len(result.errors),
            "skipped": len(result.skipped), "expected_failures": len(result.expectedFailures),
            "unexpected_successes": unexpected, "status": "PASS" if passed else "FAIL",
            "elapsed_ms": ms(start)}


def route_measurements(checkout):
    rows = []
    for target in sorted(gaps.TARGETS):
        packets, elapsed = [], []
        for _ in range(REPETITIONS):
            start = time.perf_counter()
            packets.append(planner.plan(checkout, target))
            elapsed.append(ms(start))
        stable = all(planner.canonical(p) == planner.canonical(packets[0]) for p in packets)
        body = packets[0]["body"]
        rows.append({"target": target, "repetitions": REPETITIONS, "elapsed_ms": elapsed,
                     "reproduced": stable, "plan_digest": packets[0]["digest"],
                     "completion_routes": len(body["routes"]),
                     "selected_cost": body["selected"]["cost"],
                     "affected_gates": body["selected"]["impact_count"],
                     "status": "PASS" if stable else "FAIL"})
    return rows


def benchmark(checkout, *, allow_run=False):
    if allow_run is not True:
        raise ValueError("Explicit synthetic benchmark execution opt-in required")
    # Derive subject from this module, not caller-controlled repository paths.
    source = Path(__file__).resolve().parents[2]
    checkout = Path(checkout).resolve(strict=True)
    current = ac.subject(source)
    if checkout.is_relative_to(source):
        raise ValueError("Use a separate pinned checkout outside benchmark subject")
    ex.pinned_modules(checkout)
    # Actual local capability probe is required; no mocked or unsandboxed acceptance.
    modules = ex.pinned_modules(checkout)
    code, probe = ex.invoke(modules, "isolation.py", ["--probe"], 30)
    probe_passed = (code == 0 and probe == {"backend": "bubblewrap-required",
                    "probe_passed": True, "probe_status": "passed", "execution_authorized": False}
                    and probe["probe_passed"] is True and probe["execution_authorized"] is False)
    rows, routes = [], []
    if probe_passed:
        with patch.dict(os.environ, {"ATGA_TRU_CHECKOUT": str(checkout),
                                     "ATGA_EXECUTION_TRU_CHECKOUT": str(checkout)}):
            for name, expected in SUITES.items():
                rows.append(suite_result(source / "tests", name, expected))
        routes = route_measurements(checkout)
    if ac.subject(source) != current:
        raise ValueError("Benchmark source changed during execution")
    passed = probe_passed and len(rows) == len(SUITES) and len(routes) == len(gaps.TARGETS) and all(
        row["status"] == "PASS" for row in rows + routes)
    body = {"schema": "mathos.atga-benchmark/1", "subject": current,
            "tru_commit": planner.TRU_COMMIT, "module_pins": ex.PINS,
            "advisory_module_pins": adv.PINS,
            "runtime": {"python": platform.python_version(), "system": platform.system(),
                        "machine": platform.machine()},
            "sandbox_probe_passed": probe_passed, "suites": rows, "routes": routes,
            "expected_tests": sum(SUITES.values()), "executed_tests": sum(r["executed"] for r in rows),
            "status": "PASS" if passed else "FAIL",
            "scope": SCOPE, "real_interface_gates_verified": 0,
            "release_disposition": "HOLD", "execution_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("--allow-synthetic-benchmark", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        packet = benchmark(args.checkout, allow_run=args.allow_synthetic_benchmark)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(packet, stream, indent=2, sort_keys=True)
            stream.write("\n")
        body = packet["body"]
        print(f"ATGA-R benchmark {body['status']}: {body['executed_tests']}/{body['expected_tests']} tests; release HOLD")
        return 0 if body["status"] == "PASS" else 1
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        p.exit(1, "Benchmark rejected; no acceptance granted\n")


if __name__ == "__main__":
    raise SystemExit(main())
