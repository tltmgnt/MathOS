import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory import kernel_parameter_partitions as c
from remetheon.memory import kernel_implicit_root_strategies as r
from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research import semialgebraic_certificates as s


def t(powers,value=1):
    return {"powers":list(powers),"coefficient":str(value)}


def problem():
    return dict(free=1,quantifiers=["exists"],
                polynomials=[[t((0,2)),t((1,0),-1)]],
                formula=[[[0,"="]]],guards=[[t((1,))]],
                positive=[[[0,">="]]],negative=[[[0,"<"]]])


def quick(task):
    cs=[r.quick_refutation(o) for o in k.obligations(**task)]
    assert all(x is not None for x in cs),task
    return cs


def fixture():
    data=problem()
    results=[]
    for job in c.tasks(**data):
        p=job["problem"]
        if job["kind"]=="implication":
            results.append(quick(p))
            continue
        moves=[[{"kind":"sqrt","radicand":[t((1,))]}]] if p["truth"] else [[]]
        obligations=r.obligations(**p,moves=moves)[0]
        if p["truth"]:
            proofs=[quick(task) for task in obligations]
        else:
            # x<0 and y²=x => introduce t>=0, -xt=1.
            # -1 = t*y² + (-xt-1) - t*(y²-x).
            o,=k.obligations(**obligations[0])
            self_cert=s.certificate(o["dimension"],o["inequalities"],o["equalities"],o["target"],
                                    [{"constraints":[1],"monomials":[[0,1,0]],"gram":[[1]]}],
                                    [[t((0,0,0))],[t((0,0,1),-1)]])
            assert self_cert["status"]=="infeasible"
            proofs=[[self_cert]]
        results.append({"version":"implicit-root-strategy/v1",**p,"moves":moves,
                        "certificates":[proofs]})
    return {"version":"kernel-parameter-partition/v1","problem":data,"results":results}


class ParameterPartitionTests(unittest.TestCase):
    def test_square_root_classification_and_exact_binding(self):
        recipe=fixture()
        g,proof=c.translate(recipe)
        goal=ml.contract(g)["goal"]
        self.assertIn("↔",goal)
        self.assertIn("Real.sq_sqrt",proof)
        self.assertIn("have positive_sound :",proof)
        self.assertIn("have negative_sound :",proof)
        self.assertIn("have classified :",proof)
        self.assertIn("False.elim (negative_sound hn hg)",proof)
        self.assertIn("False.elim (hg (positive_sound hp))",proof)
        self.assertNotIn("all_goals tauto",proof)
        self.assertEqual(c.translate(json.loads(json.dumps(recipe))),(g,proof))
        wrong={"nodes":[{"op":"const","name":"True"}],"root":0}
        with self.assertRaises(ValueError):
            ml.check(wrong,mathlib_root="unused",parameter_partition=recipe)

    def test_every_pair_and_uncovered_partition(self):
        data=problem()
        data["positive"].append([[0,"="]])
        jobs=c.tasks(**data)
        self.assertEqual([j["pair"] for j in jobs if j["role"]=="disjoint"],
                         [[0,1],[0,2],[1,2]])
        recipe=fixture()
        recipe["problem"]["positive"]=[]
        with self.assertRaises(ValueError):
            c.translate(recipe)
        recipe=fixture()
        recipe["results"][3]=recipe["results"][2]
        with self.assertRaises(ValueError):
            c.translate(recipe)

    def test_durable_completed_regions_and_external_submission(self):
        recipe=fixture()
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"search.sqlite"
            job=c.PartitionSearch(path,recipe["problem"])
            with self.assertRaises(ValueError):
                job.certificate()
            for i in range(2):
                self.assertEqual(job.step()["status"],"task_completed")
            # The square-root region's first proposal is saved as a cursor.
            self.assertEqual(job.step()["status"],"checkpoint")
            job.close()
            job=c.PartitionSearch(path,recipe["problem"])
            try:
                self.assertEqual(job.progress()["counts"]["done"],2)
                # Negative strategy may be externally submitted; completed
                # region data is replayed without rerunning candidate search.
                job.submit(3,recipe["results"][3])
                for _ in range(25):
                    if job.progress()["status"]=="ready_for_replay":
                        break
                    job.step()
                rebuilt=job.certificate()
                self.assertEqual(c.translate(rebuilt)[0],c.translate(recipe)[0])
                self.assertEqual(job.progress()["counts"]["done"],4)
                bad=copy.deepcopy(recipe["results"][2])
                bad["truth"]=False
                with self.assertRaises(ValueError):
                    job.submit(2,bad)
            finally:
                job.close()
            different=problem()
            different["negative"]=[]
            with self.assertRaises(ValueError):
                c.PartitionSearch(path,different)

    def test_cursor_integrity_and_cad_hints(self):
        data=problem()
        proposed=c.from_cad(data["polynomials"],data["formula"],1,["exists"],3)
        self.assertEqual(proposed["assurance"],"domain_replayed_not_kernel")
        self.assertTrue(proposed["problem"]["positive"])
        self.assertTrue(proposed["problem"]["negative"])
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"search.sqlite"
            job=c.PartitionSearch(path,data)
            job.step()
            job.step()
            job.step()
            job.close()
            job=c.PartitionSearch(path,data)
            try:
                job.db.execute("UPDATE partition_tasks SET digest='bad' WHERE id=2")
                job.submit(3,fixture()["results"][3])
                with self.assertRaises(ValueError):
                    job.step()
            finally:
                job.close()

    def test_automatic_complete_classification(self):
        with tempfile.TemporaryDirectory() as directory:
            job=c.PartitionSearch(Path(directory)/"search.sqlite",problem())
            try:
                for _ in range(60):
                    if job.progress()["status"]=="ready_for_replay":
                        break
                    job.step()
                recipe=job.certificate()
                self.assertEqual(c.translate(recipe)[0],c.translate(fixture())[0])
            finally:
                job.close()

    def test_no_admission_on_deferred_kernel(self):
        recipe=fixture()
        g,_=c.translate(recipe)
        m=TheoremMemory(":memory:",mathlib_root="unused")
        self.addCleanup(m.close)
        with patch("remetheon.memory.mathlib_adapter.check",return_value={"status":"deferred"}):
            with self.assertRaises(ReplayFailure):
                c.admit(m,recipe)
        self.assertEqual(list(m.exact_candidates(g,profile=ml.PROFILE)),[])

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel_and_portability(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        other=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        self.addCleanup(m.close)
        self.addCleanup(other.close)
        recipe=fixture()
        rid=c.admit(m,recipe)
        self.assertEqual(m.replay(rid)["evidence"]["status"],"kernel_checked")
        g,_=c.translate(recipe)
        packet=list(portable.export_records(m,rid))
        self.assertEqual(portable.import_records(other,packet,rid,g,ml.PROFILE)["evidence"]["status"],"kernel_checked")


if __name__=="__main__":
    unittest.main()
