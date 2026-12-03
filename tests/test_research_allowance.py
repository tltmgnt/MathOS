import os
import unittest
from unittest.mock import patch

from remetheon.memory import general_theorem
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.research_cost import (
    charge_check, charge_work, limit_discovery_cost, observe_discovery_cost,
)
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import TRUE, eq, rule


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ResearchAllowanceTests(unittest.TestCase):
    def test_nested_limits_and_observer_isolation(self):
        with limit_discovery_cost(check_cap=2, work_cap=5) as outer:
            with observe_discovery_cost() as observer:
                charge_work(2)
                charge_check()
                with limit_discovery_cost(check_cap=2, work_cap=1) as inner:
                    with observe_discovery_cost() as isolated:
                        charge_work(1)
                        charge_check()
                        with self.assertRaises(ResourceLimitError):
                            charge_check()
                        with self.assertRaises(ResourceLimitError):
                            charge_work(1)
                        self.assertEqual((isolated.checks, isolated.work), (1, 1))
                    self.assertEqual(inner.snapshot(), {
                        "check_cap": 2, "work_cap": 1, "checker_calls": 1,
                        "charged_work_units": 1, "denied_checker_calls": 1,
                        "denied_work_charges": 1})
                charge_work(2)
                self.assertEqual((observer.checks, observer.work), (1, 4))
            self.assertEqual(outer.snapshot(), {
                "check_cap": 2, "work_cap": 5, "checker_calls": 2,
                "charged_work_units": 5, "denied_checker_calls": 1,
                "denied_work_charges": 1})
        charge_check()
        charge_work(100)

    def test_zero_caps_validation_and_exception_restore(self):
        with self.assertRaises(ValueError):
            with limit_discovery_cost(check_cap=True, work_cap=1):
                pass
        with limit_discovery_cost(check_cap=1, work_cap=4) as outer:
            with self.assertRaises(ResourceLimitError):
                with limit_discovery_cost(check_cap=0, work_cap=0):
                    charge_check()
            charge_check()
            budget = Budget(Limits(max_work=10))
            budget.tick(4)
            with self.assertRaises(ResourceLimitError):
                budget.tick(1)
            self.assertEqual(budget.work, 4)
            self.assertEqual(outer.snapshot()["checker_calls"], 1)
            self.assertEqual(outer.snapshot()["denied_work_charges"], 1)

    def _admission_lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            target = eq(71)
            ctx = ContextualDiscovery(mem, [], target)
            seed = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
            source = rule(mem, TRUE, 71)
            baseline = list(mem.db.iterdump())
            with limit_discovery_cost(check_cap=2, work_cap=1000) as allowance:
                with self.assertRaises(ResourceLimitError):
                    mem.compose(target, source, [seed])
                self.assertEqual(allowance.snapshot()["checker_calls"], 2)
                self.assertEqual(allowance.snapshot()["denied_checker_calls"], 1)
            self.assertFalse(mem.db.in_transaction)
            self.assertEqual(list(mem.db.iterdump()), baseline)
            with limit_discovery_cost(check_cap=6, work_cap=1000) as allowance:
                proof = mem.compose(target, source, [seed])
                ctx._checked(proof, target)
                self.assertEqual(allowance.snapshot()["checker_calls"], 6)
                self.assertEqual(allowance.snapshot()["denied_checker_calls"], 0)
            with limit_discovery_cost(check_cap=0, work_cap=1000) as allowance:
                with self.assertRaises(ResourceLimitError):
                    mem.replay(proof)
                self.assertEqual(allowance.snapshot()["checker_calls"], 0)
                self.assertEqual(allowance.snapshot()["denied_checker_calls"], 1)
            ctx._checked(proof, target)
        finally:
            mem.close()

    def test_simulated_admission_rollback(self):
        with patch.object(general_theorem, "check", side_effect=simulated_check):
            self._admission_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_admission_rollback(self):
        self._admission_lifecycle()


if __name__ == "__main__":
    unittest.main()
