"""Fail-closed normalization and source-variant contracts."""
from copy import deepcopy
import unittest
from tools import external_migration_regression as gate


def fixture():
    return {"decision": "sat", "claimed": "sat", "status": "replayed",
            "wall_ns": 5, "solver_ns": 3, "replay_ns": 2,
            "payload": {"seconds": 1.25, "work_steps": 19, "proof": {"model": [1]},
                        "fallback": {"seconds": 1.1, "work_steps": 7}}}


class ExternalRegressionTests(unittest.TestCase):
    def test_clock_observations_only(self):
        a, b = fixture(), fixture()
        b["wall_ns"] = 10
        b["payload"]["fallback"]["seconds"] = 0.9
        original = deepcopy(b)
        self.assertEqual(gate.normalize_record(a, "main_portfolio"),
                         gate.normalize_record(b, "main_portfolio"))
        self.assertEqual(b, original)

    def test_preserve_proof_work_status_and_unreviewed_fields(self):
        a = fixture()
        for key, value in (("proof", {"model": [-1]}), ("work_steps", 20),
                           ("elapsed_ns", 4)):
            b = fixture()
            b["payload"][key] = value
            self.assertNotEqual(gate.normalize_record(a, "main_portfolio"),
                                gate.normalize_record(b, "main_portfolio"))
        b = fixture()
        b["status"] = "solver_unknown"
        self.assertNotEqual(gate.normalize_record(a, "main_portfolio"),
                            gate.normalize_record(b, "main_portfolio"))

    def test_invalid_time_and_budget_rejected(self):
        for v in (True, -1, 0.5):
            b = fixture()
            b["wall_ns"] = v
            with self.assertRaises(ValueError):
                gate.normalize_record(b, "main_portfolio")
        for v in (0, 1.3, True, float("nan")):
            b = fixture()
            b["payload"]["fallback"]["seconds"] = v
            with self.assertRaises(ValueError):
                gate.normalize_record(b, "main_portfolio")
        b = fixture()
        b["payload"]["seconds"] = 2.0
        with self.assertRaises(ValueError):
            gate.normalize_record(b, "main_portfolio")

    def test_nonportfolio_budget_not_normalized(self):
        a, b = fixture(), fixture()
        b["payload"]["fallback"]["seconds"] = 0.9
        self.assertNotEqual(gate.normalize_record(a, "candidate"),
                            gate.normalize_record(b, "candidate"))

    def test_source_pin_and_exact_variation(self):
        raw = gate.PROBE.read_bytes()
        self.assertEqual(gate.variant(raw, False), raw)
        a, b = raw.decode().splitlines(), gate.variant(raw, True).decode().splitlines()
        self.assertEqual(len(a), len(b))
        changed = [(x, y) for x, y in zip(a, b) if x != y]
        self.assertEqual([x for x, _ in changed], list(gate.BRIDGE_LINES))
        for x, y in changed:
            self.assertEqual(y, x.replace(gate.OLD + ".research", "remetheon.research", 1))
        with self.assertRaises(ValueError):
            gate.variant(raw + b"\n", True)


if __name__ == "__main__":
    unittest.main()
