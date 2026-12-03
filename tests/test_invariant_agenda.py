import os
import tempfile
from pathlib import Path
from fractions import Fraction
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory,_digest
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map,verify
from mathos.research.invariant_transport import bridge
from mathos.research.invariant_agenda import InvariantAgenda


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


SOURCE=polynomial_map(1,[poly(((1,),-1))])
TARGET=polynomial_map(2,[poly(((1,0),-1)),poly(((0,1),1))])
SID,TID=_digest(SOURCE),_digest(TARGET)
EDGE={"source":SID,"target":TID,"bridge":bridge(2,1,[poly(((1,1),1))])}


class InvariantAgendaTests(unittest.TestCase):
    def test_restart_discovery_harvest_transfer_and_dedup(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                a=InvariantAgenda(m,[SOURCE,TARGET],[EDGE])
                before=a.snapshot()
                self.assertEqual(a.step(work_cap=0,check_cap=0)["status"],"deferred")
                self.assertEqual(a.snapshot(),before)
                # Interrupt immediately after the second source discovery,
                # before its harvest lane has consumed the new candidate.
                events=list(a.run(rounds=8,work_cap=100000,check_cap=0))
                self.assertEqual(events[-1]["status"],"candidate")
                before=a.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                a=InvariantAgenda(m,[SOURCE,TARGET],[EDGE])
                self.assertEqual(a.snapshot(),before)
                events=list(a.run(rounds=6,work_cap=100000,check_cap=0))
                self.assertIn("harvested",[e["status"] for e in events])
                self.assertIn("transferred",[e["status"] for e in events])
                transferred=[row for row in a.candidates(TID) if row["origin"]["kind"]=="transfer"]
                self.assertEqual(len(transferred),1)
                self.assertEqual(transferred[0]["candidate"]["polynomial"],poly(((2,2),1)))
                self.assertEqual(transferred[0]["historical_state"],"pending")
                self.assertEqual(verify(TARGET,transferred[0]["candidate"],work_cap=100000)["status"],
                                 "invariant_checked")
                list(a.run(rounds=35,work_cap=100000,check_cap=0))
                rows=list(a.candidates(TID))
                self.assertEqual(len({r["id"] for r in rows}),len(rows))
                self.assertTrue(all(r["historical_state"]=="pending" for r in rows))
            finally:
                m.close()

    def test_bad_bridge_and_rotation_of_deferred_proof_jobs(self):
        m=TheoremMemory(":memory:")
        try:
            edge={**EDGE,"bridge":bridge(2,1,[poly(((0,1),1))])}
            a=InvariantAgenda(m,[SOURCE,TARGET],[edge])
            events=list(a.run(rounds=21,work_cap=100000,check_cap=0))
            self.assertIn("transfer_skipped",[e["status"] for e in events])
            self.assertFalse(any(row["origin"]["kind"]=="transfer" for row in a.candidates(TID)))
            with patch("mathos.research.polynomial_conservation.prove",
                       return_value={"status":"deferred","reason":"fixture"}) as check:
                list(a.run(rounds=28,work_cap=100000,check_cap=1))
            self.assertGreater(check.call_count,1)
            self.assertTrue(all(row["historical_state"]=="pending" for row in a.candidates(TID)))
            self.assertGreaterEqual(sum(row["attempts"]>0 for row in a.candidates(TID)),2)
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_proof_and_quarantine(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            a=InvariantAgenda(m,[SOURCE],[])
            list(a.run(rounds=6,work_cap=100000,check_cap=10))
            row=next(iter(a.candidates(SID)))
            self.assertEqual(row["historical_state"],"proved",row)
            self.assertEqual(a.replay(SID,row["id"],work_cap=100000,check_cap=2)["status"],
                             "kernel_checked")
            m.quarantine(row["proof"],"withdrawn")
            self.assertNotEqual(a.replay(SID,row["id"],work_cap=100000,check_cap=2)["status"],
                                "kernel_checked")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
