import unittest
from unittest.mock import patch

from mathos.research import dispatch_release_checks as checks


class DispatchTests(unittest.TestCase):
    @patch.object(checks.subprocess, "run")
    @patch.object(checks.subprocess, "check_output")
    @patch.object(checks, "audit")
    def test_only_missing_runs_on_selected_head(self, audit, head, run):
        workflows = [{"workflow": w, "status": "passed"} for w in checks.REQUIRED_WORKFLOWS]
        workflows[0]["status"] = "missing_exact_release_run"
        audit.return_value = {"on_main": True, "workflows": workflows}
        head.return_value = "sha\n"
        checks.dispatch("sha")
        run.assert_called_once()
        self.assertIn(workflows[0]["workflow"], run.call_args.args[0])
        head.return_value = "new"
        with self.assertRaises(RuntimeError):
            checks.dispatch("sha")
        self.assertEqual(run.call_count, 1)
