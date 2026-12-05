import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from mathos.research import distributed_cad as x
from mathos.research import persistent_real_cad as d
from mathos.research import recursive_real_cad as cad
from remetheon.memory.cad_research_memory import CADResearchMemory
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation


def t(k,c=1):
    return {"powers":list(k),"coefficient":str(c)}


def clone(v):
    return json.loads(json.dumps(v))


def rehash(v):
    v["id"]=x.digest(v["body"])
    return v


def simulated_check(goal,**kwargs):
    return {**obligation(goal),"status":"kernel_checked"}


class DistributedCADTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fs=[[t((0,2)),t((1,0),-1)]]
        self.phi=[[[0,"="]]]
        self.q=["exists","exists"]
        self.job=d.PersistentCAD(Path(tmp.name)/"cad.sqlite",self.fs,self.phi,self.q,3)
        self.addCleanup(self.job.close)

    def finish(self):
        while (task:=x.claim(self.job)) is not None:
            result=x.compute(clone(task))
            self.assertTrue(x.verify_result(task,result))
            self.assertEqual(x.submit(self.job,task,result)["status"],"checkpoint_committed")
        return self.job.certificate()

    def memory(self):
        mem=TheoremMemory(":memory:")
        self.addCleanup(mem.close)
        return mem,CADResearchMemory(mem)

    def test_portable_work_and_replay(self):
        c=self.finish()
        self.assertTrue(cad.verify(self.fs,self.phi,self.q,3,c))
        self.assertEqual(c,cad.decide(self.fs,self.phi,self.q,3))

    def test_forged_projection_and_dependencies(self):
        task=x.claim(self.job)
        result=x.compute(task)
        bad=clone(result)
        bad["body"]["result"]=[]
        rehash(bad)
        self.assertFalse(x.verify_result(task,bad))
        with self.assertRaises(ValueError):
            x.submit(self.job,task,bad)
        forged=clone(task)
        forged["body"]["dependencies"][0]["result"]=[]
        rehash(forged)
        with self.assertRaises(ValueError):
            x.submit(self.job,forged,x.compute(forged))
        self.assertEqual(x.submit(self.job,task,result)["status"],"checkpoint_committed")
        self.assertEqual(x.submit(self.job,task,result)["status"],"lease_lost")

    def test_expired_and_renewed_leases(self):
        task=x.claim(self.job)
        self.assertTrue(x.renew(self.job,task,7200))
        self.job.db.execute("UPDATE cad_tasks SET deadline=? WHERE key=?",
                            (time.time()-1,task["body"]["task"]["key"]))
        self.assertFalse(x.renew(self.job,task))
        fresh=x.claim(self.job)
        self.assertNotEqual(fresh["id"],task["id"])
        self.assertEqual(x.submit(self.job,task,x.compute(task))["status"],"lease_lost")
        self.assertEqual(x.submit(self.job,fresh,x.compute(fresh))["status"],"checkpoint_committed")

    def test_interval_checkpoints(self):
        projection=x.claim(self.job)
        x.submit(self.job,projection,x.compute(projection))
        task=x.claim(self.job)
        checkpoint=x.isolation_start(task)
        corrupt=clone(checkpoint)
        corrupt["body"]["pending"]=[]
        with self.assertRaises(ValueError):
            x.isolation_step(task,rehash(corrupt))
        steps=0
        while True:
            result=x.isolation_step(task,clone(checkpoint))
            if result["status"]=="complete":
                break
            checkpoint=result["checkpoint"]
            steps+=1
        self.assertGreater(steps,1)
        self.assertTrue(x.verify_result(task,result["evidence"]))
        self.assertEqual(result["evidence"],x.compute(task))
        self.assertEqual(x.submit(self.job,task,result["evidence"])["status"],"checkpoint_committed")
        self.assertTrue(self.finish()["truth"])

    def test_memory_admission_and_tampering(self):
        c=self.finish()
        mem,m=self.memory()
        rid=m.admit_completed(self.job)
        self.assertEqual(m.candidates(self.job._config),[rid])
        self.assertEqual(m.replay(rid)["assurance"],"domain_replayed_not_kernel")
        self.assertEqual(mem.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0],0)
        _,other=self.memory()
        packet=clone(m.export(rid))
        self.assertEqual(other.import_packet(packet),rid)
        bad=clone(c)
        bad["truth"]=False
        with self.assertRaises(ValueError):
            m.admit(self.job._config,bad)
        mem.db.execute("UPDATE cad_research_evidence SET body='{}' WHERE id=?",(rid,))
        with self.assertRaises(ValueError):
            m.replay(rid)

    def test_context_dependency_exchange_and_quarantine(self):
        # Storage-only regression: the existing theorem memory's kernel
        # integration tests exercise the actual pinned verifier.
        self.finish()
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
            mem,m=self.memory()
            true={"nodes":[{"op":"const","name":"True"}],"root":0}
            proof={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
            dep=mem.admit(true,{"kind":"term","term":proof})
            rid=m.admit_completed(self.job,[dep])
            packet=clone(m.export(rid))
            other_mem,other=self.memory()
            self.assertEqual(other.import_packet(packet),rid)
            self.assertEqual(other_mem.replay(dep)["evidence"]["status"],"kernel_checked")
            other_mem.quarantine(dep,"withdrawn context")
            with self.assertRaises(ValueError):
                other.replay(rid)
            self.assertEqual(other.candidates(self.job._config),[rid])
            missing=clone(packet)
            missing["body"]["context_bundles"]=[]
            with self.assertRaises(ValueError):
                other.import_packet(rehash(missing))


if __name__=="__main__":
    unittest.main()
