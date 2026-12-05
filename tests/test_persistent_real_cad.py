import json
import tempfile
import unittest
from pathlib import Path

from mathos.research import persistent_real_cad as d
from mathos.research import recursive_real_cad as cad
from mathos.research import parameter_real_qe as qe


def t(k,c=1):
    return {"powers":list(k),"coefficient":str(c)}


def finish(job):
    while job.step()["status"]=="checkpoint_committed":
        pass
    return job.certificate()


class PersistentCADTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"cad.sqlite"
        self.fs=[[t((0,1)),t((1,0),-1)]]
        self.phi=[[[0,"="]]]
        self.q=["forall","exists"]

    def open(self,**kwargs):
        job=d.PersistentCAD(self.path,self.fs,self.phi,self.q,3,**kwargs)
        self.addCleanup(job.close)
        return job

    def test_reopen_and_replay(self):
        job=self.open()
        with self.assertRaises(ValueError):
            job.certificate()
        self.assertEqual(job.step()["status"],"checkpoint_committed")
        self.assertEqual(job.step()["status"],"checkpoint_committed")
        other=self.open()
        self.assertEqual(job.progress(),other.progress())
        c=finish(other)
        self.assertTrue(c["truth"])
        self.assertTrue(cad.verify(self.fs,self.phi,self.q,3,json.loads(json.dumps(c))))
        self.assertEqual(c,cad.decide(self.fs,self.phi,self.q,3))
        self.assertEqual(job.certificate(),c)

    def test_expired_lease_fencing(self):
        job=self.open()
        stale=job._claim(100,2)
        other=self.open()
        self.assertIsNone(other._claim(101,2))
        fresh=other._claim(102,10)
        self.assertEqual(stale["key"],fresh["key"])
        self.assertNotEqual(stale["token"],fresh["token"])
        result=job._compute(stale)
        self.assertFalse(job._publish(stale,result,103))
        self.assertTrue(other._publish(fresh,result,103))
        self.assertFalse(other._publish(fresh,result,103))
        self.assertTrue(finish(job)["truth"])

    def test_independent_fiber_workers(self):
        # Base has three cells at x=0, so sibling stacks can be leased together.
        fs=[[t((0,2)),t((1,0),-1)]]
        def open_job():
            job=d.PersistentCAD(self.path,fs,self.phi,["exists","exists"],3)
            self.addCleanup(job.close)
            return job
        j=open_job()
        j.step()
        j.step()
        k=open_job()
        first=j._claim(100,100)
        second=k._claim(100,100)
        self.assertNotEqual(first["key"],second["key"])
        self.assertTrue(j._publish(first,j._compute(first),101))
        self.assertTrue(k._publish(second,k._compute(second),101))
        w=finish(j)
        self.assertTrue(cad.verify(fs,self.phi,["exists","exists"],3,w))

    def test_parameter_mode(self):
        fs=[[t((0,2)),t((1,0),-1)]]
        j=d.PersistentCAD(self.path,fs,self.phi,["exists","exists"],3,free=1)
        self.addCleanup(j.close)
        c=finish(j)
        self.assertTrue(qe.verify(fs,self.phi,1,["exists"],3,c))
        self.assertTrue(qe.evaluate(c,[2])["truth"])
        self.assertFalse(qe.evaluate(c,[-1])["truth"])

    def test_corruption_and_problem_mismatch(self):
        j=self.open()
        finish(j)
        with self.assertRaises(ValueError):
            d.PersistentCAD(self.path,self.fs,self.phi,["exists","exists"],3)
        key=d._stack_key(())
        r=j._done(key)
        r["fiber_degrees"].append(999)
        j.db.execute("UPDATE cad_tasks SET result=? WHERE key=?",(json.dumps(r),key))
        with self.assertRaises(ValueError):
            j.certificate()

    def test_released_failure_and_constant_dimension(self):
        q=["forall","exists"]*12
        j=d.PersistentCAD(self.path,[],[[]],q,1)
        self.addCleanup(j.close)
        task=j._claim(100,100)
        j._release(task,RuntimeError("interrupted"))
        self.assertEqual(j.progress()["counts"]["projection"]["pending"],1)
        w=finish(j)
        self.assertEqual(len(w["stacks"]),24)
        self.assertTrue(cad.verify([], [[]],q,1,w))
        with self.assertRaises(ValueError):
            j.step(0)


if __name__=="__main__":
    unittest.main()
