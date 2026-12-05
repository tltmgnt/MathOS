import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

from mathos.research import authenticated_exchange as auth
from mathos.research import external_linear_certificates as linear
from mathos.research.distributed_linear_discovery import LinearDiscovery, respond, RESPONSE

KEYS={"a":b"a"*32,"b":b"b"*32}
SAT=linear.problem(1,[{"a":["1"],"b":"1/2"},{"a":["-1"],"b":"-1/2"}])
UNSAT=linear.problem(1,[{"a":["1"],"b":"0"},{"a":["-1"],"b":"-1"}])


def sat_producer(system,*,timeout_ms):
    return {"status":"candidate","certificate":linear.certificate(system,"sat",["1/2"])}


def unsat_producer(system,*,timeout_ms):
    return {"status":"candidate","certificate":linear.certificate(system,"unsat",["1","1"])}


class DistributedLinearDiscoveryTests(unittest.TestCase):
    def test_restart_expiry_fencing_and_verification(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"central.sqlite"
            q=LinearDiscovery(path,KEYS)
            try:
                a=q.submit(SAT)
                self.assertEqual(q.submit(SAT),a)
                b=q.submit(UNSAT)
                old=q.issue("a",now=100,lifetime=10,timeout_ms=500)
                second=q.issue("b",now=100,lifetime=20,timeout_ms=500)
                self.assertEqual(old["body"]["job"],a)
                self.assertEqual(second["body"]["job"],b)
                with self.assertRaises(ValueError):
                    q.issue("a",now=101)
                late=respond(old,"a",KEYS["a"],now=105,producer=sat_producer)
                reply=respond(second,"b",KEYS["b"],now=105,producer=unsat_producer)
                q.close()
                q=LinearDiscovery(path,KEYS)
                new=q.issue("a",now=111,lifetime=20,timeout_ms=500)
                self.assertEqual(new["body"]["job"],a)
                self.assertNotEqual(old["body"]["nonce"],new["body"]["nonce"])
                with self.assertRaises(ValueError):
                    q.stage(old,late,"a",now=111)
                with self.assertRaises(ValueError):
                    q.stage(new,late,"a",now=111)
                q.stage(second,reply,"b",now=111)
                self.assertEqual(q.status(b)["historical_state"],"staged")
                with self.assertRaises(ValueError):
                    q.stage(second,reply,"b",now=111)
                good=respond(new,"a",KEYS["a"],now=112,producer=sat_producer)
                q.stage(new,good,"a",now=112)
                self.assertEqual(q.accept(work_cap=0)["status"],"verification_deferred")
                self.assertEqual(q.status(a)["historical_state"],"staged")
                for rid,decision in ((a,"sat"),(b,"unsat")):
                    result=q.accept(work_cap=10000)
                    self.assertEqual(result["id"],rid)
                    self.assertEqual(result["status"],"verified")
                    self.assertEqual(q.replay(rid,work_cap=10000)["decision"],decision)
                self.assertEqual(q.status(a)["attempts"],2)
                self.assertIsNone(q.accept(work_cap=10000))
                q.withdraw(a)
                with self.assertRaises(ValueError):
                    q.replay(a,work_cap=10000)
                q.retry(a)
                req=q.issue("a",now=113)
                q.stage(req,respond(req,"a",KEYS["a"],now=113,producer=sat_producer),"a",now=113)
                self.assertEqual(q.accept(work_cap=10000)["status"],"rejected")
            finally:
                q.close()

    def test_forged_and_unresolved_candidates(self):
        q=LinearDiscovery(":memory:",KEYS)
        try:
            rid=q.submit(UNSAT)
            req=q.issue("a",now=100)
            reply=respond(req,"a",KEYS["a"],now=100,producer=unsat_producer)
            changed=copy.deepcopy(reply)
            changed["body"]["candidate"]["values"]=["0","0"]
            with self.assertRaises(ValueError):
                q.stage(req,changed,"a",now=100)
            # Even an authenticated worker may supply an invalid certificate.
            forged=auth._seal(KEYS["a"],RESPONSE,changed["body"])
            q.stage(req,forged,"a",now=100)
            self.assertEqual(q.accept(work_cap=10000)["status"],"rejected")
            q.retry(rid)
            req=q.issue("b",now=101)
            reply=respond(req,"b",KEYS["b"],now=101,
                          producer=lambda *a,**kw:{"status":"unresolved"})
            self.assertEqual(q.stage(req,reply,"b",now=101)["status"],"deferred")
            self.assertIsNone(q.accept(work_cap=10000))
        finally:
            q.close()

    def test_changed_key_and_wrong_worker(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"central.sqlite"
            q=LinearDiscovery(path,KEYS)
            rid=q.submit(SAT)
            req=q.issue("a",now=100,lifetime=5,timeout_ms=500)
            reply=respond(req,"a",KEYS["a"],now=100,producer=sat_producer)
            with self.assertRaises(ValueError):
                respond(req,"b",KEYS["b"],now=100,producer=sat_producer)
            q.close()
            q=LinearDiscovery(path,{"a":b"c"*32,"b":KEYS["b"]})
            try:
                with self.assertRaises(ValueError):
                    q.stage(req,reply,"a",now=101)
                new=q.issue("b",now=106)
                self.assertEqual(new["body"]["job"],rid)
            finally:
                q.close()

    @unittest.skipUnless(importlib.util.find_spec("z3"),"optional Z3")
    def test_actual_external_producer(self):
        q=LinearDiscovery(":memory:",KEYS)
        try:
            for p,d in ((SAT,"sat"),(UNSAT,"unsat")):
                rid=q.submit(p)
                req=q.issue("a")
                reply=respond(req,"a",KEYS["a"])
                self.assertEqual(q.stage(req,reply,"a")["status"],"staged")
                self.assertEqual(q.accept(work_cap=10000)["status"],"verified")
                self.assertEqual(q.replay(rid,work_cap=10000)["decision"],d)
        finally:
            q.close()


if __name__=="__main__":
    unittest.main()
