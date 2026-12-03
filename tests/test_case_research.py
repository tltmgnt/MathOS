import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.case_research import (CaseResearch, aggregate_completion_families,
                                         proof_portfolio, withdrawal_cutsets,
                                         expand_proof_portfolio, expand_proof_portfolio_multistep)
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure, _json, _append
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError
from remetheon.proof_analysis.research_cost import observe_discovery_cost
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
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_kernel_restart_and_quarantine(self):
        self._lifecycle()

    def test_missing_branch_stays_unresolved(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._shared_refinement_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_shared_acquisition_restart_and_quarantine(self):
        self._shared_refinement_lifecycle()

    def test_acquisition_retry_preserves_case_checkpoint(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b, c = (eq(n) for n in (1, 2, 3))
                agenda = CaseResearch(ContextualDiscovery(mem, [binary("or", a, b)], c))
                for _ in range(3):
                    agenda.step_refine()
                before = agenda._state()
                with patch("remetheon.memory.case_research.ProofDiscovery.step_omega",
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self.assertEqual(self._dependency_comparison("all"), (6, 0))
            self.assertEqual(self._dependency_comparison("delete"), (2, 6))

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_minimized_branch_dependencies(self):
        self.assertEqual(self._dependency_comparison("delete"), (2, 6))

    def test_dependency_trial_limit_retains_checked_incumbent(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._repair_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_selective_repair_restart(self):
        self._repair_lifecycle()

    def test_repair_withdrawn_major_and_transient_failure(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._alternative_route_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_alternative_route_lifecycle(self):
        self._alternative_route_lifecycle()

    def test_alternative_deferred_and_explicit_retry(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                false = {"nodes": [{"op": "const", "name": "False"}], "root": 0}
                agenda = CaseResearch(ContextualDiscovery(mem, [], false))
                before = agenda._state()
                with patch("remetheon.memory.case_research.ProofDiscovery.step_omega",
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

    def test_withdrawal_cutsets_exhaustive(self):
        from itertools import combinations
        ids = [str(i)*64 for i in (1, 2, 3)]
        subsets = [list(s) for n in range(4) for s in combinations(ids, n)]
        nonempty = subsets[1:]
        for mask in range(1 << len(nonempty)):
            supports = [s for i, s in enumerate(nonempty) if mask & (1 << i)]
            result = withdrawal_cutsets(supports)
            hits = [set(w) for w in subsets
                    if all(set(w) & set(s) for s in supports)]
            expected = {frozenset(w) for w in hits
                        if not any(v < w for v in hits)}
            self.assertEqual({frozenset(w) for w in result["minimal_withdrawal_sets"]},
                             expected)
            self.assertEqual(result["minimum_withdrawal_count"], min(map(len, expected)))
        with self.assertRaises(ResourceLimitError):
            withdrawal_cutsets([ids], limits=Limits(max_work=1))

    def _portfolio_lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            c = eq(57)
            ctx = ContextualDiscovery(mem, [], c)
            direct = mem.admit(c, {"kind": "term", "term": primitive(c, ctx.profile)})
            t1 = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
            nodes = []
            p = _append(nodes, primitive(TRUE, ctx.profile))
            typ = _append(nodes, TRUE)
            root = len(nodes)
            nodes.append({"op": "ascribe", "left": p, "right": typ})
            t2 = mem.admit(TRUE, {"kind": "term", "term": {"nodes": nodes, "root": root}})
            bridge = rule(mem, TRUE, 57)
            left, right = (mem.compose(c, bridge, [t]) for t in (t1, t2))
            dump = list(mem.db.iterdump())
            report = proof_portfolio(ctx)
            self.assertEqual(list(mem.db.iterdump()), dump)
            self.assertEqual(set(report["supports"]), {direct, left, right})
            self.assertEqual(set(report["supports"][left]), {left, bridge, t1})
            self.assertEqual(set(report["supports"][right]), {right, bridge, t2})
            self.assertEqual(report["preferred_proof"], direct)
            self.assertEqual(report["minimum_withdrawal_count"], 2)
            self.assertIn(sorted([direct, bridge]), report["minimal_withdrawal_sets"])
            self.assertEqual(report["common_records"], [])
            with self.assertRaises(ResourceLimitError):
                proof_portfolio(ctx, max_candidates=2)
            agenda = CaseResearch(ctx)
            event = agenda.step_alternative(route_policy="resilient")
            self.assertEqual(event["status"], "branch_alternative_checked", event)
            self.assertEqual(event["discovery_status"], "portfolio_selected")
            self.assertEqual(event["proof"], direct)
            self.assertEqual(agenda.step()["proof"], direct)
            mem.quarantine(direct, "withdraw preferred route")
            report = proof_portfolio(ctx)
            self.assertEqual(report["minimum_withdrawal_count"], 1)
            self.assertEqual(report["common_records"], [bridge])
            self.assertEqual(report["excluded"][direct], "quarantined_dependency")
            self.assertEqual(agenda.repair_checkpoint()["status"], "checkpoint_repaired")
            event = agenda.step_alternative(route_policy="resilient")
            self.assertIn(event["proof"], (left, right))
            self.assertEqual(agenda.step()["proof"], event["proof"])
            mem.quarantine(bridge, "withdraw common transitive support")
            report = proof_portfolio(ctx)
            self.assertEqual(report["supports"], {})
            self.assertEqual(report["minimal_withdrawal_sets"], [[]])
            self.assertIsNone(report["preferred_proof"])
        finally:
            mem.close()

    def test_simulated_proof_portfolio_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._portfolio_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_proof_portfolio_lifecycle(self):
        self._portfolio_lifecycle()

    def _portfolio_expansion_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"portfolio_expansion.sqlite"
            c, a = eq(71), eq(72)
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], c)
                direct = mem.admit(c, {"kind": "term", "term": primitive(c, ctx.profile)})
                t = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
                p = mem.admit(a, {"kind": "term", "term": primitive(a, ctx.profile)})
                bridges = {rule(mem, TRUE, 71), rule(mem, a, 71)}
                false = {"nodes": [{"op": "const", "name": "False"}], "root": 0}
                unavailable = rule(mem, false, 71)
                self.assertEqual(proof_portfolio(ctx)["minimum_withdrawal_count"], 1)
                dump = list(mem.db.iterdump())
                self.assertEqual(expand_proof_portfolio(ctx, max_candidates=1)["status"],
                                 "deferred")
                self.assertEqual(list(mem.db.iterdump()), dump)
                event = expand_proof_portfolio(ctx)
                self.assertEqual(event["status"], "portfolio_expanded", event)
                self.assertEqual((event["minimum_withdrawal_before"],
                                  event["minimum_withdrawal_after"]), (1, 2))
                self.assertIn(event["source"], bridges)
                first = event["proof"]
                self.assertIn(event["argument"], (t, p))
                self.assertIn(event["source"], mem.replay(first)["record"]["dependencies"])
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], c)
                event = expand_proof_portfolio(ctx)
                self.assertEqual(event["status"], "portfolio_expanded", event)
                self.assertEqual((event["minimum_withdrawal_before"],
                                  event["minimum_withdrawal_after"]), (2, 3))
                second = event["proof"]
                self.assertNotEqual(first, second)
                self.assertIn(event["source"], bridges)
                self.assertNotEqual(event["source"], unavailable)
                report = proof_portfolio(ctx)
                self.assertEqual(set(report["supports"]), {direct, first, second})
                self.assertTrue(all(pair["overlap_count"] == 0 for pair in report["pairs"]))
                self.assertEqual(expand_proof_portfolio(ctx)["status"], "no_improving_route")
                mem.quarantine(direct, "withdraw initial independent proof")
                self.assertEqual(proof_portfolio(ctx)["minimum_withdrawal_count"], 2)
                self.assertEqual(list(mem.exact_candidates(false)), [])
                self.assertEqual(expand_proof_portfolio(ctx)["status"], "no_improving_route")
            finally:
                mem.close()

    def test_simulated_portfolio_expansion_restart(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._portfolio_expansion_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_portfolio_expansion_restart(self):
        self._portfolio_expansion_lifecycle()

    def _multistep_portfolio_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"multistep.sqlite"
            c, a, b = (eq(n) for n in (91, 92, 93))
            premise = binary("and", a, b)
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], c)
                direct = mem.admit(c, {"kind": "term", "term": primitive(c, ctx.profile)})
                source = rule(mem, premise, 91)
                self.assertEqual(expand_proof_portfolio(ctx)["status"], "no_improving_route")
                self.assertEqual(list(mem.exact_candidates(premise)), [])
                event = expand_proof_portfolio_multistep(ctx, max_discovery_steps=1)
                self.assertEqual(event["status"], "antecedent_step_limit", event)
                self.assertEqual(len(event["antecedent_search"]), 1)
                self.assertEqual(proof_portfolio(ctx)["minimum_withdrawal_count"], 1)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], c)
                event = expand_proof_portfolio_multistep(ctx, max_discovery_steps=16)
                self.assertEqual(event["status"], "portfolio_expanded", event)
                self.assertLessEqual(len(event["antecedent_search"]), 16)
                self.assertEqual(event["minimum_withdrawal_after"], 2)
                self.assertEqual(event["source"], source)
                proof = event["proof"]
                self.assertIn(event["acquired_antecedent"],
                              mem.replay(proof)["record"]["dependencies"])
                report = proof_portfolio(ctx)
                self.assertEqual(set(report["supports"]), {direct, proof})
                self.assertEqual(report["pairs"][0]["overlap_count"], 0)
                mem.quarantine(direct, "withdraw initial proof")
                self.assertEqual(proof_portfolio(ctx)["preferred_proof"], proof)
                self.assertEqual(expand_proof_portfolio_multistep(ctx)["status"],
                                 "no_promising_missing_antecedent")
            finally:
                mem.close()

    def test_simulated_multistep_portfolio_restart(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._multistep_portfolio_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_multistep_portfolio_restart(self):
        self._multistep_portfolio_lifecycle()

    def _allocation_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"allocation.sqlite"
            target, a, b, c, d = (eq(n) for n in (101, 102, 103, 104, 105))
            premises = (binary("and", a, b), binary("and", c, d))
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], target)
                direct = mem.admit(target, {"kind": "term", "term": primitive(target, ctx.profile)})
                sources = {rule(mem, p, 101) for p in premises}
                self.assertEqual(proof_portfolio(ctx)["minimum_withdrawal_count"], 1)
                event = expand_proof_portfolio_multistep(
                    ctx, allocation_policy="adaptive", max_discovery_steps=1)
                self.assertEqual(event["status"], "antecedent_step_limit", event)
                first = event["antecedent_search"][0]
                self.assertEqual(first["allocation_attempt"], 1)
                self.assertIn(first["source"], sources)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], target)
                event = expand_proof_portfolio_multistep(
                    ctx, allocation_policy="adaptive", max_discovery_steps=1)
                self.assertEqual(event["status"], "antecedent_step_limit", event)
                second = event["antecedent_search"][0]
                self.assertNotEqual(second["antecedent"], first["antecedent"])
                self.assertEqual(second["allocation_attempt"], 1)
                rows = mem.db.execute("SELECT attempts FROM portfolio_allocation "
                                      "WHERE target=?", (ctx.goal_id,)).fetchall()
                self.assertEqual(sorted(rows), [(1,), (1,)])
                event = expand_proof_portfolio_multistep(
                    ctx, allocation_policy="adaptive", max_discovery_steps=16)
                self.assertEqual(event["status"], "portfolio_expanded", event)
                self.assertEqual(event["minimum_withdrawal_after"], 2)
                self.assertLessEqual(len(event["antecedent_search"]), 16)
                mem.quarantine(direct, "withdraw initial route")
                self.assertEqual(proof_portfolio(ctx)["preferred_proof"], event["proof"])
            finally:
                mem.close()

    def test_simulated_adaptive_allocation_restart(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._allocation_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_adaptive_allocation_restart(self):
        self._allocation_lifecycle()

    def test_adaptive_allocation_rejects_unknown_policy(self):
        mem = TheoremMemory(":memory:")
        try:
            ctx = ContextualDiscovery(mem, [], eq(101))
            with self.assertRaises(ValueError):
                expand_proof_portfolio_multistep(ctx, allocation_policy="unknown")
        finally:
            mem.close()


    def test_repair_transitive_quarantine_and_preserve_sibling(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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

    def test_discovery_cost_observer_isolation(self):
        with observe_discovery_cost() as outer:
            Budget(Limits()).tick(3)
            with self.assertRaises(RuntimeError):
                with observe_discovery_cost() as inner:
                    Budget(Limits()).tick(7)
                    raise RuntimeError("test exceptional exit")
            Budget(Limits()).tick(2)
        Budget(Limits()).tick(11)
        self.assertEqual((outer.work, outer.checks), (5, 0))
        self.assertEqual((inner.work, inner.checks), (7, 0))

    def _cost_accounting_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"cost.sqlite"
            c, a, b, d, e = (eq(n) for n in (111, 112, 113, 114, 115))
            premises = (binary("and", a, b), binary("and", d, e))
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], c)
                direct = mem.admit(c, {"kind": "term", "term": primitive(c, ctx.profile)})
                for premise in premises:
                    rule(mem, premise, 111)
                # Exercise real replay and work accounting; control the amount
                # of search work so that the policy comparison is deterministic.
                def expensive(plan, **kwargs):
                    Budget(Limits()).tick(100)
                    mem.replay(direct)
                    mem.replay(direct)
                    return {"status": "expanded", "goal": plan.root}
                with patch("remetheon.memory.case_research.ProofDiscovery.step_omega",
                           autospec=True, side_effect=expensive):
                    event = expand_proof_portfolio_multistep(
                        ctx, allocation_policy="cost_sensitive", max_discovery_steps=1)
                self.assertEqual(event["status"], "antecedent_step_limit", event)
                first = event["antecedent_search"][0]
                self.assertEqual((first["discovery_work"], first["checker_dispatches"]), (100, 2))
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], c)
                def cheap(plan, **kwargs):
                    Budget(Limits()).tick(1)
                    mem.replay(direct)
                    return {"status": "expanded", "goal": plan.root}
                with patch("remetheon.memory.case_research.ProofDiscovery.step_omega",
                           autospec=True, side_effect=cheap):
                    event = expand_proof_portfolio_multistep(
                        ctx, allocation_policy="cost_sensitive", max_discovery_steps=2)
                self.assertEqual(event["status"], "antecedent_step_limit", event)
                second, third = event["antecedent_search"]
                self.assertNotEqual(first["antecedent"], second["antecedent"])
                self.assertEqual(second["antecedent"], third["antecedent"])
                self.assertEqual((third["cumulative_work"], third["cumulative_checks"]), (2, 2))
                rows = mem.db.execute("SELECT attempts,work,checks FROM portfolio_cost_allocation "
                                      "WHERE target=?", (ctx.goal_id,)).fetchall()
                self.assertEqual(sorted(rows), [(1, 100, 2), (2, 2, 2)])
                self.assertEqual(proof_portfolio(ctx)["minimum_withdrawal_count"], 1)
            finally:
                mem.close()

    def test_simulated_cost_sensitive_allocation(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._cost_accounting_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_cost_sensitive_accounting(self):
        self._cost_accounting_lifecycle()

if __name__=="__main__":
    unittest.main()
