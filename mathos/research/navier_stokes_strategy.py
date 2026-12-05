"""Fair, resumable search for certified periodic NS continuation strategies.

A search failure is not a singularity certificate. Every admitted route
replays from the original exact initial data, with uncertainty propagated.
"""
import json
import sqlite3
from fractions import Fraction as Q
from math import isqrt
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_critical as critical
from mathos.research import navier_stokes_criterion_synthesis as synthesis
from mathos.research import navier_stokes_concentration as concentration
from mathos.research import navier_stokes_relative_energy as relative
from mathos.research import navier_stokes_cascade as cascade
from mathos.research import navier_stokes_nonlocal_pressure as pressure


def _config(initial,viscosity,order,horizon,base_step):
    nu,B=map(rational,(viscosity,base_step))
    T=None if horizon is None else rational(horizon)
    if min(nu,B)<=0 or (T is not None and T<=0) or type(order) is not int or order<1:
        raise ValueError("positive parameters and Wiener order >=1 required")
    return {"initial":cont._rows(local._initial(initial)),"viscosity":str(nu),
            "order":order,"horizon":None if T is None else str(T),"base_step":str(B)}


def _unpair(n):
    if type(n) is not int or n<0:
        raise ValueError("natural candidate index required")
    k=(isqrt(8*n+1)-1)//2
    j=n-k*(k+1)//2
    return k-j,j


def parameters(index):
    """Bijection N -> N^3; signed dyadic radius exponents are decoded separately."""
    degree,rest=_unpair(index)
    shrink,r=_unpair(rest)
    exponent=(r+1)//2 if r%2 else -(r//2)
    return degree,shrink,exponent


def _checked_chain(cfg,steps):
    ch=cont.chain(cfg["initial"],cfg["viscosity"],cfg["order"],steps)
    if ch["status"]!="covered":
        raise ValueError("only fully replayed prefixes are admitted")
    if cfg["horizon"] is not None and unpack(ch["covered_until"])>rational(cfg["horizon"]):
        raise ValueError("prefix exceeds requested horizon")
    return ch


def _assess(cfg,steps,ch,*,synthesized=True):
    initial,nu,s=cfg["initial"],rational(cfg["viscosity"]),cfg["order"]
    T=None if cfg["horizon"] is None else rational(cfg["horizon"])
    t=unpack(ch["covered_until"])
    routes=[]
    mean_zero=(ns._K0,0) not in local._initial(initial)
    success=None
    if mean_zero:
        c=critical.certify(initial,nu,[0,s])
        routes.append({"method":"initial_critical","certificate":c})
        if c["criterion"]["status"]=="critical_small_data":
            success="global_critical"
        elif synthesized:
            refined=synthesis.synthesize(initial,nu,[0,s])
            routes.append({"method":"synthesized_critical","certificate":refined})
            if refined["status"]=="sufficient_criterion_found":
                success="global_synthesized_critical"
        center=cont._endpoint(steps[-1]["approximation"],rational(steps[-1]["horizon"])) if steps else local._initial(initial)
        M=local._bound(center,1,s)+unpack(ch["endpoint_error"])
        # For M<nu/72, B=nu/72+M satisfies both fixed-point tests.
        B=nu/72+M if M<nu/72 else nu/72
        c=cont.global_from_chain(initial,nu,s,steps,ch,B)
        routes.append({"method":"endpoint_wiener","radius":pack(B),"certificate":c})
        if success is None and c["tail"]["status"]=="global_mild_solution":
            success="global_wiener"
    if success is None and T is not None and t==T:
        success="finite_target"
    return {"version":"ns-adaptive-regularity/v2" if synthesized else "ns-adaptive-regularity/v1","configuration":cfg,
            "steps":steps,"chain":ch,"routes":routes,
            "status":success or "prefix_only",
            "unresolved":[] if success else
                ["extend_certified_prefix_or_establish_global_criterion"],
            "assurance":"arithmetic_replay_with_documented_analytic_dependencies"}


def assess(initial,viscosity,order,steps,*,horizon=None,base_step=1):
    cfg=_config(initial,viscosity,order,horizon,base_step)
    return _assess(cfg,steps,_checked_chain(cfg,steps))


def verify(initial,viscosity,order,steps,c,*,horizon=None,base_step=1):
    if type(c) is not dict:
        return False
    try:
        cfg=_config(initial,viscosity,order,horizon,base_step)
        return c==_assess(cfg,steps,_checked_chain(cfg,steps),
                          synthesized=c.get("version")!="ns-adaptive-regularity/v1")
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _proposal(cfg,steps,ch,index):
    degree,shrink,exponent=parameters(index)
    nu=rational(cfg["viscosity"])
    t=unpack(ch["covered_until"])
    T=rational(cfg["base_step"])
    if cfg["horizon"] is not None:
        T=min(T,rational(cfg["horizon"])-t)
    if T<=0:
        raise ValueError("completed horizon")
    H=6*max(Q(1),T/nu)
    T/=4**shrink
    H/=2**shrink
    center=cont._endpoint(steps[-1]["approximation"],rational(steps[-1]["horizon"])) if steps else local._initial(cfg["initial"])
    incoming=unpack(ch["endpoint_error"])
    R=2*incoming+nu/100*Q(2)**exponent
    v=local.taylor(cont._rows(center),nu,degree)
    step={"approximation":v,"horizon":str(T),"radius":str(R),"smoothing":str(H)}
    c=cont.slab(cont._rows(center),incoming,v,nu,T,R,H,cfg["order"])
    return step,c


