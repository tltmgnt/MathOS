import copy
import unittest
from commercialization.demo import build_report, evaluate, replay, sha256


class DemoTests(unittest.TestCase):
    def test_bounded_positive_and_negative_controls(self):
        bundle = build_report()
        self.assertTrue(replay(bundle))
        self.assertEqual(len(bundle["report"]["positive_cases"]), 6)
        self.assertTrue(all(x["match"] for x in bundle["report"]["positive_cases"]))
        self.assertFalse(any(x["match"] for x in bundle["report"]["negative_control_cases"]))

    def test_tampering_even_with_recomputed_hash(self):
        bundle = copy.deepcopy(build_report())
        bundle["report"]["positive_cases"][0]["observed"] = 100
        self.assertFalse(replay(bundle))
        bundle["sha256"] = sha256(bundle["report"])
        self.assertFalse(replay(bundle))

    def test_bounds(self):
        for n in (0, -1, 10001, True, 1.5):
            with self.assertRaises(ValueError):
                evaluate(n)

    def test_invalid_envelope(self):
        self.assertFalse(replay({}))
        self.assertFalse(replay(None))


if __name__ == "__main__":
    unittest.main()
