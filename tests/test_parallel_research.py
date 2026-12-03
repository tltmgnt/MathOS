import os
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from remetheon.memory.parallel_research import ResearchQueue, execute_task
from remetheon.memory.portable_theorems import export_records, import_records
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure, _digest
from remetheon.memory.universal_ir import obligation


def eq(n):
    return {"nodes":[{"op":"nat","value":n},{"op":"eq","left":0,"right":0}],"root":1}


TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}
TERM={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
ARROW={"nodes":[{"op":"const","name":"True"},{"op":"arrow","left":0,"right":0}],"root":1}
IDENTITY={"nodes":[{"op":"const","name":"True"},{"op":"var","binder":0},
                   {"op":"lambda","binder":0,"domain":0,"body":1}],"root":2}


def simulated(goal, **kwargs):
    return {**obligation(goal),"status":"kernel_checked"}


class ParallelTests(unittest.TestCase):
    def test_atomic_claims_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"queue.sqlite"
            now=[100.0]
            queue=ResearchQueue(path,clock=lambda:now[0])
            ids=[queue.submit(eq(i),method="tactic:reflexivity") for i in range(80)]
            self.assertEqual(queue.submit(eq(0),method="tactic:reflexivity"),ids[0])
            def claim(i):
                q=ResearchQueue(path,clock=lambda:now[0])
                try:
                    return q.claim(str(i),lease=10)
                finally:
                    q.close()
            with ThreadPoolExecutor(max_workers=8) as pool:
                tasks=list(pool.map(claim,range(80)))
            self.assertEqual({t["id"] for t in tasks},set(ids))
            self.assertIsNone(queue.claim("empty"))
            first=tasks[0]
            now[0]=111
            replacement=queue.claim("recover")
            # FIFO claims may not follow thread submission order.
            stale=next(t for t in tasks if t["id"]==replacement["id"])
            self.assertNotEqual(replacement["token"],stale["token"])
            with self.assertRaises(ValueError):
                queue.report(stale,status="unresolved")
            queue.renew(replacement,lease=20)
            queue.report(replacement,status="deferred")
            queue.retry(replacement["id"])
            queue.close()
            queue=ResearchQueue(path,clock=lambda:now[0])
            self.assertEqual(queue.status(replacement["id"])["attempts"],2)
            self.assertEqual(queue.claim("restart")["id"],replacement["id"])
            queue.close()

    def test_staged_result_requires_central_replay(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated):
            queue=ResearchQueue(":memory:")
            worker,central=TheoremMemory(":memory:"),TheoremMemory(":memory:")
            jid=queue.submit(eq(7),method="tactic:reflexivity")
            task=queue.claim("worker")
            self.assertEqual(execute_task(queue,task,worker),"candidate")
            self.assertEqual(queue.status(jid)["status"],"staged")
            self.assertEqual(list(central.exact_candidates(eq(7))),[])
            result=queue.accept_next(central)
            self.assertEqual(result["status"],"proved")
            self.assertEqual(queue.status(jid)["status"],"awaiting_replay")
            self.assertEqual(queue.status(jid,memory=central)["proof"],result["proof"])
            central.quarantine(result["proof"],"withdrawal")
            self.assertEqual(queue.status(jid,memory=central)["status"],"verification_deferred")
            queue.close()
            worker.close()
            central.close()

    def test_wrong_goal_and_forged_record_rejected(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated):
            q=ResearchQueue(":memory:")
            worker,central=TheoremMemory(":memory:"),TheoremMemory(":memory:")
            proof=worker.admit(eq(2),{"kind":"strategy","strategy":"reflexivity"})
            q.submit(eq(3))
            task=q.claim("wrong goal")
            q.report(task,status="candidate",root=proof,records=export_records(worker,proof))
            self.assertEqual(q.accept_next(central)["status"],"rejected")
            self.assertEqual(list(central.exact_candidates(eq(3))),[])
            q.submit(eq(4))
            task=q.claim("forged")
            records=list(export_records(worker,proof))
            records[0]["body"]["graph"]=eq(4)
            q.report(task,status="candidate",root=proof,records=records)
            self.assertEqual(q.accept_next(central)["status"],"rejected")
            q.close()
            worker.close()
            central.close()

    def test_dependency_stream_and_deferred_verifier(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated):
            worker,central=TheoremMemory(":memory:"),TheoremMemory(":memory:")
            a=worker.admit(TRUE,{"kind":"term","term":TERM})
            f=worker.admit(ARROW,{"kind":"term","term":IDENTITY})
            root=worker.compose(TRUE,f,[a])
            records=list(export_records(worker,root))
            self.assertEqual(records[-1]["id"],root)
            with self.assertRaises(ValueError):
                import_records(central,reversed(records),root,TRUE,"lean-init-4.14.0")
            q=ResearchQueue(":memory:")
            jid=q.submit(TRUE)
            task=q.claim("worker")
            q.report(task,status="candidate",root=root,records=records)
            with patch("remetheon.memory.general_theorem.check",return_value={"status":"deferred"}):
                self.assertEqual(q.accept_next(central)["status"],"verification_deferred")
            q.retry(jid)
            self.assertEqual(q.accept_next(central)["proof"],root)
            self.assertEqual(central.replay(root)["record"]["dependencies"],[f,a])
            worker.close()
            central.close()
            q.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_kernel_worker_and_central(self):
        q=ResearchQueue(":memory:")
        worker,central=TheoremMemory(":memory:"),TheoremMemory(":memory:")
        jid=q.submit(eq(123),method="tactic:reflexivity")
        task=q.claim("worker")
        self.assertEqual(execute_task(q,task,worker),"candidate")
        result=q.accept_next(central)
        self.assertEqual(result["status"],"proved",result)
        self.assertEqual(q.status(jid,memory=central)["proof"],result["proof"])
        # A correctly hashed false theorem recipe is still not evidence.
        bad={"nodes":[{"op":"const","name":"False"}],"root":0}
        body={"version":"theorem-memory/v1","profile":"lean-init-4.14.0",
              "graph":bad,"recipe":{"kind":"term","term":TERM},"dependencies":[]}
        forged=_digest(body)
        q.submit(bad)
        task=q.claim("forged")
        q.report(task,status="candidate",root=forged,records=[{"id":forged,"body":body}])
        self.assertEqual(q.accept_next(central)["status"],"rejected")
        self.assertEqual(list(central.exact_candidates(bad)),[])
        q.close()
        worker.close()
        central.close()


if __name__=="__main__":
    unittest.main()
