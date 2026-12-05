import copy
import unittest

from remetheon.research import interface_gaps as gaps
from remetheon.proof_analysis.tga_level6 import digest


class InterfaceGapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet = gaps.analyze()

    def test_unified_route(self):
        body = self.packet["body"]
        self.assertEqual(body["verified_gate_count"], 0)
        self.assertEqual(body["reports"]["unified"]["minimal_completion_sets"],
                         [sorted(gaps.GATES)])
        self.assertEqual(body["reports"]["unified"]["finite_oracle"]["status"], "PASS")
        self.assertEqual(body["frontier"][0]["gate"], "workspace")

    def test_alternative_routes(self):
        result = self.packet["body"]["reports"]["accessible_entry"]
        common = {"workspace", "tutor", "verification", "privacy"}
        self.assertEqual(set(result["common_to_all_modeled_routes"]), common)
        self.assertEqual({frozenset(r) for r in result["minimal_completion_sets"]},
                         {frozenset(common | {"notation"}), frozenset(common | {"voice"})})

    def test_replay_and_tampering(self):
        self.assertTrue(gaps.verify(self.packet))
        forged = copy.deepcopy(self.packet)
        forged["body"]["verified_gate_count"] = 10
        forged["digest"] = digest(forged["body"])
        self.assertFalse(gaps.verify(forged))


if __name__ == "__main__":
    unittest.main()
