import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.research import atga_benchmark as bench


class BenchmarkTests(unittest.TestCase):
    def test_required_denominator(self):
        self.assertEqual(sum(bench.SUITES.values()), 77)

    def test_skip_and_count_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "test_atga_benchmark_fixture.py").write_text(
                "import unittest\nclass Sample(unittest.TestCase):\n"
                " @unittest.skip('fixture')\n def test_skip(self): pass\n")
            self.addCleanup(__import__("sys").modules.pop, "test_atga_benchmark_fixture", None)
            result = bench.suite_result(path, "test_atga_benchmark_fixture.py", 1)
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["skipped"], 1)
            result = bench.suite_result(path, "test_atga_benchmark_fixture.py", 2)
            self.assertEqual(result["status"], "FAIL")

    def test_route_reproduction(self):
        def plan(checkout, target):
            return {"digest": target, "body": {"routes": [{}],
                    "selected": {"cost": 1, "impact_count": 2}}}
        with patch.object(bench.planner, "plan", side_effect=plan):
            rows = bench.route_measurements("fixture")
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(row["status"] == "PASS" and len(row["elapsed_ms"]) == 3 for row in rows))

    def test_no_implicit_execution(self):
        with self.assertRaises(ValueError):
            bench.benchmark("missing")


if __name__ == "__main__":
    unittest.main()
