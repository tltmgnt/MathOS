import copy
import os
import unittest
from unittest.mock import patch

from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.portfolio_bound_certificates import (
    bind_certificate, compose_bound_certificates)
from mathos.memory.proof_discovery import primitive
from mathos.memory.theorem_memory import TheoremMemory, _append
from mathos.memory.universal_ir import obligation
from mathos.proof_analysis.tga_engine import ResourceLimitError
from scripts.contextual_strategy_benchmark import eq, rule, TRUE


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ReplayBoundCertificateTests(unittest.TestCase):
    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            goal = eq(57)
            ctx = ContextualDiscovery(mem, [], goal)
            direct = mem.admit(goal, {"kind": "term",
                                    "term": primitive(goal, ctx.profile)})
            truth = mem.admit(TRUE, {"kind": "term",
                                    "term": primitive(TRUE, ctx.profile)})
            bridge = rule(mem, TRUE, 57)
            other = mem.compose(goal, bridge, [truth])
            scenarios = {"baseline": ([], 1), "direct": ([direct], 3),
                         "bridge": ([bridge], 2)}
            a = bind_certificate(ctx, scenarios, 2, [direct])
            b = bind_certificate(ctx, scenarios, 2, [other])
            c = bind_certificate(ctx, scenarios, 2, [direct, other])
            self.assertEqual(a["model_id"], b["model_id"])
            combined = compose_bound_certificates(ctx, scenarios, 2, [a, b, c])
            self.assertEqual((combined["lower"], combined["upper"]), (6, 6))
            self.assertEqual(combined["selected_records"], [direct, other])
            self.assertTrue(combined["optimal_for_fixed_model"])
            self.assertEqual(combined["model_id"], compose_bound_certificates(
                ctx, dict(reversed(list(scenarios.items()))), 2, [c])["model_id"])
            with self.assertRaises(ValueError):
                compose_bound_certificates(ctx, scenarios, 1, [a])
            with self.assertRaises(ValueError):
                compose_bound_certificates(ctx, {**scenarios, "extra": ([], 1)}, 2, [a])
            forged = copy.deepcopy(a)
            forged["certificate"]["upper"] -= 1
            with self.assertRaises(ValueError):
                compose_bound_certificates(ctx, scenarios, 2, [forged])
            forged = copy.deepcopy(a)
            forged["manifest"]["capacity"] = 3
            with self.assertRaises(ValueError):
                compose_bound_certificates(ctx, scenarios, 2, [forged])
            with self.assertRaises(ResourceLimitError):
                compose_bound_certificates(ctx, scenarios, 2, [a, b], max_certificates=1)
            mem.quarantine(bridge, "withdraw transitive support")
            with self.assertRaises(ValueError):
                compose_bound_certificates(ctx, scenarios, 2, [a, b, c])
            fresh = bind_certificate(ctx, scenarios, 2, [direct])
            result = compose_bound_certificates(ctx, scenarios, 2, [fresh])
            self.assertNotEqual(fresh["model_id"], a["model_id"])
            self.assertEqual((result["lower"], result["upper"]), (3, 3))
        finally:
            mem.close()

    def test_simulated_replay_binding_and_quarantine(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_replay_binding_and_quarantine(self):
        self._lifecycle()

    def test_new_route_invalidates_old_identity(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                goal = eq(57)
                ctx = ContextualDiscovery(mem, [], goal)
                direct = mem.admit(goal, {"kind": "term",
                                        "term": primitive(goal, ctx.profile)})
                scenarios = {"base": ([], 1)}
                old = bind_certificate(ctx, scenarios, 1, [direct])
                nodes = []
                p = _append(nodes, primitive(goal, ctx.profile))
                typ = _append(nodes, goal)
                root = len(nodes)
                nodes.append({"op": "ascribe", "left": p, "right": typ})
                alternative = mem.admit(goal, {"kind": "term",
                                        "term": {"nodes": nodes, "root": root}})
                self.assertNotEqual(alternative, direct)
                with self.assertRaises(ValueError):
                    compose_bound_certificates(ctx, scenarios, 1, [old])
                new = bind_certificate(ctx, scenarios, 1, [alternative])
                self.assertNotEqual(old["model_id"], new["model_id"])
            finally:
                mem.close()
