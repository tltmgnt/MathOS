import unittest
from mathos.research import derived_complexes as dc, filtered_spectral as fs
from mathos.research import chow_correspondences as cc
from mathos.research.rational_cohomology import matrix
from mathos.research.analytic_intervals import unpack


def mat(rows):
    return matrix(len(rows),len(rows[0]),rows)


def entries(M):
    return [[unpack(x) for x in row] for row in M["entries"]]


def terms(rows):
    return [[m,unpack(c)] for m,c in rows]


class DerivedTests(unittest.TestCase):
    def test_cone_identity(self):
        d=[mat([[1,0]])]
        F=[mat([[1,0],[0,1]]),mat([[1]])]
        c=dc.cone([2,1],d,[2,1],d,F)
        self.assertTrue(c["quasi_isomorphism"])
        self.assertEqual(c["induced_ranks"],[1,0])
        self.assertTrue(dc.verify_cone([2,1],d,[2,1],d,F,c))

    def test_cone_noniso(self):
        F=[mat([[0,0]])]
        c=dc.cone([2],[],[1],[],F)
        self.assertEqual(c["long_exact_dimensions"],[2,1])
        self.assertFalse(c["quasi_isomorphism"])
        self.assertFalse(dc.verify_cone([2],[],[1],[],F,dict(c,quasi_isomorphism=True)))

    def test_invalid_chain_map(self):
        d=[mat([[1]])]
        with self.assertRaises(ValueError):
            dc.cone([1,1],d,[1,1],d,[mat([[1]]),mat([[0]])])

    def test_tensor(self):
        d=[mat([[1,0],[0,0]])]
        c=dc.tensor([2,2],d,[2,2],d)
        self.assertEqual(c["kunneth_dimensions"],[1,2,1])
        self.assertTrue(dc.verify_tensor([2,2],d,[2,2],d,c))

    def test_spectral_d2(self):
        d=[mat([[1]])]
        c=fs.pages([1,1],d,[[0],[2]])
        self.assertEqual(c["pages"][0]["differential_ranks"][0][0],0)
        self.assertEqual(c["pages"][1]["differential_ranks"][0][0],1)
        self.assertEqual(sum(map(sum,c["pages"][2]["dimensions"])),0)
        self.assertTrue(fs.verify_pages([1,1],d,[[0],[2]],c))

    def test_spectral_d0_and_permanent(self):
        d=[mat([[1,0]])]
        c=fs.pages([2,1],d,[[0,3],[0]])
        self.assertEqual(c["pages"][0]["dimensions"][0],[0,0,0,1,0,0])
        self.assertEqual(c["pages"][-1]["dimensions"],c["pages"][0]["dimensions"])
        with self.assertRaises(ValueError):
            fs.pages([1,1],[mat([[1]])],[[2],[0]])


class MotiveTests(unittest.TestCase):
    def test_realization_and_composition(self):
        A=mat([[2,0],[0,3]])
        B=mat([[5,0],[0,7]])
        a=cc.realize([1],[1],A)
        b=cc.realize([1],[1],B)
        c=cc.compose([1],[1],[1],terms(a["cycle"]),terms(b["cycle"]))
        self.assertEqual(entries(c["action"]),[[10,0],[0,21]])
        self.assertTrue(cc.verify_composition([1],[1],[1],terms(a["cycle"]),terms(b["cycle"]),c))
        self.assertTrue(cc.verify_realize([1],[1],A,a))
        with self.assertRaises(ValueError):
            cc.realize([1],[1],mat([[1,1],[0,1]]))

    def test_nondiagonal_projector(self):
        M=mat([[0,0,0,0],[0,1,2,0],[0,0,0,0],[0,0,0,1]])
        c=cc.projector([1,1],M)
        self.assertEqual(c["tate_multiplicities"],[0,1,1])
        self.assertTrue(cc.verify_projector([1,1],M,c))
        self.assertFalse(cc.verify_projector([1,1],M,dict(c,tate_multiplicities=[0,2,1])))
        with self.assertRaises(ValueError):
            cc.projector([1],mat([[2,0],[0,1]]))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_derived_motives"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
