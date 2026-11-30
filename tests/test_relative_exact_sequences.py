import copy
import itertools
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from mathos.memory import relative_exact_sequences as r


class RelativeSequenceTests(unittest.TestCase):
    def test_interval_endpoints(self):
        dims,ds,sub = [2,1],[[0,0],[3]],[[0,1],[]]
        packet = r.sequence_certificate(dims,ds,sub)
        result = r.verify_sequence(dims,ds,sub,packet)
        self.assertEqual(result["relative_betti"],[0,1])
        self.assertEqual(packet["maps"][1]["connecting"][0]["coordinates"],3)

    def test_disk_boundary(self):
        dims,ds,sub = [3,3,1],[[0]*3,[3,6,5],[7]],[[0,1,2],[0,1,2],[]]
        packet = r.sequence_certificate(dims,ds,sub)
        result = r.verify_sequence(dims,ds,sub,packet)
        self.assertEqual(result["sub_betti"],[1,1,0])
        self.assertEqual(result["ambient_betti"],[1,0,0])
        self.assertEqual(result["relative_betti"],[0,0,1])
        self.assertEqual(packet["maps"][2]["connecting"][0]["coordinates"],1)

    def test_all_coordinate_subcomplexes(self):
        dims,ds = [2,2],[[0,0],[3,3]]
        choices = [[],[0],[1],[0,1]]
        for a,b in itertools.product(choices,repeat=2):
            if b and a!=[0,1]:
                with self.assertRaises(ValueError):
                    r.sequence_certificate(dims,ds,[a,b])
            else:
                packet = r.sequence_certificate(dims,ds,[a,b])
                r.verify_sequence(dims,ds,[a,b],packet)

    def test_empty_full_and_zero(self):
        self.assertEqual(r.verify_sequence([],[],[],r.sequence_certificate([],[],[]))["dimensions"],[])
        for sub in ([[],[]],[[0,1],[0]]):
            dims,ds = [2,1],[[0,0],[3]]
            packet = r.sequence_certificate(dims,ds,sub)
            self.assertEqual(r.verify_sequence(dims,ds,sub,packet)["relative_betti"],
                             [1,0] if not sub[0] else [0,0])

    def test_tampering(self):
        dims,ds,sub = [2,1],[[0,0],[3]],[[0,1],[]]
        packet = r.sequence_certificate(dims,ds,sub)
        bad = copy.deepcopy(packet)
        bad["maps"][1]["connecting"][0]["coordinates"] = 0
        with self.assertRaises(ValueError):
            r.verify_sequence(dims,ds,sub,bad)
        bad = copy.deepcopy(packet)
        bad["exactness"].pop()
        with self.assertRaises(ValueError):
            r.verify_sequence(dims,ds,sub,bad)
        with self.assertRaises(ValueError):
            r.verify_sequence(dims,ds,[[0],[]],packet)

    @unittest.skipUnless(os.environ.get("MATHOS_MATHLIB_ROOT"),"pinned Mathlib not configured")
    def test_kernel_bridge(self):
        dims,ds,sub = [2,1],[[0,0],[3]],[[0,1],[]]
        source = (Path(__file__).resolve().parents[1]/"formal"/"ExactSequence.lean").read_text()
        source += "\n"+r.lean_examples(dims,ds,sub,r.sequence_certificate(dims,ds,sub))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Check.lean"
            path.write_text(source)
            result = subprocess.run(["lake","env","lean",str(path)],
                    cwd=os.environ["MATHOS_MATHLIB_ROOT"],capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=="__main__":
    unittest.main()
