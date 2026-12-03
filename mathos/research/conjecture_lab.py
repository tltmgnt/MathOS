"""Persistent counterexample-guided conjecture search.

All proofs and checked counterinstances use the existing pinned theorem
memory. Sample observations, guard proposals and novelty hints are not
formal evidence. Single writer; no fixed candidate or sample ceiling.
"""
import json

from remetheon.memory.adaptive_research import AdaptiveResearch
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _contract, _digest, _json, _append,
)
from remetheon.memory.theorem_schema import alpha_equal, match_schema
from remetheon.memory.theory_discovery import generalize_scoped
from mathos.research import nat_conjectures as nat


def screen(memory,graph,*,profile=INIT_PROFILE):
    """Screen local verified knowledge, not the entire mathematical literature.

    A schema match is only a syntactic hint; a checked alpha match is
    known up to renaming. Absence of matches never establishes novelty.
    """
    _contract(profile,graph)
    for rid,_ in memory.candidates(graph,profile=profile):
        try:
            record=memory._load(rid)
            if alpha_equal(record["graph"],graph,profile=profile):
                item=memory.replay(rid)
                return {"status":"known_alpha","record":item["id"]}
        except (ValueError,ReplayFailure):
            continue
    for rid in memory.schema_candidates(profile=profile):
        try:
            record=memory._load(rid)
            if match_schema(record["graph"],graph,profile=profile) is not None:
                memory.replay(rid)
                return {"status":"schema_match_hint","record":rid}
        except (ValueError,ReplayFailure):
            continue
    return {"status":"no_local_match","record":None}


def generalize_verified(memory,left,right,domain,*,profile=INIT_PROFILE):
    """Create an unproved generalized obligation from two replayed theorems."""
    items=[memory.replay(rid) for rid in (left,right)]
    if any(item["record"]["profile"]!=profile for item in items):
        raise ValueError("cross-profile generalization")
    result=generalize_scoped(*(item["record"]["graph"] for item in items),
                             domain,profile=profile)
    return {**result,"sources":[left,right],"profile":profile,
            "screen":screen(memory,result["graph"],profile=profile)}


def implication(a,b,*,profile=INIT_PROFILE):
    """Construct a strength-comparison obligation; not an asserted entailment."""
    _contract(profile,a)
    _contract(profile,b)
    nodes=[]
    x,y=_append(nodes,a),_append(nodes,b)
    nodes.append({"op":"arrow","left":x,"right":y})
    result={"nodes":nodes,"root":len(nodes)-1}
    _contract(profile,result)
    return result


