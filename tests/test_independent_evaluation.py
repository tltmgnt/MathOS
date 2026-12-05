import copy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from remetheon.memory.universal_ir import obligation
from mathos.research.kernel_replay_packet import export_packet
from mathos.research.lab_evaluation import freeze, run, ARMS, DOMAINS
from mathos.research import domain_router
from mathos.research.independent_evaluation import (
    commit_corpus, reveal, challenges, evaluate_packets, compare_reproduction, _seal,
)

ROOT=Path(__file__).resolve().parents[1]
SHA="a"*40
SALT="b"*64


def goal(n):
    return {"nodes":[{"op":"nat","value":n},{"op":"eq","left":0,"right":0}],"root":1}


def corpus():
    # Deliberately trivial synthetic fixtures, NOT independent advanced cases.
    return {"version":"mathos-formal-evaluation-corpus/v1","evaluator":"fixture",
            "cases":[{"id":str(i),"domain":d,"profile":INIT_PROFILE,"graph":goal(i),
                      "provenance":"synthetic fixture","scope":"reflexivity control"}
                     for i,d in enumerate(sorted(DOMAINS))]}


def commit(c):
    return commit_corpus(c,salt=SALT,source_sha=SHA,registration="fixture only",
                         work_cap=1000,check_cap=1)


class IndependentEvaluationTests(unittest.TestCase):
    def test_commitment_binding(self):
        c=corpus()
        frozen=commit(c)
        self.assertNotIn("cases",frozen)
        self.assertNotIn("salt",frozen)
        self.assertEqual(reveal(frozen,c,salt=SALT),c)
        self.assertEqual(len(challenges(frozen,c,salt=SALT)["cases"]),7)
        for row in challenges(frozen,c,salt=SALT)["cases"]:
            self.assertNotIn("provenance",row)
        with self.assertRaises(ValueError):
            reveal(frozen,c,salt="c"*64)
        broken=copy.deepcopy(c)
        broken["cases"][0]["scope"]="changed"
        with self.assertRaises(ValueError):
            reveal(frozen,broken,salt=SALT)
        with self.assertRaises(ValueError):
            commit({**c,"cases":c["cases"][:-1]})
        broken=copy.deepcopy(c)
        broken["cases"][1]["graph"]=broken["cases"][0]["graph"]
        with self.assertRaises(ValueError):
            commit(broken)

    def _replay(self):
        c=corpus()
        frozen=commit(c)
        source=TheoremMemory(":memory:")
        receiver=TheoremMemory(":memory:")
        try:
            rid=source.admit(goal(0),{"kind":"strategy","strategy":"reflexivity"})
            exported=export_packet(source,rid,source_sha=SHA,work_cap=1000,check_cap=1)
            self.assertEqual(exported["status"],"kernel_packet_exported",exported)
            packet=exported["packet"]
            submission={"version":"mathos-formal-submission/v1","commitment":frozen["id"],
                        "system":"fixture","packets":{"0":packet,"1":packet}}
            result=evaluate_packets(receiver,frozen,c,submission,salt=SALT)
            self.assertEqual(result["total"],7)
            self.assertEqual(result["proved"],1)
            self.assertEqual([e["result"]["status"] for e in result["events"]],
                             ["kernel_packet_replayed","rejected"]+["missing"]*5)
            self.assertFalse(result["independence_authenticated"])
            self.assertEqual(receiver.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
            submission["packets"]["unknown"]=packet
            with self.assertRaises(ValueError):
                evaluate_packets(receiver,frozen,c,submission,salt=SALT)
        finally:
            source.close()
            receiver.close()

    def test_simulated_replay(self):
        def simulated(g,**kw):
            return {**obligation(g),"status":"kernel_checked","source_sha256":"f"*64,
                    "lean_version":"Lean (version 4.14.0, fixture)","transitive_axioms":[]}
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated):
            self._replay()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_replay(self):
        self._replay()

    def test_reproduction_comparison(self):
        plan=json.loads((ROOT/"docs/portfolio/LAB_PLAN.v1.json").read_text())
        rows=[{"id":"a","obligation":domain_router.request("prime.count",{"n":10}),"expected":4}]
        frozen=freeze(plan,rows,SHA)
        def worker(body,arm,budget,sha):
            return {"status":"resolved","observation":4,"elapsed_wall_ns":10}
        def changed(body,arm,budget,sha):
            return {"status":"resolved","observation":3 if arm==ARMS[0] else 4,
                    "elapsed_wall_ns":20}
        a=run(frozen,rows,source_sha=SHA,runner=worker)
        b=run(frozen,rows,source_sha=SHA,runner=changed)
        result=compare_reproduction(frozen,rows,a,b,reviewer="fixture",
                                    disclosure="same developer, not independent")
        self.assertEqual(result["total_comparisons"],2)
        self.assertEqual(len(result["discrepancies"]),1)
        self.assertEqual(result["discrepancies"][0]["arm"],ARMS[0])
        self.assertFalse(result["independence_authenticated"])
        self.assertFalse(result["fresh_execution_authenticated"])
        broken=copy.deepcopy(b)
        broken["summary"][ARMS[0]]["matched"]=1
        broken=_seal({k:v for k,v in broken.items() if k!="id"})
        with self.assertRaises(ValueError):
            compare_reproduction(frozen,rows,a,broken,reviewer="fixture",disclosure="fixture")
        broken=copy.deepcopy(a)
        broken["events"].pop()
        broken=_seal({k:v for k,v in broken.items() if k!="id"})
        with self.assertRaises(ValueError):
            compare_reproduction(frozen,rows,a,broken,reviewer="fixture",disclosure="fixture")


if __name__=="__main__":
    unittest.main()
