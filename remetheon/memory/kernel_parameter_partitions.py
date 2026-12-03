"""Kernel-bound parameter classifications from independent guarded strategies.

The partition is proved, not inferred from CAD sample labels. Every pair of
distinct clauses (even of the same truth value) must be disjoint.
"""
import hashlib
import json
import sqlite3
from remetheon.memory import kernel_algebraic as ka
from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import kernel_implicit_root_strategies as r
from remetheon.memory import mathlib_adapter as ml

FIELDS={"free","quantifiers","polynomials","formula","guards","positive","negative"}


def _json(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)


def _digest(x):
    return hashlib.sha256(_json(x).encode()).hexdigest()


def tasks(free,quantifiers,polynomials,formula,guards,positive,negative):
    """Deterministic task order: cover, all pairs, then every region."""
    r._problem(free,quantifiers,polynomials,formula,guards,positive,True)
    r._problem(free,quantifiers,polynomials,formula,guards,negative,False)
    clauses=positive+negative
    def imp(A,B):
        return dict(dimension=free,polynomials=guards,antecedent=A,consequent=B)
    out=[{"kind":"implication","role":"coverage","problem":imp([[]],clauses)}]
    for i in range(len(clauses)):
        for j in range(i+1,len(clauses)):
            out.append({"kind":"implication","role":"disjoint","pair":[i,j],
                        "problem":imp([clauses[i]+clauses[j]],[])})
    for i,clause in enumerate(clauses):
        out.append({"kind":"strategy","role":"region","index":i,
                    "problem":dict(free=free,quantifiers=quantifiers,polynomials=polynomials,
                                 formula=formula,guards=guards,guard_formula=[clause],
                                 truth=i<len(positive))})
    return out


def from_cad(polynomials,formula,free,quantifiers,bits=8):
    """Produce an untrusted classification proposal with replayed CAD context."""
    c=r.propose_regions(polynomials,formula,free,quantifiers,bits)
    problem=dict(free=free,quantifiers=quantifiers,polynomials=polynomials,formula=formula,
                 guards=c["guards"],positive=c["positive"],negative=c["negative"])
    tasks(**problem)
    return {"problem":problem,"evidence":c["evidence"],"assurance":"domain_replayed_not_kernel"}


def _translate_task(task,result):
    data=task["problem"]
    if task["kind"]=="implication":
        return k.implication(**data,certificates=result)
    if type(result) is not dict or any(result.get(key)!=value for key,value in data.items()):
        raise ValueError("strategy targets a different parameter region or game")
    return r.translate(result)


def _and(G,parts):
    tail=G.const("True")
    for part in reversed(parts):
        tail=G.node("and",left=part,right=tail)
    return tail


