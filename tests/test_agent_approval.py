import tempfile
from pathlib import Path
import unittest
from mathos.research.agent_approval import ApprovalGate
from mathos.research.agent_orchestration import AgentOrchestrator
from mathos.research.unified_research import UnifiedResearch
from mathos.research.domain_router import request

ROSTER=[{"id":"worker","role":"domain_worker","selectors":["riemann"]},
        {"id":"check","role":"domain_verifier","selectors":[]}]
ROLES={"operator":"operator","second":"operator","reviewer":"reviewer","auditor":"auditor"}


class AgentApprovalTests(unittest.TestCase):
    def test_gate_roles_and_one_use(self):
        q=UnifiedResearch(":memory:")
        try:
            task=q.enqueue(request("prime.count",{"n":10}))["id"]
            dispatcher=AgentOrchestrator(q,ROSTER)
            g=ApprovalGate(dispatcher,ROLES)
            self.assertEqual(g.request("reviewer",work_cap=1000,check_cap=1)["status"],"denied")
            rid=g.request("operator",work_cap=1000,check_cap=0)["request"]
            self.assertEqual(g.execute("operator",rid)["status"],"denied")
            self.assertEqual(g.decide("operator",rid,approve=True)["status"],"denied")
            self.assertEqual(g.decide("reviewer",rid,approve=True)["status"],"approved")
            self.assertEqual(g.execute("second",rid)["status"],"denied")
            self.assertEqual(g.execute("operator",rid)["event"]["event"]["status"],"staged")
            self.assertEqual(g.execute("operator",rid)["status"],"denied")
            self.assertEqual(q.domain_status(task)["status"],"staged")
            rejected=g.request("operator",work_cap=1000,check_cap=1)["request"]
            self.assertEqual(g.decide("reviewer",rejected,approve=False)["status"],"rejected")
            self.assertEqual(g.execute("operator",rejected)["status"],"denied")
            rid=g.request("operator",work_cap=1000,check_cap=1)["request"]
            g.decide("reviewer",rid,approve=True)
            self.assertEqual(g.execute("operator",rid)["event"]["event"]["status"],"verified")
            self.assertEqual(q.domain_status(task)["status"],"verified")
            report=g.audit("auditor")
            self.assertFalse(report["identity_authenticated"])
            self.assertEqual(len([e for e in report["events"] if e["action"]=="consumed"]),2)
            with self.assertRaises(ValueError):
                g.audit("operator")
        finally:
            q.close()

    def test_restart_stale_approval_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"queue.sqlite"
            q=UnifiedResearch(path)
            try:
                a=AgentOrchestrator(q,ROSTER)
                g=ApprovalGate(a,ROLES)
                rid=g.request("operator",work_cap=1000,check_cap=0)["request"]
                stale=g.request("operator",work_cap=1000,check_cap=0)["request"]
                g.decide("reviewer",rid,approve=True)
                g.decide("reviewer",stale,approve=True)
                anchor=g.audit("auditor")["anchor"]
            finally:
                q.close()
            q=UnifiedResearch(path)
            try:
                g=ApprovalGate(AgentOrchestrator(q,ROSTER),ROLES)
                self.assertTrue(g.audit("auditor",anchor=anchor)["external_anchor_checked"])
                self.assertEqual(g.execute("operator",rid)["status"],"executed")
                self.assertEqual(g.execute("operator",stale)["status"],"denied")
                latest=g.audit("auditor")["anchor"]
                q.db.execute("DELETE FROM agent_approval_audit WHERE project=? AND seq=?",
                             (g.project,latest["seq"]))
                with self.assertRaises(ValueError):
                    g.audit("auditor",anchor=latest)
                q.db.execute("UPDATE agent_approval_audit SET digest=? WHERE project=? AND seq=1",
                             ("f"*64,g.project))
                with self.assertRaises(ValueError):
                    g.audit("auditor")
            finally:
                q.close()


if __name__=="__main__":
    unittest.main()
