import copy
import itertools
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from mathos.memory import exact_integral_homology as ih
from mathos.memory import smith_basis_refinement as s


class SmithBasisTests(unittest.TestCase):
    def test_exhaustive_2x2(self):
        for a,b,c,d in itertools.product(range(-2,3),repeat=4):
            A = [[a,b],[c,d]]
            packet = s.basis_certificate(A,2,2)
            self.assertEqual(s.verify_basis(A,2,2,packet),ih.rational_rank(A,2,2))

    def test_rectangular_empty_and_negative(self):
        for A,m,n in (([[2,-4,6],[3,9,12]],2,3),([],0,3),
                      ([[],[]],2,0),([],0,0),([[-6]],1,1)):
            packet = s.basis_certificate(A,m,n)
            self.assertEqual(s.verify_basis(A,m,n,packet),ih.rational_rank(A,m,n))

    def test_torsion_and_free_coordinates(self):
        A,D = [],[[2,0],[0,6],[0,0]]
        packet = s.quotient_certificate(A,0,3,D,2)
        self.assertEqual(s.verify_quotient(A,0,3,D,2,packet),
                         {"kernel_rank":3,"free_rank":1,"torsion":[2,6]})
        for x in ([-3,14,-7],[1,2,-7],[5,-4,-7]):
            result = s.cycle_coordinates(A,0,3,D,2,packet,x)
            self.assertEqual(result["torsion"],[1,2])
            self.assertEqual(result["free"],[-7])
            self.assertEqual(result["representative"],[1,2,-7])

    def test_noncoordinate_kernel(self):
        A,D = [[2,2,0]],[[3],[-3],[0]]
        packet = s.quotient_certificate(A,1,3,D,1)
        self.assertEqual(s.verify_quotient(A,1,3,D,1,packet)["torsion"],[3])
        x,y = [1,-1,5],[4,-4,5]
        a,b = [s.cycle_coordinates(A,1,3,D,1,packet,v) for v in (x,y)]
        self.assertEqual(a["representative"],b["representative"])
        self.assertEqual(a["torsion"],b["torsion"])
        self.assertEqual(a["free"],b["free"])
        with self.assertRaises(ValueError):
            s.cycle_coordinates(A,1,3,D,1,packet,[1,0,0])
        with self.assertRaises(ValueError):
            s.quotient_certificate(A,1,3,[[1],[0],[0]],1)

    def test_tamper(self):
        A = [[2,4],[0,6]]
        cert = s.basis_certificate(A,2,2)
        for field in ("U","Ui","V","Vi"):
            bad = copy.deepcopy(cert)
            bad[field][0][0] += 1
            with self.assertRaises(ValueError):
                s.verify_basis(A,2,2,bad)
        bad = copy.deepcopy(cert)
        bad["diagonal"] = [2,5]
        with self.assertRaises(ValueError):
            s.verify_basis(A,2,2,bad)

    @unittest.skipUnless(os.environ.get("MATHOS_MATHLIB_ROOT"),"pinned Mathlib not configured")
    def test_kernel_bridge(self):
        source = (Path(__file__).resolve().parents[1]/"formal"/"SmithBasis.lean").read_text()
        for A,m,n in (([[2,4],[0,6]],2,2),([[-3,6]],1,2),([],0,2)):
            source += "\n"+s.lean_example(A,m,n,s.basis_certificate(A,m,n))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Check.lean"
            path.write_text(source)
            result = subprocess.run(["lake","env","lean",str(path)],
                    cwd=os.environ["MATHOS_MATHLIB_ROOT"],capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=="__main__":
    unittest.main()
