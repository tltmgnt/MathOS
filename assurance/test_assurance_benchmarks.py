"""Benchmark structural contracts; synthetic inputs, no provider/kernel execution."""
import copy
import itertools
import unittest
from mathos.memory.theorem_memory import INIT_PROFILE, _digest
from mathos.research import theorem_benchmark as b
from mathos.research import benchmark_coverage as coverage
from mathos.research import competitive_trials as trials


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


def reflexive(k=0):
    return graph({"op":"const","name":"Nat"}, {"op":"var","binder":k},
                 {"op":"eq","left":1,"right":1},
                 {"op":"forall","binder":k,"domain":0,"body":2})


def eq(n):
    return graph({"op":"nat","value":n},{"op":"eq","left":0,"right":0})


def case(cid,g,split="test",symbol=None):
    return {"id":cid,"split":split,"family":cid,"profile":INIT_PROFILE,
            "graph":g,"expected":"prove","source":{"url":"urn:synthetic:assurance",
            "revision":"synthetic-v1","symbol":symbol or cid,"mapping":"translation"}}


def corpus(*cases):
    return {"version":"theorem-benchmark/v1","name":"synthetic assurance only","cases":list(cases)}


def manifest(*symbols):
    return {"version":"external-benchmark-inventory/v1","dataset":"synthetic",
            "revision":"synthetic-v1","url":"urn:synthetic:assurance","test_symbols":list(symbols)}


def package(c,policy):
    config={"actions":2,"timeout":1,"policies":[policy]}
    if policy=="external_proposer": config["provider_model"]="synthetic-model-label"
    return {"version":"theorem-benchmark-evidence/v1","corpus_sha256":b.validate_corpus(c),
            "configuration":config,"training":[],"results":[
            {"case":x["id"],"policy":policy,"direction":"unresolved","root":None,
             "records":[],"attempts":[],"elapsed":0,"score":"unresolved"}
            for x in c["cases"] if x["split"]=="test"]}


def trial_packet(c, policies, statuses):
    config={"policies":policies,"actions":2,"timeout":1,"wall_seconds":5,"repetitions":3}
    rows=[]
    for (i,p),status in zip(itertools.product(range(3),policies),statuses):
        rows.append({"repetition":i,"policy":p,"status":status,
                     "package":package(c,p) if status=="trial_completed" else None})
    body={"version":"competitive-trials/v1","corpus_sha256":b.validate_corpus(c),
          "revision":"synthetic-revision-not-an-attestation","configuration":config,
          "trials":rows,"summary":trials._summary(c,config,rows),
          "resource_isolation":"external_controls_not_verified","independent_review":"not_established"}
    return {"body":body,"digest":_digest(body)}


