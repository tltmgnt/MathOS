import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from remetheon.memory.universal_ir import obligation
from mathos.research.agent_orchestration import AgentOrchestrator, roster
from mathos.research.unified_research import UnifiedResearch, theorem_request
from mathos.research import domain_router as router


GOAL={"nodes":[{"op":"nat","value":123},{"op":"eq","left":0,"right":0}],"root":1}
DOMAIN_AGENTS=[
    {"id":"prime","role":"domain_worker","selectors":["riemann"]},
    {"id":"central-domain","role":"domain_verifier","selectors":[]},
]
MIXED_AGENTS=[
    DOMAIN_AGENTS[0],
    {"id":"lean","role":"theorem_worker","selectors":[INIT_PROFILE]},
    DOMAIN_AGENTS[1],
    {"id":"central-lean","role":"theorem_verifier","selectors":[]},
]


class AgentOrchestrationTests(unittest.TestCase):
    def test_roles_and_selectors(self):
        self.assertEqual(roster(DOMAIN_AGENTS),DOMAIN_AGENTS)
        for invalid in (
            [],
            DOMAIN_AGENTS+[DOMAIN_AGENTS[0]],
            [{"id":"worker","role":"domain_verifier","selectors":["riemann"]}],
            [{"id":"worker","role":"domain_worker","selectors":[INIT_PROFILE]}],
            [{"id":"worker","role":"custom","selectors":[]}],
            [{"id":"worker","role":"domain_worker","selectors":["riemann","riemann"]}],
        ):
            with self.assertRaises(ValueError):
                roster(invalid)

    def test_domain_restart_and_renewable_allowance(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"queue.sqlite"
            q=UnifiedResearch(path)
            try:
                task=q.enqueue(router.request("prime.count",{"n":10}))["id"]
                other=q.enqueue(router.request("elliptic.local",{"curve":{"a":0,"b":-2},"prime":5}))["id"]
                a=AgentOrchestrator(q,DOMAIN_AGENTS)
                before=a.snapshot()
                self.assertEqual(a.step(work_cap=0,check_cap=1)["status"],"deferred")
                self.assertEqual(a.snapshot(),before)
                event=a.step(work_cap=1000,check_cap=0)
                self.assertEqual(event["event"]["status"],"staged")
                self.assertEqual(event["event"]["id"],task)
                self.assertIsNone(q.domain_status(task)["evidence"])
                snapshot=a.snapshot()
            finally:
                q.close()
            q=UnifiedResearch(path)
            try:
                a=AgentOrchestrator(q,DOMAIN_AGENTS)
                self.assertEqual(a.snapshot(),snapshot)
                self.assertEqual(a.step(work_cap=1000,check_cap=0)["status"],"deferred")
                self.assertEqual(q.domain_status(task)["status"],"staged")
                events=list(a.run(rounds=2,work_cap=1000,check_cap=1))
                self.assertEqual(events[0]["status"],"idle")
                accepted=events[1]["event"]
                self.assertEqual(accepted["status"],"verified")
                self.assertEqual(q.replay_domain(accepted["evidence"])["observation"],4)
                self.assertEqual(q.domain_status(other)["status"],"queued")
                q.quarantine_domain(accepted["evidence"],"withdraw evidence")
                self.assertEqual(q.domain_status(task)["status"],"verification_deferred")
            finally:
                q.close()

    def test_interrupted_worker_and_stale_lease(self):
        now=[100]
        q=UnifiedResearch(":memory:",clock=lambda:now[0])
        try:
            rid=q.enqueue(router.request("prime.count",{"n":20}))["id"]
            old=q.claim_domain("interrupted",lease=1)
            a=AgentOrchestrator(q,DOMAIN_AGENTS)
            self.assertEqual(a.step(work_cap=1000,check_cap=0)["status"],"idle")
            self.assertEqual(a.step(work_cap=1000,check_cap=1)["status"],"idle")
            now[0]=102
            event=a.step(work_cap=1000,check_cap=0)
            self.assertEqual(event["event"]["id"],rid)
            self.assertEqual(event["event"]["status"],"staged")
            with self.assertRaises(ValueError):
                q.report_domain(old,router.compute(old["body"]))
            self.assertEqual(a.step(work_cap=1000,check_cap=1)["event"]["status"],"verified")
        finally:
            q.close()

    def test_distinct_scratch_and_verifier(self):
        q=UnifiedResearch(":memory:")
        with tempfile.TemporaryDirectory() as directory:
            a=TheoremMemory(Path(directory)/"memory.sqlite")
            b=TheoremMemory(Path(directory)/"memory.sqlite")
            try:
                with self.assertRaises(ValueError):
                    AgentOrchestrator(q,MIXED_AGENTS,scratch=a,verifier=a)
                with self.assertRaises(ValueError):
                    AgentOrchestrator(q,MIXED_AGENTS,scratch=a,verifier=b)
            finally:
                a.close()
                b.close()
                q.close()

    def _mixed(self):
        q=UnifiedResearch(":memory:")
        scratch,verifier=TheoremMemory(":memory:"),TheoremMemory(":memory:")
        try:
            domain=q.enqueue(router.request("prime.count",{"n":10}))["id"]
            theorem=q.enqueue(theorem_request(GOAL,method="tactic:reflexivity"))["id"]
            a=AgentOrchestrator(q,MIXED_AGENTS,scratch=scratch,verifier=verifier)
            first=list(a.run(rounds=2,work_cap=10000,check_cap=10))
            self.assertEqual([e["event"]["status"] for e in first],["staged","candidate"])
            self.assertIsNone(q.status(theorem)["proof"])
            self.assertIsNone(q.domain_status(domain)["evidence"])
            second=list(a.run(rounds=2,work_cap=10000,check_cap=10))
            self.assertEqual([e["event"]["status"] for e in second],["verified","proved"])
            self.assertEqual(q.status(theorem,memory=verifier)["status"],"proved")
            self.assertEqual(q.domain_status(domain)["status"],"verified")
            self.assertEqual(a.snapshot()["next_agent"],"prime")
        finally:
            q.close()
            scratch.close()
            verifier.close()

    def test_simulated_mixed_agents(self):
        with patch("remetheon.memory.general_theorem.check",
                   side_effect=lambda g,**kw:{**obligation(g),"status":"kernel_checked"}):
            self._mixed()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_mixed_agents(self):
        self._mixed()


if __name__=="__main__":
    unittest.main()
