"""Synthetic GitHub fixtures exercise governance rejection, not live approval."""
import unittest
from unittest.mock import patch

from mathos.research import release_governance as gov
from mathos.research import release_evidence as rel

SHA="a"*40
HEAD="b"*40
MERGE="c"*40
REPO={"id":rel.REPO_ID,"full_name":rel.REPO}


def review(**changes):
    body={"id":10,"state":"APPROVED","user":{"id":3,"type":"User"},
          "commit_id":HEAD,"submitted_at":"2026-11-01T00:00:00Z",
          "author_association":"MEMBER"}
    body.update(changes)
    return body


def github(path):
    if path=="":
        return REPO
    if path=="/branches/main":
        return {"name":"main","commit":{"sha":SHA},"protected":True}
    if path.startswith("/compare/"):
        return {"status":"ahead","merge_base_commit":{"sha":path.split("/compare/")[1].split("...")[0]}}
    if path.startswith("/pulls/"):
        n=int(path.rsplit("/",1)[1])
        return {"number":n,"merged":True,"state":"closed","merge_commit_sha":MERGE,
                "base":{"ref":gov.PROJECT_PRS.get(n,"main"),"repo":REPO},
                "head":{"sha":HEAD,"repo":REPO},"user":{"id":1},"merged_by":{"id":2},
                "merged_at":"2026-11-02T00:00:00Z"}
    if path.startswith("/actions/workflows/"):
        filename=path.split("/")[3]
        return {"total_count":1,"workflow_runs":[{"head_sha":SHA,"head_branch":"main",
            "event":"push","repository":REPO,"head_repository":REPO,
            "path":".github/workflows/"+filename,"id":1,"run_number":1,
            "run_attempt":1,"status":"completed","conclusion":"success"}]}
    raise AssertionError(path)


class GovernanceTests(unittest.TestCase):
    def run_audit(self,reviews=None,source=github):
        with patch.object(rel,"_get",side_effect=source),patch.object(rel,"_get_list",
                     return_value=[review()] if reviews is None else reviews):
            return gov.audit(SHA)

    def test_complete_observation_is_not_independent_acceptance(self):
        result=self.run_audit()
        self.assertEqual(result["status"],"observed")
        self.assertTrue(result["automated_evidence_complete"])
        self.assertTrue(result["account_review_coverage"])
        self.assertFalse(result["independent_acceptance"])
        self.assertFalse(result["deployment_authorized"])
        self.assertEqual(len(result["project_prs"]),len(gov.PROJECT_PRS))

    def test_review_rejections(self):
        for rows in ([],[review(user={"id":1,"type":"User"})],
                     [review(user={"id":2,"type":"User"})],
                     [review(commit_id=MERGE)],[review(author_association="NONE")],
                     [review(user={"id":3,"type":"Bot"})],
                     [review(submitted_at="2026-11-03T00:00:00Z")],
                     [review(),review(id=11,state="DISMISSED")],
                     [review(),review(id=11,state="CHANGES_REQUESTED")]):
            with self.subTest(rows=rows):
                self.assertFalse(self.run_audit(rows)["account_review_coverage"])
        self.assertEqual(self.run_audit([review()]*100)["status"],"unavailable")

    def test_missing_exact_run_not_substituted(self):
        def mock(path):
            r=github(path)
            if path.startswith("/actions/workflows/"):
                r["workflow_runs"][0]["event"]="pull_request"
            return r
        self.assertFalse(self.run_audit(source=mock)["automated_evidence_complete"])

    def test_wrong_target_or_missing_head_ancestry(self):
        def wrong(path):
            r=github(path)
            if path=="/pulls/553":
                r["base"]["ref"]="main"
            return r
        self.assertFalse(self.run_audit(source=wrong)["automated_evidence_complete"])
        def no_head(path):
            r=github(path)
            if path.startswith("/compare/"+HEAD):
                r["status"]="diverged"
            return r
        self.assertFalse(self.run_audit(source=no_head)["automated_evidence_complete"])

    def test_main_changed_and_unprotected(self):
        calls=0
        def changing(path):
            nonlocal calls
            r=github(path)
            if path=="/branches/main":
                calls+=1
                if calls>1:
                    r["commit"]["sha"]=MERGE
            return r
        result=self.run_audit(source=changing)
        self.assertEqual(result["status"],"main_changed_during_audit")
        self.assertFalse(result["automated_evidence_complete"])
        def unprotected(path):
            r=github(path)
            if path=="/branches/main":
                r["protected"]=False
            return r
        self.assertFalse(self.run_audit(source=unprotected)["main_protection_reported"])

    def test_approval_required(self):
        with self.assertRaises(SystemExit):
            gov.main([SHA])


if __name__=="__main__":
    unittest.main()
