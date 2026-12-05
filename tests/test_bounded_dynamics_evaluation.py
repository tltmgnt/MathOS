import unittest

from mathos.research import bounded_dynamics_evaluation as e


class BoundedDynamicsEvaluationTests(unittest.TestCase):
    def test_frozen_protocol(self):
        p=e.protocol()
        self.assertEqual(p,e.protocol())
        self.assertEqual(len(p["cases"]),5)
        self.assertEqual(p["arms"],["static_roots","autonomous","static_seeded"])
        self.assertEqual(p["dispatches_per_arm"],100)
        self.assertEqual(sum(len(c["targets"]) for c in p["cases"]),7)
        self.assertTrue(all(not set(c["targets"])&set(c["negative_controls"])
                            for c in p["cases"]))
        self.assertEqual(p["checker_cap"],0)

    def test_summary_preserves_negative_and_unresolved(self):
        p=e.protocol()
        rows=[{"arm":"autonomous","target_hits":["lyapunov"],
               "unresolved_targets":["energy_relation"],
               "negative_control_hits":["strict_power_2"],
               "charged_search_work":10,"charged_verification_work":20,
               "dispatches":5,"candidate_statuses":{"exact_reproduced":1,"rejected":1}}]
        result=e.summarize(p,rows)
        self.assertEqual(result["autonomous"]["target_hits"],1)
        self.assertEqual(result["autonomous"]["unresolved_targets"],1)
        self.assertEqual(result["autonomous"]["negative_control_hits"],1)
        self.assertEqual(result["autonomous"]["candidate_statuses"]["rejected"],1)
        self.assertEqual(result["static_roots"]["dispatches"],0)

    def test_matched_nonlinear_case(self):
        p=e.protocol()
        case=p["cases"][0]
        static=e._run_arm(case,"static_roots",p)
        auto=e._run_arm(case,"autonomous",p)
        seeded=e._run_arm(case,"static_seeded",p)
        for row in (static,auto,seeded):
            self.assertEqual(row["dispatches"],p["dispatches_per_arm"])
            self.assertEqual(row["checker_calls"],0)
            self.assertEqual(row["negative_control_hits"],[])
            self.assertIn("lyapunov",row["target_hits"])
        self.assertEqual(static["target_hits"],["lyapunov"])
        self.assertEqual(auto["target_hits"],sorted(case["targets"]))
        self.assertEqual(seeded["target_hits"],sorted(case["targets"]))
        self.assertTrue(all(x["status"]=="premise_checked" for x in auto["edges"]))

    def test_growth_is_unresolved_not_refutation(self):
        p=e.protocol()
        case=p["cases"][-1]
        row=e._run_arm(case,"static_roots",p)
        self.assertEqual(row["target_hits"],[])
        self.assertEqual(row["negative_control_hits"],[])
        self.assertEqual(row["certificates"],[])


    def test_dependency_scoring_requires_a_replayed_root_path(self):
        jobs=[{"id":"root","root":True},{"id":"child","root":False},
              {"id":"grandchild","root":False},{"id":"orphan","root":False}]
        edges=[{"edge":{"parent":"child","child":"grandchild"},"status":"premise_checked"},
               {"edge":{"parent":"root","child":"child"},"status":"deferred"},
               {"edge":{"parent":"orphan","child":"orphan"},"status":"premise_checked"}]
        self.assertEqual(e._eligible_jobs(jobs,edges),{"root"})
        edges[1]["status"]="premise_checked"
        self.assertEqual(e._eligible_jobs(jobs,edges),{"root","child","grandchild"})
        edges.append({"edge":{"parent":"root","child":"missing"},"status":"premise_checked"})
        with self.assertRaises(ValueError):
            e._eligible_jobs(jobs,edges)



if __name__=="__main__":
    unittest.main()
