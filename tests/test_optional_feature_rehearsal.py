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

    def test_locked_wheels_and_exact_install_closure(self):
        wheels = {"demo_pkg-1.2.3-py3-none-any.whl": {"sha256": "a"*64, "bytes": 9}}
        versions, req = p.locked_requirements(wheels)
        self.assertEqual(versions, {"demo-pkg": "1.2.3"})
        self.assertEqual(req, "demo-pkg==1.2.3 --hash=sha256:" + "a"*64 + "\n")
        installed = [{"name": "pip", "version": "24.0"},
                     {"name": "setuptools", "version": "79.0.1"},
                     {"name": "remetheon-distribution-contract-probe", "version": "0.0.0"},
                     {"name": "demo_pkg", "version": "1.2.3"}]
        p.check_locked_install(installed, versions)
        with self.assertRaises(ValueError):
            p.check_locked_install(installed[:-1], versions)
        with self.assertRaises(ValueError):
            p.check_locked_install(installed + [{"name": "unexpected", "version": "1"}], versions)
        with self.assertRaises(ValueError):
            p.locked_requirements({"../bad-1-py3-none-any.whl": {"sha256": "a"*64, "bytes": 9}})

    def test_worker_profile_contract(self):
        from tools.optional_feature_worker import PROFILES
        self.assertEqual(set(PROFILES), set(p.PINS))


if __name__ == "__main__":
    unittest.main()
