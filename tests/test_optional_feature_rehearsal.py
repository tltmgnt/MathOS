import tempfile
import unittest
from pathlib import Path
from tools import optional_feature_rehearsal as p


class OptionalFeatureTests(unittest.TestCase):
    def test_profile_pins_and_isolation(self):
        p.check_pins("ai", [{"name": "openai", "version": "2.51.0"},
                            {"name": "httpx", "version": "0.28.1"}])
        with self.assertRaises(ValueError):
            p.check_pins("ai", [{"name": "openai", "version": "0.0.0"}])
        with self.assertRaises(ValueError):
            p.check_pins("ai", [{"name": "openai", "version": "2.51.0"},
                                {"name": "numpy", "version": "2.3.5"}])
        with self.assertRaises(ValueError):
            p.check_pins("baseline", [{"name": "Pillow", "version": "12.0.0"}])

    def test_wheelhouse_rejects_nonwheels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test.whl").write_bytes(b"fixture")
            self.assertEqual(p.wheelhouse_manifest(root)["test.whl"]["bytes"], 7)
            (root / "source.tar.gz").write_bytes(b"fixture")
            with self.assertRaises(ValueError):
                p.wheelhouse_manifest(root)

    def test_worker_profile_contract(self):
        from tools.optional_feature_worker import PROFILES
        self.assertEqual(set(PROFILES), set(p.PINS))


if __name__ == "__main__":
    unittest.main()
