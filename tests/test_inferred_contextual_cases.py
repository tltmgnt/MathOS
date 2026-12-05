"""Inferred majors are checked witnesses, not new global assumptions."""
import os
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_cases import case_term, prove_with_cases
from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation, render
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import eq, rule, TRUE
from scripts.contextual_strategy_evaluation import binary


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class InferredCaseTests(unittest.TestCase):
    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            a,b,c,d,e = (eq(n) for n in (1,2,3,4,5))
            disj = binary("or", a, b)
            target = binary("or", b, a)
            projection = ContextualDiscovery(mem, [binary("and", disj,c)], target)
            application = ContextualDiscovery(mem, [c,binary("arrow",c,disj)], target)
            for ctx in (projection, application):
                self.assertIsNone(case_term(ctx))
                self.assertEqual(prove_with_cases(ctx)["status"], "unresolved")
                candidate = case_term(ctx, inferred=True)
                self.assertIsNotNone(candidate)
                self.assertIn("«elim»",render(candidate))
                result = prove_with_cases(ctx,inferred=True)
                self.assertEqual(result["status"],"kernel_checked",result)
                self.assertEqual(mem.replay(result["proof"])["evidence"]["id"],ctx.goal_id)
            # Inferred disjunctions in separate recursive branch contexts.
            nested = ContextualDiscovery(mem, [disj, binary("arrow",a,binary("or",c,d)),
                                                binary("arrow",b,binary("or",c,d))],
                                         binary("or",d,c))
            self.assertIsNone(case_term(nested))
            candidate = case_term(nested,inferred=True)
            self.assertIsNotNone(candidate)
            self.assertGreaterEqual(render(candidate).count("«elim»"),3)
            result = prove_with_cases(nested,inferred=True)
            self.assertEqual(result["status"],"kernel_checked",result)
            # An explicit selected theorem record can ground the antecedent
            # of an inferred disjunction; replay must preserve its dependency.
            bridge = rule(mem,TRUE,5)
            ctx = ContextualDiscovery(mem,[binary("arrow",e,disj)],target)
            self.assertEqual(prove_with_cases(ctx, inferred=True)["status"],"unresolved")
            result = prove_with_cases(ctx,[bridge],inferred=True)
            self.assertEqual(result["status"],"kernel_checked",result)
            self.assertEqual(result["selected_records"],[bridge])
            for h in (a,b,c,d,e,disj,target):
                self.assertEqual(list(mem.exact_candidates(h)),[])
            mem.quarantine(bridge,"withdraw bridge")
            with self.assertRaises(ValueError):
                mem.replay(result["proof"])
        finally:
            mem.close()

    def test_simulated_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1","requires pinned Lean")
    def test_actual_kernel_lifecycle(self):
        self._lifecycle()

    def test_ungrounded_and_missing_branch(self):
        mem = TheoremMemory(":memory:")
        try:
            a,b,c = (eq(n) for n in (1,2,3))
            disj = binary("or",a,b)
            before = list(mem.db.iterdump())
            for hs,goal in [
                ([binary("arrow",c,disj)],binary("or",b,a)),
                ([binary("and",disj,c)],a),
                ([a],c),
            ]:
                ctx=ContextualDiscovery(mem,hs,goal)
                self.assertIsNone(case_term(ctx,inferred=True))
                self.assertEqual(prove_with_cases(ctx,inferred=True)["status"],"unresolved")
            self.assertEqual(list(mem.db.iterdump()),before)
        finally:
            mem.close()

    def test_resource_limit_and_opt_in(self):
        mem=TheoremMemory(":memory:")
        try:
            a,b,c=(eq(n) for n in (1,2,3))
            ctx=ContextualDiscovery(mem,[binary("and",binary("or",a,b),c)],binary("or",b,a))
            before=list(mem.db.iterdump())
            with self.assertRaises(ResourceLimitError):
                case_term(ctx,inferred=True,limits=Limits(max_work=1))
            self.assertEqual(prove_with_cases(ctx,inferred=True,limits=Limits(max_work=1))["status"],"deferred")
            with self.assertRaises(ValueError):
                prove_with_records(ctx,[],inferred_cases=True)
            self.assertEqual(list(mem.db.iterdump()),before)
        finally:
            mem.close()


if __name__=="__main__":
    unittest.main()