class BenchmarkAssurance(unittest.TestCase):
    def test_inventory_scope_and_coverage(self):
        c=corpus(case("a",eq(0)),case("b",eq(1)))
        a=coverage.audit(manifest("a","b"),c)
        self.assertTrue(a["exact_inventory_coverage"])
        self.assertEqual(a["semantic_fidelity"],"not_reviewed")
        self.assertEqual(a["independent_curation"],"not_established")
        self.assertFalse(coverage.audit(manifest("a","b","c"),c)["exact_inventory_coverage"])
        self.assertFalse(coverage.audit(manifest("a"),c)["exact_inventory_coverage"])
        q=copy.deepcopy(c); q["cases"][1]["source"]["symbol"]="a"
        self.assertEqual(coverage.audit(manifest("a","b"),q)["duplicates"],["a"])
        q=copy.deepcopy(c); q["cases"][1]["source"]["revision"]="different"
        self.assertEqual(coverage.audit(manifest("a","b"),q)["other_test_cases"],["b"])
        with self.assertRaises(ValueError): coverage.audit(manifest("a","a"),c)
        print("INVENTORY: matching caller-authored IDs accepted with nonreview labels; 5 negative controls")

    def test_split_leakage_scope(self):
        p=reflexive()
        for g in (p,reflexive(7),b.negation(p)):
            with self.assertRaises(ValueError): b.validate_corpus(corpus(case("train",p,"train"),case("test",g)))
        q=case("test",eq(0)); q["family"]="train"
        with self.assertRaises(ValueError): b.validate_corpus(corpus(case("train",p,"train"),q))
        # Exact logical equivalence P <-> (P and True) is not alpha-equivalence.
        wrapped={"nodes":[*p["nodes"],{"op":"const","name":"True"},
                 {"op":"and","left":p["root"],"right":len(p["nodes"])}],"root":len(p["nodes"])+1}
        for g in (wrapped,b.negation(b.negation(p)),eq(0)):
            # Last case is a direct instance of the quantified training proposition.
            b.validate_corpus(corpus(case("train",p,"train",symbol="same"),case("test",g,symbol="same")))
        print("SPLIT: 4 controls rejected; 3 semantic/instance-related overlaps accepted")

    def test_unresolved_package_and_metadata(self):
        c=corpus(case("a",eq(0)),case("b",eq(1))); d=b.validate_corpus(c)
        p=package(c,"external_proposer")
        self.assertTrue(b.verify_package(c,d,p))
        for mutation in ("missing","duplicate","score","root","actions","digest"):
            q=copy.deepcopy(p)
            if mutation=="missing": q["results"].pop()
            if mutation=="duplicate": q["results"].append(q["results"][0])
            if mutation=="score": q["results"][0]["score"]="matched"
            if mutation=="root": q["results"][0]["root"]="0"*64
            if mutation=="actions": q["results"][0]["attempts"]=[None]*3
            if mutation=="digest": q["corpus_sha256"]="0"*64
            self.assertFalse(b.verify_package(c,d,q),mutation)
        q=copy.deepcopy(p); q["configuration"]["provider_model"]="different-unobserved-model"
        q["results"][0]["elapsed"]=-100
        q["results"][0]["attempts"]=[None,{"arbitrary":"metadata"}]
        self.assertTrue(b.verify_package(c,d,q))
        self.assertEqual(b.summarize(q)["external_proposer"]["search_actions"],2)
        print("PACKAGE: 6 negative controls; unobserved model/negative elapsed/malformed attempts accepted")

    def test_all_trial_status_patterns(self):
        c=corpus(case("a",eq(0)),case("b",eq(1))); d=b.validate_corpus(c)
        policies=["fixed_tactics","external_proposer"]
        statuses=("trial_completed","trial_timeout","trial_failed")
        count=0
        for pattern in itertools.product(statuses,repeat=6):
            p=trial_packet(c,policies,pattern)
            self.assertTrue(trials.verify(c,d,p))
            for j,policy in enumerate(policies):
                complete=sum(s=="trial_completed" for s in pattern[j::2])
                actual=p["body"]["summary"][policy]
                self.assertEqual(actual["test_case_trials"],6)
                self.assertEqual(actual["completed_trials"],complete)
                self.assertEqual(actual["unresolved"],complete*2)
                self.assertEqual(actual["incomplete_trial_cases"],6-complete*2)
                self.assertEqual(actual["matched"],0)
            count+=1
        print("TRIAL PATTERNS",count,"complete/timeout/failure denominator checks")

    def test_trial_binding_and_execution_scope(self):
        c=corpus(case("a",eq(0)),case("b",eq(1))); d=b.validate_corpus(c)
        p=trial_packet(c,["fixed_tactics","external_proposer"],["trial_completed"]*6)
        for mutation in ("missing","duplicate","summary","policy","review","budget"):
            q=copy.deepcopy(p); body=q["body"]
            if mutation=="missing": body["trials"].pop()
            if mutation=="duplicate": body["trials"].append(body["trials"][0])
            if mutation=="summary": body["summary"]["fixed_tactics"]["matched"]=1
            if mutation=="policy": body["trials"][0]["package"]["configuration"]["policies"]=["cold_adaptive"]
            if mutation=="review": body["independent_review"]="established"
            if mutation=="budget": body["configuration"]["actions"]=3
            q["digest"]=_digest(body)
            self.assertFalse(trials.verify(c,d,q),mutation)
        # Deliberately no execution: copies of the same unresolved package,
        # different declared provider labels, reversed order, new wall limit.
        q=copy.deepcopy(p); body=q["body"]
        for t in body["trials"]:
            if t["policy"]=="external_proposer":
                t["package"]["configuration"]["provider_model"]="label-"+str(t["repetition"])
        body["trials"].reverse(); body["revision"]="unverified-source-revision"
        body["configuration"]["wall_seconds"]=999
        q["digest"]=_digest(body)
        self.assertTrue(trials.verify(c,d,q))
        print("TRIAL: 6 controls rejected; reused packages/mixed model labels/order/revision/wall accepted")


if __name__=="__main__": unittest.main()
