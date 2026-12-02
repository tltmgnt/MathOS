"""Focused unittest receipts: required kernel tests must actually pass.

A receipt records developer test execution, not a kernel proof or attestation.
"""
import argparse
import json
import platform
import unittest
from collections import Counter
from pathlib import Path


REQUIRED = {
    "polynomial_conservation": ["PolynomialConservationTests.test_actual_kernel"],
    "polynomial_bridge_discovery": ["BridgeDiscoveryTests.test_actual_kernel"],
    "observable_closure": ["ObservableClosureTests.test_actual_bridge"],
    "continuous_invariants": ["ContinuousInvariantTests.test_actual_ring_replay"],
    "differential_relations": ["DifferentialRelationTests.test_actual_ring_replay"],
    "lyapunov_synthesis": ["LyapunovTests.test_actual_ring_replay"],
    "nonlinear_stability": ["NonlinearStabilityTests.test_actual_ring_replay"],
    "unified_dynamics": ["UnifiedDynamicsTests.test_fresh_native_proof"],
    "autonomous_theory": ["AutonomousTheoryTests.test_kernel_dependency_fresh_replay_and_quarantine"],
    "proof_dependency_audit": ["ProofDependencyAuditTests.test_actual_kernel_and_quarantine",
                               "ProofDependencyAuditTests.test_actual_mathlib_composed_dynamics"],
    "portable_dynamics": ["PortableDynamicsTests.test_composed_kernel_export_and_separate_reproduction",
                          "PortableDynamicsTests.test_unrelated_valid_proof_cannot_bind_certificate"],
}


class ReceiptResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


def receipt(result, required):
    """Fail closed on missing, skipped, duplicated or unsuccessful required tests."""
    if len(set(required)) != len(required):
        raise ValueError("duplicate required test identity")
    successes = Counter(result.passed)
    problems = {
        "failures": [t.id() for t, _ in result.failures],
        "errors": [t.id() for t, _ in result.errors],
        "skips": [{"id": t.id(), "reason": why} for t, why in result.skipped],
        "expected_failures": [t.id() for t, _ in result.expectedFailures],
        "unexpected_successes": [t.id() for t in result.unexpectedSuccesses],
    }
    missing = [rid for rid in required if successes[rid] != 1]
    nonpasses = set(problems["failures"] + problems["errors"] +
                    problems["expected_failures"] + problems["unexpected_successes"] +
                    [row["id"] for row in problems["skips"]])
    missing = sorted(set(missing) | (set(required) & nonpasses))
    # Fail even if a future suite adds a skipped/expected-failure test:
    # this dedicated workflow is intentionally a full replay gate.
    clean = (result.testsRun > 0 and result.wasSuccessful() and not missing
             and not nonpasses and len(result.passed) == result.testsRun
             and all(count == 1 for count in successes.values()))
    return {"version": "focused-proof-regression-receipt/v1",
            "status": "passed" if clean else "incomplete_or_failed",
            "tests_run": result.testsRun, "passed": sorted(result.passed),
            "required": sorted(required), "required_not_passed": missing, **problems,
            "scope": "developer_unittest_execution_not_kernel_attestation"}


def run(suite, *, start_dir="tests", stream=None):
    required = ["test_" + suite + "." + name for name in REQUIRED[suite]]
    tests = unittest.TestLoader().discover(start_dir, pattern="test_" + suite + ".py")
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=ReceiptResult).run(tests)
    return {"suite": suite, "python": platform.python_version(), **receipt(result, required)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True, choices=sorted(REQUIRED))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = run(args.suite)
    args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
