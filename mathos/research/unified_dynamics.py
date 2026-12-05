"""Typed unified agenda for existing rational polynomial dynamics engines.

Native semantics and certificate assurance remain separate. This module
dispatches a caller-supplied roster; it does not invent systems or goals.
"""
import json

from remetheon.memory.theorem_memory import _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import polynomial_conservation as d
from mathos.research import continuous_invariants as c
from mathos.research import invariant_transport as t
from mathos.research import polynomial_bridge_discovery as b
from mathos.research import observable_closure as o
from mathos.research import differential_relations as r
from mathos.research import lyapunov_synthesis as l
from mathos.research import nonlinear_stability as s
from mathos.research.operator_algebra import _decode, _encode


# The tags are deliberately distinct even when native schemas share fields.
_KINDS={
    "discrete_invariant": (d.ConservationResearch,d.verify,d.prove,"invariant_checked","kernel_checked"),
    "continuous_invariant": (c.ContinuousInvariantResearch,c.verify,c.prove,"invariant_checked","kernel_checked"),
    "discrete_bridge": (b.BridgeResearch,b.verify,b.prove,"bridge_checked","kernel_checked_bridge"),
    "discrete_closure": (o.ObservableClosure,o.verify,o.prove,"closure_checked","kernel_checked_bridge"),
    "differential_relation": (r.DifferentialRelationResearch,r.verify,r.prove,"relation_checked","kernel_checked"),
    "lyapunov": (l.LyapunovResearch,l.verify,l.prove,"lyapunov_checked","kernel_checked_identities"),
    "strict_stability": (s.StabilityResearch,s.verify,s.prove,"strict_dissipation_checked","kernel_checked_identities"),
}
_STREAMS={"discrete_invariant":"conservation_candidate",
          "continuous_invariant":"continuous_invariant_candidate",
          "discrete_bridge":"linear_bridge_candidate"}
_ERRORS=(ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError)


def observable_action(system,polynomial):
    """Apply the native generator: pullback for a map, Lie derivative for a flow."""
    if type(system) is not dict:
        raise ValueError("invalid system")
    if system.get("version")=="rational-polynomial-vector-field/v1":
        return c.lie_derivative(system,polynomial)
    n,f=d._read(system)
    charge_work(len(polynomial)+1)
    return _encode(t._compose(_decode(polynomial,n),f,n))


def job(kind,inputs):
    """Canonical job binding. Input is the native problem, except bridge pairs."""
    if type(kind) is not str or kind not in _KINDS:
        raise ValueError("unknown dynamics job kind")
    if kind=="discrete_invariant":
        d._read(inputs)
    elif kind=="continuous_invariant":
        c._read(inputs)
    elif kind=="discrete_bridge":
        if type(inputs) is not dict or set(inputs)!={"target","source"}:
            raise ValueError("bridge endpoints required")
        b._inputs(inputs["target"],inputs["source"])
    elif kind=="discrete_closure":
        o._read(inputs)
    elif kind=="differential_relation":
        r._read(inputs)
    elif kind=="lyapunov":
        l._template(inputs)
    else:
        if type(inputs) is not dict or set(inputs)!={"version","field","lyapunov","rates","power"}:
            raise ValueError("invalid stability problem")
        if _json(s.problem(inputs["field"],inputs["lyapunov"],inputs["rates"],
                           power=inputs["power"]))!=_json(inputs):
            raise ValueError("noncanonical stability problem")
    return json.loads(_json({"version":"unified-dynamics-job/v1","kind":kind,"inputs":inputs}))


def _read(j):
    if type(j) is not dict or set(j)!={"version","kind","inputs"}:
        raise ValueError("invalid dynamics job")
    if _json(job(j["kind"],j["inputs"]))!=_json(j):
        raise ValueError("job binding mismatch")
    return j["kind"],j["inputs"]


def _args(kind,p):
    if kind=="discrete_bridge":
        return [p["target"],p["source"]]
    if kind in ("lyapunov","strict_stability"):
        return [p["field"]]
    return [p]


def envelope(j,item):
    _read(j)
    if type(item) is not dict:
        raise ValueError("native certificate required")
    return json.loads(_json({"version":"unified-dynamics-certificate/v1",
                            "job":_digest(j),"kind":j["kind"],"native":item}))


def _unwrap(j,item):
    kind,p=_read(j)
    if (type(item) is not dict or set(item)!={"version","job","kind","native"}
            or _json(envelope(j,item["native"]))!=_json(item)):
        raise ValueError("certificate/job binding mismatch")
    return kind,p,item["native"]


def _verify(j,item,work_cap):
    kind,p,native=_unwrap(j,item)
    result=_KINDS[kind][1](*_args(kind,p),native,work_cap=work_cap)
    if result["status"]==_KINDS[kind][3]:
        # Stability rate search has a narrower contract than the native verifier.
        if kind=="strict_stability" and (native["lyapunov"]!=p["lyapunov"]
                or native["power"]!=p["power"] or native["rate"] not in p["rates"]):
            return {"status":"rejected","reason":"outside stability job"}
        # Lyapunov native verification accepts arbitrary witnesses; require the
        # polynomial itself to lie in the declared finite diagonal template.
        if kind=="lyapunov":
            v=_decode(native["polynomial"],p["field"]["dimension"])
            keys={tuple(2*a for a in m) for m in p["monomials"]}
            if set(v)!=keys or any(a.denominator!=1 or not 1<=a<=p["max_weight"] for a in v.values()):
                return {"status":"rejected","reason":"outside Lyapunov template"}
    return result


