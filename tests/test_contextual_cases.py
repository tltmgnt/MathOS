import os
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_cases import case_term, prove_with_cases
from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation, render
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import eq, rule
from scripts.contextual_strategy_evaluation import binary
from scripts.contextual_strategy_source_evaluation import source_fixture


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ContextualCasesTests(unittest.TestCase):
    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            ctx, records = source_fixture(mem, "or_comm_forward")
            self.assertEqual(prove_with_records(ctx, records)["status"], "unresolved")
            result = prove_with_cases(ctx, records)
            self.assertEqual(result["status"], "kernel_checked", result)
            self.assertEqual(mem.replay(result["proof"])["evidence"]["id"], ctx.goal_id)
            self.assertEqual(list(mem.exact_candidates(ctx._conclusion)), [])
            a,b,c = (eq(n) for n in (1,2,3))
            source = binary("or", binary("or",a,b),c)
            target = binary("or",c,binary("or",b,a))
            nested = ContextualDiscovery(mem,[source],target)
            term = case_term(nested)
            self.assertIsNotNone(term)
            self.assertGreaterEqual(render(term).count("«elim»"),2)
            self.assertEqual(prove_with_cases(nested)["status"],"kernel_checked")
            arrow = ContextualDiscovery(mem,[],binary("arrow",source,target))
            self.assertEqual(prove_with_cases(arrow)["status"],"kernel_checked")
            left,right = rule(mem,a,9),rule(mem,b,9)
            conditional = ContextualDiscovery(mem,[binary("or",a,b)],eq(9))
            self.assertEqual(prove_with_cases(conditional,[left])["status"],"unresolved")
            proof = prove_with_cases(conditional,[left,right])
            self.assertEqual(proof["status"],"kernel_checked",proof)
            self.assertEqual(proof["selected_records"],[left,right])
            for h in (a,b,eq(9)):
                self.assertEqual(list(mem.exact_candidates(h)),[])
            mem.quarantine(left,"withdraw branch rule")
            with self.assertRaises(ValueError):
                mem.replay(proof["proof"])
        finally:
            mem.close()

    def test_simulated_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1","requires pinned Lean")
    def test_actual_kernel_lifecycle(self):
        self._lifecycle()

    def test_no_branch_leak_and_budget(self):
        mem = TheoremMemory(":memory:")
        try:
            a,b=eq(1),eq(2)
            ctx=ContextualDiscovery(mem,[binary("or",a,b)],a)
            before=list(mem.db.iterdump())
            self.assertIsNone(case_term(ctx))
            self.assertEqual(prove_with_cases(ctx)["status"],"unresolved")
            self.assertEqual(list(mem.db.iterdump()),before)
            reverse=ContextualDiscovery(mem,[binary("or",a,b)],binary("or",b,a))
            with self.assertRaises(ResourceLimitError):
                case_term(reverse,limits=Limits(max_work=1))
            self.assertEqual(prove_with_cases(reverse,limits=Limits(max_work=1))["status"],"deferred")
            self.assertEqual(list(mem.db.iterdump()),before)
        finally:
            mem.close()


if __name__=="__main__":
    unittest.main()
