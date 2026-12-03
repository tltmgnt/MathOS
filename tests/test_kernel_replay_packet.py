import copy
import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory, MATHLIB_PROFILE
from remetheon.memory import mathlib_adapter
from remetheon.memory.universal_ir import obligation
from mathos.research.kernel_replay_packet import export_packet,replay_packet,validate_packet,_seal

SHA="a"*40
TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}
TERM={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
ARROW={"nodes":[{"op":"const","name":"True"},{"op":"arrow","left":0,"right":0}],"root":1}
ID={"nodes":[{"op":"const","name":"True"},{"op":"var","binder":0},
             {"op":"lambda","binder":0,"domain":0,"body":1}],"root":2}


class KernelReplayPacketTests(unittest.TestCase):
    def _lifecycle(self,**kwargs):
        source=TheoremMemory(":memory:",**kwargs)
        receiver=TheoremMemory(":memory:",**kwargs)
        try:
            profile=MATHLIB_PROFILE if kwargs.get("mathlib_root") else "lean-init-4.14.0"
            a=source.admit(TRUE,{"kind":"term","term":TERM},profile=profile)
            f=source.admit(ARROW,{"kind":"term","term":ID},profile=profile)
            root=source.compose(TRUE,f,[a],profile=profile)
            self.assertEqual(export_packet(source,root,source_sha=SHA,work_cap=1000,check_cap=0)
                             ["status"],"deferred")
            result=export_packet(source,root,source_sha=SHA,work_cap=1000,check_cap=3)
            self.assertEqual(result["status"],"kernel_packet_exported",result)
            packet=json.loads(json.dumps(result["packet"]))
            self.assertEqual(len(packet["records"]),3)
            self.assertEqual(validate_packet(packet),packet)
            self.assertEqual(replay_packet(receiver,packet,work_cap=1000,check_cap=2)
                             ["status"],"deferred")
            fresh=replay_packet(receiver,packet,work_cap=1000,check_cap=3)
            self.assertEqual(fresh["status"],"kernel_packet_replayed",fresh)
            self.assertEqual(fresh["records_checked"],3)
            self.assertEqual(receiver.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
            for mutate in (
                lambda p:p["records"].reverse(),
                lambda p:p["records"][0]["audit"].update(transitive_axioms=["sorryAx"]),
                lambda p:p["records"].append(copy.deepcopy(p["records"][0])),
            ):
                forged=copy.deepcopy(packet)
                mutate(forged)
                forged=_seal({k:v for k,v in forged.items() if k!="id"})
                with self.assertRaises(ValueError):
                    validate_packet(forged)
            # A structurally valid, resealed source digest is not proof.
            forged=copy.deepcopy(packet)
            forged["records"][-1]["audit"]["source_sha256"]="0"*64
            forged=_seal({k:v for k,v in forged.items() if k!="id"})
            validate_packet(forged)
            self.assertEqual(replay_packet(receiver,forged,work_cap=1000,check_cap=3)
                             ["status"],"rejected")
            source.quarantine(a,"withdraw dependency")
            self.assertEqual(replay_packet(source,packet,work_cap=1000,check_cap=3)
                             ["status"],"rejected")
            self.assertNotEqual(export_packet(source,root,source_sha=SHA,work_cap=1000,check_cap=3)
                                ["status"],"kernel_packet_exported")
        finally:
            source.close()
            receiver.close()

    def test_simulated_closure(self):
        def simulated(g,**kw):
            return {**obligation(g),"status":"kernel_checked","source_sha256":"f"*64,
                    "lean_version":"Lean (version 4.14.0, x86_64-unknown-linux-gnu, commit abc, Release)",
                    "transitive_axioms":[]}
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_init_closure(self):
        self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_mathlib_closure(self):
        self._lifecycle(mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])


if __name__=="__main__":
    unittest.main()
