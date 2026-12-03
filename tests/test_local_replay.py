"""Storage and execution boundary tests; real Lean replay is opt-in."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from mathos.research.local_replay import (
    BUDGET, make_request, validate_request, replay_local, run_bounded,
    main, _digest,
)


def graph(*nodes):
    return {"nodes":list(nodes), "root":len(nodes)-1}


TRUE=graph({"op":"const","name":"True"})
TERM=graph({"op":"const","name":"True.intro"})
ARROW=graph({"op":"const","name":"True"},{"op":"arrow","left":0,"right":0})
IDENTITY=graph({"op":"const","name":"True"},{"op":"var","binder":0},
               {"op":"lambda","binder":0,"domain":0,"body":1})


def simulated(goal, **kwargs):
    return {**obligation(goal),"status":"kernel_checked"}


class LocalReplayTests(unittest.TestCase):
    def test_transitive_replay_and_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
                "remetheon.memory.general_theorem.check",side_effect=simulated):
            db=Path(tmp)/"store.sqlite"
            mem=TheoremMemory(db)
            a=mem.admit(TRUE,{"kind":"term","term":TERM})
            f=mem.admit(ARROW,{"kind":"term","term":IDENTITY})
            b=mem.compose(TRUE,f,[a])
            mem.close()
            request=make_request(db,b)
            before=db.read_bytes()
            result=replay_local(request,db,lean="/trusted/test-only")
            body=result["body"]
            self.assertEqual(body["status"],"kernel_checked")
            self.assertEqual({r["record_id"] for r in body["checked_records"]},{a,f,b})
            self.assertEqual(_digest(body),result["receipt_id"])
            self.assertFalse(body["independent_review"])
            self.assertEqual(db.read_bytes(),before)
            altered=copy.deepcopy(request)
            altered["body"]["budget"]["wall_seconds"]+=1
            altered["request_id"]=_digest(altered["body"])
            with self.assertRaises(ValueError):
                validate_request(altered)
            # Root request cannot be retargeted to a different goal identity.
            altered=copy.deepcopy(request)
            altered["body"]["goal_id"]="0"*64
            altered["request_id"]=_digest(altered["body"])
            self.assertEqual(replay_local(altered,db,lean="/trusted/test-only")["body"]["status"],"request_mismatch")
            with patch.dict(BUDGET,{"max_records":1}):
                limited=make_request(db,b)
                self.assertEqual(replay_local(limited,db,lean="/trusted/test-only")["body"]["status"],"budget_exhausted")
            mem=TheoremMemory(db)
            mem.quarantine(a,"withdrawn")
            mem.close()
            failed=replay_local(request,db,lean="/trusted/test-only")["body"]
            self.assertEqual(failed["status"],"invalid_or_quarantined_record")
            self.assertFalse(failed["fresh_kernel_replay"])
            self.assertEqual(failed["checked_records"],[])

    def test_operator_approval_and_unavailable_backend(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
                "remetheon.memory.general_theorem.check",side_effect=simulated):
            db=Path(tmp)/"store.sqlite"
            mem=TheoremMemory(db)
            rid=mem.admit(TRUE,{"kind":"term","term":TERM})
            mem.close()
            request=make_request(db,rid)
            path=Path(tmp)/"request.json"
            path.write_text(json.dumps(request))
            with self.assertRaises(SystemExit):
                main(["run","--request",str(path),"--db",str(db)])
            self.assertEqual(replay_local(request,db)["body"]["status"],"unavailable")
            if os.name=="posix":
                self.assertEqual(run_bounded(path,db)["body"]["status"],"unavailable")

    def test_supervisor_timeout_fails_closed(self):
        if os.name != "posix":
            self.skipTest("POSIX supervisor only")
        with tempfile.TemporaryDirectory() as tmp, patch(
                "remetheon.memory.general_theorem.check",side_effect=simulated):
            db=Path(tmp)/"store.sqlite"
            mem=TheoremMemory(db)
            rid=mem.admit(TRUE,{"kind":"term","term":TERM})
            mem.close()
            path=Path(tmp)/"request.json"
            path.write_text(json.dumps(make_request(db,rid)))
            import subprocess
            with patch("mathos.research.local_replay.subprocess.Popen") as spawn, patch(
                    "mathos.research.local_replay.os.killpg") as kill:
                proc=spawn.return_value
                proc.pid=12345
                proc.wait.side_effect=[subprocess.TimeoutExpired("worker",120),-9]
                receipt=run_bounded(path,db)["body"]
                self.assertEqual(receipt["status"],"budget_exhausted")
                self.assertFalse(receipt["fresh_kernel_replay"])
                self.assertEqual(receipt["checked_records"],[])
                kill.assert_called_once()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1" and os.name=="posix",
                         "requires installed pinned Lean and POSIX")
    def test_real_kernel_supervised_replay(self):
        import shutil
        lean=shutil.which("lean")
        self.assertIsNotNone(lean)
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"store.sqlite"
            mem=TheoremMemory(db,lean=lean,timeout=20)
            rid=mem.admit(TRUE,{"kind":"term","term":TERM})
            mem.close()
            path=Path(tmp)/"request.json"
            path.write_text(json.dumps(make_request(db,rid)))
            before=db.read_bytes()
            result=run_bounded(path,db,lean=lean)["body"]
            self.assertEqual(result["status"],"kernel_checked")
            self.assertTrue(result["fresh_kernel_replay"])
            self.assertEqual(result["checked_records"][0]["record_id"],rid)
            self.assertEqual(db.read_bytes(),before)
