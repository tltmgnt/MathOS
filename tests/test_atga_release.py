import unittest
from unittest.mock import patch

from remetheon.research import atga_release as rel
from remetheon.research import atga_benchmark as bench
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import interface_gaps as gaps
from remetheon.research import atga_installed_browser as installed
from remetheon.research import atga_native_browser as native


def browser_report():
    return installed.report(SUBJECT, "fixture",
                            [{"case": k, "status": "PASS", "elapsed_ms": 1} for k in installed.CASES],
                            native.timing_summary(list(range(native.TRIALS))))

SUBJECT = {"commit": "a" * 40, "tree": "b" * 40}


def packet():
    rows = [{"suite": k, "expected": n, "executed": n, "failures": 0,
             "errors": 0, "skipped": 0, "expected_failures": 0,
             "unexpected_successes": 0, "elapsed_ms": 1, "status": "PASS"}
            for k, n in bench.SUITES.items()]
    routes = [{"target": k, "status": "PASS", "reproduced": True,
               "repetitions": bench.REPETITIONS, "elapsed_ms": [1] * bench.REPETITIONS,
               "plan_digest": "c" * 64} for k in gaps.TARGETS]
    b = {"schema": "mathos.atga-benchmark/1", "subject": SUBJECT,
         "tru_commit": planner.TRU_COMMIT, "module_pins": ex.PINS,
         "advisory_module_pins": rel.adv.PINS,
         "sandbox_probe_passed": True, "status": "PASS", "release_disposition": "HOLD",
         "execution_authorized": False, "real_interface_gates_verified": 0,
         "expected_tests": sum(bench.SUITES.values()), "executed_tests": sum(bench.SUITES.values()),
         "suites": rows, "routes": routes}
    return {"body": b, "digest": ex.fingerprint(b)}


def ci(kind, run_id=1):
    path, names = rel.WORKFLOWS[kind]
    run = {"id": run_id, "run_attempt": 2, "head_sha": SUBJECT["commit"],
           "head_branch": "main", "event": "push", "repository": {"full_name": rel.REPO},
           "head_repository": {"full_name": rel.REPO}, "path": path,
           "status": "completed", "conclusion": "success"}
    jobs = [{"id": i + 10, "run_id": run_id, "run_attempt": 2,
             "head_sha": SUBJECT["commit"], "name": name, "status": "completed",
             "conclusion": "success", "steps": [{"name": step, "status": "completed", "conclusion": "success"}
                                                for step in sorted(rel.REQUIRED_STEPS[name])]}
            for i, name in enumerate(sorted(names))]
    return run, {"jobs": jobs, "total_count": len(jobs)}


class ReleaseTests(unittest.TestCase):
    def test_benchmark_consistency_and_external_digest(self):
        value = packet()
        self.assertEqual(rel.check_benchmark(value, SUBJECT, value["digest"])["tests"], 77)
        with self.assertRaises(ValueError):
            rel.check_benchmark(value, SUBJECT, "0" * 64)
        value["body"]["suites"][0]["skipped"] = 1
        value["digest"] = ex.fingerprint(value["body"])
        with self.assertRaises(ValueError):
            rel.check_benchmark(value, SUBJECT, value["digest"])

    def test_exact_main_and_attempt(self):
        run, jobs = ci("execution")
        self.assertEqual(rel.check_run(run, jobs, SUBJECT, "execution", 1)["attempt"], 2)
        for key, bad in (("event", "pull_request"), ("head_sha", "0" * 40),
                         ("head_branch", "feature"), ("conclusion", "failure"),
                         ("path", ".github/workflows/other.yml")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                rel.check_run(dict(run, **{key: bad}), jobs, SUBJECT, "execution", 1)
        jobs["jobs"][0]["run_attempt"] = 1
        with self.assertRaises(ValueError):
            rel.check_run(run, jobs, SUBJECT, "execution", 1)

    def test_missing_and_failed_job(self):
        run, jobs = ci("execution")
        short = {"jobs": jobs["jobs"][:1], "total_count": 1}
        with self.assertRaises(ValueError):
            rel.check_run(run, short, SUBJECT, "execution", 1)
        jobs["jobs"][0]["steps"][0]["conclusion"] = "skipped"
        with self.assertRaises(ValueError):
            rel.check_run(run, jobs, SUBJECT, "execution", 1)
        jobs["jobs"][0]["steps"][0]["conclusion"] = "success"
        jobs["jobs"][0]["conclusion"] = "skipped"
        with self.assertRaises(ValueError):
            rel.check_run(run, jobs, SUBJECT, "execution", 1)

    def test_offline_no_network_and_hold(self):
        with patch.object(rel.ac, "subject", return_value=SUBJECT), patch.object(rel, "get_json") as get:
            b = rel.audit("fixture")["body"]
        get.assert_not_called()
        self.assertEqual(len(b["engineering_open"]), 6)
        self.assertEqual(b["release_disposition"], "HOLD")

    def test_all_engineering_observations_still_hold(self):
        value = packet()
        ids = dict(zip(rel.WORKFLOWS, (1, 2, 3)))
        payloads = {}
        prefix = "/repos/" + rel.REPO
        payloads[prefix + "/git/ref/heads/main"] = {"object": {"sha": SUBJECT["commit"]}}
        payloads[prefix + "/git/commits/" + SUBJECT["commit"]] = {
            "sha": SUBJECT["commit"], "tree": {"sha": SUBJECT["tree"]}}
        for kind, run_id in ids.items():
            run, jobs = ci(kind, run_id)
            path = prefix + "/actions/runs/" + str(run_id)
            payloads[path] = run
            payloads[path + "/attempts/2/jobs?per_page=100"] = jobs
        with patch.object(rel.ac, "subject", return_value=SUBJECT), patch.object(rel, "get_json", side_effect=payloads.__getitem__):
            browser = browser_report()
            body = rel.audit("fixture", value, value["digest"], ids, allow_live=True,
                             browser_report=browser, expected_browser_digest=browser["digest"])["body"]
        self.assertEqual(body["engineering_open"], [])
        self.assertEqual(set(body["external_open"]), set(rel.EXTERNAL))
        self.assertFalse(body["execution_authorized"])
        self.assertFalse(body["publication_authorized"])
        self.assertEqual(body["release_disposition"], "HOLD")

    def test_installed_summary_rejects_wrong_subject_and_missing_cases(self):
        report = browser_report()
        self.assertEqual(installed.check_summary(report, SUBJECT, report["digest"])["cases"], 16)
        with self.assertRaises(ValueError):
            installed.check_summary(report, {"commit": "d" * 40, "tree": "e" * 40}, report["digest"])
        report["body"]["cases"].pop()
        report["digest"] = ex.fingerprint(report["body"])
        with self.assertRaises(ValueError):
            installed.check_summary(report, SUBJECT, report["digest"])

    def test_no_arbitrary_destination(self):
        with self.assertRaises(ValueError):
            rel.get_json("/repos/other/project/actions/runs/1")


if __name__ == "__main__":
    unittest.main()
