import json
import unittest
from fractions import Fraction as Q

from mathos.research import recursive_real_cad as c
from mathos.research.analytic_intervals import unpack


def t(k,z=1):
    return {"powers":list(k),"coefficient":str(z)}


class RecursiveCADTests(unittest.TestCase):
    def test_three_variable_alternation(self):
        # forall x exists y forall z: y=x and z^2>=0
        fs=[[t((0,1,0)),t((1,0,0),-1)],[t((0,0,2))]]
        f=[[[0,"="],[1,">="]]]
        q=["forall","exists","forall"]
        w=c.decide(fs,f,q,4)
        self.assertTrue(w["truth"])
        self.assertTrue(c.verify(fs,f,q,4,json.loads(json.dumps(w))))
        q=["exists","forall","exists"]
        self.assertFalse(c.decide(fs,f,q,4)["truth"])

    def test_nested_algebraic_tower(self):
        # x=sqrt(2), y=sqrt(x), z^2=y; no rational feasible triple.
        fs=[[t((2,0,0)),t((0,0,0),-2)],
            [t((0,2,0)),t((1,0,0),-1)],
            [t((0,0,2)),t((0,1,0),-1)]]
        f=[[[0,"="],[1,"="],[2,"="]]]
        q=["exists"]*3
        w=c.decide(fs,f,q,3)
        self.assertTrue(w["truth"])
        stacks={tuple(s["path"]):s for s in w["stacks"]}
        path=()
        for _ in q:
            s=stacks[path]
            i=next(i for i,v in enumerate(s["cells"]) if v["truth"])
            self.assertEqual(s["cells"][i]["kind"],"root")
            path+=(i,)
        self.assertTrue(c.verify(fs,f,q,3,w))
        stacks[path[:-1]]["cells"][path[-1]]["signs"][0]=1
        self.assertFalse(c.verify(fs,f,q,3,w))

    def test_minimal_root_sample_preserves_exact_signs(self):
        fiber=[{1:Q(1),0:Q(-2)}, {2:Q(1),0:Q(-4)},
               {2:Q(1),0:Q(-2)}, {}, {0:Q(5)}]
        from mathos.research import real_algebraic_qe as a
        u=a._union(fiber)
        intervals=[(Q(-3),Q(-7,4)),(Q(-3,2),Q(-1)),
                   (Q(1),Q(3,2)),(Q(7,4),Q(3))]
        cells=a._cells(fiber,u,intervals)
        for i,(l,r) in enumerate(intervals):
            signs=cells[2*i+1]["signs"]
            self.assertEqual(signs,[a._root_sign(f,u,l,r) for f in fiber])
            sample=c._root_sample(fiber,signs,l,r,1)
            self.assertEqual(signs,[a._sign(a._eval(f,sample)) for f in fiber])
        self.assertEqual(c._root_sample(fiber,cells[-2]["signs"],Q(7,4),Q(3),1),Q(2))
        self.assertIsInstance(c._root_sample(fiber,cells[5]["signs"],Q(1),Q(3,2),1),c._Value)

    def test_ordered_field_arithmetic(self):
        u={2:Q(1),0:Q(-2)}
        alpha=c._Tower(u,Q(1),Q(2),1).make({1:Q(1)})
        self.assertFalse(alpha*alpha-2)
        self.assertTrue(alpha>1)
        v={2:Q(1),0:-alpha}
        beta=c._Tower(v,Q(1),Q(2),2).make({1:Q(1)})
        self.assertFalse(beta*beta-alpha)
        self.assertFalse((beta+alpha)/(beta+alpha)-1)
        self.assertTrue(beta<alpha)
        self.assertTrue(alpha>beta)
        self.assertTrue(beta>1)
        with self.assertRaises(ZeroDivisionError):
            _=1/(beta*beta-alpha)

    def test_positive_dimensional_nullification(self):
        # At x=0, xyz nullifies on the whole free y-axis.
        fs=[[t((1,1,1))],[t((1,0,0))]]
        f=[[[0,"="],[1,"="]]]
        q=["exists","forall","forall"]
        w=c.decide(fs,f,q,4)
        self.assertTrue(w["truth"])
        base=w["stacks"][0]
        i=next(i for i,v in enumerate(base["cells"]) if v["truth"])
        middle=next(s for s in w["stacks"] if s["path"]==[i])
        self.assertTrue(middle["truth"])
        for j in range(len(middle["cells"])):
            leaf=next(s for s in w["stacks"] if s["path"]==[i,j])
            self.assertEqual(leaf["fiber_degrees"],[-1,-1])
            self.assertEqual(len(leaf["cells"]),1)
        self.assertTrue(c.verify(fs,f,q,4,w))
        w["stacks"].pop()
        self.assertFalse(c.verify(fs,f,q,4,w))

    def test_degree_drop_and_rank(self):
        # x*y^2+y-1 has degree one at x=0, and has repeated
        # root at x=-1/4. Both events must be projected.
        fs=[[t((1,2)),t((0,1)),t((0,0),-1)]]
        q=["forall","exists"]
        f=[[[0,"="]]]
        w=c.decide(fs,f,q,4)
        self.assertFalse(w["truth"])
        self.assertTrue(any(s["fiber_degrees"]==[1] for s in w["stacks"] if s["path"]))
        self.assertTrue(c.verify(fs,f,q,4,w))
        # Repeated-root polynomial has rank one rather than two.
        coeff={2:{(0,):Q(1)},1:{(1,):Q(-2)},0:{(2,):Q(1)}}
        indicators=c._rank_indicators(coeff,1)
        self.assertTrue(indicators[0])
        self.assertEqual(indicators[1],{})

    def test_semialgebraic_and_unbounded_dimension(self):
        fs=[[t((2,0,0)),t((0,2,0)),t((0,0,2)),t((0,0,0),-1)]]
        target=[t((2,0,0)),t((0,2,0))]
        w=c.nonnegative_on_set(3,[],fs,target,3)
        self.assertEqual(w["status"],"nonnegative_on_set")
        self.assertTrue(c.verify_nonnegative(3,[],fs,target,3,w))
        q=["exists","forall"]*12
        w=c.decide([], [[]],q,1)
        self.assertTrue(w["truth"])
        self.assertEqual(len(w["stacks"]),24)
        self.assertTrue(c.verify([], [[]],q,1,w))

    def test_validation_and_replay(self):
        self.assertFalse(c.verify([],[],["exists"],4,{}))
        with self.assertRaises(ValueError):
            c.decide([],[],[])
        with self.assertRaises(ValueError):
            c.decide([[t((1,))]],[],["exists","exists"])
        with self.assertRaises(ValueError):
            c.decide([],[],["exists"],0)
        f=[[t((1,),1),t((0,),-10**80)]]
        w=c.decide(f,[[[0,"="]]],["exists"],100)
        l,r=map(unpack,w["stacks"][0]["intervals"][0])
        self.assertLess(l,10**80)
        self.assertGreater(r,10**80)
        self.assertTrue(c.verify(f,[[[0,"="]]],["exists"],100,w))


if __name__=="__main__":
    unittest.main()
