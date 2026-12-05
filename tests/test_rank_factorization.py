import copy
import itertools
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from remetheon.memory import rank_factorization as f


def span(columns):
    result = {0}
    for c in columns:
        result |= {x^c for x in result}
    return result


class RankFactorizationTests(unittest.TestCase):
    def test_exhaustive_small(self):
        for rows,n in ((0,0),(0,3),(3,0),(2,3),(3,2)):
            for cols in itertools.product(range(1<<rows),repeat=n):
                cols = list(cols)
                cert = f.factorize(rows,cols)
                self.assertEqual(1<<f.verify(rows,cols,cert),len(span(cols)))

    def test_rectangular_and_dependent(self):
        cols = [0,3,6,5,3]
        cert = f.factorize(4,cols)
        self.assertEqual(cert["rank"],2)
        self.assertEqual(f._multiply(cert["L"],cols),cert["C"])
        self.assertEqual(f._multiply(cols,cert["R"]),cert["B"])

    def test_tampering(self):
        cols = [3,6,5]
        cert = f.factorize(3,cols)
        for field in ("B","C","L","R"):
            bad = copy.deepcopy(cert)
            bad[field][0] ^= 1
            # Some changes in a complementary direction may still yield
            # a valid certificate; corrupt the shape as an unconditional test.
            bad[field].append(0)
            with self.assertRaises(ValueError):
                f.verify(3,cols,bad)
        bad = copy.deepcopy(cert)
        bad["C"][0] ^= 1
        with self.assertRaises(ValueError):
            f.verify(3,cols,bad)
        bad = copy.deepcopy(cert)
        bad["rank"] = True
        with self.assertRaises(ValueError):
            f.verify(3,cols,bad)

    def test_invalid_matrix(self):
        for rows,cols in ((-1,[]),(2,[4]),(1,[True]),(1,[-1])):
            with self.assertRaises(ValueError):
                f.factorize(rows,cols)

    def test_render(self):
        cert = f.factorize(2,[3,3])
        self.assertIn("MathOS.RankCertificate.check",f.lean_example(2,[3,3],cert))
        cert["rank"] = 2
        with self.assertRaises(ValueError):
            f.lean_example(2,[3,3],cert)

    @unittest.skipUnless(os.environ.get("MATHOS_MATHLIB_ROOT"),"pinned Mathlib not configured")
    def test_kernel_bridge(self):
        source = (Path(__file__).resolve().parents[1]/"formal"/"RankFactorization.lean").read_text()
        cases = [(2,[3,3]),(3,[3,6,5]),(2,[1,2]),(0,[])]
        for rows,cols in cases:
            source += "\n" + f.lean_example(rows,cols,f.factorize(rows,cols))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Check.lean"
            path.write_text(source)
            result = subprocess.run(["lake","env","lean",str(path)],
                    cwd=os.environ["MATHOS_MATHLIB_ROOT"],capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__ == "__main__":
    unittest.main()
