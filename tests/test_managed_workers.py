"""Separate stores and real central replay; no claim of distinct physical hosts."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from mathos.research.research_acceleration import GapAgenda, worker_packet
from mathos.research import managed_workers as m
from mathos.research import authenticated_exchange as legacy

TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}
TERM={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
K1=bytes(range(32))
K2=bytes(range(1,33))
K3=bytes(range(2,34))


class ManagedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"central.sqlite"
        self.central=TheoremMemory(self.path,timeout=20)
        self.worker=TheoremMemory(Path(self.tmp.name)/"worker.sqlite",timeout=20)
        self.agenda=GapAgenda(self.central)
        self.job=self.agenda.submit("Navier-Stokes","weak_compactness",TRUE)
        self.reg=m.ManagedWorkers(self.agenda)

    def tearDown(self):
        self.central.close()
        self.worker.close()
        self.tmp.cleanup()

    def test_identity_rotation_expiry_and_persistence(self):
        self.assertEqual(self.reg.register("alpha",K1),1)
        self.reg.register("beta",K2)
        with self.assertRaises(ValueError):
            self.reg.register("gamma",K1)
        req=self.reg.issue(self.job,"alpha",K1,actions=2,lifetime=10,now=100)
        with self.assertRaises(ValueError):
            self.reg.issue(self.job,"alpha",K1,actions=1,now=101)
        with self.assertRaises(ValueError):
            m.respond(self.worker,req,"beta",K2,now=101)
        changed=copy.deepcopy(req)
        changed["body"]["actions"]=16
        with self.assertRaises(ValueError):
            m.respond(self.worker,changed,"alpha",K1,now=101)
        with self.assertRaises(ValueError):
            m.respond(self.worker,req,"alpha",K1,now=110)
        with self.assertRaises(ValueError):
            self.reg.issue(self.job,"beta",K2,actions=17,now=101)
        with self.assertRaises(ValueError):
            self.reg.rotate("alpha",K2)
        self.assertEqual(self.reg.rotate("alpha",K3),2)
        with self.assertRaises(ValueError):
            self.reg.issue(self.job,"alpha",K1,actions=1,now=102)
        with self.assertRaises(ValueError):
            self.reg.register("gamma",K1)
        self.central.close()
        self.central=TheoremMemory(self.path,timeout=20)
        self.agenda=GapAgenda(self.central)
        self.reg=m.ManagedWorkers(self.agenda)
        new=self.reg.issue(self.job,"alpha",K3,actions=1,lifetime=10,now=103)
        self.assertEqual(new["body"]["epoch"],2)
        self.assertEqual(self.central.db.execute(
            "SELECT state FROM managed_worker_lease WHERE nonce=?",
            (req["body"]["exchange"]["body"]["nonce"],)).fetchone()[0],"revoked")
        self.reg.revoke("alpha")
        with self.assertRaises(ValueError):
            self.reg.issue(self.job,"alpha",K3,actions=1,now=104)
        self.assertEqual(self.central.db.execute(
            "SELECT state FROM managed_worker_lease WHERE nonce=?",
            (new["body"]["exchange"]["body"]["nonce"],)).fetchone()[0],"revoked")
        expired=self.reg.issue(self.job,"beta",K2,actions=1,lifetime=1,now=120)
        self.reg.issue(self.job,"beta",K2,actions=1,now=121)
        self.assertEqual(self.central.db.execute(
            "SELECT state FROM managed_worker_lease WHERE nonce=?",
            (expired["body"]["exchange"]["body"]["nonce"],)).fetchone()[0],"expired")

    def test_signed_budget_and_fail_closed_consumption(self):
        self.reg.register("alpha",K1)
        with patch("remetheon.memory.general_theorem.check",side_effect=lambda g,**kw:
                   {**obligation(g),"status":"kernel_checked"}):
            rid=self.worker.admit(TRUE,{"kind":"term","term":TERM})
            req=self.reg.issue(self.job,"alpha",K1,actions=3,now=10)
            packet=worker_packet(self.worker,req["body"]["exchange"]["body"]["request"],rid)
            with patch("mathos.research.authenticated_exchange.solve_request",return_value=packet) as solve:
                reply=m.respond(self.worker,req,"alpha",K1,now=11)
                self.assertEqual(solve.call_args.kwargs["actions"],3)
            bad=copy.deepcopy(reply)
            bad["body"]["request_digest"]="0"*64
            with self.assertRaises(ValueError):
                self.reg.accept(req,bad,"alpha",K1,now=12)
            # Authentication succeeded but central verification fails; lease is spent.
            with patch.object(self.agenda,"accept",side_effect=ValueError("test rejection")):
                with self.assertRaises(ValueError):
                    self.reg.accept(req,reply,"alpha",K1,now=12)
            with self.assertRaises(ValueError):
                self.reg.accept(req,reply,"alpha",K1,now=13)
            self.assertEqual(self.agenda.status(self.job),"open")

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_real_kernel_managed_exchange(self):
        self.reg.register("alpha",K1)
        self.reg.register("beta",K2)
        self.worker.admit(TRUE,{"kind":"term","term":TERM})
        req=self.reg.issue(self.job,"alpha",K1,actions=1,now=10)
        reply=m.respond(self.worker,req,"alpha",K1,now=11)
        self.assertIsNotNone(reply)
        with self.assertRaises(ValueError):
            self.reg.accept(req,reply,"beta",K2,now=12)
        self.assertEqual(self.reg.accept(req,reply,"alpha",K1,now=12),"subgoal_checked")
        self.assertEqual(self.agenda.status(self.job),"subgoal_checked")
        with self.assertRaises(ValueError):
            self.reg.accept(req,reply,"alpha",K1,now=13)
        root=self.central.db.execute("SELECT proof FROM acceleration_gap WHERE id=?",
                                     (self.job,)).fetchone()[0]
        self.central.quarantine(root,"test withdrawal")
        self.assertEqual(self.agenda.status(self.job),"stale")


if __name__=="__main__":
    unittest.main()
