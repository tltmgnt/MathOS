import copy
import json
import os
import unittest
from fractions import Fraction

from remetheon.memory.theorem_memory import TheoremMemory, _digest
from mathos.research import continuous_invariants as c
from mathos.research import differential_relations as r
from mathos.research import lyapunov_synthesis as l
from mathos.research import nonlinear_stability as s
from mathos.research import polynomial_conservation as d
from mathos.research import unified_dynamics as u
from mathos.research.operator_algebra import _encode
from mathos.research.portable_dynamics import export_packet, verify_packet, reproduce


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


X=poly(((1,),1))
V=poly(((2,),1))
FIELD=c.vector_field(1,[poly(((1,),-1))])
ZERO=c.vector_field(1,[[]])
MAP=d.polynomial_map(1,[X])
BASE=l.certificate(FIELD,V,[],[{"weight":"2","polynomial":X}])
STRICT=s.certificate(FIELD,BASE,"2",1,[])
REL=r.problem(FIELD,V)
JOBS=[
    (u.job("discrete_invariant",MAP),d.candidate(MAP,X)),
    (u.job("continuous_invariant",ZERO),c.candidate(ZERO,X)),
    (u.job("differential_relation",REL),r.candidate(REL,poly(((0,),2),((1,),1)))),
    (u.job("lyapunov",l.problem(FIELD,max_weight=1)),BASE),
    (u.job("strict_stability",s.problem(FIELD,BASE,["2"])),STRICT),
]


def rehash(packet):
    packet["digest"]=_digest({k:v for k,v in packet.items() if k!="digest"})


