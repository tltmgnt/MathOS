import json
import tempfile
import unittest
from fractions import Fraction as Q
from pathlib import Path

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_strategy as a
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local


def shear(value="1/100",k=1):
    return [{"k":[i,0,0],"j":0,"u":[[0,0],[value,0],[0,0]]} for i in (-k,k)]


def mean(value):
    return [{"k":[0,0,0],"j":0,"u":[[value,0],[0,0],[0,0]]}]


class StrategyTests(unittest.TestCase):
    def test_initial_critical_and_tampering(self):
        u=shear()
        c=a.assess(u,1,1,[])
        self.assertEqual(c["status"],"global_critical")
        self.assertTrue(a.verify(u,1,1,[],json.loads(json.dumps(c))))
        c["routes"][0]["certificate"]["criterion"]["status"]="inconclusive"
        self.assertFalse(a.verify(u,1,1,[],c))
        c=a.assess(shear(1),1,1,[])
        self.assertEqual(c["status"],"prefix_only")
        self.assertTrue(c["unresolved"])

    def test_unbounded_parameter_enumeration(self):
        def pair(x,y):
            return (x+y)*(x+y+1)//2+y
        for d,h,r in [(0,0,0),(3,4,1),(10**80,10**60,10**40),(2,7,13)]:
            index=pair(d,pair(h,r))
            exp=(r+1)//2 if r%2 else -(r//2)
            self.assertEqual(a.parameters(index),(d,h,exp))
        self.assertEqual(len({a.parameters(i) for i in range(300)}),300)
        with self.assertRaises(ValueError):
            a.parameters(-1)

    def test_finite_target_and_replay(self):
        u=mean("1/100")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"research.sqlite"
            search=a.Search(path,u,1,horizon="1/16",base_step="1/16")
            self.assertEqual(search.result()["status"],"prefix_only")
            e=search.step()
            self.assertEqual(e["status"],"admitted")
            c=e["result"]
            self.assertEqual(c["status"],"finite_target")
            self.assertEqual(unpack(c["chain"]["covered_until"]),Q(1,16))
            self.assertEqual(search.step()["status"],"complete")
            self.assertTrue(a.verify(u,1,1,c["steps"],c,horizon="1/16",base_step="1/16"))
            search.close()
            search=a.Search(path,u,1,horizon="1/16",base_step="1/16")
            self.assertEqual(search.result(),c)
            search.close()
            with self.assertRaises(ValueError):
                a.Search(path,u,2,horizon="1/16",base_step="1/16")

    def test_pause_resume_and_fair_branching(self):
        u=mean("1/10")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"research.sqlite"
            q=a.Search(path,u,1,horizon=1,base_step="1/16")
            first=list(q.run(2))
            self.assertEqual([x["status"] for x in first],["deferred","deferred"])
            self.assertEqual(q.result()["status"],"prefix_only")
            q.close()
            q=a.Search(path,u,1,horizon=1,base_step="1/16")
            third=q.step()
            self.assertEqual((third["candidate"],third["depth"],third["status"]),(2,0,"admitted"))
            self.assertEqual(unpack(third["result"]["chain"]["covered_until"]),Q(1,64))
            fourth=q.step()
            fifth=q.step()
            self.assertEqual((fourth["depth"],fourth["candidate"]),(0,3))
            self.assertEqual((fifth["depth"],fifth["candidate"]),(1,0))
            c=q.result()
            self.assertTrue(a.verify(u,1,1,c["steps"],c,horizon=1,base_step="1/16"))
            self.assertEqual(list(q.run(0)),[])
            q.close()

    def test_replayed_prefix_diagnostics(self):
        u=shear("1/10000")
        steps=[{"approximation":local.taylor(u,1,2),"horizon":"1/16",
                "radius":"1/1000","smoothing":"3/2"},
               {"approximation":[],"horizon":1,"radius":"1/1000000","smoothing":6}]
        ch=cont.chain(u,1,1,steps)
        self.assertEqual(ch["status"],"inconclusive")
        c=a.diagnostics(u,1,1,steps,ch,[0,1,10**80])
        self.assertEqual(unpack(c["covered_until"]),Q(1,16))
        self.assertEqual(len(c["pressure"]["slabs"]),1)
        self.assertEqual(c["relative"]["status"],"same_data_uniqueness_on_prefix")
        self.assertEqual(len(c["tails"]),3)
        self.assertTrue(a.verify_diagnostics(u,1,1,steps,ch,[0,1,10**80],c))
        c["covered_until"]=["1","1"]
        self.assertFalse(a.verify_diagnostics(u,1,1,steps,ch,[0,1,10**80],c))
        with self.assertRaises(ValueError):
            a.assess(u,1,1,steps)

    def test_initial_global_and_configuration_validation(self):
        q=a.Search(":memory:",[],1)
        self.assertEqual(q.step()["result"]["status"],"global_critical")
        q.close()
        with self.assertRaises(ValueError):
            a.assess([],1,0,[])
        with self.assertRaises(ValueError):
            a.assess([],1,1,[],horizon=0)


if __name__=="__main__":
    unittest.main()
