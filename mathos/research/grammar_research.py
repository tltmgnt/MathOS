"""Interleaved grammar exploration and replay-gated mathematical rule reuse."""
from remetheon.memory.adaptive_research import AdaptiveResearch
from remetheon.memory.theorem_memory import ReplayFailure,_contract
from remetheon.memory.theorem_schema import match_schema
from remetheon.memory.theory_discovery import pattern_term
from remetheon.memory.proof_discovery import subgraph


class GrammarResearch:
    """One generation action and at most one proof-search action per tick.

    Persistent round-robin agenda, with both positive and negative goals.
    Generated statements are never automatically assumed.
    """
    def __init__(self,grammar):
        self.grammar=grammar
        self.memory,self.db,self.profile=grammar.memory,grammar.db,grammar.profile
        self.project=grammar.project
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS grammar_goal (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            term TEXT NOT NULL, direction INTEGER NOT NULL DEFAULT 0,
            positive TEXT NOT NULL DEFAULT 'ready',
            negative TEXT NOT NULL DEFAULT 'ready',
            status TEXT NOT NULL DEFAULT 'searching', proof TEXT,
            UNIQUE(project,term)
        );
        CREATE INDEX IF NOT EXISTS grammar_goal_ready
            ON grammar_goal(project,status,seq);
        """)

    def _sync(self):
        # Recover generated propositions even after a crash before scheduling.
        with self.db:
            self.db.execute("""INSERT OR IGNORE INTO grammar_goal(project,term)
                SELECT project,id FROM grammar_term WHERE project=? AND sort='Prop' ORDER BY seq""",
                (self.project,))

    def _goal(self,rid,negate=False):
        return self.grammar.graph(rid,negate=negate)

    def _check(self,proof,rid,negate=False):
        item=self.memory.replay(proof)
        expected=_contract(self.profile,self._goal(rid,negate))
        if any(item["evidence"].get(k)!=v for k,v in expected.items()):
            raise ValueError("grammar proof targets another proposition")
        return item

    def status(self,rid):
        row=self.db.execute("""SELECT status,proof,positive,negative FROM grammar_goal
            WHERE project=? AND term=?""",(self.project,rid)).fetchone()
        if row is None:
            raise ValueError("unknown grammar goal")
        state,proof,p,n=row
        if state in ("proved","refuted"):
            try:
                self._check(proof,rid,state=="refuted")
            except (ValueError,ReplayFailure):
                state,proof="verification_deferred",None
        return {"term":rid,"status":state,"proof":proof,"positive":p,"negative":n}

    def search_step(self):
        self._sync()
        row=self.db.execute("""SELECT term,direction,positive,negative FROM grammar_goal
            WHERE project=? AND status='searching' ORDER BY seq LIMIT 1""",(self.project,)).fetchone()
        if row is None:
            return {"status":"frontier_idle"}
        rid,i,p,n=row
        states=[p,n]
        if states[i] not in ("ready","active"):
            i=1-i
        goal=self._goal(rid,bool(i))
        state,proof="searching",None
        try:
            # Prefer explicit reusable proof terms on the first turn.
            if states[i]=="ready":
                term=pattern_term(goal)
                if term is not None:
                    try:
                        proof=self.memory.admit(goal,{"kind":"term","term":term},profile=self.profile)
                    except (ValueError,ReplayFailure):
                        pass
            if proof is None:
                event=AdaptiveResearch(self.memory,goal,profile=self.profile).step()
                if event["status"]=="proved":
                    proof=event["proof"]
                states[i]=event["status"] if event["status"] in ("deferred","unresolved") else "active"
            if proof is not None:
                self._check(proof,rid,bool(i))
                states[i]="proved"
                state="refuted" if i else "proved"
        except (ValueError,ReplayFailure):
            states[i],proof="deferred",None
        if state=="searching" and all(s not in ("ready","active") for s in states):
            state="deferred" if "deferred" in states else "unresolved"
        with self.db:
            self.db.execute("""UPDATE grammar_goal SET direction=?,positive=?,negative=?,status=?,proof=?,
                seq=(SELECT COALESCE(MAX(seq),0)+1 FROM grammar_goal)
                WHERE project=? AND term=?""",
                (1-i,*states,state,proof,self.project,rid))
        return self.status(rid)

    def retry(self,rid):
        row=self.db.execute("SELECT status FROM grammar_goal WHERE project=? AND term=?",
                            (self.project,rid)).fetchone()
        if row is None or row[0] not in ("deferred","unresolved"):
            raise ValueError("goal is not retryable")
        for i in (False,True):
            AdaptiveResearch(self.memory,self._goal(rid,i),profile=self.profile).retry()
        with self.db:
            self.db.execute("""UPDATE grammar_goal SET direction=0,positive='ready',
                negative='ready',status='searching',proof=NULL WHERE project=? AND term=?""",
                (self.project,rid))

    def step(self):
        generated=self.grammar.step()
        return {"generation":generated,"search":self.search_step()}

    def run(self,work_budget=None):
        if work_budget is not None and (type(work_budget) is not int or work_budget<0):
            raise ValueError("invalid work budget")
        count=0
        while work_budget is None or count<work_budget:
            yield self.step()
            count+=1


class RuleBook:
    """Register only replayed explicit equality/implication/biconditional rules.

    A rule is a theorem record, not an extension of Lean's inference rules.
    Specialization and application are always checked by the original kernel.
    """
    def __init__(self,memory,*,profile):
        self.memory,self.db,self.profile=memory,memory.db,profile
        self.db.execute("""CREATE TABLE IF NOT EXISTS grammar_rule (
            profile TEXT NOT NULL, proof TEXT NOT NULL,
            PRIMARY KEY(profile,proof))""")
        self.db.commit()

    def _checked(self,rid):
        item=self.memory.replay(rid)
        record=item["record"]
        if record["profile"]!=self.profile or item["term"] is None:
            raise ValueError("rule requires same-profile explicit proof")
        g=record["graph"]
        root=g["root"]
        while g["nodes"][root]["op"]=="forall":
            root=g["nodes"][root]["body"]
        if g["nodes"][root]["op"] not in ("eq","arrow","iff"):
            raise ValueError("unsupported rule conclusion")
        return item

    def register(self,rid):
        self._checked(rid)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO grammar_rule VALUES (?,?)",(self.profile,rid))
        return rid

    def rules(self):
        for (rid,) in self.db.execute("SELECT proof FROM grammar_rule WHERE profile=? ORDER BY proof",
                                     (self.profile,)):
            try:
                self._checked(rid)
            except (ValueError,ReplayFailure):
                continue
            yield rid

    def instantiate(self,rid,target):
        item=self._checked(rid)
        if self.db.execute("SELECT 1 FROM grammar_rule WHERE profile=? AND proof=?",
                           (self.profile,rid)).fetchone() is None:
            raise ValueError("unregistered rule")
        source=item["record"]["graph"]
        if _contract(self.profile,source)==_contract(self.profile,target):
            return rid
        terms=match_schema(source,target,profile=self.profile)
        if not terms:
            raise ValueError("no closed structural specialization")
        proof=self.memory.specialize(target,rid,terms,profile=self.profile)
        self.memory.replay(proof)
        return proof

    def apply(self,rid,implication,premise,conclusion):
        """Instantiate an implication and apply a checked explicit premise."""
        if implication["nodes"][implication["root"]]["op"]!="arrow":
            raise ValueError("closed implication required")
        fn=self.instantiate(rid,implication)
        result=self.memory.compose(conclusion,fn,[premise],profile=self.profile)
        self.memory.replay(result)
        return result

    def simplify(self,rid,equality):
        """Witness a strictly smaller closed right term, not a context rewrite."""
        root=equality["nodes"][equality["root"]]
        if root["op"]!="eq":
            raise ValueError("closed equality required")
        a,b=(subgraph(equality,root[k]) for k in ("left","right"))
        _contract(self.profile,a)
        _contract(self.profile,b)
        if len(b["nodes"])>=len(a["nodes"]):
            raise ValueError("rewrite must strictly reduce reachable DAG node count")
        proof=self.instantiate(rid,equality)
        return {"status":"equality_checked","proof":proof,"replacement":b}
