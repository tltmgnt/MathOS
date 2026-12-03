"""Actual Linux subprocess supervision and optional pinned Lean exchange."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from mathos.research import worker_supervisor as s
from mathos.research import authenticated_exchange as exchange
from mathos.research.research_acceleration import GapAgenda
from remetheon.memory.theorem_memory import TheoremMemory

TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}
TERM={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
KEY=bytes(range(32))


@unittest.skipUnless(s._linux(),"Linux process supervision only")
class SupervisorTests(unittest.TestCase):
    def test_real_deadline_and_process_group_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            marker=Path(directory)/"escaped"
            child="import time,pathlib;time.sleep(1.5);pathlib.Path("+repr(str(marker))+").write_text('bad')"
            parent="import subprocess,sys,time;subprocess.Popen([sys.executable,'-c',"+repr(child)+"]);time.sleep(5)"
            start=time.monotonic()
            status=s._supervise([sys.executable,"-c",parent],s._worker_env(KEY),seconds=0.4)
            self.assertEqual(status,"deadline_exceeded")
            self.assertLess(time.monotonic()-start,3)
            time.sleep(1.7)
            self.assertFalse(marker.exists())
        with tempfile.TemporaryDirectory() as directory:
            marker=Path(directory)/"after-exit"
            child="import time,pathlib;time.sleep(1.5);pathlib.Path("+repr(str(marker))+").write_text('bad')"
            parent="import subprocess,sys;subprocess.Popen([sys.executable,'-c',"+repr(child)+"])"
            self.assertEqual(s._supervise([sys.executable,"-c",parent],s._worker_env(KEY),seconds=2),"exited")
            time.sleep(1.7)
            self.assertFalse(marker.exists())
        self.assertEqual(s._supervise([sys.executable,"-c","raise SystemExit(7)"],s._worker_env(KEY),seconds=2),
                         "worker_failed")

    def test_real_rlimits_and_environment(self):
        code=("from mathos.research.worker_supervisor import _apply_limits,POLICY;"
              "import resource;_apply_limits();"
              "assert resource.getrlimit(resource.RLIMIT_CORE)==(0,0);"
              "assert resource.getrlimit(resource.RLIMIT_CPU)[1]<=POLICY['cpu_seconds_per_process'];"
              "assert resource.getrlimit(resource.RLIMIT_AS)[1]<=POLICY['address_space_bytes_per_process'];"
              "assert resource.getrlimit(resource.RLIMIT_FSIZE)[1]<=POLICY['file_bytes_per_process'];"
              "assert resource.getrlimit(resource.RLIMIT_NOFILE)[1]<=POLICY['open_files_per_process']")
        with patch.dict(os.environ,{"MATHOS_PROVER_API_KEY":"never-forward","SECRET":"never-forward"}):
            env=s._worker_env(KEY)
            self.assertNotIn("MATHOS_PROVER_API_KEY",env)
            self.assertNotIn("SECRET",env)
            self.assertEqual(s._supervise([sys.executable,"-c",code],env,seconds=5),"exited")

    def test_approval_budget_no_overwrite_and_sanitized_receipt(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{"MATHOS_WORKER_KEY":KEY.hex()}):
            db=Path(directory)/"worker.sqlite"
            m=TheoremMemory(db)
            m.close()
            req=Path(directory)/"request.json"
            out=Path(directory)/"response.json"
            args=argparse.Namespace(mode="legacy",worker="worker-a",actions=1,db=str(db),
                request=str(req),output=str(out),lean=None,mathlib_root=None,
                approve_local_execution=False)
            with self.assertRaises(ValueError):
                s.run(args)
            args.approve_local_execution=True
            args.actions=17
            with self.assertRaises(ValueError):
                s.run(args)
            args.actions=1
            out.write_bytes(b"keep")
            receipt=s.run(args)
            self.assertEqual(receipt["status"],"output_conflict")
            self.assertEqual(out.read_bytes(),b"keep")
            encoded=json.dumps(receipt)
            for secret in (str(db),str(req),str(out),KEY.hex(),"worker-a"):
                self.assertNotIn(secret,encoded)
            self.assertFalse(receipt["central_proof_admitted"])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_real_supervised_worker_and_central_replay(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{"MATHOS_WORKER_KEY":KEY.hex()}):
            central=TheoremMemory(Path(directory)/"central.sqlite",timeout=20)
            worker_path=Path(directory)/"worker.sqlite"
            worker=TheoremMemory(worker_path,timeout=20)
            try:
                worker.admit(TRUE,{"kind":"term","term":TERM})
                agenda=GapAgenda(central)
                job=agenda.submit("Navier-Stokes","weak_compactness",TRUE)
                request=exchange.issue(agenda,job,"worker-a",KEY,lifetime=600)
                req=Path(directory)/"request.json"
                req.write_text(json.dumps(request))
                out=Path(directory)/"response.json"
                args=argparse.Namespace(mode="legacy",worker="worker-a",actions=1,db=str(worker_path),
                    request=str(req),output=str(out),lean=None,mathlib_root=None,approve_local_execution=True)
                worker.close()
                worker=None
                before=central.db.execute("SELECT proof FROM acceleration_gap WHERE id=?",(job,)).fetchone()
                receipt=s.run(args)
                self.assertEqual(receipt["status"],"response_written")
                self.assertFalse(receipt["central_proof_admitted"])
                self.assertEqual(central.db.execute("SELECT proof FROM acceleration_gap WHERE id=?",(job,)).fetchone(),before)
                self.assertEqual(out.stat().st_mode & 0o777,0o600)
                self.assertEqual(exchange.accept(agenda,request,json.loads(out.read_text()),"worker-a",KEY),"subgoal_checked")
            finally:
                if worker is not None:worker.close()
                central.close()


if __name__=="__main__":
    unittest.main()
