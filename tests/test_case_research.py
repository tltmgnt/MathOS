import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory.case_research import CaseResearch, aggregate_completion_families
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.theorem_memory import TheoremMemory, ReplayFailure, _json, _append
from mathos.memory.proof_discovery import primitive
from mathos.memory.universal_ir import obligation
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import eq,rule,TRUE
from scripts.contextual_strategy_evaluation import binary


def simulated_check(goal,**kwargs):
    return {**obligation(goal),"status":"kernel_checked"}


class CaseResearchTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"case.sqlite"
            mem=TheoremMemory(path)
            a,b,c=(eq(n) for n in (1,2,3))
            disj=binary("or",a,b)
            target=binary("or",b,a)
            try:
                bridge=rule(mem,TRUE,3)
                ctx=ContextualDiscovery(mem,[binary("arrow",c,disj)],target)
                agenda=CaseResearch(ctx,records=[bridge])
                self.assertEqual(agenda.step()["status"],"split")
                self.assertEqual(agenda.step()["status"],"branch_checked")
                before=agenda._state()
                self.assertEqual(before["nodes"]["L"]["status"],"checked")
                dump=list(mem.db.iterdump())
                left=agenda.gap_snapshot("L")
                right=agenda.gap_snapshot("R")
                self.assertEqual(left["branch_proof_status"],"kernel_checked")
                self.assertEqual(right["branch_proof_status"],"not_checked")
                self.assertEqual(left["scope_hypotheses"][-1],a)
                self.assertEqual(right["scope_hypotheses"][-1],b)
                self.assertEqual(list(mem.db.iterdump()),dump)
                self.assertEqual(agenda.step(limits=Limits(max_work=1))["status"],"deferred")
                self.assertEqual(agenda._state(),before)
                project=agenda.project
            finally:
                mem.close()
            mem=TheoremMemory(path)
            try:
                ctx=ContextualDiscovery(mem,[binary("arrow",c,disj)],target)
                agenda=CaseResearch(ctx,records=[bridge])
                self.assertEqual(agenda.project,project)
                self.assertEqual(agenda._state(),before)
                self.assertEqual(agenda.step()["status"],"branch_checked")
                joined=agenda.step()
                self.assertEqual(joined["status"],"joined",joined)
                result=agenda.step()
                self.assertEqual(result["status"],"kernel_checked",result)
                self.assertEqual(agenda.step()["proof"],result["proof"])
                state=agenda._state()
                self.assertIn(before["nodes"]["L"]["proof"],
                              mem.replay(joined["proof"])["record"]["dependencies"])
                self.assertIn(bridge,mem.replay(result["proof"])["record"]["dependencies"])
                for h in (a,b,c,disj,target):
                    self.assertEqual(list(mem.exact_candidates(h)),[])
                mem.quarantine(state["nodes"]["L"]["proof"],"withdraw branch")
                self.assertEqual(agenda.step()["status"],"deferred")
                with self.assertRaises(ValueError):
                    mem.replay(result["proof"])
            finally:
                mem.close()

    def test_simulated_restart_and_quarantine(self):
        with patch("mathos.memory.general_theorem.check",side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_kernel_restart_and_quarantine(self):
        self._lifecycle()

    def test_missing_branch_stays_unresolved(self):
        with patch("mathos.memory.general_theorem.check",side_effect=simulated_check):
            mem=TheoremMemory(":memory:")
            try:
                a,b=eq(1),eq(2)
                ctx=ContextualDiscovery(mem,[binary("or",a,b)],a)
                agenda=CaseResearch(ctx)
                self.assertEqual(agenda.step()["status"],"split")
                self.assertEqual(agenda.step()["status"],"branch_checked")
                self.assertEqual(agenda.step()["status"],"branch_unresolved")
                self.assertEqual(agenda.step()["status"],"unresolved")
                self.assertIsNone(agenda._state()["final"])
                self.assertEqual(list(mem.exact_candidates(a)),[])
                self.assertEqual(agenda.gap_snapshot("R")["gap"]["model_status"],
                                 "MODEL_ADDITIONAL_PROOFS")
            finally:
                mem.close()

    def test_peeled_goal_and_checkpoint_corruption(self):
        with patch("mathos.memory.general_theorem.check",side_effect=simulated_check):
            mem=TheoremMemory(":memory:")
            try:
                a,b=eq(1),eq(2)
                ctx=ContextualDiscovery(mem,[],binary("arrow",binary("or",a,b),binary("or",b,a)))
                agenda=CaseResearch(ctx)
                for expected in ("split","branch_checked","branch_checked","joined","kernel_checked"):
                    result=agenda.step()
                    self.assertEqual(result["status"],expected,result)
                self.assertEqual(mem.replay(result["proof"])["evidence"]["id"],ctx.goal_id)
                with mem.db:
                    mem.db.execute("UPDATE case_research_project SET checksum='bad' WHERE id=?",
                                   (agenda.project,))
                with self.assertRaises(ValueError):
                    agenda.step()
            finally:
                mem.close()


    def test_aggregate_family_exhaustive_coverage(self):
        a, b = ("independent:formula:" + x for x in ("a", "b"))
        subsets = [[], [a], [b], [a, b]]
        families = [[s for i, s in enumerate(subsets) if mask & (1 << i)]
                    for mask in range(16)]
        for left in families:
            for right in families:
                result = aggregate_completion_families({"L": left, "R": right})
                joined = result["remaining_independent_sets"]
                for availability in subsets:
                    covers = lambda family: any(set(s) <= set(availability) for s in family)
                    self.assertEqual(covers(joined), covers(left) and covers(right))
                self.assertFalse(any(set(x) < set(y) for x in joined for y in joined))
        self.assertEqual(aggregate_completion_families({})["remaining_independent_sets"], [[]])

    def test_shared_obligation_impact_and_limits(self):
        a, b, c = ("independent:formula:" + x for x in ("a", "b", "c"))
        result = aggregate_completion_families({"L": [[a], [b]], "R": [[a], [c]]})
        self.assertEqual(result["remaining_independent_sets"], [[a], [b, c]])
        self.assertEqual(result["obligation_impacts"][0],
                         {"obligation": a, "branches": ["L", "R"],
                          "singleton_closes": ["L", "R"]})
        with self.assertRaises(ValueError):
            aggregate_completion_families({"L": [["context:formula:a"]]})
        with self.assertRaises(ResourceLimitError):
            aggregate_completion_families({"L": [[a], [b]]}, limits=Limits(max_work=1))

    def test_aggregate_scoped_snapshot_and_adaptive_step(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b = eq(1), eq(2)
                ctx = ContextualDiscovery(mem, [binary("or", b, a)], a)
                agenda = CaseResearch(ctx)
                self.assertEqual(agenda.step()["status"], "split")
                before = agenda._state()
                dump = list(mem.db.iterdump())
                report = agenda.aggregate_gap_snapshot()
                self.assertEqual(report["branch_families"]["R"], [[]])
                self.assertNotEqual(report["branch_families"]["L"], [[]])
                self.assertEqual(report["branch_priority"][0], "R")
                self.assertEqual(report["mathematical_certification"], "NOT_CERTIFIED")
                self.assertEqual(list(mem.db.iterdump()), dump)
                with self.assertRaises(ResourceLimitError):
                    agenda.aggregate_gap_snapshot(max_diagnostics=1)
                self.assertEqual(agenda.step(scheduling="gap", max_diagnostics=1)["status"],
                                 "deferred")
                self.assertEqual(agenda._state(), before)
                result = agenda.step(scheduling="gap")
                self.assertEqual((result["status"], result["path"]), ("branch_checked", "R"))
                remaining = agenda.aggregate_gap_snapshot()
                self.assertEqual(set(remaining["branch_families"]), {"L"})
                self.assertEqual(remaining["remaining_independent_sets"],
                                 report["remaining_independent_sets"])
                mem.quarantine(result["proof"], "withdraw checked branch")
                with self.assertRaises((ValueError, ReplayFailure)):
                    agenda.aggregate_gap_snapshot()
                self.assertIsNone(agenda._state()["final"])
            finally:
                mem.close()

    def _shared_refinement_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"shared.sqlite"
            a, b, c = (eq(n) for n in (1, 2, 3))
            hypotheses = [binary("or", a, b)]
            mem = TheoremMemory(db)
            try:
                agenda = CaseResearch(ContextualDiscovery(mem, hypotheses, c))
                for expected in ("split", "branch_unresolved", "branch_unresolved"):
                    event = agenda.step_refine()
                    self.assertEqual(event["status"], expected, event)
                before = agenda._state()
                snapshot = agenda.refinement_snapshot()
                impact = snapshot["obligation_impacts"][0]
                self.assertEqual(impact["singleton_closes"], ["L", "R"])
                event = agenda.step_refine()
                self.assertEqual(event["status"], "obligation_acquired", event)
                acquired = event["proof"]
                self.assertEqual(agenda._state(), before)
                project = agenda.project
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                agenda = CaseResearch(ContextualDiscovery(mem, hypotheses, c))
                self.assertEqual(agenda.project, project)
                self.assertEqual(agenda._state(), before)
                dump = list(mem.db.iterdump())
                snapshot = agenda.refinement_snapshot()
                self.assertEqual(snapshot["remaining_independent_sets"], [[]])
                self.assertEqual(snapshot["acquired_records"], [acquired])
                self.assertEqual(list(mem.db.iterdump()), dump)
                for path in ("L", "R"):
                    event = agenda.step_refine()
                    self.assertEqual((event["status"], event["path"]),
                                     ("branch_refined", path), event)
                    self.assertIn(acquired, mem.replay(event["proof"])["record"]["dependencies"])
                self.assertEqual(agenda.step_refine()["status"], "joined")
                final = agenda.step_refine()
                self.assertEqual(final["status"], "kernel_checked", final)
                mem.quarantine(acquired, "withdraw shared source")
                with self.assertRaises((ValueError, ReplayFailure)):
                    agenda.refinement_snapshot()
                self.assertEqual(agenda.step_refine()["status"], "deferred")
                with self.assertRaises(ValueError):
                    mem.replay(final["proof"])
            finally:
                mem.close()

    def test_simulated_shared_acquisition_restart_and_quarantine(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._shared_refinement_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_shared_acquisition_restart_and_quarantine(self):
        self._shared_refinement_lifecycle()

    def test_acquisition_retry_preserves_case_checkpoint(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b, c = (eq(n) for n in (1, 2, 3))
                agenda = CaseResearch(ContextualDiscovery(mem, [binary("or", a, b)], c))
                for _ in range(3):
                    agenda.step_refine()
                before = agenda._state()
                with patch("mathos.memory.case_research.ProofDiscovery.step_omega",
                           return_value={"status": "deferred"}):
                    event = agenda.step_refine()
                self.assertEqual(event["acquisition_status"], "deferred")
                leaf = event["obligation"]
                self.assertEqual(agenda._state(), before)
                self.assertEqual(agenda.retry_obligation(leaf)["status"], "acquisition_retried")
                self.assertEqual(agenda._state(), before)
                self.assertEqual(agenda.refinement_snapshot()["acquisition_statuses"][leaf], "active")
                self.assertEqual(agenda.step_refine()["status"], "obligation_acquired")
                with self.assertRaises(ValueError):
                    agenda.retry_obligation(leaf)
            finally:
                mem.close()

    def _dependency_comparison(self, policy, trials=16):
        # Controlled pre-acquired pool: two distinct branch supports and
        # one irrelevant independent result. Not an acquisition-order benchmark.
        mem = TheoremMemory(":memory:")
        try:
            p, r, c, noise = (eq(n) for n in (11, 12, 13, 99))
            major = binary("or", binary("arrow", p, c), binary("arrow", r, c))
            agenda = CaseResearch(ContextualDiscovery(mem, [major], c))
            for expected in ("split", "branch_unresolved", "branch_unresolved"):
                event = agenda.step_refine()
                self.assertEqual(event["status"], expected, event)
            sources = []
            for graph in (p, r, noise):
                term = primitive(graph, agenda.context.profile)
                rid = mem.admit(graph, {"kind": "term", "term": term},
                                profile=agenda.context.profile)
                agenda.context._checked(rid, graph)
                sources.append(rid)
                with mem.db:
                    mem.db.execute("INSERT INTO case_research_acquisition VALUES(?,?,?,?,?)",
                                   (agenda.project, agenda._obligation_key(graph),
                                    _json(graph), "checked", rid))
            before = agenda._state()
            events = []
            for path in ("L", "R"):
                event = agenda.step_refine(dependency_policy=policy,
                                           max_dependency_trials=trials)
                self.assertEqual((event["status"], event["path"]),
                                 ("branch_refined", path), event)
                self.assertEqual(event["direct_count_before"], 3)
                self.assertEqual(event["minimality_certification"], "NOT_CERTIFIED")
                events.append(event)
            self.assertEqual(before["nodes"][""]["major_proof"],
                             agenda._state()["nodes"][""]["major_proof"])
            self.assertEqual(agenda.step_refine()["status"], "joined")
            final = agenda.step_refine()
            self.assertEqual(final["status"], "kernel_checked", final)
            reduced = policy == "delete" and trials >= 3
            if reduced:
                self.assertEqual(events[0]["selected_records"], [sources[0]])
                self.assertEqual(events[1]["selected_records"], [sources[1]])
            else:
                self.assertEqual([e["direct_count_after"] for e in events], [3, 3])
            mem.quarantine(sources[2], "withdraw irrelevant acquired source")
            if reduced:
                self.assertEqual(mem.replay(final["proof"])["evidence"]["id"],
                                 agenda.context.goal_id)
                mem.quarantine(sources[0], "withdraw left source")
                with self.assertRaises(ValueError):
                    mem.replay(events[0]["proof"])
                self.assertIsNotNone(mem.replay(events[1]["proof"])["term"])
                with self.assertRaises(ValueError):
                    mem.replay(final["proof"])
            else:
                with self.assertRaises(ValueError):
                    mem.replay(final["proof"])
            return (sum(e["direct_count_after"] for e in events),
                    sum(e["dependency_trials"] for e in events))
        finally:
            mem.close()

    def test_simulated_dependency_policy_comparison(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self.assertEqual(self._dependency_comparison("all"), (6, 0))
            self.assertEqual(self._dependency_comparison("delete"), (2, 6))

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_minimized_branch_dependencies(self):
        self.assertEqual(self._dependency_comparison("delete"), (2, 6))

    def test_dependency_trial_limit_retains_checked_incumbent(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self.assertEqual(self._dependency_comparison("delete", trials=0), (6, 0))

    def _repair_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"repair.sqlite"
            c, b = eq(31), eq(32)
            hypotheses = [binary("or", c, b)]
            mem = TheoremMemory(db)
            try:
                agenda = CaseResearch(ContextualDiscovery(mem, hypotheses, c))
                for expected in ("split", "branch_checked", "branch_unresolved",
                                 "obligation_acquired", "branch_refined", "joined", "kernel_checked"):
                    event = agenda.step_refine(dependency_policy="delete")
                    self.assertEqual(event["status"], expected, event)
                old_final = event["proof"]
                before = agenda._state()
                left = before["nodes"]["L"]["proof"]
                old_right = before["nodes"]["R"]["proof"]
                snapshot = agenda.refinement_snapshot()
                withdrawn = snapshot["acquired_records"][0]
                leaf = agenda._obligation_key(c)
                # Distinct exact proof with explicit, independently checked
                # provenance; never remove quarantine from the old recipe.
                true_id = mem.admit(TRUE, {"kind": "term",
                    "term": primitive(TRUE, agenda.context.profile)})
                bridge = rule(mem, TRUE, 31)
                replacement = mem.compose(c, bridge, [true_id])
                self.assertNotEqual(replacement, withdrawn)
                mem.quarantine(withdrawn, "withdraw original acquisition")
                self.assertEqual(agenda.repair_checkpoint(limits=Limits(max_work=1))["status"],
                                 "deferred")
                self.assertEqual(agenda._state(), before)
                result = agenda.step_recover()
                self.assertEqual(result["status"], "checkpoint_repaired", result)
                self.assertEqual(result["reopened"], ["", "R"])
                self.assertEqual(result["preserved_checked"], ["L"])
                self.assertEqual(result["withdrawn_acquisitions"], [leaf])
                self.assertTrue(result["cleared_final"])
                repaired = agenda._state()
                self.assertEqual(repaired["nodes"]["L"]["proof"], left)
                self.assertEqual(repaired["nodes"]["R"]["status"], "unresolved")
                self.assertIsNone(repaired["final"])
                with self.assertRaises(ValueError):
                    mem.replay(old_final)
                with self.assertRaises(ValueError):
                    mem.replay(old_right)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                agenda = CaseResearch(ContextualDiscovery(mem, hypotheses, c))
                self.assertEqual(agenda._state(), repaired)
                dump = list(mem.db.iterdump())
                self.assertEqual(agenda.repair_checkpoint()["status"], "checkpoint_clean")
                self.assertEqual(list(mem.db.iterdump()), dump)
                event = agenda.step_recover()
                self.assertEqual(event["status"], "acquisition_retried", event)
                event = agenda.step_recover()
                self.assertEqual(event["status"], "obligation_acquired", event)
                self.assertEqual(event["proof"], replacement)
                for expected in ("branch_refined", "joined", "kernel_checked"):
                    event = agenda.step_recover()
                    self.assertEqual(event["status"], expected, event)
                self.assertEqual(agenda._state()["nodes"]["L"]["proof"], left)
                self.assertNotEqual(event["proof"], old_final)
                self.assertEqual(mem.replay(event["proof"])["evidence"]["id"],
                                 agenda.context.goal_id)
                self.assertIsNotNone(mem.replay(left)["term"])
            finally:
                mem.close()

    def test_simulated_selective_repair_restart(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._repair_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_selective_repair_restart(self):
        self._repair_lifecycle()

    def test_repair_withdrawn_major_and_transient_failure(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b = eq(1), eq(2)
                agenda = CaseResearch(ContextualDiscovery(mem, [binary("or", a, b)], a))
                self.assertEqual(agenda.step()["status"], "split")
                self.assertEqual(agenda.step()["status"], "branch_checked")
                before = agenda._state()
                with patch.object(ContextualDiscovery, "_checked",
                                  side_effect=ReplayFailure({"status": "unavailable"})):
                    self.assertEqual(agenda.repair_checkpoint()["status"], "deferred")
                self.assertEqual(agenda._state(), before)
                mem.quarantine(before["nodes"][""]["major_proof"], "withdraw major")
                event = agenda.repair_checkpoint()
                self.assertEqual(event["status"], "checkpoint_repaired", event)
                self.assertEqual(event["discarded"], ["L", "R"])
                self.assertEqual(agenda._state()["nodes"], {"": {"status": "pending"}})
            finally:
                mem.close()

    def _alternative_route_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"alternative.sqlite"
            a, b = eq(41), eq(42)
            major, goal = binary("or", a, b), binary("or", b, a)
            mem = TheoremMemory(db)
            try:
                agenda = CaseResearch(ContextualDiscovery(mem, [major], goal))
                for expected in ("split", "branch_checked", "branch_checked",
                                 "joined", "kernel_checked"):
                    event = agenda.step()
                    self.assertEqual(event["status"], expected, event)
                old_final = event["proof"]
                before = agenda._state()
                old_left = before["nodes"]["L"]["proof"]
                right = before["nodes"]["R"]["proof"]
                target = ContextualDiscovery(mem, [major, a], goal)
                # A distinct source proves the same conditional using
                # reflexivity instead of the withdrawn local-assumption
                # proof. No exact replacement has yet been admitted.
                source = ContextualDiscovery(mem, [TRUE, major, a], goal)
                nodes = []
                proof = _append(nodes, primitive(a, source.profile))
                fn = len(nodes)
                nodes.append({"op": "const", "name": "Or.inr"})
                body = len(nodes)
                nodes.append({"op": "app", "fn": fn, "args": [proof]})
                target_type = _append(nodes, goal)
                root = len(nodes)
                nodes.append({"op": "ascribe", "left": body, "right": target_type})
                for binder, domain in reversed(list(enumerate([TRUE, major, a]))):
                    typ = _append(nodes, domain)
                    index = len(nodes)
                    nodes.append({"op": "lambda", "binder": binder,
                                  "domain": typ, "body": root})
                    root = index
                support = mem.admit(source.conditional_graph,
                                    {"kind": "term", "term": {"nodes": nodes, "root": root}})
                mem.quarantine(old_left, "withdraw original local-assumption construction")
                self.assertEqual(list(mem.exact_candidates(target.conditional_graph)), [old_left])
                event = agenda.repair_checkpoint()
                self.assertEqual(event["status"], "checkpoint_repaired", event)
                self.assertEqual(event["preserved_checked"], ["R"])
                repaired = agenda._state()
                event = agenda.step_recover(alternative_routes=True, max_alternative_steps=1)
                self.assertEqual(event["status"], "alternative_attempted", event)
                self.assertEqual(event["path"], "L")
                self.assertEqual(event["attempt"], 1)
                self.assertEqual(agenda._state(), repaired)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                agenda = CaseResearch(ContextualDiscovery(mem, [major], goal))
                self.assertEqual(agenda._state(), repaired)
                event = agenda.step_alternative("L", max_alternative_steps=1)
                self.assertEqual(event["reason"], "alternative_frontier_exhausted")
                for _ in range(16):
                    event = agenda.step_recover(alternative_routes=True)
                    if event["status"] == "branch_alternative_checked":
                        break
                    self.assertEqual(event["status"], "alternative_attempted", event)
                self.assertEqual(event["status"], "branch_alternative_checked", event)
                alternative = event["proof"]
                self.assertNotEqual(alternative, old_left)
                self.assertIn(support, mem.replay(alternative)["record"]["dependencies"])
                self.assertEqual(agenda._state()["nodes"]["R"]["proof"], right)
                self.assertEqual(agenda.step_recover()["status"], "joined")
                event = agenda.step_recover()
                self.assertEqual(event["status"], "kernel_checked", event)
                self.assertNotEqual(event["proof"], old_final)
                with self.assertRaises(ValueError):
                    mem.replay(old_left)
                with self.assertRaises(ValueError):
                    mem.replay(old_final)
                self.assertIsNotNone(mem.replay(event["proof"])["term"])
                self.assertEqual(agenda._state()["nodes"]["R"]["proof"], right)
            finally:
                mem.close()

    def test_simulated_alternative_route_lifecycle(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._alternative_route_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_alternative_route_lifecycle(self):
        self._alternative_route_lifecycle()

    def test_alternative_deferred_and_explicit_retry(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                false = {"nodes": [{"op": "const", "name": "False"}], "root": 0}
                agenda = CaseResearch(ContextualDiscovery(mem, [], false))
                before = agenda._state()
                with patch("mathos.memory.case_research.ProofDiscovery.step_omega",
                           return_value={"status": "deferred"}):
                    event = agenda.step_alternative(max_alternative_steps=1)
                self.assertEqual(event["status"], "alternative_attempted")
                self.assertEqual(event["discovery_status"], "deferred")
                self.assertEqual(agenda._state(), before)
                self.assertEqual(agenda.step_alternative(max_alternative_steps=1)["reason"],
                                 "alternative_frontier_exhausted")
                self.assertEqual(agenda.retry_alternative("")["status"], "alternative_retried")
                event = agenda.step_alternative(max_alternative_steps=1)
                self.assertEqual(event["attempt"], 1)
                self.assertEqual(agenda._state(), before)
            finally:
                mem.close()

    def test_repair_transitive_quarantine_and_preserve_sibling(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            with tempfile.TemporaryDirectory() as directory:
                db = Path(directory)/"repair.sqlite"
                p, r, c, noise = (eq(n) for n in (11, 12, 13, 99))
                major = binary("or", binary("arrow", p, c), binary("arrow", r, c))
                mem = TheoremMemory(db)
                try:
                    agenda = CaseResearch(ContextualDiscovery(mem, [major], c))
                    for expected in ("split", "branch_unresolved", "branch_unresolved"):
                        self.assertEqual(agenda.step_refine()["status"], expected)
                    sources = []
                    for graph in (p, r, noise):
                        rid = mem.admit(graph, {"kind": "term",
                                                "term": primitive(graph, agenda.context.profile)},
                                        profile=agenda.context.profile)
                        sources.append(rid)
                        with mem.db:
                            mem.db.execute("INSERT INTO case_research_acquisition VALUES(?,?,?,?,?)",
                                           (agenda.project, agenda._obligation_key(graph),
                                            _json(graph), "checked", rid))
                    for side in ("L", "R"):
                        result = agenda.step_refine(dependency_policy="delete")
                        self.assertEqual((result["status"], result["path"]),
                                         ("branch_refined", side), result)
                    self.assertEqual(agenda.step_refine()["status"], "joined")
                    self.assertEqual(agenda.step_refine()["status"], "kernel_checked")
                    before = agenda._state()
                    mem.quarantine(sources[2], "unused acquisition")
                    dump = list(mem.db.iterdump())
                    self.assertEqual(agenda.repair_quarantine(max_dependency_visits=1)["status"],
                                     "deferred")
                    self.assertEqual(list(mem.db.iterdump()), dump)
                    result = agenda.repair_quarantine()
                    self.assertEqual(result["status"], "repaired", result)
                    self.assertEqual(result["reopened"], [])
                    self.assertFalse(result["final_cleared"])
                    self.assertEqual(agenda._state(), before)
                    self.assertEqual(agenda.refinement_snapshot()["acquisition_statuses"]
                                     [agenda._obligation_key(noise)], "deferred")
                    self.assertEqual(agenda.repair_quarantine()["status"], "unchanged")
                    mem.quarantine(sources[0], "left acquisition")
                    result = agenda.repair_quarantine()
                    self.assertEqual(result["status"], "repaired", result)
                    self.assertEqual(result["reopened"], ["", "L"])
                    self.assertTrue(result["final_cleared"])
                    self.assertEqual(agenda._state()["nodes"]["R"], before["nodes"]["R"])
                    self.assertEqual(agenda._state()["nodes"]["L"]["status"], "unresolved")
                    self.assertEqual(agenda._state()["nodes"][""]["status"], "split")
                    self.assertIsNone(agenda._state()["final"])
                    with self.assertRaises(ValueError):
                        mem.replay(before["final"])
                    self.assertIsNotNone(mem.replay(before["nodes"]["R"]["proof"])["term"])
                    saved = agenda._state()
                finally:
                    mem.close()
                mem = TheoremMemory(db)
                try:
                    agenda = CaseResearch(ContextualDiscovery(mem, [major], c))
                    self.assertEqual(agenda._state(), saved)
                    self.assertEqual(agenda.repair_quarantine()["status"], "unchanged")
                    self.assertEqual(set(agenda.refinement_snapshot()["branch_families"]), {"L"})
                    self.assertEqual(agenda.retry_obligation(agenda._obligation_key(p))["status"],
                                     "acquisition_retried")
                    self.assertEqual(agenda._state(), saved)
                finally:
                    mem.close()

    def test_repair_quarantined_major_discards_only_checkpoint_subtree(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b = eq(1), eq(2)
                agenda = CaseResearch(ContextualDiscovery(
                    mem, [binary("or", a, b)], binary("or", b, a)))
                for expected in ("split", "branch_checked", "branch_checked",
                                 "joined", "kernel_checked"):
                    self.assertEqual(agenda.step()["status"], expected)
                before = agenda._state()
                mem.quarantine(before["nodes"][""]["major_proof"], "withdraw major")
                result = agenda.repair_quarantine()
                self.assertEqual(result["status"], "repaired", result)
                self.assertEqual(result["discarded_paths"], ["L", "R"])
                self.assertEqual(agenda._state(), {"nodes": {"": {"status": "pending"}},
                                                   "final": None})
                for side in ("L", "R"):
                    self.assertIsNotNone(mem.replay(before["nodes"][side]["proof"])["term"])
            finally:
                mem.close()

    def test_repair_blocks_immutable_source_and_unexplained_replay_error(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b, c = (eq(n) for n in (1, 2, 3))
                bridge = rule(mem, TRUE, 3)
                agenda = CaseResearch(ContextualDiscovery(
                    mem, [binary("arrow", c, binary("or", a, b))],
                    binary("or", b, a)), records=[bridge])
                self.assertEqual(agenda.step()["status"], "split")
                dump = list(mem.db.iterdump())
                with patch.object(mem, "replay", side_effect=ValueError("unexplained failure")):
                    self.assertEqual(agenda.repair_quarantine()["status"], "deferred")
                self.assertEqual(list(mem.db.iterdump()), dump)
                mem.quarantine(bridge, "immutable source withdrawn")
                dump = list(mem.db.iterdump())
                self.assertEqual(agenda.repair_quarantine()["status"], "blocked")
                self.assertEqual(list(mem.db.iterdump()), dump)
            finally:
                mem.close()

if __name__=="__main__":
    unittest.main()