class PortableDynamicsTests(unittest.TestCase):
    def test_exact_roundtrip_without_database(self):
        for j,native in JOBS:
            item=u.envelope(j,native)
            result=export_packet(None,j,item,work_cap=100000)
            self.assertEqual(result["status"],"exported",result)
            packet=json.loads(json.dumps(result["packet"]))
            self.assertEqual(packet,result["packet"])
            self.assertIsNone(packet["proof"])
            self.assertEqual(verify_packet(packet,work_cap=100000)["status"],
                             "exact_certificate_checked")
            self.assertEqual(reproduce(packet,work_cap=100000,check_cap=0)["status"],
                             "exact_reproduced")
            self.assertEqual(verify_packet(packet,work_cap=0)["status"],"deferred")
            bad=copy.deepcopy(packet)
            bad["certificate"]["job"]="invalid"
            self.assertEqual(verify_packet(bad,work_cap=100000)["status"],"rejected")
            rehash(bad)
            self.assertEqual(verify_packet(bad,work_cap=100000)["status"],"rejected")

    def test_rehashed_semantic_tamper(self):
        j,native=JOBS[-1]
        packet=export_packet(None,j,u.envelope(j,native),work_cap=100000)["packet"]
        bad=copy.deepcopy(packet)
        bad["certificate"]["native"]["rate"]="3"
        rehash(bad)
        self.assertEqual(reproduce(bad,work_cap=100000,check_cap=0)["status"],"rejected")
        bad=copy.deepcopy(packet)
        bad["proof"]={"root":"0"*64,"goal":"0"*64,"records":[]}
        rehash(bad)
        self.assertEqual(verify_packet(bad,work_cap=100000)["status"],"rejected")

    def test_no_checker_no_kernel_export(self):
        j,native=JOBS[2]
        memory=TheoremMemory(":memory:")
        try:
            result=export_packet(memory,j,u.envelope(j,native),kernel=True,
                                 work_cap=100000,check_cap=0)
            self.assertNotEqual(result["status"],"exported")
            self.assertNotIn("packet",result)
        finally:
            memory.close()


    def test_source_audit_deferral_survives_export(self):
        # Simulate the audit outcome after native proof dispatch; this
        # checks control flow only, not kernel correctness.
        from unittest.mock import patch
        from mathos.research import portable_dynamics as pd
        j,native=JOBS[2]
        row={"status":"deferred","reason":"resource_limit"}
        proof={"status":"kernel_checked","proof":"0"*64,"goal":"1"*64}
        memory=TheoremMemory(":memory:")
        try:
            with patch.object(pd.u,"prove",return_value=proof), \
                 patch.object(pd,"audit",return_value={"reports":[row]}), \
                 patch.object(pd,"export_records") as export:
                result=export_packet(memory,j,u.envelope(j,native),kernel=True,
                                     work_cap=100000,check_cap=10)
                self.assertEqual(result["status"],"deferred")
                self.assertEqual(result["audit"],row)
                self.assertNotIn("packet",result)
                export.assert_not_called()
        finally:
            memory.close()

    def test_receiving_audit_deferral_survives_reproduction(self):
        # Mock native proof and import receipts to isolate the final gate.
        from unittest.mock import patch
        from mathos.research import portable_dynamics as pd
        j,native=JOBS[2]
        root,goal="0"*64,"1"*64
        body={"graph":{},"profile":"fixture"}
        proof={"status":"kernel_checked","proof":root,"goal":goal}
        packet={"job":j,"certificate":u.envelope(j,native),
                "proof":{"root":root,"goal":goal,"records":[]}}
        row={"status":"deferred","reason":"resource_limit"}
        received={"id":root,"record":body,"evidence":{"status":"kernel_checked"}}
        with patch.object(pd,"_validate",return_value=({"status":"exact_certificate_checked"},body)), \
             patch.object(pd.u,"prove",return_value=proof), \
             patch.object(pd,"import_records",return_value=received), \
             patch.object(pd,"audit",return_value={"reports":[row]}):
            result=reproduce(packet,work_cap=100000,check_cap=10)
            self.assertEqual(result["status"],"deferred")
            self.assertEqual(result["audit"],row)
            self.assertNotIn("assurance",result)


    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_composed_kernel_export_and_separate_reproduction(self):
        root=os.environ["MATHOS_MATHLIB_ROOT"]
        source=TheoremMemory(":memory:",mathlib_root=root)
        try:
            j,native=JOBS[3]
            result=export_packet(source,j,u.envelope(j,native),kernel=True,
                                 work_cap=1000000,check_cap=100)
            self.assertEqual(result["status"],"exported",result)
            packet=result["packet"]
            self.assertGreater(len(packet["proof"]["records"]),1)
        finally:
            source.close()
        packet=json.loads(json.dumps(packet))
        self.assertEqual(verify_packet(packet,work_cap=1000000)["status"],
                         "exact_certificate_checked")
        result=reproduce(packet,work_cap=1000000,check_cap=100,mathlib_root=root)
        self.assertEqual(result["status"],"kernel_reproduced",result)
        self.assertEqual(result["root"],packet["proof"]["root"])
        self.assertNotEqual(reproduce(packet,work_cap=1000000,check_cap=0,
                                     mathlib_root=root)["status"],"kernel_reproduced")
        bad=copy.deepcopy(packet)
        bad["proof"]["records"].reverse()
        rehash(bad)
        self.assertEqual(verify_packet(bad,work_cap=1000000)["status"],"rejected")
        bad=copy.deepcopy(packet)
        bad["proof"]["records"].pop(0)
        rehash(bad)
        self.assertEqual(verify_packet(bad,work_cap=1000000)["status"],"rejected")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_unrelated_valid_proof_cannot_bind_certificate(self):
        root=os.environ["MATHOS_MATHLIB_ROOT"]
        source=TheoremMemory(":memory:",mathlib_root=root)
        try:
            j,native=JOBS[2]
            first=export_packet(source,j,u.envelope(j,native),kernel=True,
                                work_cap=1000000,check_cap=100)
            j,native=JOBS[3]
            second=export_packet(source,j,u.envelope(j,native),kernel=True,
                                 work_cap=1000000,check_cap=100)
            self.assertEqual(first["status"],"exported",first)
            self.assertEqual(second["status"],"exported",second)
            bad=copy.deepcopy(first["packet"])
            bad["proof"]=second["packet"]["proof"]
            rehash(bad)
            # Structural check is intentionally not a proof binding claim.
            self.assertEqual(verify_packet(bad,work_cap=1000000)["status"],
                             "exact_certificate_checked")
            self.assertEqual(reproduce(bad,work_cap=1000000,check_cap=100,
                                      mathlib_root=root)["status"],"rejected")
        finally:
            source.close()


if __name__=="__main__":
    unittest.main()
