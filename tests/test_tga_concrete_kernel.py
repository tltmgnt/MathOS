import copy
import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
from tools import tga_concrete_kernel as k
from tools import tga_refutation_bridge as r


class ConcreteKernelTests(unittest.TestCase):
    def test_lean_import_precedes_module_doc(self):
        source=(k.ROOT/"formal/TGAConcreteRefutation.lean").read_text(encoding="utf-8")
        self.assertEqual(source.splitlines()[0],"import TGACoverageEncoding")

    def test_conflict_adapter_exposes_decidable_membership(self):
        source=(k.ROOT/"formal/TGAConcreteRefutation.lean").read_text(encoding="utf-8")
        conflict=source.split("theorem checked_conflict",1)[1].split("theorem checked_unit",1)[0]
        self.assertIn("change (lit.1, !lit.2) ∈ p",conflict)
        self.assertLess(conflict.index("change (lit.1, !lit.2) ∈ p"),
                        conflict.index("exact of_decide_eq_true"))
        # A source-level regression guard is not the Lean kernel proof.
        self.assertNotIn("classical",conflict)

    def test_partition_is_complete_and_disjoint(self):
        rows={}
        for name in k.EXPECTED_CASES:
            key=(name,"stress" if name in ("full-5","pairs-5") else "original")
            rows[key]=([[]],0,{"steps":[["conflict",0]]})
        for i in range(392):
            rows[(f"fixture-{i:03d}","original")]=([[]],0,{"steps":[["conflict",0]]})
        for i in range(10):
            rows[(f"large-{i:02d}","large")]=([[]],128,{"steps":[["conflict",0]]})
        batches,plan=k.partition(rows)
        self.assertEqual(list(map(len,batches.values())),[15]+[49]*8)
        self.assertEqual(plan["deferred"],10)
        self.assertEqual(len({x for b in batches.values() for x in b}),407)
        self.assertEqual(len(plan["cases"]),417)
        self.assertEqual(k.partition(dict(reversed(list(rows.items())))),(batches,plan))
        rows.pop(("large-00","large"))
        with self.assertRaisesRegex(ValueError,"partition changed"):
            k.partition(rows)

    def test_failed_run_retains_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(k,"ROOT",root), patch.object(k.agent,"subject",return_value={"commit":"fixture"}):
                output=root/"artifacts"/"failed"
                def fail(out,current,batch):
                    (out/"diagnostic.txt").write_text("fixture")
                    raise ValueError("expected failure")
                with patch.object(k,"run_batch",side_effect=fail):
                    with self.assertRaisesRegex(ValueError,"expected failure"):
                        k.run(output)
                self.assertTrue((output/"incomplete.json").is_file())
                self.assertFalse((output/"summary.json").exists())
                self.assertEqual(len((output/"SHA256SUMS").read_text().splitlines()),2)

    def test_exact_branch_order(self):
        cnf=[(1,2),(1,-2),(-1,2),(-1,-2)]
        cert,_=r.search.produce(cnf,2)
        packet=r.checked(cnf,2,cert)["refutation"]
        source=k.translate(cnf,2,packet)
        self.assertIn("Refutation.split (x := (0 : Fin 2))",source)
        self.assertIn("root_refutation_unsat cnf node0",source)
        self.assertNotIn("native_decide",source)
        self.assertNotIn("sorry",source)
        self.assertEqual(source.count("private theorem node"),len(packet["steps"]))
        bad=copy.deepcopy(packet)
        bad["steps"].pop()
        with self.assertRaisesRegex(ValueError,"incomplete"):
            k.translate(cnf,2,bad)

    def test_false_local_premise_left_to_kernel(self):
        cnf=[[1]]
        packet={"schema":"remetheon.tga.explicit-refutation/1",
                "cnf_sha256":k.c.digest(cnf),"n":1,"steps":[["conflict",0]]}
        self.assertIn("(by decide) (by decide)",k.translate(cnf,1,packet))
        packet["cnf_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"binding"):
            k.translate(cnf,1,packet)

    def test_deferred_profile_and_shared_source(self):
        n=128
        cnf=[list(range(-1,-n-1,-1))]+[[i] for i in range(1,n+1)]
        cert,_=r.search.produce(cnf,n)
        packet=r.checked(cnf,n,cert)["refutation"]
        self.assertEqual(len(packet["steps"]),129)
        with self.assertRaisesRegex(ValueError,"formula budget"):
            k.translate(cnf,n,packet)
        with self.assertRaisesRegex(ValueError,"dimensions changed"):
            k.translate(cnf,n,packet,deferred_case="and-256")
        source=k.translate(cnf,n,packet,deferred_case="and-128")
        self.assertIn("private def state0 : Clause 128 := []",source)
        self.assertIn("private def row128 : Clause 128",source)
        self.assertIn("root_refutation_unsat cnf node0",source)
        self.assertEqual(source.count("private theorem node"),129)
        self.assertLess(len(source.encode()),k.MAX_EXTENDED_SOURCE)
        self.assertNotIn("native_decide",source)
        self.assertNotIn("sorry",source)

    def test_deferred_partition_exact(self):
        rows={}
        for name,(n,nclauses,nsteps) in k.DEFERRED.items():
            key=(name,"large" if name.startswith(("and-","or-")) else "stress")
            rows[key]=([[]]*nclauses,n,{"steps":[["conflict",0]]*nsteps})
        plan={"cases":[{"case":key[0],"variant":key[1],"batch":"deferred"} for key in rows]}
        self.assertEqual(len(k.deferred_batches(rows,plan)),10)
        plan["cases"].pop()
        with self.assertRaisesRegex(ValueError,"partition mismatch"):
            k.deferred_batches(rows,plan)

    def test_empty_clause_zero_variables(self):
        cnf=[[]]
        cert,_=r.search.produce(cnf,0)
        packet=r.checked(cnf,0,cert)["refutation"]
        self.assertIn("def cnf : List (Clause 0) := [[]]",k.translate(cnf,0,packet))


if __name__=="__main__":
    unittest.main()