def diagnostics(initial,viscosity,order,steps,certificate,cutoffs):
    """Read-only evidence on a replayed finite prefix; never extends it."""
    if not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("invalid continuation certificate")
    if type(cutoffs) is not list or len(set(cutoffs))!=len(cutoffs):
        raise ValueError("distinct cutoffs required")
    cuts=[concentration._cutoff(n) for n in cutoffs]
    mean_zero=(ns._K0,0) not in local._initial(initial)
    return {"version":"ns-prefix-diagnostics/v1",
            "covered_until":certificate["covered_until"],
            "integrals":critical.continuation_integrals(initial,viscosity,order,steps,certificate),
            "pressure":pressure.continuation_pressure(initial,viscosity,order,steps,certificate),
            "flux":cascade.continuation_flux(initial,viscosity,order,steps,certificate,cuts),
            "relative":relative.continuation_stability(initial,initial,viscosity,order,steps,certificate),
            "tails":[concentration.continuation_tail(initial,viscosity,order,steps,certificate,n,1,[order])
                     for n in cuts] if mean_zero else [],
            "scope":"certified_finite_prefix_only"}


def verify_diagnostics(initial,viscosity,order,steps,certificate,cutoffs,c):
    try:
        return c==diagnostics(initial,viscosity,order,steps,certificate,cutoffs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _json(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))


class Search:
    """FIFO dovetailing: each successful prefix has its own infinite stream.

    One transaction consumes one attempt, requeues that prefix at the next
    index, and appends an admitted child. No fixed depth or attempt cap.
    A crashed transaction leaves its job available. SQLite is a local
    checkpoint, not a trusted proof store; result() always replays.
    """

    def __init__(self,path,initial,viscosity,order=1,*,horizon=None,base_step=1):
        self.cfg=_config(initial,viscosity,order,horizon,base_step)
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, steps TEXT NOT NULL, candidate TEXT NOT NULL)")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row=self.db.execute("SELECT value FROM meta WHERE key='configuration'").fetchone()
            if row is None:
                self.db.execute("INSERT INTO meta VALUES ('configuration',?)",(_json(self.cfg),))
                self.db.execute("INSERT INTO meta VALUES ('best','[]')")
                self.db.execute("INSERT INTO jobs(steps,candidate) VALUES ('[]','0')")
            elif row[0]!=_json(self.cfg):
                raise ValueError("checkpoint belongs to a different problem")
            self.db.commit()
        except BaseException:
            self.db.rollback()
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def result(self):
        steps=json.loads(self.db.execute("SELECT value FROM meta WHERE key='best'").fetchone()[0])
        return _assess(self.cfg,steps,_checked_chain(self.cfg,steps))

    def step(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            best=self.result()
            if best["status"]!="prefix_only":
                self.db.commit()
                return {"status":"complete","result":best}
            row=self.db.execute("SELECT id,steps,candidate FROM jobs ORDER BY id LIMIT 1").fetchone()
            if row is None:
                raise ValueError("missing search frontier")
            job,encoded,index=row
            steps=json.loads(encoded)
            index=int(index)
            ch=_checked_chain(self.cfg,steps)
            proposal,c=_proposal(self.cfg,steps,ch,index)
            self.db.execute("DELETE FROM jobs WHERE id=?",(job,))
            self.db.execute("INSERT INTO jobs(steps,candidate) VALUES (?,?)",(encoded,str(index+1)))
            accepted=c["status"]=="certified_slab"
            if accepted:
                child=steps+[proposal]
                ch2=_checked_chain(self.cfg,child)
                outcome=_assess(self.cfg,child,ch2)
                if outcome["status"]!="prefix_only" or unpack(ch2["covered_until"])>unpack(best["chain"]["covered_until"]):
                    self.db.execute("UPDATE meta SET value=? WHERE key='best'",(_json(child),))
                if outcome["status"]=="prefix_only":
                    self.db.execute("INSERT INTO jobs(steps,candidate) VALUES (?,'0')",(_json(child),))
            self.db.commit()
            return {"status":"admitted" if accepted else "deferred",
                    "candidate":index,"depth":len(steps),"proposal":proposal,
                    "slab":c,"result":self.result()}
        except BaseException:
            self.db.rollback()
            raise

    def run(self,attempts=None):
        """Lazy generator; optional caller budget only pauses, never refutes."""
        if attempts is not None and (type(attempts) is not int or attempts<0):
            raise ValueError("natural caller budget required")
        count=0
        while attempts is None or count<attempts:
            event=self.step()
            yield event
            count+=1
            if event["result"]["status"]!="prefix_only":
                return