class ConjectureLab:
    def __init__(self,memory,name,universe,*,profile=INIT_PROFILE):
        if type(name) is not str or not name.strip():
            raise ValueError("project name required")
        self.memory,self.db,self.profile=memory,memory.db,profile
        self.u=nat._read(universe)
        # Validate the profile even before generating the first relation.
        _contract(profile,{"nodes":[{"op":"const","name":"True"}],"root":0})
        self.project=_digest({"version":"nat-cegis/v2","name":name,
                              "profile":profile,"universe":self.u})
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS conjecture_sample (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            id TEXT NOT NULL, body TEXT NOT NULL, UNIQUE(project,id)
        );
        CREATE TABLE IF NOT EXISTS conjecture_candidate (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            id TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL,
            proof TEXT, witness TEXT, novelty TEXT,
            UNIQUE(project,id)
        );
        CREATE INDEX IF NOT EXISTS conjecture_ready
            ON conjecture_candidate(project,status,seq);
        CREATE TABLE IF NOT EXISTS conjecture_edge (
            project TEXT NOT NULL, parent TEXT NOT NULL, child TEXT NOT NULL,
            PRIMARY KEY(project,parent,child)
        );
        """)

    def add_sample(self,assignment):
        a=nat._assignment(self.u,assignment)[:]
        rid=_digest(a)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO conjecture_sample(project,id,body) VALUES (?,?,?)",
                            (self.project,rid,_json(a)))
        return rid

    def samples(self):
        for rid,raw in self.db.execute("""SELECT id,body FROM conjecture_sample
                WHERE project=? ORDER BY seq""",(self.project,)):
            a=nat._assignment(self.u,json.loads(raw))
            if _digest(a)!=rid:
                raise ValueError("corrupt sample")
            yield a

    def sample_more(self,count):
        """Resume fair enumeration by skipping previously persisted assignments."""
        if type(count) is not int or count<0:
            raise ValueError("invalid sample count")
        if count==0:
            return
        existing={_digest(a) for a in self.samples()}
        for a in nat.assignments(self.u["variables"]):
            if _digest(a) in existing:
                continue
            self.add_sample(a)
            yield a
            count-=1
            if not count:
                return

    def _insert(self,c):
        c=nat._law(self.u,c)
        rid=_digest(c)
        self.db.execute("""INSERT OR IGNORE INTO conjecture_candidate
            (project,id,body,status) VALUES (?,?,?,'queued')""",
            (self.project,rid,_json(c)))
        return rid

    def propose(self,c):
        with self.db:
            return self._insert(c)

    def generate(self):
        """Lazily propose candidate relations supported by at least one sample."""
        for c in nat.proposals(self.u,self.samples()):
            yield self.propose(c)

    def _load(self,rid):
        row=self.db.execute("""SELECT body,status,proof,witness,novelty FROM conjecture_candidate
            WHERE project=? AND id=?""",(self.project,rid)).fetchone()
        if row is None:
            raise ValueError("unknown conjecture")
        raw,status,proof,witness,novelty=row
        c=nat._law(self.u,json.loads(raw))
        if _digest(c)!=rid:
            raise ValueError("corrupt conjecture identity")
        return c,status,proof,json.loads(witness) if witness else None,json.loads(novelty) if novelty else None

    def _checked(self,rid,goal):
        item=self.memory.replay(rid)
        claim=_contract(self.profile,goal)
        if any(item["evidence"].get(k)!=v for k,v in claim.items()):
            raise ValueError("wrong conjecture evidence")
        return item

    def _record(self,rid,status,proof=None,witness=None,novelty=None):
        with self.db:
            self.db.execute("""UPDATE conjecture_candidate SET status=?,proof=?,witness=?,
                novelty=COALESCE(?,novelty) WHERE project=? AND id=?""",
                (status,proof,None if witness is None else _json(witness),
                 None if novelty is None else _json(novelty),self.project,rid))
        return {"id":rid,"status":status,"proof":proof,"witness":witness}

    def status(self,rid):
        c,status,proof,witness,novelty=self._load(rid)
        if status in ("proved","counterinstance_checked"):
            try:
                if status=="proved":
                    if witness is not None:
                        raise ValueError("unexpected witness")
                    goal=nat.graph(self.u,c,profile=self.profile)
                else:
                    obs=nat.observe(self.u,c,witness)
                    if not obs["applicable"] or obs["conclusion"]:
                        raise ValueError("invalid counterinstance")
                    goal=nat.graph(self.u,c,assignment=witness,negate=True,profile=self.profile)
                self._checked(proof,goal)
            except (ValueError,ReplayFailure,TypeError,KeyError):
                status,proof="verification_deferred",None
        return {"id":rid,"law":c,"status":status,"proof":proof,"witness":witness,
                "screen":novelty}

    def step(self):
        row=self.db.execute("""SELECT id FROM conjecture_candidate WHERE project=?
            AND status IN ('queued','searching') ORDER BY CASE status WHEN 'queued' THEN 0 ELSE 1 END,seq
            LIMIT 1""",(self.project,)).fetchone()
        if row is None:
            return {"status":"frontier_idle"}
        rid=row[0]
        c,_,_,_,novelty=self._load(rid)
        goal=nat.graph(self.u,c,profile=self.profile)
        for a in self.samples():
            obs=nat.observe(self.u,c,a)
            if obs["applicable"] and not obs["conclusion"]:
                instance=nat.graph(self.u,c,assignment=a,negate=True,profile=self.profile)
                try:
                    proof=self.memory.admit(instance,{"kind":"strategy","strategy":"decide"},
                                            profile=self.profile)
                    self._checked(proof,instance)
                except ReplayFailure as exc:
                    return {**self._record(rid,"deferred",witness=a),"diagnostic":exc.report}
                except ValueError as exc:
                    return {**self._record(rid,"deferred",witness=a),"diagnostic":str(exc)}
                return self._record(rid,"counterinstance_checked",proof=proof,witness=a)
        if novelty is None:
            novelty=screen(self.memory,goal,profile=self.profile)
            # Store the pre-search screen; do not describe post-proof matches
            # in the same memory as evidence of prior knowledge.
            self._record(rid,"searching",novelty=novelty)
        session=AdaptiveResearch(self.memory,goal,profile=self.profile)
        try:
            event=session.step()
            if event["status"]=="proved":
                self._checked(event["proof"],goal)
                return self._record(rid,"proved",proof=event["proof"])
            if event["status"] in ("deferred","unresolved"):
                return self._record(rid,event["status"])
            # Rotate searching candidates for fair continuation.
            with self.db:
                # Keep the immutable body/ID; round-robin by moving the row.
                self.db.execute("""UPDATE conjecture_candidate SET seq=
                    (SELECT COALESCE(MAX(seq),0)+1 FROM conjecture_candidate)
                    WHERE project=? AND id=?""",(self.project,rid))
            return self._record(rid,"searching")
        except (ReplayFailure,ValueError):
            return self._record(rid,"deferred")

    def expand(self,rid):
        """Generate new hypotheses only from a freshly checked counterinstance."""
        result=self.status(rid)
        if result["status"]!="counterinstance_checked":
            raise ValueError("checked counterinstance required")
        for c in nat.refinements(self.u,result["law"],self.samples()):
            with self.db:
                child=self._insert(c)
                self.db.execute("INSERT OR IGNORE INTO conjecture_edge VALUES (?,?,?)",
                                (self.project,rid,child))
            yield child

    def retry(self,rid):
        c,status,_,_,_=self._load(rid)
        if status not in ("deferred","unresolved"):
            raise ValueError("candidate is not retryable")
        AdaptiveResearch(self.memory,nat.graph(self.u,c,profile=self.profile),
                         profile=self.profile).retry()
        self._record(rid,"queued")

    def run(self,*,work_budget=None,expand=False):
        if work_budget is not None and (type(work_budget) is not int or work_budget<0):
            raise ValueError("invalid budget")
        count=0
        while work_budget is None or count<work_budget:
            event=self.step()
            yield event
            if event["status"]=="frontier_idle":
                return
            if expand and event["status"]=="counterinstance_checked":
                for child in self.expand(event["id"]):
                    yield {"status":"hypothesis_proposed","parent":event["id"],"id":child}
            count+=1
