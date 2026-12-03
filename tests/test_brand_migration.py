import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools import brand_migration as bm


class MigrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init")
        self.git("config", "user.name", "fixture")
        self.git("config", "user.email", "fixture@example.invalid")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True,
                              capture_output=True).stdout

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")

    def test_case_and_repository_identity(self):
        old = bm.OLD
        self.assertEqual(bm.rename(old + ".core"), "remetheon.core")
        self.assertEqual(bm.rename(old.upper() + "_HOST"), "REMETHEON_HOST")
        self.assertEqual(bm.rename("https://github.com/tltmgnt/" + old + "/pull/1"),
                         "https://github.com/tltmgnt/REMETHEON-AI/pull/1")
        self.assertEqual(bm.rename("tltmgnt/" + old), "tltmgnt/REMETHEON-AI")

    def test_read_only_plan_and_protection(self):
        old = bm.OLD
        self.write(old + "/core.py", "import " + old + "\n")
        self.write("README.md", old.title())
        self.write("evidence/receipt.json", json.dumps({"name": old, "digest": "a" * 64}))
        self.write("LICENSE", old)
        self.commit()
        packet, changes = bm.plan(self.root)
        self.assertEqual(set(changes), {old + "/core.py", "README.md"})
        self.assertEqual(changes[old + "/core.py"], ("remetheon/core.py", b"import remetheon\n"))
        self.assertEqual(len(packet["body"]["manual_review"]), 2)
        self.assertEqual(bm.plan(self.root)[0], packet)
        self.assertEqual(self.git("status", "--porcelain"), b"")

    def test_destination_collision(self):
        self.write(bm.OLD + "/core.py", "x=1")
        self.write("remetheon/core.py", "x=2")
        self.commit()
        with self.assertRaises(ValueError):
            bm.plan(self.root)

    def test_explicit_transitional_bridge_is_retained(self):
        old = bm.OLD + "/core.py"
        self.write(old, bm.BRIDGE_MARKER.decode() + "from remetheon import core\n")
        self.write("remetheon/core.py", "x=2")
        self.commit()
        packet, changes = bm.plan(self.root)
        self.assertNotIn(old, changes)
        self.assertIn({"path":old,"reason":"transitional-import-review"},
                      packet["body"]["manual_review"])

    def test_distinct_canonical_and_regression_test_destinations(self):
        self.write("tests/test_remetheon_core.py", "canonical suite")
        self.write("tests/test_remetheon_core_regression.py", "original regression suite")
        self.commit()
        packet, changes = bm.plan(self.root)
        self.assertEqual(changes, {})
        self.assertEqual(packet["body"]["manual_review"], [])
        self.assertEqual(packet["body"]["tracked_files"], 2)

    def test_known_research_initializer_collision_is_retained_for_review(self):
        old = bm.OLD + "/research/__init__.py"
        self.write(old, '"""Bounded mathematical research probes; not Millennium proof certification."""\n')
        self.write("remetheon/research/__init__.py",
                   '"""Scoped mathematical research and governed repair; not theorem certification."""\n')
        self.commit()
        packet, changes = bm.plan(self.root)
        self.assertEqual(changes, {})
        self.assertIn({"path": old, "reason": "research-package-initializer-review"},
                      packet["body"]["manual_review"])
        self.assertEqual(self.git("status", "--porcelain"), b"")

    def test_unknown_research_initializer_collision_rejected(self):
        self.write(bm.OLD + "/research/__init__.py", "x = 1\n")
        self.write("remetheon/research/__init__.py", "x = 2\n")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Destination collision"):
            bm.plan(self.root)

    def test_research_alias_is_retained_for_manual_review(self):
        old = bm.OLD + "/research/pnp_algebra_frontier.py"
        alias = ('"""Transitional module alias for canonical research."""\n'
                 'import sys\nfrom remetheon.research import pnp_algebra_frontier as _implementation\n'
                 'sys.modules[__name__] = _implementation\n')
        self.write(old, alias)
        self.write("remetheon/research/pnp_algebra_frontier.py", "x=2\n")
        self.commit()
        packet, changes = bm.plan(self.root)
        self.assertNotIn(old, changes)
        self.assertIn({"path": old, "reason": "transitional-research-import-review"},
                      packet["body"]["manual_review"])
        self.write(old, alias + "x=1\n")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Destination collision"):
            bm.plan(self.root)

    def test_dirty_source_rejected(self):
        self.write("README.md", "original")
        self.commit()
        self.write("README.md", "changed")
        with self.assertRaises(ValueError):
            bm.plan(self.root)


if __name__ == "__main__":
    unittest.main()
