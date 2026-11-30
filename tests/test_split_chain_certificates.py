import copy
import itertools
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from mathos.memory import rank_factorization as rf
from mathos.memory import split_chain_certificates as s


def span(columns):
    values = {0}
    for c in columns:
        values |= {x^c for x in values}
    return values


class ChainCertificateTests(unittest.TestCase):
    def test_exhaustive_local(self):
        # All 16 outgoing and 16 incoming 2x2 binary matrices.
        for A in itertools.product(range(4),repeat=2):
            for D in itertools.product(range(4),repeat=2):
                A1,D1 = list(A),list(D)
                if any(rf._multiply(A1,D1)):
                    with self.assertRaises(ValueError):
                        s.local_certificate(2,2,A1,D1)
                    continue
                cert = s.local_certificate(2,2,A1,D1)
                result = s.verify_local(2,2,A1,D1,cert)
                cycles = {x for x in range(4) if not rf._apply(A1,x)}
                image = span(D1)
                self.assertEqual(len(cycles),len(image)*(1<<result["betti"]))
                for x in cycles:
                    c = s.cycle_coordinates(2,2,A1,D1,cert,x)
                    for y in image:
                        self.assertEqual(c["coordinates"],s.cycle_coordinates(2,2,A1,D1,cert,x^y)["coordinates"])

    def test_triangle_boundary_and_filled(self):
        # Edges 01, 12, 02. Vertices have zero differential.
        self.assertEqual(s.verify_chain([3,3],[ [0]*3,[3,6,5] ],
                    s.chain_certificate([3,3],[[0]*3,[3,6,5]])),[1,1])
        dims,ds = [3,3,1],[[0]*3,[3,6,5],[7]]
        self.assertEqual(s.verify_chain(dims,ds,s.chain_certificate(dims,ds)),[1,0,0])

    def test_boundary_lift_and_quotient(self):
        cert = s.local_certificate(1,4,[0,0,0,1],[1,2,3])
        self.assertEqual(s.verify_local(1,4,[0,0,0,1],[1,2,3],cert)["betti"],1)
        for x in range(8):
            c = s.cycle_coordinates(1,4,[0,0,0,1],[1,2,3],cert,x)
            self.assertEqual(c["coordinates"],x>>2)
        with self.assertRaises(ValueError):
            s.cycle_coordinates(1,4,[0,0,0,1],[1,2,3],cert,8)

    def test_tampering(self):
        A,D = [0,1,0],[1]
        cert = s.local_certificate(1,3,A,D)
        for field in ("P","Q"):
            bad = copy.deepcopy(cert)
            bad[field][0] = 0
            with self.assertRaises(ValueError):
                s.verify_local(1,3,A,D,bad)
        bad = copy.deepcopy(cert)
        bad["incoming"]["rank"] = 0
        with self.assertRaises(ValueError):
            s.verify_local(1,3,A,D,bad)
        with self.assertRaises(ValueError):
            s.verify_local(1,3,A,[2],cert)

    def test_zero_shapes(self):
        self.assertEqual(s.verify_chain([],[],[]),[])
        for dims,ds in (([0],[[]]),([0,2],[[],[0,0]]),([2,0],[[0,0],[]])):
            self.assertEqual(s.verify_chain(dims,ds,s.chain_certificate(dims,ds)),dims)
        with self.assertRaises(ValueError):
            s.chain_certificate([2],[[0]])

    @unittest.skipUnless(os.environ.get("MATHOS_MATHLIB_ROOT"),"pinned Mathlib not configured")
    def test_kernel_bridge(self):
        source = (Path(__file__).resolve().parents[1]/"formal"/"ChainSplit.lean").read_text()
        for m,n,A,D in ((1,3,[0,1,0],[1]),(0,2,[0,0],[3]),(0,0,[],[])):
            source += "\n"+s.lean_example(m,n,A,D,s.local_certificate(m,n,A,D))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Check.lean"
            path.write_text(source)
            result = subprocess.run(["lake","env","lean",str(path)],
                    cwd=os.environ["MATHOS_MATHLIB_ROOT"],capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=="__main__":
    unittest.main()
