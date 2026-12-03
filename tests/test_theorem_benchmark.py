import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from mathos.research.public_theorem_corpus import public_corpus,build
from mathos.research.theorem_benchmark import (
    validate_corpus,run,verify_package,summarize,negation,
)
from remetheon.memory.theorem_memory import INIT_PROFILE,MATHLIB_PROFILE


def fixture():
    def case(id,split,family,expr,expected):
        return {"id":id,"split":split,"family":family,"profile":INIT_PROFILE,
                "graph":build(INIT_PROFILE,[],expr),"expected":expected,
                "source":{"url":"https://example.invalid/test-fixture","revision":"fixture",
                          "symbol":id,"mapping":"adversarial_mutation"}}
    return {"version":"theorem-benchmark/v1","name":"authored-test-only",
            "cases":[case("train","train","training",("eq",1,1),"prove"),
                     case("true","test","positive",("eq",2,2),"prove"),
                     case("false","test","negative",("eq",3,4),"refute")]}


class BenchmarkTests(unittest.TestCase):
    def test_public_source_contracts(self):
        c=public_corpus()
        self.assertEqual(len(c["cases"]),15)
        self.assertEqual(validate_corpus(c),validate_corpus(json.loads(json.dumps(c))))
        self.assertEqual(sum(r["split"]=="test" for r in c["cases"]),12)
        self.assertEqual(sum(r["expected"]=="refute" for r in c["cases"]),2)
        self.assertTrue(all(r["source"]["revision"] in r["source"]["url"] for r in c["cases"]))

    def test_split_and_digest_controls(self):
        c=fixture()
        digest=validate_corpus(c)
        with self.assertRaises(ValueError):
            run(c,"wrong",actions=1,timeout=1)
        d=copy.deepcopy(c)
        d["cases"][1]["family"]="training"
        with self.assertRaises(ValueError):
            validate_corpus(d)
        d=copy.deepcopy(c)
        d["cases"][1]["graph"]=negation(d["cases"][0]["graph"])
        with self.assertRaises(ValueError):
            validate_corpus(d)
        d=copy.deepcopy(c)
        d["cases"][0]["graph"]=build(INIT_PROFILE,[("p","Prop")],("arrow","p","p"))
        d["cases"][1]["graph"]=copy.deepcopy(d["cases"][0]["graph"])
        for node in d["cases"][1]["graph"]["nodes"]:
            if "binder" in node:
                node["binder"]+=42
        with self.assertRaises(ValueError):
            validate_corpus(d)
        self.assertEqual(digest,validate_corpus(c))

    def test_unavailable_is_unresolved_and_coverage_is_checked(self):
        c=fixture()
        digest=validate_corpus(c)
        with tempfile.TemporaryDirectory() as d:
            lean=str(Path(d)/"nonexistent-lean")
            report=run(c,digest,actions=2,timeout=1,policies=["fixed_tactics"],lean=lean)
            self.assertEqual(summarize(report)["fixed_tactics"]["unresolved"],2)
            self.assertTrue(verify_package(c,digest,report,lean=lean))
            report["results"].pop()
            self.assertFalse(verify_package(c,digest,report,lean=lean))

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_real_proof_and_refutation_replay(self):
        c=fixture()
        digest=validate_corpus(c)
        report=run(c,digest,actions=18,timeout=30,
                   policies=["fixed_tactics","cold_adaptive","trained_adaptive"])
        self.assertEqual(summarize(report)["fixed_tactics"]["matched"],2)
        self.assertTrue(verify_package(c,digest,json.loads(json.dumps(report))))
        self.assertEqual(len(report["training"]),1)
        good=next(x for x in report["results"] if x["case"]=="true" and x["policy"]=="fixed_tactics")
        bad=next(x for x in report["results"] if x["case"]=="false" and x["policy"]=="fixed_tactics")
        self.assertEqual(bad["direction"],"refute")
        bad["records"]=good["records"]
        bad["root"]=good["root"]
        self.assertFalse(verify_package(c,digest,report))

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT") and os.getenv("MATHOS_BENCHMARK_MATHLIB")=="1",
                         "opt-in pinned Mathlib reconstruction")
    def test_real_mathlib_reconstruction(self):
        c=public_corpus()
        c["cases"]=[r for r in c["cases"] if r["id"]=="mul-left-comm-Real"]
        digest=validate_corpus(c)
        root=os.environ["MATHOS_MATHLIB_ROOT"]
        report=run(c,digest,actions=24,timeout=60,
                   policies=["fixed_tactics"],mathlib_root=root)
        self.assertEqual(summarize(report)["fixed_tactics"]["matched"],1)
        self.assertTrue(verify_package(c,digest,report,mathlib_root=root))


if __name__=="__main__":
    unittest.main()
