"""Evidence-aware construction of dependent polynomial dynamics research jobs.

A finite rule registry derives new goals from freshly checked certificates.
It never treats a scheduled goal or historical proof flag as a theorem.
"""
import json

from remetheon.memory.theorem_memory import _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import unified_dynamics as u
from mathos.research import differential_relations as r
from mathos.research import nonlinear_stability as s


_RULES={
    "continuous_invariant":"invariant_to_differential",
    "lyapunov":"lyapunov_to_strict_stability",
    "discrete_closure":"closure_to_linear_invariant",
    "discrete_bridge":"bridge_to_source_invariant",
    "strict_stability":"exact_decay_to_differential",
}
_TARGETS={"continuous_invariant":"differential_relation",
          "lyapunov":"strict_stability","discrete_closure":"discrete_invariant",
          "discrete_bridge":"discrete_invariant","strict_stability":"differential_relation"}
_RANK={"continuous_invariant":0,"lyapunov":0,"discrete_closure":0,"discrete_bridge":0,
       "strict_stability":1,"discrete_invariant":1,"differential_relation":2}


def problem(roots,*,rates=None,powers=None,evidence="exact",max_jobs=128):
    if type(roots) is not list or not roots:
        raise ValueError("nonempty root job roster required")
    if type(max_jobs) is not int or max_jobs<len(roots):
        raise ValueError("job capacity must cover roots")
    if evidence not in ("exact","kernel"):
        raise ValueError("unknown promotion evidence policy")
    for j in roots:
        u._read(j)
    if len({_digest(j) for j in roots})!=len(roots):
        raise ValueError("duplicate root job")
    if rates is None:
        rates=["2","1","1/2"]
    if powers is None:
        powers=[1,2]
    if type(rates) is not list or not rates or type(powers) is not list or not powers:
        raise ValueError("nonempty finite rate and power rosters required")
    qs=[s._positive(a) for a in rates]
    ks=[s._exponent(k) for k in powers]
    if len(set(qs))!=len(qs) or len(set(ks))!=len(ks):
        raise ValueError("duplicate promotion parameter")
    return json.loads(_json({"version":"autonomous-dynamics-theory/v1",
        "roots":roots,"rates":[str(q) for q in sorted(qs,reverse=True)],
        "powers":sorted(ks),"evidence":evidence,"max_jobs":max_jobs}))


def _read(p):
    fields={"version","roots","rates","powers","evidence","max_jobs"}
    if type(p) is not dict or set(p)!=fields:
        raise ValueError("invalid theory problem")
    if _json(problem(p["roots"],rates=p["rates"],powers=p["powers"],
                     evidence=p["evidence"],max_jobs=p["max_jobs"]))!=_json(p):
        raise ValueError("noncanonical theory problem")


def _derive(p,j,item):
    """Generate goals, not evidence; caller must freshly verify the premise."""
    kind,inputs,native=u._unwrap(j,item)
    if kind=="continuous_invariant":
        return [u.job("differential_relation",r.problem(inputs,native["polynomial"]))]
    if kind=="lyapunov":
        return [u.job("strict_stability",s.problem(inputs["field"],native,p["rates"],power=k))
                for k in p["powers"]]
    if kind=="discrete_closure":
        return [u.job("discrete_invariant",native["linear_system"])]
    if kind=="discrete_bridge":
        return [u.job("discrete_invariant",inputs["source"])]
    if kind=="strict_stability" and native["power"]==1 and not native["residual"]:
        # Equality -Lie_F V=beta V, not just an inequality, gives an
        # annihilator of the energy observable. Still discover/replay it
        # through the native differential engine rather than assert it.
        return [u.job("differential_relation",r.problem(inputs["field"],native["lyapunov"]["polynomial"]))]
    return []


