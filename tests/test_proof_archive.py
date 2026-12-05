import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE, _digest
from remetheon.memory.universal_ir import obligation
from remetheon.memory.proof_archive import ProofArchive

TRUE={"nodes":[{"op":"const","name":"True"}],"root":0}
INTRO={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
ARROW={"nodes":[{"op":"const","name":"True"},{"op":"arrow","left":0,"right":0}],"root":1}
ID={"nodes":[{"op":"const","name":"True"},{"op":"var","binder":0},
             {"op":"lambda","binder":0,"domain":0,"body":1}],"root":2}


class ProofArchiveTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"archive.sqlite"
            source=TheoremMemory(":memory:")
            verifier=TheoremMemory(":memory:")
            archive=ProofArchive(path)
            try:
                a=source.admit(TRUE,{"kind":"term","term":INTRO})
                f=source.admit(ARROW,{"kind":"term","term":ID})
                b=source.compose(TRUE,f,[a])
                c=source.compose(TRUE,f,[b])
                denied=archive.copy_page(source,page_size=2,work_cap=1)
                self.assertEqual(denied["status"],"deferred")
                self.assertEqual(archive.stats()["records"],0)
                first=archive.copy_page(source,page_size=2,work_cap=2)
                self.assertEqual(first["copied"],2)
                archive.close()
                archive=ProofArchive(path)
                second=archive.copy_page(source,after=first["next"],page_size=2,work_cap=2)
                self.assertEqual(second["copied"],2)
                end=archive.copy_page(source,after=second["next"],page_size=2,work_cap=2)
                self.assertTrue(end["exhausted"])
                self.assertEqual(archive.stats()["records"],4)
                self.assertEqual(archive.stats()["unique_blobs"],6)
                for rid in (a,f,b,c):
                    self.assertEqual(archive._load(rid),source._load(rid))
                found=archive.candidates(TRUE,profile=INIT_PROFILE,page_size=2)
                found+=archive.candidates(TRUE,profile=INIT_PROFILE,after=found[-1],page_size=2)
                self.assertEqual(found,sorted([a,b,c]))
                self.assertEqual(archive.replay(verifier,c,work_cap=100,check_cap=3)["status"],"deferred")
                r=archive.replay(verifier,c,work_cap=100,check_cap=4)
                self.assertEqual(r["status"],"kernel_checked_archive",r)
                self.assertEqual(r["records_checked"],4)
                self.assertEqual(verifier.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0],0)
                source.quarantine(a,"withdrawn")
                self.assertEqual(archive.replay(source,c,work_cap=100,check_cap=4)["status"],"rejected")
                page=archive.copy_page(source,page_size=10,work_cap=10)
                self.assertEqual(page["withdrawn"],1)
                self.assertEqual(archive.replay(verifier,c,work_cap=100,check_cap=4)["status"],"rejected")
                self.assertNotIn(a,archive.candidates(TRUE,profile=INIT_PROFILE))
                self.assertEqual(archive.replay(verifier,f,work_cap=100,check_cap=1)["status"],"kernel_checked_archive")
            finally:
                source.close()
                verifier.close()
                archive.close()

    def test_simulated_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check",
                   side_effect=lambda g,**kw:{**obligation(g),"status":"kernel_checked"}):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_lifecycle(self):
        self._lifecycle()

    def test_candidate_and_corruption(self):
        archive=ProofArchive(":memory:")
        verifier=TheoremMemory(":memory:")
        try:
            body={"version":"theorem-memory/v1","profile":INIT_PROFILE,"graph":TRUE,
                  "recipe":{"kind":"term","term":INTRO},"dependencies":[]}
            rid=_digest(body)
            archive.stage(rid,body)
            self.assertEqual(archive.candidates(TRUE,profile=INIT_PROFILE),[rid])
            self.assertEqual(archive.replay(verifier,rid,work_cap=0,check_cap=1)["status"],"deferred")
            with patch("remetheon.memory.general_theorem.check",return_value={"status":"rejected"}):
                self.assertNotEqual(archive.replay(verifier,rid,work_cap=100,check_cap=1)["status"],
                                    "kernel_checked_archive")
            archive.db.execute("UPDATE proof_archive_blob SET body='{}' WHERE id=?",(_digest(TRUE),))
            archive.db.commit()
            with self.assertRaises(ValueError):
                archive._load(rid)
            self.assertEqual(archive.replay(verifier,rid,work_cap=100,check_cap=1)["status"],"rejected")
        finally:
            archive.close()
            verifier.close()


if __name__=="__main__":
    unittest.main()
