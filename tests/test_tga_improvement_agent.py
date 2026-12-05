import copy
import unittest
from unittest.mock import patch
from tools import tga_improvement_agent as a


class AgentTests(unittest.TestCase):
    def test_prerequisites_and_budget(self):
        calls = []
        def run(name):
            def task(results):
                calls.append(name)
                return {"name": name}
            return task
        with patch.object(a, "TASKS", {k: run(k) for k in a.ORDER}):
            result = a.campaign({"commit": "fixture"}, 2, ["scale", "cost", "adversarial", "baseline", "encoding", "closure", "search", "refutation"])
            self.assertEqual(calls, ["baseline", "scale"])
            self.assertEqual(result["body"]["status"], "TASK_BUDGET_REACHED")
            self.assertFalse(result["body"]["perfect_rating_earned"])
            self.assertTrue(a.replay(result, {"commit": "fixture"})["reproduced"])

    def test_json_roundtrip_replay(self):
        import json
        with patch.object(a, "TASKS", {"baseline": lambda _: {"route": ("a", "b")}}):
            p = a.campaign({"commit": "fixture"}, 1)
            self.assertTrue(a.replay(json.loads(json.dumps(p)), {"commit": "fixture"})["reproduced"])

    def test_failure_stops_and_never_credits(self):
        def bad(_):
            raise ValueError("fixture failure")
        with patch.object(a, "TASKS", {"baseline": bad}):
            b = a.campaign({"commit": "fixture"})["body"]
        self.assertEqual(b["status"], "FAILED_REVIEW_REQUIRED")
        self.assertEqual(b["results"], {})
        self.assertEqual(b["remaining_automated"], list(a.ORDER))
        self.assertEqual(b["release_disposition"], "HOLD")

    def test_advice_validation_and_replay_binding(self):
        self.assertEqual(a.priority(["run shell"])[1], "deterministic")
        with patch.object(a, "TASKS", {"baseline": lambda _: {"fixture": True}}):
            p = a.campaign({"commit": "fixture"}, 1)
            with self.assertRaises(ValueError):
                a.replay(p, {"commit": "other"})
            changed = copy.deepcopy(p)
            changed["body"]["perfect_rating_earned"] = True
            changed["sha256"] = a.check.digest(changed["body"])
            with self.assertRaisesRegex(ValueError, "replay differs"):
                a.replay(changed, {"commit": "fixture"})

    def test_actual_encoding_bridge(self):
        from tools import tga_encoding_bridge as e
        from tools import tga_dual_suite as s
        from remetheon.proof_analysis.gap_analysis import Claim
        g = {"a": Claim("a", "open"), "b": Claim("b", "open"),
             "t": s.derived(("a",), ("b",))}
        row = s.evaluate(g, "t", oracle_required=True)
        r = e.run({"fixture": row})
        self.assertEqual(r["case_count"], 259)
        self.assertIsNone(e.evaluate([], [[]], [])["witness"])
        self.assertIsNone(e.evaluate([], [], [[]])["witness"])
        self.assertEqual(e.evaluate([], [], [])["witness"], [])
        with patch.object(e.c, "coverage_clauses", return_value=[(1,)]):
            with self.assertRaisesRegex(ValueError, "translation"):
                e.evaluate(["a"], [["a"]], [["a"]])
        with patch.object(e.c, "uncovered_assignment", return_value=None):
            with self.assertRaisesRegex(ValueError, "verdict"):
                e.evaluate(["a"], [], [])

    def test_grounded_trace_bridge(self):
        from tools import tga_closure_bridge as bridge
        from tools import tga_dual_suite as s
        from remetheon.proof_analysis.gap_analysis import Claim
        g = {"a": Claim("a","open"), "b": s.derived(("a",),("c",)),
             "c": s.derived(("b","b"),), "t": s.derived(("c",),)}
        # The fixture includes duplicate premises and a seeded cycle.
        r = bridge.evaluate("fixture",g,"t")
        self.assertEqual([x["decision"] for x in r["assignments"]],[False,True])
        self.assertEqual(r["assignments"][1]["steps"],3)
        self.assertEqual(len(bridge.negative_controls()),6)
        with patch.object(bridge,"synchronous",return_value=set()):
            with self.assertRaisesRegex(ValueError,"oracle differs"):
                bridge.evaluate("fixture",g,"t")

    def test_search_certificates(self):
        from tools import tga_search_certificate as s
        cnf=[(1,2),(1,-2),(-1,2),(-1,-2)]
        packet,checked=s.produce(cnf,2)
        self.assertEqual(checked["splits"],1)
        self.assertEqual(checked["conflicts"],2)
        # Checking an existing packet does not invoke the original search.
        with patch.object(s.producer,"uncovered_assignment",side_effect=AssertionError):
            self.assertEqual(s.check_certificate(cnf,2,packet),checked)
        self.assertEqual(len(s.negative_controls()),7)
        self.assertEqual(s.produce([],0)[0]["verdict"],"SAT")
        self.assertEqual(s.produce([()],0)[0]["verdict"],"UNSAT")
        with self.assertRaises(ValueError):
            s.produce([(0,)],1)

    def test_explicit_refutation_replay(self):
        from tools import tga_refutation_bridge as r
        cnf = r.full_assignment_cnf(3)
        cert,_ = r.search.produce(cnf,3)
        checked = r.checked(cnf,3,cert)
        self.assertEqual(checked["verification"]["splits"],3)
        self.assertEqual(checked["verification"]["conflicts"],4)
        with patch.object(r.search,"check_certificate",side_effect=AssertionError):
            self.assertEqual(r.replay(cnf,3,checked["refutation"]),checked["verification"])
        self.assertEqual(len(r.negative_controls()),8)
        self.assertEqual(r.truth_count(cnf[1:],3),1)

    def test_scale_and_cost_are_finite(self):
        # Real sparse and high-output controls, not mocked verification.
        r = a.scale({})
        self.assertEqual(r["case_count"], 7)
        self.assertEqual(r["max_open_leaves"], 512)
        self.assertTrue(r["budget_failure_observed"])
        self.assertEqual(r["cases"]["eight-pair-product"]["completion_count"], 256)


if __name__ == "__main__":
    unittest.main()
