import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_interactions as g
from mathos.research import navier_stokes_continuum as local


def pair(k,v):
    return [{"k":[sign*x for x in k],"j":0,
             "u":[[str(Q(a)),str(sign*Q(b))] for a,b in v]} for sign in (-1,1)]


def beltrami(A=1):
    return (pair((1,0,0),[(0,0),(A,0),(0,A)])+
            pair((0,1,0),[(0,A),(0,0),(A,0)])+
            pair((0,0,1),[(A,0),(0,A),(0,0)]))


def shear(A=1,phase=False):
    return pair((1,0,0),[(0,0),(0,A) if phase else (A,0),(0,0)])


def mean(A=1):
    return [{"k":[0,0,0],"j":0,"u":[[A,0],[0,0],[0,0]]}]


def steady_not_heat():
    # psi=2 cos(x)+2 cos(y); horizontal field=(psi_y,-psi_x).
    # Passive field psi^2 minus its mean is advected trivially at t=0,
    # but its two Laplacian shells decay at different rates.
    u=pair((1,0,0),[(0,0),(0,-1),(0,0)])
    u+=pair((0,1,0),[(0,1),(0,0),(0,0)])
    for k in [(2,0,0),(0,2,0)]:
        u+=pair(k,[(0,0),(0,0),(1,0)])
    for k in [(1,1,0),(1,-1,0)]:
        u+=pair(k,[(0,0),(0,0),(2,0)])
    return u


class InteractionTests(unittest.TestCase):
    def test_full_rank_beltrami_cancellation(self):
        u=beltrami(10**100)
        c=g.interactions(u)
        self.assertEqual(c["nonlinearity"],[])
        self.assertEqual(c["cancelled_pairs"],21)
        self.assertTrue(g.verify_interactions(u,json.loads(json.dumps(c))))
        h=g.helicity(u)
        self.assertEqual(unpack(h["energy_squared"]),12*10**200)
        self.assertEqual(h["energy_squared"],h["helicity"])
        self.assertTrue(all(r["polarization"]=="positive" for r in h["modes"]))
        self.assertTrue(all(r["exact_split"]["negative"]==[] for r in h["modes"]))
        self.assertTrue(g.verify_helicity(u,64,h))
        w=g.heat_orbit(u,1)
        self.assertEqual(w["status"],"global_exact_heat")
        self.assertEqual(len(w["shells"]),1)
        self.assertEqual(unpack(w["integrated_gradient_bound"]),12*10**100)
        self.assertTrue(g.verify_heat(u,1,w))
        self.assertEqual(g.assess_strategy(u,1,1,[])["status"],"global_exact_heat")

    def test_initial_cancellation_is_not_heat_invariance(self):
        u=steady_not_heat()
        self.assertEqual(local._bilinear(local._initial(u),local._initial(u)),{})
        c=g.interactions(u)
        self.assertEqual(c["nonlinearity"],[])
        self.assertLess(c["cancelled_pairs"],len(c["pairs"]))
        w=g.heat_orbit(u,1)
        self.assertEqual(w["status"],"heat_ansatz_refuted")
        nonzero=[r["rate_squared_sum"] for r in w["interaction_groups"] if r["nonlinearity"]]
        self.assertEqual(nonzero,[3,5])
        self.assertTrue(g.verify_heat(u,1,w))
        w["obstruction"]=None
        self.assertFalse(g.verify_heat(u,1,w))

    def test_helical_radicals_and_opposite_sign(self):
        u=pair((1,1,0),[(1,0),(-1,0),(0,1)])
        c=g.helicity(u,500)
        for r in c["modes"]:
            self.assertIsNone(r["exact_split"])
            self.assertEqual(r["polarization"],"mixed")
            self.assertEqual(unpack(r["helicity"]),-4)
            for label in ("positive_energy","negative_energy"):
                z=r[label]
                self.assertGreaterEqual(unpack(z["lower"]),0)
                self.assertLessEqual(unpack(z["upper"])-unpack(z["lower"]),Q(1,2**501))
        self.assertTrue(g.verify_helicity(u,500,c))
        n=pair((1,0,0),[(0,0),(1,0),(0,-1)])
        self.assertTrue(all(r["polarization"]=="negative" for r in g.helicity(n)["modes"]))

    def test_invariant_subspace_with_nonzero_nonlinearity(self):
        basis=[mean(),shear(),shear(1,True)]
        u=mean()+shear()
        c=g.invariant_subspace(basis,u,1)
        self.assertEqual(c["status"],"global_invariant_ODE")
        self.assertEqual(c["dimension"],3)
        self.assertEqual([unpack(x) for x in c["checks"][0]["coordinates"]],[1,1,0])
        self.assertEqual([[unpack(x) for x in r] for r in c["energy_gram"]],[[1,0,0],[0,2,0],[0,0,2]])
        q=next(r for r in c["checks"] if r["operation"]=="quadratic" and r["indices"]==[0,1])
        self.assertEqual(list(map(unpack,q["coordinates"])),[0,0,-1])
        self.assertTrue(g.verify_subspace(basis,u,1,json.loads(json.dumps(c))))
        c["checks"][0]["coordinates"][0]=["0","1"]
        self.assertFalse(g.verify_subspace(basis,u,1,c))
        self.assertEqual(g.heat_orbit(u,1)["status"],"heat_ansatz_refuted")
        with self.assertRaises(ValueError):
            g.invariant_subspace([shear(),shear(2)],u,1)

    def test_lazy_closure_expansion(self):
        u=mean()+shear()
        c=g.discover_shell_span(u,1)
        self.assertEqual(c["status"],"span_obstructed")
        self.assertTrue(c["failed_checks"])
        self.assertTrue(g.verify_shell_span(u,1,c))
        trace=list(g.closure_search(u,1))
        self.assertEqual([r["dimension"] for r in trace],[2,3])
        self.assertEqual(trace[-1]["status"],"global_invariant_ODE")
        basis=[g._unpack_field(f) for f in trace[-1]["basis"]]
        self.assertTrue(g.verify_subspace(basis,u,1,trace[-1]))
        self.assertEqual(g.discover_shell_span(beltrami(),1)["status"],"global_invariant_ODE")

    def test_sparse_modes_and_invalid(self):
        K=10**80
        u=pair((K,0,0),[(0,0),(1,0),(0,K)])
        c=g.heat_orbit(u,"1/3")
        self.assertEqual(c["status"],"global_exact_heat")
        self.assertEqual(unpack(c["shells"][0]["decay_rate"]),Q(K*K,3))
        self.assertTrue(g.verify_heat(u,"1/3",c))
        self.assertEqual(g.invariant_subspace([],[],1)["status"],"global_invariant_ODE")
        with self.assertRaises(ValueError):
            g.heat_orbit([],0)
        with self.assertRaises(ValueError):
            g.helicity([],0)
        with self.assertRaises(ValueError):
            g.interactions([{"k":[1,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}])


if __name__=="__main__":
    unittest.main()
