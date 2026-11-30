import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import quartic_multiscale_blocks as b
from mathos.research import quartic_shell_flow as s


class MultiscaleTests(unittest.TestCase):
    def test_exact_gaussian_blocks(self):
        j = [[3,-1,0],[-1,3,-1],[0,-1,3]]
        c = b.trajectory(j,[0]*3,[1]*3,[[0],[2]])
        self.assertEqual(unpack(c["stages"][-1]["hessian_lower_matrix"][0][0]),Q(7,3))
        self.assertEqual(unpack(c["uniform_curvature_lower"]),1)
        self.assertTrue(b.verify_trajectory(j,[0]*3,[1]*3,[[0],[2]],c))
        d = b.trajectory(j,[0]*3,[1]*3,[[2,0]])
        self.assertEqual(c["stages"][-1],d["stages"][-1])

    def test_interacting_blocks(self):
        j = [[3,-1,0],[-1,3,-1],[0,-1,3]]
        c = b.trajectory(j,["1/24"]*3,[1]*3,[[0,2]])
        self.assertEqual(unpack(c["uniform_curvature_lower"]),Q(1,2))
        self.assertEqual(unpack(c["stages"][-1]["hessian_lower_matrix"][0][0]),Q(17,10))
        self.assertFalse(b.verify_trajectory(j,["1/24"]*3,[1]*3,[[0,2]],dict(c,polynomial_projection_used=True)))

    def test_invalid_blocks(self):
        for blocks in ([[0,0]],[[0,1]],[[2]],[[]]):
            with self.assertRaises(ValueError):
                b.trajectory([[2,-1],[-1,2]],[0,0],[1,1],blocks)
        with self.assertRaises(ValueError):
            b.trajectory([[2,-1],[-1,2]],[1,1],[1,1],[])

    def test_field_regulator(self):
        a=b.field_regulator(1,2)
        d=b.field_regulator(1,4)
        self.assertLess(unpack(d["coordinate_tail_upper"]),unpack(a["coordinate_tail_upper"]))
        self.assertEqual(unpack(d["normalized_effective_action_lower_at_radius"]),8)

    def test_gaussian_semigroup(self):
        c=s.trajectory(2,0,["1/4","3/4"])
        d=s.trajectory(2,0,[1])
        self.assertEqual(c["stages"][-1],d["stages"][-1])
        self.assertEqual(unpack(c["uniform_curvature_lower"]),Q(2,3))
        self.assertEqual(list(map(unpack,c["stages"][-1]["running_mass_interval"])),[Q(2,3)]*2)

    def test_interacting_shell(self):
        c=s.trajectory(1,"1/10",["1/2","1/2"],4,64,48)
        d=s.trajectory(1,"1/10",[1],4,64,48)
        self.assertEqual(c["stages"][-1],d["stages"][-1])
        last=c["stages"][-1]
        lo,hi=map(unpack,last["running_mass_interval"])
        self.assertTrue(Q(1,2)<=lo<=hi<=1)
        lo,hi=map(unpack,last["running_quartic_interval"])
        self.assertLessEqual(lo,hi)
        self.assertGreater(unpack(last["sixth_order_remainder_norm_upper"]),0)
        self.assertTrue(s.verify_trajectory(1,"1/10",["1/2","1/2"],4,64,48,c))
        self.assertFalse(s.verify_trajectory(1,"1/10",["1/2","1/2"],4,64,48,dict(c,exact_shell_semigroup=False)))

    def test_zero_shell_and_invalid(self):
        c=s.coefficients(1,"1/10",0)
        self.assertEqual(list(map(unpack,c["running_quartic_interval"])),[Q(1,10)]*2)
        self.assertEqual(unpack(c["sixth_order_remainder_norm_upper"]),0)
        with self.assertRaises(ValueError):
            s.trajectory(1,0,[-1])

    def test_scaling(self):
        self.assertEqual(s.canonical_power(4,2)["classification"],"relevant")
        self.assertEqual(s.canonical_power(4,4)["classification"],"marginal")
        self.assertEqual(s.canonical_power(4,6)["classification"],"irrelevant")
        c=s.cutoff_diagnostic(1,"1/10",[0,1],Q(1,2))
        self.assertFalse(c["target_met_at_all_supplied_cutoffs"])
        self.assertFalse(c["nonexistence_inferred"])
        self.assertFalse(c["continuum_limit_certified"])


if __name__=="__main__":
    unittest.main()