def verify(j,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            charge_work(1)
            native=_verify(j,item,work_cap)
            result={"status":native["status"],"native_result":native}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except _ERRORS as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def prove(memory,j,item,*,work_cap,check_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        try:
            charge_work(1)
            kind,p,native=_unwrap(j,item)
            checked=_verify(j,item,work_cap)
            if checked["status"]!=_KINDS[kind][3]:
                result={"status":checked["status"],"native_result":checked}
            else:
                fn=_KINDS[kind][2]
                args=_args(kind,p)
                if kind=="discrete_closure":
                    result=fn(*args,native,memory,work_cap=work_cap,check_cap=check_cap)
                else:
                    result=fn(memory,*args,native,work_cap=work_cap,check_cap=check_cap)
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except _ERRORS as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


class UnifiedDynamics:
    """Round-robin native discovery, recoverable stream harvest and proof lanes."""
    def __init__(self,memory,jobs):
        self.memory,self.db=memory,memory.db
        if self.db.in_transaction or type(jobs) is not list or not jobs:
            raise ValueError("idle memory and nonempty job roster required")
        self.jobs={}
        for j in jobs:
            _read(j)
            jid=_digest(j)
            if jid in self.jobs:
                raise ValueError("duplicate job")
            self.jobs[jid]=json.loads(_json(j))
        self.project=_digest({"version":"unified-dynamics-agenda/v1","jobs":jobs})
        self.engines={}
        self.lanes=[]
        for jid,j in self.jobs.items():
            kind,p=j["kind"],j["inputs"]
            args=_args(kind,p) if kind=="discrete_bridge" else [p]
            self.engines[jid]=_KINDS[kind][0](memory,*args)
            self.lanes.append(("discover",jid))
            if kind in _STREAMS:
                self.lanes.append(("harvest",jid))
            self.lanes.append(("prove",jid))
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS unified_dynamics_project (
            id TEXT PRIMARY KEY, cursor INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS unified_dynamics_job (
            project TEXT NOT NULL, job TEXT NOT NULL, harvested INTEGER NOT NULL,
            done INTEGER NOT NULL, PRIMARY KEY(project,job));
        CREATE TABLE IF NOT EXISTS unified_dynamics_item (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            job TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL,
            state TEXT NOT NULL, attempts INTEGER NOT NULL, last_turn INTEGER NOT NULL,
            proof TEXT, UNIQUE(project,job,id));
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO unified_dynamics_project VALUES (?,0)",(self.project,))
            for jid in self.jobs:
                self.db.execute("INSERT OR IGNORE INTO unified_dynamics_job VALUES (?,?,0,0)",
                                (self.project,jid))

    def _cursor(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT cursor FROM unified_dynamics_project WHERE id=?",(self.project,)).fetchone()
        if row is None or type(row[0]) is not int or row[0]<0:
            raise ValueError("invalid agenda cursor")
        return row[0]

    def _state(self,jid):
        row=self.db.execute("SELECT harvested,done FROM unified_dynamics_job WHERE project=? AND job=?",
                            (self.project,jid)).fetchone()
        if row is None or type(row[0]) is not int or row[0]<0 or row[1] not in (0,1):
            raise ValueError("invalid job state")
        return row

    def _insert(self,jid,item,turn):
        wrapped=envelope(self.jobs[jid],item)
        rid=_digest(wrapped)
        cur=self.db.execute("""INSERT OR IGNORE INTO unified_dynamics_item
            (project,job,id,body,state,attempts,last_turn,proof) VALUES (?,?,?,?,'pending',0,?,NULL)""",
            (self.project,jid,rid,_json(wrapped),turn))
        row=self.db.execute("SELECT body FROM unified_dynamics_item WHERE project=? AND job=? AND id=?",
                            (self.project,jid,rid)).fetchone()
        if row!=(_json(wrapped),):
            raise ValueError("candidate identity mismatch")
        return rid,bool(cur.rowcount)

    def _discover(self,jid,turn,work_cap):
        _,done=self._state(jid)
        if done:
            return {"status":"idle"}
        result=self.engines[jid].step(work_cap=work_cap)
        kind=self.jobs[jid]["kind"]
        if kind not in _STREAMS and result["status"] in ("closed","found","exhausted"):
            item=result.get("certificate")
            if result["status"]=="exhausted":
                if item is not None:
                    return {"status":"rejected","reason":"exhaustion returned a certificate"}
            else:
                if item is None:
                    return {"status":"rejected","reason":"terminal discovery missing certificate"}
                wrapped=envelope(self.jobs[jid],item)
                checked=verify(self.jobs[jid],wrapped,work_cap=work_cap)
                if checked["status"]!=_KINDS[kind][3]:
                    # Do not mark done: the native terminal checkpoint can
                    # be replayed on the next discovery lane after deferral.
                    return checked
            with self.db:
                if item is not None:
                    rid,_=self._insert(jid,item,turn)
                    result={**result,"candidate_id":rid}
                self.db.execute("UPDATE unified_dynamics_job SET done=1 WHERE project=? AND job=?",
                                (self.project,jid))
        return result

    def _harvest(self,jid,turn,work_cap):
        previous,_=self._state(jid)
        table=_STREAMS[self.jobs[jid]["kind"]]
        row=self.db.execute("SELECT seq,body FROM "+table+" WHERE project=? AND seq>? ORDER BY seq LIMIT 1",
                            (self.engines[jid].project,previous)).fetchone()
        if row is None:
            return {"status":"idle"}
        seq,raw=row
        item=json.loads(raw)
        wrapped=envelope(self.jobs[jid],item)
        checked=verify(self.jobs[jid],wrapped,work_cap=work_cap)
        if checked["status"]!=_KINDS[self.jobs[jid]["kind"]][3]:
            return checked
        with self.db:
            rid,new=self._insert(jid,item,turn)
            cur=self.db.execute("UPDATE unified_dynamics_job SET harvested=? WHERE project=? AND job=? AND harvested=?",
                                (seq,self.project,jid,previous))
            if cur.rowcount!=1:
                raise ValueError("harvest cursor changed")
        return {"status":"harvested" if new else "duplicate","candidate_id":rid}

    def _proof(self,jid,turn,work_cap,check_cap):
        if not check_cap:
            return {"status":"deferred","reason":"no_checker_grant"}
        row=self.db.execute("""SELECT seq,id,body FROM unified_dynamics_item
            WHERE project=? AND job=? AND state='pending' ORDER BY last_turn,seq LIMIT 1""",
            (self.project,jid)).fetchone()
        if row is None:
            return {"status":"idle"}
        seq,rid,raw=row
        item=json.loads(raw)
        if _digest(item)!=rid:
            raise ValueError("stored candidate digest mismatch")
        result=prove(self.memory,self.jobs[jid],item,work_cap=work_cap,check_cap=check_cap)
        state=("proved" if result["status"]==_KINDS[self.jobs[jid]["kind"]][4]
               else "rejected" if result["status"]=="rejected" else "pending")
        with self.db:
            self.db.execute("""UPDATE unified_dynamics_item SET state=?,attempts=attempts+1,last_turn=?,proof=?
                WHERE project=? AND seq=?""",(state,turn,result.get("proof"),self.project,seq))
        return {**result,"candidate_id":rid}

    def snapshot(self):
        turn=self._cursor()
        counts=dict(self.db.execute("SELECT state,COUNT(*) FROM unified_dynamics_item WHERE project=? GROUP BY state",
                                    (self.project,)))
        return {"project":self.project,"dispatches":turn,
                "next_lane":list(self.lanes[turn%len(self.lanes)]),"historical_counts":counts}

    def step(self,*,work_cap,check_cap=0):
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
            lane=None
            try:
                charge_work(1)
                turn=self._cursor()
                mode,jid=self.lanes[turn%len(self.lanes)]
                lane=[mode,jid]
                # Rotate before native calls. Native terminal certificates are
                # replayable and stream harvest cursors recover missed results.
                with self.db:
                    cur=self.db.execute("UPDATE unified_dynamics_project SET cursor=? WHERE id=? AND cursor=?",
                                        (turn+1,self.project,turn))
                    if cur.rowcount!=1:
                        raise ValueError("agenda cursor changed")
                if mode=="discover":
                    result=self._discover(jid,turn,work_cap)
                elif mode=="harvest":
                    result=self._harvest(jid,turn,work_cap)
                else:
                    result=self._proof(jid,turn,work_cap,check_cap)
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=grant.snapshot()
        return {"version":"unified-dynamics-event/v1","project":self.project,
                "lane":lane,"result":result,"usage":usage}

    def candidates(self,jid):
        if jid not in self.jobs:
            raise ValueError("unknown job")
        for rid,raw,state,attempts,proof in self.db.execute("""SELECT id,body,state,attempts,proof
            FROM unified_dynamics_item WHERE project=? AND job=? ORDER BY seq""",(self.project,jid)):
            yield {"id":rid,"certificate":json.loads(raw),"historical_state":state,
                   "attempts":attempts,"proof":proof}

    def replay(self,jid,rid,*,work_cap,check_cap):
        if jid not in self.jobs:
            raise ValueError("unknown job")
        row=self.db.execute("SELECT body FROM unified_dynamics_item WHERE project=? AND job=? AND id=?",
                            (self.project,jid,rid)).fetchone()
        if row is None:
            raise ValueError("unknown candidate")
        item=json.loads(row[0])
        if _digest(item)!=rid:
            raise ValueError("stored candidate digest mismatch")
        return prove(self.memory,self.jobs[jid],item,work_cap=work_cap,check_cap=check_cap)