def translate(recipe):
    if type(recipe) is not dict or set(recipe)!={"version","problem","results"} or recipe["version"]!="kernel-parameter-partition/v1":
        raise ValueError("invalid partition recipe")
    data=recipe["problem"]
    if type(data) is not dict or set(data)!=FIELDS:
        raise ValueError("invalid classification problem")
    jobs=tasks(**data)
    results=recipe["results"]
    if type(results) is not list or len(results)!=len(jobs):
        raise ValueError("one proof result per exact task required")
    free=data["free"]
    q=data["quantifiers"]
    positive,negative=data["positive"],data["negative"]
    clauses=positive+negative
    fs=k._input(free+len(q),data["polynomials"],data["formula"],[])
    gs=k._input(free,data["guards"],clauses,[])
    G=ka._Graph(free+len(q))
    suffix=k._formula(G,fs,data["formula"])
    for i in reversed(range(len(q))):
        suffix=G.node(q[i],binder=free+i,domain=G.real,body=suffix)
    P,N=k._formula(G,gs,positive),k._formula(G,gs,negative)
    # Both truth classes are explicit, as are coverage and pairwise
    # non-overlap of all individual clauses.
    parts=[G.node("iff",left=suffix,right=P),
           G.node("iff",left=G.node("not",arg=suffix),right=N),
           G.node("or",left=P,right=N)]
    for task in jobs:
        if task["role"]=="disjoint":
            i,j=task["pair"]
            pair=G.node("and",left=k._formula(G,gs,[clauses[i]]),
                        right=k._formula(G,gs,[clauses[j]]))
            parts.append(G.node("not",arg=pair))
    root=_and(G,parts)
    for i in reversed(range(free)):
        root=G.node("forall",binder=i,domain=G.real,body=root)
    graph={"nodes":G.nodes,"root":root}
    lines=["classical"]
    for i,(task,result) in enumerate(zip(jobs,results)):
        g,proof=_translate_task(task,result)
        proof=proof.splitlines()
        lines+=["have part"+str(i)+" : "+ml.contract(g)["goal"]+" := "+proof[0]]+proof[1:]
    params=["v"+str(i) for i in range(free)]
    if params:
        lines+=["intro "+" ".join(params)]
    for i in range(len(jobs)):
        lines+=["have evidence"+str(i)+" := part"+str(i)+"".join(" "+v for v in params)]
    lines+=["have covered := evidence0 (Or.inl True.intro)"]
    # Do not send quantified games to tauto: it can destruct their
    # existential witnesses before applying the checked region theorem.
    # Assemble the DNF injections and the equivalences explicitly.
    variables=params+["v"+str(i) for i in range(free,free+len(q))]
    game=k._text(fs,data["formula"],variables)
    for i in reversed(range(len(q))):
        game="("+("∀" if q[i]=="forall" else "∃")+" ("+variables[free+i]+" : ℝ), "+game+")"
    pos_text,neg_text=k._text(gs,positive,params),k._text(gs,negative,params)
    first_region=len(jobs)-len(clauses)
    for name,region,offset,target in [
            ("positive_sound",positive,0,game),
            ("negative_sound",negative,len(positive),"(¬ "+game+")")]:
        lines+=["have "+name+" : "+k._text(gs,region,params)+" → "+target+" := by",
                "  intro hg"]
        for i in range(len(region)):
            lines+=["  rcases hg with hc | hg",
                    "  · exact evidence"+str(first_region+offset+i)+" (Or.inl hc)"]
        lines+=["  exact False.elim hg"]
    lines+=["have classified : "+pos_text+" ∨ "+neg_text+" := by",
            "  have h := covered"]
    for i in range(len(clauses)):
        is_positive=i<len(positive)
        index=i if is_positive else i-len(positive)
        injection="Or.inl hc"
        for _ in range(index):
            injection="Or.inr ("+injection+")"
        lines+=["  rcases h with hc | h",
                "  · exact "+("Or.inl" if is_positive else "Or.inr")+" ("+injection+")"]
    lines+=["  exact False.elim h"]
    lines+=["refine ⟨"+", ".join(["?_","?_","classified"]+["?_"]*(len(parts)-3)+["True.intro"])+"⟩",
            "· constructor",
            "  · intro hg",
            "    rcases classified with hp | hn",
            "    · exact hp",
            "    · exact False.elim (negative_sound hn hg)",
            "  · exact positive_sound",
            "· constructor",
            "  · intro hg",
            "    rcases classified with hp | hn",
            "    · exact False.elim (hg (positive_sound hp))",
            "    · exact hn",
            "  · exact negative_sound"]
    for i,task in enumerate(jobs):
        if task["role"]!="disjoint":
            continue
        left,right=task["pair"]
        # The checked disjointness lemma takes one concatenated clause.
        # Rebuild that conjunction from the two singleton DNF proofs.
        combined="hj"
        for j in reversed(range(len(clauses[left]))):
            projection="hi"+".2"*j+".1"
            combined="And.intro "+projection+" ("+combined+")"
        lines+=["· intro hp",
                "  rcases hp with ⟨hi, hj⟩",
                "  rcases hi with hi | hi",
                "  · rcases hj with hj | hj",
                "    · exact evidence"+str(i)+" (Or.inl ("+combined+"))",
                "    · exact False.elim hj",
                "  · exact False.elim hi"]
    return graph,"by\n  "+"\n  ".join(lines)


def _events(task):
    if task["kind"]=="implication":
        return r._search(task["problem"])
    return r.discover(**task["problem"])


def _result(task,event):
    if task["kind"]=="implication" and event.get("status")=="certificates_found":
        return event["certificates"]
    if task["kind"]=="strategy" and event.get("status")=="recipe_found":
        return event["recipe"]
    return None


