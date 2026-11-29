import unittest
from fractions import Fraction
from mathos.research import unbounded_spectral as sp, operator_states as os
from mathos.research import quantum_transfer as qt
from mathos.research.analytic_intervals import unpack
from mathos.research.rational_cohomology import matrix


def mat(rows):
    return matrix(len(rows),len(rows[0]) if rows else 0,rows)


def model():
    return (mat([[1,-1],[-1,1]]),[0,2],mat([[1,1],[1,-1]]),3,2,2)


class SpectralTests(unittest.TestCase):
    def test_spectral_resolution_and_projection(self):
        args=model()
        c=sp.spectral(*args)
        self.assertEqual(c["kernel_dimension"],1)
        self.assertEqual(unpack(c["positive_gap"]),2)
        self.assertTrue(sp.verify_spectral(*args,c))
        for t,count in ((-1,0),(0,1),(2,2),(3,3),(5,4),(11,5)):
            w=sp.projector(*args,t)
            self.assertEqual(w["rank"],count)
            self.assertTrue(sp.verify_projector(*args,t,w))
        self.assertFalse(sp.verify_spectral(*args,dict(c,kernel_dimension=0)))

    def test_invalid_eigenbasis(self):
        H,vals,B,a,b,p=model()
        with self.assertRaises(ValueError):
            sp.spectral(H,[0,3],B,a,b,p)
        with self.assertRaises(ValueError):
            sp.spectral(H,vals,mat([[1,1],[1,1]]),a,b,p)
        with self.assertRaises(ValueError):
            sp.spectral(H,vals,B,a,0,p)

    def test_compact_resolvent(self):
        args=model()
        c=sp.resolvent(*args,1,3)
        self.assertEqual(unpack(c["operator_norm"]),1)
        self.assertEqual(unpack(c["tail_norm"]),Fraction(1,22))
        self.assertTrue(sp.verify_resolvent(*args,1,3,c))
        w=sp.compact_modulus(*args,1,Fraction(1,10**100))
        self.assertLess(unpack(w["witness"]["tail_norm"]),Fraction(1,10**100))
        self.assertTrue(sp.verify_modulus(*args,1,Fraction(1,10**100),w))
        self.assertFalse(sp.verify_resolvent(*args,1,3,dict(c,rank_upper=1)))

    def test_heat_trace(self):
        args=(mat([]),[],mat([]),1,1,1)
        c=sp.heat_trace(*args,1,12,48)
        lo,hi=map(unpack,c["trace_interval"])
        # Geometric exact sum of exponentials lies between these
        # independent rational bounds (e between 2.71828 and 2.71829).
        self.assertLess(lo,Fraction(100000,171828))
        self.assertGreater(hi,Fraction(100000,171829))
        self.assertLess(hi-lo,Fraction(1,10000))
        self.assertTrue(sp.verify_heat_trace(*args,1,12,48,c))
        with self.assertRaises(ValueError):
            sp.heat_trace(*args,0,12)


class StateTests(unittest.TestCase):
    def test_pure_density_and_null_ideal(self):
        D=mat([[1,0],[0,0]])
        As=[mat([[1,0],[0,0]]),mat([[0,1],[0,0]]),mat([[0,0],[1,0]])]
        c=os.gns(D,As)
        self.assertEqual(c["span_dimension"],2)
        self.assertEqual(c["full_gns_dimension"],2)
        self.assertTrue(os.verify_gns(D,As,c))
        L=mat([[0,1],[1,0]])
        w=os.left_action(D,As,L,1)
        self.assertTrue(os.verify_left_action(D,As,L,1,w))
        with self.assertRaises(ValueError):
            os.left_action(D,As,L,"1/2")
        self.assertFalse(os.verify_gns(D,As,dict(c,span_dimension=3)))

    def test_mixed_state_and_invalid_density(self):
        D=mat([["1/2",0],[0,"1/2"]])
        I=mat([[1,0],[0,1]])
        self.assertEqual(os.gns(D,[I,I])["full_gns_dimension"],4)
        self.assertEqual(os.gns(D,[I,I])["span_dimension"],1)
        for bad in (mat([[2,0],[0,-1]]),I,mat([[1,1],[0,0]])):
            with self.assertRaises(ValueError):
                os.gns(bad,[I])


def transfer_model():
    return (mat([["3/4","1/4"],["1/4","3/4"]]),[1,1],"1/2","1/2","1/4")


class TransferTests(unittest.TestCase):
    def test_gap_and_connected_correlation(self):
        args=transfer_model()
        c=qt.gap(*args)
        self.assertEqual(unpack(c["hamiltonian_gap_lower"]),2)
        self.assertTrue(qt.verify_gap(*args,c))
        w=qt.correlation(*args,[1,-1],[1,-1],3)
        self.assertEqual(unpack(w["correlation"]),Fraction(1,4))
        self.assertEqual(unpack(w["squared_upper"]),Fraction(1,16))
        self.assertTrue(qt.verify_correlation(*args,[1,-1],[1,-1],3,w))

    def test_reflection_nullspace(self):
        args=transfer_model()
        ins=[[0,[1,-1]],[1,[2,-2]],[2,[1,1]]]
        c=qt.reflection(*args,ins)
        self.assertEqual(c["quotient_dimension"],2)
        self.assertTrue(qt.verify_reflection(*args,ins,c))
        self.assertFalse(qt.verify_reflection(*args,ins,dict(c,quotient_dimension=3)))
        with self.assertRaises(ValueError):
            qt.reflection(*args,[[-1,[1,1]]])

    def test_reject_negative_and_extra_vacuum(self):
        for T in (mat([[0,1],[1,0]]),mat([[1,0],[0,1]])):
            with self.assertRaises(ValueError):
                qt.gap(T,[1,1],"1/4","1/2",1)
        args=transfer_model()
        with self.assertRaises(ValueError):
            qt.gap(args[0],[1,0],*args[2:])
        w=qt.uniform_family(10**100,"1/2",1)
        self.assertFalse(w["continuum_reconstruction_certified"])
        self.assertTrue(qt.verify_family(10**100,"1/2",1,w))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_spectral_quantum"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
