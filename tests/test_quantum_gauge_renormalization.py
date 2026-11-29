import unittest
from fractions import Fraction as Q
from mathos.research import cubical_z2_gauge as cg
from mathos.research import lattice_gauge_transfer as lt, electric_gauge_limit as el
from mathos.research.analytic_intervals import unpack


class SurfaceTests(unittest.TestCase):
    def test_cube_closed_surface(self):
        c=cg.measure([1,1,1],"1/2",[[0],[0,1],list(range(6))])
        self.assertEqual(c["closed_surface_dimension"],1)
        self.assertEqual(unpack(c["normalized_haar_partition"]),Q(65,64))
        self.assertEqual([unpack(x["expectation"]) for x in c["wilson_observables"]],
                         [Q(34,65),Q(4,13),1])
        self.assertTrue(cg.verify_measure([1,1,1],"1/2",[[0],[0,1],list(range(6))],c))
        self.assertFalse(cg.verify_measure([1,1,1],"1/2",[[0],[0,1],list(range(6))],dict(c,closed_surface_dimension=0)))

    def test_four_dimensional_cube(self):
        c=cg.measure([1,1,1,1],"1/3",[[0]])
        self.assertEqual((c["vertices"],c["links"],len(c["plaquettes"])),(16,32,24))
        self.assertEqual(c["closed_surface_dimension"],7)
        self.assertEqual(sum(c["partition_coefficients"]),128)
        self.assertGreater(unpack(c["normalized_haar_partition"]),1)
        with self.assertRaises(ValueError):
            cg.measure([1,1,1,1],1,[])
        with self.assertRaises(ValueError):
            cg.measure([1,1,1,1],"1/2",[[0,0]])

    def test_coarse_marginal(self):
        c=cg.marginal([1,1,1],"1/2",[[0],[1]])
        self.assertFalse(c["independent"])
        self.assertGreater(unpack(c["product_approximation_tv"]),0)
        self.assertEqual(sum(map(unpack,c["probabilities_by_negative_sign_mask"])),1)
        self.assertTrue(cg.verify_marginal([1,1,1],"1/2",[[0],[1]],c))
        self.assertTrue(cg.marginal([1,1,1],0,[[0],[1]])["independent"])

    def test_blocked_four_dimensional_surfaces(self):
        _,_,P=cg.geometry([2,1,1,1])
        ids=lambda j:[i for i,(v,a,b,_) in enumerate(P) if a==0 and b==j and v[1:]==(0,0,0)]
        surfaces=[ids(1),ids(2)]
        self.assertEqual(list(map(len,surfaces)),[2,2])
        c=cg.marginal([2,1,1,1],"1/2",surfaces)
        self.assertEqual(sum(map(unpack,c["probabilities_by_negative_sign_mask"])),1)
        self.assertFalse(c["independent"])


class TransferTests(unittest.TestCase):
    def test_slab_reflection_and_partition(self):
        c=lt.slab("1/2",[0,1,2,3,1])
        self.assertTrue(c["independent_surface_partition_match"])
        self.assertEqual(unpack(c["reflection_gram"]["entries"][0][0]),1)
        self.assertTrue(lt.verify_slab("1/2",[0,1,2,3,1],c))
        self.assertFalse(lt.verify_slab("1/2",[0,1,2,3,1],dict(c,independent_surface_partition_match=False)))

    def test_transfer_and_decimation(self):
        c=lt.transfer("1/2","1/3")
        self.assertEqual(c["physical_dimension"],32)
        self.assertEqual(min(k for k in c["cycle_lengths"] if k),4)
        self.assertTrue(c["strictly_positive_spectrum"])
        self.assertTrue(lt.verify_transfer("1/2","1/3",c))
        d=lt.decimate("1/2","1/3",2)
        self.assertEqual(unpack(d["excited_ratio_upper"]),unpack(c["excited_ratio_upper"])**2)
        self.assertTrue(lt.verify_decimation("1/2","1/3",2,d))
        with self.assertRaises(ValueError):
            lt.decimate("1/2","1/3",0)

    def test_zero_temporal_rate(self):
        c=lt.transfer(0,"1/3")
        self.assertFalse(c["strictly_positive_spectrum"])
        self.assertEqual(unpack(c["excited_ratio_upper"]),0)
        self.assertTrue(all(unpack(x)==Q(1,32) for row in c["temporal_kernel"]["entries"] for x in row))


class LimitTests(unittest.TestCase):
    def test_electric_limit(self):
        c=el.electric_limit(2,"1/100",50,48)
        self.assertEqual(unpack(c["time"]),Q(1,2))
        self.assertEqual(unpack(c["continuous_time_gap"]),8)
        self.assertEqual(unpack(c["sampled_path_total_variation_upper"]),Q(3,50))
        self.assertTrue(el.verify_electric_limit(2,"1/100",50,48,c))
        self.assertFalse(el.verify_electric_limit(2,"1/100",50,48,dict(c,spatial_continuum_certified=True)))
        self.assertEqual(unpack(el.scaling_obstruction("1/2","1/100")["physical_gap_lower"]),Q(375,4))
        with self.assertRaises(ValueError):
            el.electric_limit(2,"1/2",1)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_quantum_gauge_renormalization"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