class PartitionSearch:
    """Single-coordinator durable per-region search.

    Completed proofs persist without recomputation. Incomplete iterator
    state is reconstructed by deterministic event replay after reopening.
    A cursor is scheduling metadata, never mathematical evidence.
    """
    def __init__(self,path,problem):
        if type(problem) is not dict or set(problem)!=FIELDS:
            raise ValueError("invalid classification problem")
        self.problem=json.loads(_json(problem))
        self.jobs=tasks(**self.problem)
        self.db=sqlite3.connect(path,timeout=30,isolation_level=None)
        self.live={}
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("CREATE TABLE IF NOT EXISTS partition_problem (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)")
            self.db.execute("""CREATE TABLE IF NOT EXISTS partition_tasks (
                id INTEGER PRIMARY KEY, cursor INTEGER NOT NULL,
                digest TEXT NOT NULL, state TEXT NOT NULL, result TEXT)""")
            body=_json({"version":"partition-search/v1","problem":self.problem})
            old=self.db.execute("SELECT body FROM partition_problem WHERE id=1").fetchone()
            if old is None:
                self.db.execute("INSERT INTO partition_problem VALUES (1,?)",(body,))
                self.db.executemany("INSERT INTO partition_tasks VALUES (?,0,?,'pending',NULL)",
                                    [(i,_digest([])) for i in range(len(self.jobs))])
            elif old[0]!=body:
                raise ValueError("checkpoint belongs to a different problem")
            ids=[row[0] for row in self.db.execute("SELECT id FROM partition_tasks ORDER BY id")]
            if ids!=list(range(len(self.jobs))):
                raise ValueError("incomplete task manifest")
            self.db.execute("COMMIT")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.live.clear()
        self.db.close()

    def progress(self):
        rows=self.db.execute("SELECT state,count(*) FROM partition_tasks GROUP BY state").fetchall()
        counts=dict(pending=0,done=0,exhausted=0)
        counts.update(rows)
        status="ready_for_replay" if counts["done"]==len(self.jobs) else (
            "unresolved" if not counts["pending"] else "in_progress")
        return {"status":status,"counts":counts}

    def _iterator(self,i,cursor,digest):
        current=self.live.get(i)
        if current and current[:2]==(cursor,digest):
            return current[2]
        it=iter(_events(self.jobs[i]))
        h=_digest([])
        for _ in range(cursor):
            event=next(it,None)
            if event is None or _result(self.jobs[i],event) is not None:
                raise ValueError("invalid pending search cursor")
            h=_digest([h,event])
        if h!=digest:
            raise ValueError("search event history mismatch")
        return it

    def step(self):
        """Commit one event round-robin; interruption rolls back that event."""
        self.db.execute("BEGIN IMMEDIATE")
        i=None
        try:
            row=self.db.execute("""SELECT id,cursor,digest FROM partition_tasks
                WHERE state='pending' ORDER BY cursor,id LIMIT 1""").fetchone()
            if row is None:
                out=self.progress()
            else:
                i,cursor,digest=row
                it=self._iterator(i,cursor,digest)
                event=next(it,None)
                if event is None:
                    self.db.execute("UPDATE partition_tasks SET state='exhausted' WHERE id=?",(i,))
                    self.live.pop(i,None)
                    out={"status":"task_unresolved","task":i}
                else:
                    h=_digest([digest,event])
                    result=_result(self.jobs[i],event)
                    if result is not None:
                        _translate_task(self.jobs[i],result)
                    state="done" if result is not None else "pending"
                    self.db.execute("UPDATE partition_tasks SET cursor=?,digest=?,state=?,result=? WHERE id=?",
                                    (cursor+1,h,state,_json(result) if result is not None else None,i))
                    if state=="pending":
                        self.live[i]=(cursor+1,h,it)
                    else:
                        self.live.pop(i,None)
                    out={"status":"task_completed" if state=="done" else "checkpoint",
                         "task":i,"cursor":cursor+1,"event":event}
            self.db.execute("COMMIT")
            return out
        except BaseException:
            self.db.execute("ROLLBACK")
            self.live.pop(i,None)
            raise

    def submit(self,i,result):
        """Admit external proof data only against the exact task."""
        if type(i) is not int or not 0<=i<len(self.jobs):
            raise ValueError("invalid task identity")
        _translate_task(self.jobs[i],result)
        encoded=_json(result)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            state,old=self.db.execute("SELECT state,result FROM partition_tasks WHERE id=?",(i,)).fetchone()
            if state=="done" and old!=encoded:
                raise ValueError("completed result is immutable")
            self.db.execute("UPDATE partition_tasks SET state='done',result=? WHERE id=?",(encoded,i))
            self.db.execute("COMMIT")
            self.live.pop(i,None)
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def certificate(self):
        """A completed frontier still needs independent translation and kernel replay."""
        rows=self.db.execute("SELECT id,state,result FROM partition_tasks ORDER BY id").fetchall()
        if [i for i,_,_ in rows]!=list(range(len(self.jobs))) or any(state!="done" for _,state,_ in rows):
            raise ValueError("incomplete classification")
        recipe={"version":"kernel-parameter-partition/v1","problem":self.problem,
                "results":[json.loads(body) for _,_,body in rows]}
        translate(recipe)
        return recipe


def admit(memory,recipe):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(recipe)
    return memory.admit(graph,{"kind":"parameter_partition","certificate":recipe},profile=MATHLIB_PROFILE)
