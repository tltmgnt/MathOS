import unittest
from fractions import Fraction as Q
from mathos.research import projective_probability as pp
from mathos.research import distributional_gaussian as dg
from mathos.research import os_limit_forms as os
from mathos.research.analytic_intervals import unpack
from mathos.research.rational_cohomology import matrix


def mat(rows):
    return matrix(len(rows),len(rows[0]) if rows else 0,rows)


class ProjectiveTests(unittest.TestCase):
    def test_finite_consistency(self):
        levels=[[[[],1]],[[[0],"1/2"],[[1],"1/2"]],
                [[[0,0],"1/4"],[[0,1],"1/4"],[[1,0],"1/2"]]]
        c=pp.finite_audit(2,levels)
        self.assertTrue(pp.verify_audit(2,levels,c))
        self.assertFalse(c["arbitrary_future_levels_verified"])
        with self.assertRaises(ValueError):
            pp.finite_audit(2,levels[:2]+[[[[0,0],1]]])
        self.assertFalse(pp.verify_audit(2,levels,dict(c,arbitrary_future_levels_verified=True)))

    def test_marginal_order(self):
        rows=[[[0,1,1],"1/3"],[[1,0,0],"2/3"]]
        c=pp.marginal(2,3,rows,[2,0])
        self.assertEqual(c["marginal"],[[[0,1],["2","3"]],[[1,0],["1","3"]]])
        self.assertTrue(pp.verify_marginal(2,3,rows,[2,0],c))
        with self.assertRaises(ValueError):
            pp.marginal(2,3,rows,[1,1])

    def test_markov_projective(self):
        p=["1/2","1/2"]
        T=mat([["3/4","1/4"],["1/4","3/4"]])
        c=pp.markov(p,T,[0,2],[0,0])
        self.assertEqual(unpack(c["probability"]),Q(5,16))
        self.assertTrue(c["reversible_stationary"])
        self.assertTrue(pp.verify_markov(p,T,[0,2],[0,0],c))
        for t in (1,3):
            w=pp.markov_marginal(p,T,[0,2],[0,0],t)
            self.assertEqual(w["base"],c)
            self.assertTrue(pp.verify_markov_marginal(p,T,[0,2],[0,0],t,w))
        w=pp.markov_marginal(p,T,[3],[1],0)
        self.assertEqual(unpack(w["marginal_sum"]),Q(1,2))
        with self.assertRaises(ValueError):
            pp.markov(p,mat([[1,1],[0,1]]),[],[])

    def test_nonstationary_and_zero_cylinder(self):
        T=mat([[0,1],[1,0]])
        c=pp.markov([1,0],T,[0,1],[0,0])
        self.assertEqual(unpack(c["probability"]),0)
        self.assertFalse(c["stationary"])
        self.assertFalse(c["reversible_stationary"])
        self.assertTrue(pp.verify_markov([1,0],T,[0,1],[0,0],c))


class GaussianTests(unittest.TestCase):
    def test_covariance(self):
        tests=[[[0,"constant",1],[2,"cos",2]],[[2,"cos",3],[2,"sin",4]]]
        c=dg.covariance(tests,1)
        self.assertEqual(c["limit_covariance"]["entries"],[[["5","1"],["6","1"]],[["6","1"],["19","1"]]])
        self.assertEqual(c["truncated_covariance"]["entries"],[[["1","1"],["0","1"]],[["0","1"],["0","1"]]])
        self.assertTrue(dg.verify_covariance(tests,1,c))
        self.assertFalse(dg.verify_covariance(tests,1,dict(c,error_psd={})))
        with self.assertRaises(ValueError):
            dg.covariance([[[0,"sin",1]]],0)

    def test_uniform_tightness(self):
        c=dg.tightness("1/100")
        self.assertEqual(unpack(c["compact_ball_radius_squared"]),500)
        self.assertTrue(dg.verify_tightness("1/100",c))
        d=dg.compact_modulus(500,9)
        self.assertEqual(unpack(d["h_minus_two_tail_squared_upper"]),Q(500,101))
        self.assertEqual(d["projection_rank"],19)
        self.assertTrue(dg.verify_compact(500,9,d))

    def test_strong_coupling(self):
        c=dg.strong_limit(100,1,"1/1000")
        self.assertTrue(c["strict_tolerance_met"])
        self.assertEqual(unpack(c["mean_squared_tail_upper"]),Q(1,1500000))
        self.assertTrue(dg.verify_limit(100,1,"1/1000",c))
        self.assertFalse(dg.strong_limit(1,1,"1/1000")["strict_tolerance_met"])


class ReflectionTests(unittest.TestCase):
    def test_quotient(self):
        G=mat([[1,1,2],[1,2,4],[2,4,8]])
        H=mat([[1,1,2],[1,"3/2",3],[2,3,6]])
        c=os.reconstruct(G,H,"1/2")
        self.assertEqual(c["basis_indices"],[0,1])
        self.assertEqual(c["quotient_dimension"],2)
        self.assertEqual(c["compressed_operator"]["entries"],[[["1","1"],["1","2"]],[["0","1"],["1","2"]]])
        self.assertTrue(os.verify_reconstruction(G,H,"1/2",c))
        self.assertFalse(os.verify_reconstruction(G,H,"1/2",dict(c,vacuum_dimension=2)))

    def test_reject_gap_and_null_violation(self):
        G=mat([[1,0,0],[0,1,1],[0,1,1]])
        for H in (mat([[1,0,0],[0,1,1],[0,1,1]]),
                  mat([[1,0,0],[0,"1/2",0],[0,0,"1/2"]]),
                  mat([[1,0,0],[0,-1,-1],[0,-1,-1]])):
            with self.assertRaises(ValueError):
                os.reconstruct(G,H,"1/2")

    def test_infinite_diagonal(self):
        c=os.diagonal_family("1/2",[0,1,1,2],2,"1/4")
        self.assertEqual(c["truncated"]["quotient_dimension"],3)
        self.assertEqual(c["limit"]["quotient_dimension"],4)
        self.assertEqual(unpack(c["entry_tail_upper"]),Q(1,4))
        self.assertEqual(unpack(c["physical_gap_lower"]),2)
        self.assertTrue(os.verify_diagonal("1/2",[0,1,1,2],2,"1/4",c))
        self.assertEqual(os.diagonal_family("1/2",[0,1],0,1)["truncated"]["quotient_dimension"],1)

    def test_conditional_limit_error(self):
        c=os.limit_error([1,-2,3],"1/100")
        self.assertEqual(unpack(c["quadratic_error_upper"]),Q(9,25))
        self.assertFalse(c["all_index_convergence_verified"])
        self.assertTrue(os.verify_limit_error([1,-2,3],"1/100",c))
        self.assertFalse(os.verify_limit_error([1,-2,3],"1/100",dict(c,all_index_convergence_verified=True)))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_projective_os"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