class AutonomousTheory:
    """Single trusted local writer; bounded roster, fair durable lane rotation."""
    def __init__(self,memory,p):
        self.memory,self.db=memory,memory.db
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        _read(p)
        self.problem=json.loads(_json(p))
        self.project=_digest(p)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS dynamics_theory_project (
            id TEXT PRIMARY KEY, turn INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS dynamics_theory_job (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            id TEXT NOT NULL, body TEXT NOT NULL, root INTEGER NOT NULL,
            UNIQUE(project,id));
        CREATE TABLE IF NOT EXISTS dynamics_theory_lane (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            job TEXT NOT NULL, mode TEXT NOT NULL, last_turn INTEGER NOT NULL,
            harvested INTEGER NOT NULL, UNIQUE(project,job,mode));
        CREATE TABLE IF NOT EXISTS dynamics_theory_edge (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            parent TEXT NOT NULL, candidate TEXT NOT NULL, child TEXT NOT NULL,
            rule TEXT NOT NULL, evidence TEXT NOT NULL,
            UNIQUE(project,parent,candidate,child,rule));
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO dynamics_theory_project VALUES (?,0)",(self.project,))
            for j in self.problem["roots"]:
                self._insert_job(j,True,-1)

    def _insert_job(self,j,root,turn):
        jid=_digest(j)
        cur=self.db.execute("""INSERT OR IGNORE INTO dynamics_theory_job
            (project,id,body,root) VALUES (?,?,?,?)""",
            (self.project,jid,_json(j),int(root)))
        row=self.db.execute("SELECT body,root FROM dynamics_theory_job WHERE project=? AND id=?",
                            (self.project,jid)).fetchone()
        if row is None or row[0]!=_json(j) or (root and not row[1]):
            raise ValueError("job identity mismatch")
        if cur.rowcount:
            for mode in (["discover","promote"] if j["kind"] in _RULES else ["discover"]):
                self.db.execute("""INSERT INTO dynamics_theory_lane
                    (project,job,mode,last_turn,harvested) VALUES (?,?,?,?,0)""",
                    (self.project,jid,mode,turn))
        return jid,bool(cur.rowcount)

    def _job(self,jid):
        row=self.db.execute("SELECT body,root FROM dynamics_theory_job WHERE project=? AND id=?",
                            (self.project,jid)).fetchone()
        if row is None:
            raise ValueError("unknown theory job")
        j=json.loads(row[0])
        if _digest(j)!=jid or row[1] not in (0,1):
            raise ValueError("stored job binding mismatch")
        u._read(j)
        return j,bool(row[1])

    def _agenda(self,j):
        # A singleton native agenda is stable even as the theory roster grows.
        return u.UnifiedDynamics(self.memory,[j])

    def _agenda_id(self,j):
        return _digest({"version":"unified-dynamics-agenda/v1","jobs":[j]})

    def _candidate(self,j,rid):
        row=self.db.execute("""SELECT body FROM unified_dynamics_item
            WHERE project=? AND job=? AND id=?""",
            (self._agenda_id(j),_digest(j),rid)).fetchone()
        if row is None:
            raise ValueError("missing premise candidate")
        item=json.loads(row[0])
        if _digest(item)!=rid:
            raise ValueError("candidate digest mismatch")
        return item

    def _evidence(self,j,item,work_cap,check_cap):
        checked=u.verify(j,item,work_cap=work_cap)
        if checked["status"]!=u._KINDS[j["kind"]][3]:
            return checked
        if self.problem["evidence"]=="kernel":
            proof=u.prove(self.memory,j,item,work_cap=work_cap,check_cap=check_cap)
            if proof["status"]!=u._KINDS[j["kind"]][4]:
                return proof
            return {"status":"premise_checked","policy":"kernel","native_result":proof}
        return {"status":"premise_checked","policy":"exact","native_result":checked}

    def _edge_check(self,parent,rid,child,rule,work_cap,check_cap):
        j,_=self._job(parent)
        target,_=self._job(child)
        # Strictly increasing kind ranks bound recursive replay and reject cycles,
        # even if a stored dependency is malformed.
        if (_RULES.get(j["kind"])!=rule or _TARGETS.get(j["kind"])!=target["kind"]
                or _RANK[j["kind"]]>=_RANK[target["kind"]]):
            raise ValueError("invalid typed dependency")
        gate=self._gate(parent,work_cap,check_cap)
        if gate["status"] not in ("root","premise_checked"):
            return {"status":"dependency_blocked","premise":gate}
        item=self._candidate(j,rid)
        result=self._evidence(j,item,work_cap,check_cap)
        if result["status"]!="premise_checked":
            return result
        children=_derive(self.problem,j,item)
        if not any(_json(c)==_json(target) for c in children):
            raise ValueError("derived job mismatch")
        return result

    def _gate(self,jid,work_cap,check_cap):
        j,root=self._job(jid)
        if root:
            return {"status":"root"}
        row=self.db.execute("""SELECT parent,candidate,rule FROM dynamics_theory_edge
            WHERE project=? AND child=? ORDER BY seq LIMIT 1""",
            (self.project,jid)).fetchone()
        if row is None:
            raise ValueError("derived job missing origin")
        return self._edge_check(row[0],row[1],jid,row[2],work_cap,check_cap)

    def _promote(self,jid,lane,previous,turn,work_cap,check_cap):
        j,_=self._job(jid)
        rule=_RULES.get(j["kind"])
        if rule is None:
            raise ValueError("invalid promotion lane")
        gate=self._gate(jid,work_cap,check_cap)
        if gate["status"] not in ("root","premise_checked"):
            return {"status":"dependency_blocked","premise":gate}
        # Ensure native tables exist even if a prior discovery was interrupted.
        self._agenda(j)
        row=self.db.execute("""SELECT seq,id,body FROM unified_dynamics_item
            WHERE project=? AND job=? AND seq>? ORDER BY seq LIMIT 1""",
            (self._agenda_id(j),jid,previous)).fetchone()
        if row is None:
            return {"status":"idle"}
        seq,rid,raw=row
        item=json.loads(raw)
        if _digest(item)!=rid:
            raise ValueError("premise digest mismatch")
        evidence=self._evidence(j,item,work_cap,check_cap)
        if evidence["status"]!="premise_checked":
            return evidence
        children=_derive(self.problem,j,item)
        ids={_digest(c) for c in children}
        existing={x[0] for x in self.db.execute(
            "SELECT id FROM dynamics_theory_job WHERE project=?",(self.project,))}
        if len(existing|ids)>self.problem["max_jobs"]:
            return {"status":"capacity_reached","candidate":rid}
        created=[]
        with self.db:
            for child in children:
                cid,new=self._insert_job(child,False,turn)
                self.db.execute("""INSERT OR IGNORE INTO dynamics_theory_edge
                    (project,parent,candidate,child,rule,evidence) VALUES (?,?,?,?,?,?)""",
                    (self.project,jid,rid,cid,rule,evidence["policy"]))
                if new:
                    created.append(cid)
            cur=self.db.execute("""UPDATE dynamics_theory_lane SET harvested=?
                WHERE project=? AND seq=? AND harvested=?""",
                (seq,self.project,lane,previous))
            if cur.rowcount!=1:
                raise ValueError("promotion cursor changed")
        return {"status":"promoted" if children else "no_applicable_rule","candidate":rid,"rule":rule,
                "children":sorted(ids),"new_jobs":created,"evidence":evidence["policy"]}

    def _turn(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT turn FROM dynamics_theory_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None or type(row[0]) is not int or row[0]<0:
            raise ValueError("invalid theory cursor")
        return row[0]

    def snapshot(self):
        turn=self._turn()
        count,roots=self.db.execute("""SELECT COUNT(*),SUM(root) FROM dynamics_theory_job
            WHERE project=?""",(self.project,)).fetchone()
        edges=self.db.execute("SELECT COUNT(*) FROM dynamics_theory_edge WHERE project=?",
                              (self.project,)).fetchone()[0]
        return {"project":self.project,"dispatches":turn,"jobs":count,"roots":roots,
                "derived_jobs":count-roots,"historical_edges":edges,
                "evidence_policy":self.problem["evidence"]}

    def jobs(self):
        for jid,raw,root in self.db.execute("""SELECT id,body,root FROM dynamics_theory_job
            WHERE project=? ORDER BY seq""",(self.project,)):
            yield {"id":jid,"job":json.loads(raw),"root":bool(root)}

    def dependencies(self):
        for parent,rid,child,rule,evidence in self.db.execute("""SELECT parent,candidate,child,rule,evidence
            FROM dynamics_theory_edge WHERE project=? ORDER BY seq""",(self.project,)):
            yield {"parent":parent,"candidate":rid,"child":child,"rule":rule,
                   "historical_evidence":evidence}

    def step(self,*,work_cap,check_cap=0):
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
            lane=None
            try:
                charge_work(1)
                turn=self._turn()
                seq,jid,mode,previous=self.db.execute("""SELECT seq,job,mode,harvested
                    FROM dynamics_theory_lane WHERE project=? ORDER BY last_turn,seq LIMIT 1""",
                    (self.project,)).fetchone()
                lane=[mode,jid]
                with self.db:
                    cur=self.db.execute("UPDATE dynamics_theory_project SET turn=? WHERE id=? AND turn=?",
                                        (turn+1,self.project,turn))
                    if cur.rowcount!=1:
                        raise ValueError("theory cursor changed")
                    self.db.execute("UPDATE dynamics_theory_lane SET last_turn=? WHERE project=? AND seq=?",
                                    (turn,self.project,seq))
                if mode=="promote":
                    result=self._promote(jid,seq,previous,turn,work_cap,check_cap)
                elif mode=="discover":
                    gate=self._gate(jid,work_cap,check_cap)
                    if gate["status"] in ("root","premise_checked"):
                        j,_=self._job(jid)
                        native=self._agenda(j).step(work_cap=work_cap,check_cap=check_cap)
                        # Preserve the nested agenda receipt and expose its actual
                        # status consistently with promotion and blocked lanes.
                        result={**native,"status":native["result"]["status"]}
                    else:
                        result={"status":"dependency_blocked","premise":gate}
                else:
                    raise ValueError("unknown theory lane")
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except u._ERRORS as exc:
                result={"status":"rejected","reason":str(exc)}
            usage=grant.snapshot()
        return {"version":"dynamics-theory-event/v1","project":self.project,"lane":lane,
                "result":result,"usage":usage}

    def candidates(self,jid):
        j,_=self._job(jid)
        yield from self._agenda(j).candidates(jid)

    def replay_dependency(self,parent,rid,child,rule,*,work_cap,check_cap=0):
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
            try:
                charge_work(1)
                row=self.db.execute("""SELECT 1 FROM dynamics_theory_edge
                    WHERE project=? AND parent=? AND candidate=? AND child=? AND rule=?""",
                    (self.project,parent,rid,child,rule)).fetchone()
                if row is None:
                    raise ValueError("unknown dependency")
                result=self._edge_check(parent,rid,child,rule,work_cap,check_cap)
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except u._ERRORS as exc:
                result={"status":"rejected","reason":str(exc)}
            usage=grant.snapshot()
        return {**result,"usage":usage}

    def replay(self,jid,rid,*,work_cap,check_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
            try:
                charge_work(1)
                gate=self._gate(jid,work_cap,check_cap)
                if gate["status"] not in ("root","premise_checked"):
                    result={"status":"dependency_blocked","premise":gate}
                else:
                    j,_=self._job(jid)
                    result=u.prove(self.memory,j,self._candidate(j,rid),
                                   work_cap=work_cap,check_cap=check_cap)
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except u._ERRORS as exc:
                result={"status":"rejected","reason":str(exc)}
            usage=grant.snapshot()
        return {**result,"usage":usage}
