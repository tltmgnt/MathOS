import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from mathos.research.continuous_research import ContinuousResearch
from mathos.research import authenticated_exchange as exchange

TRUE = {"nodes":[{"op":"const","name":"True"}],"root":0}
FALSE = {"nodes":[{"op":"const","name":"False"}],"root":0}
TERM = {"nodes":[{"op":"const","name":"True.intro"}],"root":0}
TRACK = "Navier-Stokes"
GAP = "weak_compactness"


class ContinuousTests(unittest.TestCase):
    def test_resume_fairness_and_no_fixed_round_ceiling(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"campaign.sqlite"
            m = TheoremMemory(path)
            try:
                c = ContinuousResearch(m)
                a = c.submit(TRACK,GAP,TRUE,profile=INIT_PROFILE)
                b = c.submit(TRACK,GAP,FALSE,profile=INIT_PROFILE)
                self.assertEqual(c.submit(TRACK,GAP,TRUE,profile=INIT_PROFILE),a)
                with patch.object(c,"_local",return_value=("retry",None)):
                    events = list(c.run(actions=3))
                self.assertEqual([(e["claim"],e["direction"]) for e in events],
                                 [(a,"prove"),(b,"prove"),(a,"refute")])
            finally:
                m.close()
            m = TheoremMemory(path)
            try:
                c = ContinuousResearch(m)
                with patch.object(c,"_local",return_value=("retry",None)):
                    events = list(c.run(actions=101))
                self.assertEqual((events[0]["claim"],events[0]["direction"]),(b,"refute"))
                self.assertEqual(len(list(c.history(a)))+len(list(c.history(b))),104)
                self.assertEqual(c.status(a)["status"],"open")
            finally:
                m.close()

    def test_live_proposals_interleaved_and_untrusted(self):
        m = TheoremMemory(":memory:")
        try:
            requests = []
            def proposer(request):
                requests.append(copy.deepcopy(request))
                return {"request_id":"wrong","recipe":{"kind":"strategy","strategy":"rfl"}}
            c = ContinuousResearch(m,proposer=proposer)
            cid = c.submit(TRACK,GAP,TRUE,profile=INIT_PROFILE)
            with patch.object(c,"_local",return_value=("retry",None)):
                events = list(c.run(actions=8))
            self.assertEqual([(e["method"],e["direction"]) for e in events[:4]],
                             [("local","prove"),("local","refute"),("external","prove"),("external","refute")])
            self.assertEqual([r["attempt"] for r in requests],[0,0,1,1])
            self.assertTrue(all(e["status"]=="rejected" for e in events if e["method"]=="external"))
            self.assertEqual(c.status(cid)["status"],"open")
            self.assertEqual(m.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
        finally:
            m.close()

    def test_blocked_dependencies_and_tamper(self):
        m = TheoremMemory(":memory:")
        try:
            c = ContinuousResearch(m)
            first = c.submit(TRACK,GAP,TRUE,profile=INIT_PROFILE)
            dep = c.status(first)["jobs"]["prove"]
            second = c.submit(TRACK,GAP,FALSE,profile=INIT_PROFILE,dependencies=[dep])
            self.assertEqual(c.status(second)["status"],"blocked")
            self.assertEqual(list(c.run(actions=0)),[])
            with self.assertRaises(ValueError):
                list(c.run(actions=-1))
            with m.db:
                m.db.execute("UPDATE continuous_claim SET body='{}' WHERE id=?",(first,))
            with self.assertRaises(ValueError):
                c.status(first)
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_signed_worker_and_stopping_on_exact_proof(self):
        central,worker = TheoremMemory(":memory:"),TheoremMemory(":memory:")
        try:
            c = ContinuousResearch(central)
            cid = c.submit(TRACK,GAP,TRUE,profile=INIT_PROFILE)
            job = c.status(cid)["jobs"]["prove"]
            worker.admit(TRUE,{"kind":"term","term":TERM},profile=INIT_PROFILE)
            key = bytes(range(32))
            request = exchange.issue(c.agenda,job,"worker",key,now=10)
            response = exchange.respond(worker,request,"worker",key,actions=1,now=11)
            self.assertIsNotNone(response)
            self.assertEqual(exchange.accept(c.agenda,request,response,"worker",key,now=12),"subgoal_checked")
            self.assertEqual(c.status(cid)["status"],"proved")
            self.assertEqual(list(c.run()),[{"status":"idle_or_blocked"}])
            with self.assertRaises(ValueError):
                exchange.accept(c.agenda,request,response,"worker",key,now=13)
            central.quarantine(c.status(cid)["root"],"test revocation")
            self.assertEqual(c.status(cid)["status"],"open")
        finally:
            central.close()
            worker.close()


if __name__ == "__main__":
    unittest.main()
