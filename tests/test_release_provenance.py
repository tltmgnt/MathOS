import copy
import hashlib
import subprocess
import tempfile
from pathlib import Path
import unittest

from mathos.research.release_provenance import inspect, verify, review, REVIEW_FIELDS


def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],stderr=subprocess.STDOUT).decode().strip()


class ReleaseProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        git(self.root,"init")
        git(self.root,"config","user.email","fixture@example.invalid")
        git(self.root,"config","user.name","Fixture")
        (self.root/"public.txt").write_bytes(b"public fixture\n")
        (self.root/"private.txt").write_bytes(b"private fixture\n")
        (self.root/"link.txt").symlink_to("private.txt")
        git(self.root,"add",".")
        git(self.root,"commit","-m","fixture")
        self.sha=git(self.root,"rev-parse","HEAD")
        self.inventory={"version":"mathos-release-inventory/v1","scope":"fixture",
            "artifacts":[{"path":"public.txt","kind":"source","classification":"public",
                "origin":"fixture","license":"Apache-2.0","redistribution":"declared_allowed"},
                {"path":"private.txt","kind":"dataset","classification":"restricted",
                "origin":"private provenance","license":None,"redistribution":"prohibited"}],
            "model_use":{"status":"unknown","identifier":None,"revision":None,
                         "license":None,"notes":"private model details"}}

    def test_selected_commit_privacy_and_digest(self):
        r=inspect(self.root,self.inventory,source_sha=self.sha)
        self.assertEqual(r["withheld_count"],1)
        self.assertEqual(r["public_artifacts"][0]["sha256"],
                         hashlib.sha256(b"public fixture\n").hexdigest())
        self.assertNotIn("private.txt",str(r))
        self.assertNotIn("private provenance",str(r))
        self.assertNotIn("private model details",str(r))
        self.assertFalse(r["release_authorized"])
        self.assertTrue(verify(self.root,self.inventory,r))
        altered=copy.deepcopy(r)
        altered["public_artifacts"][0]["sha256"]="0"*64
        self.assertFalse(verify(self.root,self.inventory,altered))
        self.assertEqual(len(r["blockers"]),2)

    def test_wrong_source_dirty_checkout_and_unsafe_paths(self):
        with self.assertRaises(ValueError):
            inspect(self.root,self.inventory,source_sha="0"*40)
        for name in ("../public.txt","/public.txt","link.txt","absent.txt"):
            bad=copy.deepcopy(self.inventory)
            bad["artifacts"][0]["path"]=name
            with self.assertRaises(ValueError):
                inspect(self.root,bad,source_sha=self.sha)
        (self.root/"untracked.txt").write_text("fixture")
        with self.assertRaises(ValueError):
            inspect(self.root,self.inventory,source_sha=self.sha)

    def test_review_binding_and_unresolved_metadata(self):
        r=inspect(self.root,self.inventory,source_sha=self.sha)
        d={"version":"mathos-release-review/v1","report":r["id"],"reviewer":"fixture",
           "reference":"fixture only","checks":dict.fromkeys(REVIEW_FIELDS,True)}
        self.assertFalse(review(self.root,self.inventory,r,d)["recorded_checklist_complete"])
        inventory=copy.deepcopy(self.inventory)
        inventory["artifacts"]=inventory["artifacts"][:1]
        inventory["model_use"].update(status="none_declared")
        r=inspect(self.root,inventory,source_sha=self.sha)
        with self.assertRaises(ValueError):
            review(self.root,inventory,r,d)
        d["report"]=r["id"]
        accepted=review(self.root,inventory,r,d)
        self.assertTrue(accepted["recorded_checklist_complete"])
        self.assertFalse(accepted["review_authenticated"])
        self.assertFalse(accepted["release_authorized"])
        d["checks"]["privacy"]=False
        self.assertFalse(review(self.root,inventory,r,d)["recorded_checklist_complete"])


if __name__=="__main__":
    unittest.main()
