import copy
import os
from pathlib import Path
import tempfile
import unittest

from remetheon.research import atga_repair as atga
from remetheon.research import interface_gaps as gaps


class PlanningTests(unittest.TestCase):
    def test_impact_and_prerequisites(self):
        graph = {k: list(v) for k, v in gaps.PREREQUISITES.items()}
        self.assertEqual(atga.impact(graph, {"workspace"}), set(graph) - {"privacy"})
        self.assertEqual(atga.impact(graph, {"privacy"}), {"privacy", "learning", "research"})
        self.assertEqual(atga.prerequisites({"voice", "verification"}),
                         {"workspace", "voice", "notation", "tutor", "verification"})

    def test_unpinned_source_rejected(self):
        with self.assertRaises(ValueError):
            atga.tru_analyze(b"print('untrusted')", {"a": []}, {"a"})

    def test_invalid_inputs_rejected_before_checkout(self):
        with self.assertRaises(ValueError):
            atga.plan("missing", "unknown")
        with self.assertRaises(ValueError):
            atga.plan("missing", risk_weight=True)
        with self.assertRaises(ValueError):
            atga.plan("missing", costs={"workspace": 1})


@unittest.skipUnless(os.environ.get("ATGA_TRU_CHECKOUT"), "pinned TopoRepair checkout required")
class CrossRepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checkout = Path(os.environ["ATGA_TRU_CHECKOUT"])
        cls.packet = atga.plan(cls.checkout, "accessible_entry")

    def test_route_and_order(self):
        body = self.packet["body"]
        self.assertEqual(len(body["routes"]), 2)
        self.assertEqual(set(body["selected"]["scheduled_set"]),
                         {"workspace", "notation", "tutor", "verification", "privacy"})
        self.assertEqual(body["selected"]["impact_count"], 10)
        self.assertEqual({t["gate"] for t in body["tasks"] if t["status"] == "review-required"},
                         {"workspace", "privacy"})
        self.assertFalse(body["execution_authorized"])
        self.assertEqual(body["verified_gate_count"], 0)

    def test_independent_replay_and_rehashed_forgery(self):
        self.assertTrue(atga.verify(self.checkout, self.packet, target="accessible_entry"))
        forged = copy.deepcopy(self.packet)
        forged["body"]["verified_gate_count"] = 10
        forged["digest"] = atga.digest(forged["body"])
        self.assertFalse(atga.verify(self.checkout, forged, target="accessible_entry"))

    def test_unified_and_cost_validation(self):
        costs = dict.fromkeys(gaps.GATES, 2)
        body = atga.plan(self.checkout, costs=costs, risk_weight=3)["body"]
        self.assertEqual(body["selected"]["score"], 50)
        self.assertEqual(body["open_gates"], sorted(gaps.GATES))
        self.assertEqual(body["release_disposition"], "HOLD")

    def test_modified_source_rejected(self):
        source = atga.pinned_source(self.checkout)
        with self.assertRaises(ValueError):
            atga.tru_analyze(source + b"\n", {"a": []}, {"a"})


if __name__ == "__main__":
    unittest.main()
