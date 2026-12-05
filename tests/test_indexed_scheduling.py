import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from remetheon.memory.theorem_memory import INIT_PROFILE,MATHLIB_PROFILE
from mathos.research.indexed_scheduling import IndexedResearch
from mathos.research.unified_research import UnifiedResearch,theorem_request
from mathos.research.domain_router import request,compute


class IndexedSchedulingTests(unittest.TestCase):
    def test_migration_fifo_and_fencing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"queue.sqlite"
            now=[100]
            q=UnifiedResearch(path,clock=lambda:now[0])
            try:
                incompatible=q.enqueue(request("elliptic.local",{"curve":{"a":0,"b":-2},"prime":5}))["id"]
                a=q.enqueue(request("prime.count",{"n":10}))["id"]
                b=q.enqueue(request("prime.count",{"n":20}))["id"]
                old=q.claim_domain("old",domains=["riemann"],lease=1)
                self.assertEqual(old["id"],a)
            finally:
                q.close()
            q=IndexedResearch(path,clock=lambda:now[0])
            try:
                self.assertIsNone(q.claim_domain("none",domains=[]))
                now[0]=102
                new=q.claim_domain("new",domains=["riemann"])
                self.assertEqual(new["id"],a)
                with self.assertRaises(ValueError):
                    q.report_domain(old,compute(old["body"]))
                q.report_domain(new,compute(new["body"]))
                self.assertEqual(q.accept_domain()["status"],"verified")
                self.assertEqual(q.claim_domain("next",domains=["riemann"])["id"],b)
                self.assertEqual(q.claim_domain("any")["id"],incompatible)
            finally:
                q.close()

    def test_theorem_profile_index(self):
        q=IndexedResearch(":memory:")
        try:
            graph={"nodes":[{"op":"const","name":"True"}],"root":0}
            a=q.enqueue(theorem_request(graph,profile=INIT_PROFILE))["id"]
            b=q.enqueue(theorem_request(graph,profile=MATHLIB_PROFILE))["id"]
            self.assertEqual(q.claim("mathlib",profiles=[MATHLIB_PROFILE])["id"],b)
            self.assertIsNone(q.claim("mathlib2",profiles=[MATHLIB_PROFILE]))
            self.assertEqual(q.claim("init",profiles=[INIT_PROFILE])["id"],a)
        finally:
            q.close()

    def test_concurrent_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"queue.sqlite"
            q=IndexedResearch(path)
            try:
                ids={q.enqueue(request("prime.count",{"n":n}))["id"] for n in range(24)}
            finally:
                q.close()
            def claim(i):
                worker=IndexedResearch(path)
                try:
                    return worker.claim_domain(str(i),domains=["riemann"])["id"]
                finally:
                    worker.close()
            with ThreadPoolExecutor(max_workers=4) as pool:
                found=list(pool.map(claim,range(24)))
            self.assertEqual(len(set(found)),24)
            self.assertEqual(set(found),ids)

    def test_fifo_across_selectors(self):
        q=IndexedResearch(":memory:")
        try:
            a=q.enqueue(request("prime.count",{"n":10}))["id"]
            b=q.enqueue(request("elliptic.local",{"curve":{"a":0,"b":-2},"prime":5}))["id"]
            self.assertEqual(q.claim_domain("mixed",domains=["bsd","riemann"])["id"],a)
            self.assertEqual(q.claim_domain("mixed",domains=["riemann","bsd"])["id"],b)
        finally:
            q.close()


if __name__=="__main__":
    unittest.main()
