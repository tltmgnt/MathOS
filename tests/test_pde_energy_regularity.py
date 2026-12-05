import unittest
from fractions import Fraction

from mathos.research import ns_local_energy as le
from mathos.research import ns_h1_regularity as hr
from mathos.research import pde_energy_stability as es
from mathos.research.analytic_intervals import unpack


def shear(amplitude="1/100",j=0,k=1):
    return [{"k":[s*k,0,0],"j":j,"u":[[0,0],[amplitude,0],[0,0]]} for s in (-1,1)]


def interaction():
    return shear(1)+[{"k":[0,s,0],"j":0,"u":[[2,0],[0,0],[0,0]]} for s in (-1,1)]


UNIT=[{"k":[0,0,0],"j":0,"z":[1,0]}]


class LocalEnergyTests(unittest.TestCase):
    def test_steady_shear_residual(self):
        u=shear(1)
        c=le.local_energy(u,2,1,UNIT)
        self.assertEqual(unpack(c["initial_tested_energy"]),1)
        self.assertEqual(unpack(c["final_tested_energy"]),1)
        self.assertEqual(unpack(c["tested_dissipation"]),4)
        self.assertEqual(unpack(c["residual_work"]),4)
        self.assertTrue(le.verify(u,2,1,UNIT,c))
        self.assertFalse(le.verify(u,2,1,UNIT,dict(c,residual_work=["0","1"])))

    def test_pressure_and_nonconstant_test(self):
        u=interaction()+shear("1/2",j=1)
        psi=UNIT+[{"k":[s,0,0],"j":1,"z":["1/3",0]} for s in (-1,1)]
        c=le.local_energy(u,"1/2","2/3",psi)
        self.assertTrue(c["pressure"])
        self.assertGreater(unpack(c["tested_dissipation"]),0)
        self.assertTrue(le.verify(u,"1/2","2/3",psi,c))
        self.assertFalse(le.verify(u,"1/2","2/3",psi,dict(c,pressure=[])))

    def test_invalid_test_and_velocity(self):
        with self.assertRaises(ValueError):
            le.local_energy(shear(),1,1,[{"k":[1,0,0],"j":0,"z":[1,0]}])
        with self.assertRaises(ValueError):
            le.local_energy(shear()[:1],1,1,UNIT)
        self.assertEqual(unpack(le.local_energy([],1,1,UNIT)["tested_dissipation"]),0)


class H1Tests(unittest.TestCase):
    def test_strict_absorption_and_boundary(self):
        c=hr.h1_bound("1/128",1)
        self.assertEqual(c["status"],"global_h1_strong_solution")
        self.assertEqual(unpack(c["absorption_gap"]),Fraction(1,4))
        self.assertEqual(unpack(c["integrated_laplacian_squared_bound"]),Fraction(1,64))
        self.assertTrue(hr.verify_h1_bound("1/128",1,c))
        self.assertEqual(hr.h1_bound("1/64",1)["status"],"inconclusive")
        self.assertEqual(hr.h1_bound(1,1)["status"],"inconclusive")
        with self.assertRaises(ValueError):
            hr.h1_bound(-1,1)

    def test_fourier_small_data_and_mean(self):
        u=shear()
        c=hr.small_data(u,1)
        self.assertEqual(unpack(c["bound"]["gradient_squared_bound"]),Fraction(1,5000))
        self.assertTrue(hr.verify_small_data(u,1,c))
        self.assertEqual(hr.small_data(shear(1,k=10**8),1)["bound"]["status"],"inconclusive")
        with self.assertRaises(ValueError):
            hr.small_data([{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}],1)

    def test_serrin_and_interpolation(self):
        c=hr.conditional_serrin(2,1,10**60)
        self.assertEqual(c["dyadic_exponent"],2*10**60)
        self.assertFalse(c["actual_solution_integral_verified"])
        self.assertTrue(hr.verify_serrin(2,1,10**60,c))
        self.assertFalse(hr.verify_serrin(2,1,10**60,dict(c,actual_solution_integral_verified=True)))
        rows=shear(1)+shear("1/2",k=2)
        w=hr.interpolate(rows,0,4,2)
        self.assertLess(unpack(w["lhs"]),unpack(w["rhs"]))
        self.assertTrue(hr.verify_interpolation(rows,0,4,2,w))
        with self.assertRaises(ValueError):
            hr.interpolate(rows,1,2,1)


class StabilityTests(unittest.TestCase):
    def test_residual_and_initial_error(self):
        c=es.relative_energy(shear(2),shear(1),1,1)
        self.assertEqual(unpack(c["initial_error_squared"]),2)
        self.assertEqual(unpack(c["residual_l2_time_squared"]),2)
        self.assertEqual(unpack(c["gradient_sup_time_integral_upper"]),2)
        self.assertEqual(c["dyadic_exponent"],10)
        self.assertTrue(es.verify_relative(shear(2),shear(1),1,1,c))
        self.assertFalse(es.verify_relative(shear(2),shear(1),1,1,dict(c,residual_l2_time_squared=["0","1"])))

    def test_zero_and_polynomial(self):
        c=es.relative_energy([],[],1,1)
        self.assertEqual(unpack(c["error_coefficient"]),0)
        v=shear(1)+shear(-1,j=1)
        w=es.relative_energy(shear(1),v,1,1)
        self.assertEqual(unpack(w["residual_l2_time_squared"]),Fraction(2,3))
        self.assertTrue(es.verify_relative(shear(1),v,1,1,w))

    def test_yang_mills_energy(self):
        X=[[0,1],[-1,0]]
        rows=[[[s*2,0],[1],[1,0]] for s in (-1,1)]
        c=es.commuting_yang_mills_energy(2,2,X,rows)
        self.assertEqual(unpack(c["initial_energy"]),8)
        self.assertEqual(unpack(c["terms"][0]["dissipation_coefficient"]),64)
        self.assertTrue(es.verify_yang_mills(2,2,X,rows,c))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_pde_energy"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
