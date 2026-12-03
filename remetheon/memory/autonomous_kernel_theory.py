"""Persistent, counterexample-guided structural theory formation.

Examples motivate conjectures; they are not proofs of their generalization.
Every admitted result, including a refutation, requires pinned kernel replay.
"""
import json
from fractions import Fraction as Q
from remetheon.memory import kernel_composition as c
from remetheon.memory import kernel_conjecture_agenda as a
from remetheon.memory import kernel_algebraic as ka
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_schema import _children, _shape, _BIND, _REFS, alpha_equal
from remetheon.memory.theory_discovery import generalize_scoped

PROFILE=tm.MATHLIB_PROFILE
DOMAINS=("Nat","Real","Int","Prop")


def domain(name):
    node={"op":"prop"} if name=="Prop" else {"op":"const","name":name}
    return {"nodes":[node],"root":0}


def negation(graph):
    nodes=list(graph["nodes"])+[{"op":"not","arg":graph["root"]}]
    result={"nodes":nodes,"root":len(nodes)-1}
    ml.contract(result)
    return result


def fingerprint(graph):
    """Alpha-aware digest of reachable syntax, independent of DAG sharing."""
    ml.contract(graph)
    nodes=graph["nodes"]
    start=(graph["root"],())
    memo={}
    stack=[(start,False)]
    while stack:
        state,done=stack.pop()
        if state in memo:
            continue
        i,scope=state
        node=nodes[i]
        if node["op"]=="var":
            depth=tuple(reversed(scope)).index(node["binder"])
            memo[state]=tm._digest(["bound",depth])
            continue
        if node["op"] in _BIND:
            kids=[(node["domain"],scope),(node["body"],scope+(node["binder"],))]
        else:
            kids=[(j,scope) for j in _children(node)]
        if done:
            memo[state]=tm._digest([_shape(node),[memo[k] for k in kids]])
        else:
            stack.append((state,True))
            stack.extend((k,False) for k in reversed(kids))
    return memo[start]


def telescope(graph):
    ml.contract(graph)
    nodes=graph["nodes"]
    i=graph["root"]
    out=[]
    while nodes[i]["op"]=="forall":
        b=nodes[i]
        out.append(b)
        i=b["body"]
    return out,i


def instance(graph,terms):
    """Capture-avoiding specialization of a leading forall telescope.

    Only closed arguments are accepted. Lean remains the type authority.
    Inner binders shadow replacements, including reused integer labels.
    """
    prefix,root=telescope(graph)
    if type(terms) is not list or not terms or len(terms)>len(prefix):
        raise ValueError("invalid universal specialization")
    chosen=prefix[:len(terms)]
    if len({b["binder"] for b in chosen})!=len(chosen):
        raise ValueError("ambiguous repeated outer binder")
    root=chosen[-1]["body"]
    nodes=[]
    replacements={}
    for b,term in zip(chosen,terms):
        ml.contract(term)
        replacements[b["binder"]]=tm._append(nodes,term)
    start=(root,frozenset())
    memo={}
    stack=[(start,False)]
    src=graph["nodes"]
    while stack:
        state,done=stack.pop()
        if state in memo:
            continue
        i,shadow=state
        old=src[i]
        if old["op"]=="var" and old["binder"] in replacements and old["binder"] not in shadow:
            memo[state]=replacements[old["binder"]]
            continue
        refs={key:(old[key],shadow) for key in _REFS if key in old}
        if old["op"] in _BIND:
            refs["body"]=(old["body"],shadow|{old["binder"]})
        args=[(j,shadow) for j in old.get("args",[])]
        if not done:
            stack.append((state,True))
            stack.extend((j,False) for j in list(refs.values())+args)
            continue
        new=dict(old)
        for key,j in refs.items():
            new[key]=memo[j]
        if "args" in old:
            new["args"]=[memo[j] for j in args]
        memo[state]=len(nodes)
        nodes.append(new)
    result=subgraph({"nodes":nodes,"root":memo[start]},memo[start])
    ml.contract(result)
    return result


def predicate(graph):
    """Propose a closed lambda abstraction, not a new global definition."""
    prefix,root=telescope(graph)
    if not prefix:
        return None
    nodes=list(graph["nodes"])
    for b in reversed(prefix):
        nodes.append({"op":"lambda","binder":b["binder"],"domain":b["domain"],"body":root})
        root=len(nodes)-1
    result=subgraph({"nodes":nodes,"root":root},root)
    ml.contract(result)
    return result


def _numeric_domains(graph):
    prefix,_=telescope(graph)
    names=[]
    for b in prefix:
        node=graph["nodes"][b["domain"]]
        if node.get("op")!="const" or node.get("name") not in ("Nat","Real"):
            return []
        names.append(node["name"])
    return names if len({b["binder"] for b in prefix})==len(prefix) else []


def _sample(names,height,index):
    if type(height) is not int or height<1 or type(index) is not int or index<0:
        raise ValueError("invalid sample cursor")
    sizes=[height+1 if n=="Nat" else (2*height+1)*height for n in names]
    total=1
    for size in sizes:
        total*=size
    if not names or index>=total:
        raise ValueError("sample cursor outside shell")
    values=[]
    for name,size in zip(names,sizes):
        digit=index%size
        index//=size
        if name=="Nat":
            values.append(Q(digit))
        else:
            values.append(Q(digit%(2*height+1)-height,1+digit//(2*height+1)))
    terms=[]
    for name,v in zip(names,values):
        if name=="Nat":
            terms.append({"nodes":[{"op":"nat","value":int(v)}],"root":0})
        else:
            G=ka._Graph(0)
            terms.append(G.finish(G.num(v)))
    return values,terms,total


def refinements(graph,values):
    """Exclude a checked counterexample with simple order guards.

    These are conjectures, not repairs known to be true or useful.
    """
    prefix,root=telescope(graph)
    names=_numeric_domains(graph)
    if len(names)!=len(values):
        raise ValueError("counterexample dimension mismatch")
    for i in range(len(names)):
        for j in range(i+1,len(names)):
            if names[i]!=names[j] or values[i]==values[j]:
                continue
            nodes=list(graph["nodes"])
            left,right=len(nodes),len(nodes)+1
            nodes.extend({"op":"var","binder":prefix[k]["binder"]} for k in (i,j))
            # Orient the weak inequality to exclude the observed assignment.
            if values[i]<values[j]:
                left,right=right,left
            fn=len(nodes)
            nodes.append({"op":"const","name":"LE.le"})
            guard=len(nodes)
            nodes.append({"op":"app","fn":fn,"args":[left,right]})
            nodes.append({"op":"arrow","left":guard,"right":root})
            target=len(nodes)-1
            for b in reversed(prefix):
                nodes.append({**b,"body":target})
                target=len(nodes)-1
            candidate=subgraph({"nodes":nodes,"root":target},target)
            ml.contract(candidate)
            yield candidate


def refute(memory,graph,terms):
    """Check the negated instance, then the negated original universal."""
    target=negation(instance(graph,terms))
    known=memory.reuse_exact(target,profile=PROFILE)
    source=known["id"] if known else memory.admit(
        target,{"kind":"strategy","strategy":"closed_numeric_refutation"},profile=PROFILE)
    recipe={"kind":"kernel_compose","rule":"counterexample","source":source,"terms":terms}
    return c.admit(memory,negation(graph),recipe)


class TheoryLab:
    """Single-coordinator durable pair frontier and conjecture feedback loop."""
    def __init__(self,path,memory,name="default"):
        if type(name) is not str or not name.strip():
            raise ValueError("nonempty theory name required")
        self.memory=memory
        self.agenda=a.ConjectureAgenda(path,memory)
        self.db=self.agenda.db
        self.project=tm._digest({"version":"autonomous-theory/v1","name":name,"profile":PROFILE,
                                 "domains":DOMAINS})
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS kernel_theory_member(
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            signature TEXT NOT NULL, proof TEXT NOT NULL, UNIQUE(project,signature));
        CREATE TABLE IF NOT EXISTS kernel_theory_pair(
            project TEXT NOT NULL, id TEXT NOT NULL, PRIMARY KEY(project,id));
        CREATE TABLE IF NOT EXISTS kernel_theory_candidate(
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            signature TEXT NOT NULL, body TEXT NOT NULL, agenda TEXT NOT NULL,
            state TEXT NOT NULL, turns INTEGER NOT NULL DEFAULT 0,
            height TEXT NOT NULL DEFAULT '1', sample TEXT NOT NULL DEFAULT '0',
            proof TEXT, UNIQUE(project,signature));
        CREATE TABLE IF NOT EXISTS kernel_theory_clock(
            project TEXT PRIMARY KEY, phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO kernel_theory_clock VALUES (?,0)",(self.project,))

    def close(self):
        self.agenda.close()

    def add(self,rid):
        item=self.memory.replay(rid)
        if item["record"]["profile"]!=PROFILE:
            raise ValueError("same-profile theorem required")
        signature=fingerprint(item["record"]["graph"])
        with self.db:
            cur=self.db.execute("INSERT OR IGNORE INTO kernel_theory_member(project,signature,proof) VALUES (?,?,?)",
                                (self.project,signature,rid))
            if cur.rowcount:
                self.db.execute("UPDATE kernel_theory_candidate SET state='pending' WHERE project=? AND state='unresolved'",
                                (self.project,))
        return signature

    def seed_all(self):
        ids=[rid for rid, in self.memory.db.execute(
            "SELECT id FROM theorem_record WHERE profile=? ORDER BY id",(PROFILE,))]
        for rid in ids:
            try:
                self.add(rid)
            except (ValueError,tm.ReplayFailure):
                continue

    def propose(self,graph,provenance):
        sig=fingerprint(graph)
        if self.db.execute("SELECT 1 FROM kernel_theory_member WHERE project=? AND signature=?",
                           (self.project,sig)).fetchone():
            return None
        body={"graph":graph,"provenance":provenance,"predicate":predicate(graph)}
        if self.db.execute("SELECT 1 FROM kernel_theory_candidate WHERE project=? AND signature=?",
                           (self.project,sig)).fetchone():
            return sig
        job=self.agenda.add(graph)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO kernel_theory_candidate(project,signature,body,agenda,state) VALUES (?,?,?,?,'pending')",
                            (self.project,sig,tm._json(body),job))
        return sig

    def _expand(self):
        for left,right in self.db.execute("""SELECT a.proof,b.proof FROM kernel_theory_member a
                JOIN kernel_theory_member b ON a.project=b.project AND a.seq<b.seq
                WHERE a.project=? ORDER BY b.seq,a.seq""",(self.project,)):
            for name in DOMAINS:
                aid=tm._digest([left,right,name])
                if self.db.execute("SELECT 1 FROM kernel_theory_pair WHERE project=? AND id=?",
                                   (self.project,aid)).fetchone():
                    continue
                try:
                    graphs=[self.memory.replay(rid)["record"]["graph"] for rid in (left,right)]
                    proposal=generalize_scoped(*graphs,domain(name),profile=PROFILE)
                    sig=None
                    if proposal["instances"][0]:
                        sig=self.propose(proposal["graph"],{"kind":"generalization","sources":[left,right],
                            "domain":name,"instances":proposal["instances"]})
                    status="conjecture_proposed" if sig else "skipped"
                except tm.ReplayFailure as exc:
                    if exc.report.get("status") in ("deferred","unavailable"):
                        return {"status":exc.report["status"],"pair":aid}
                    sig,status=None,"unresolved_pair"
                except ValueError:
                    sig,status=None,"unresolved_pair"
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO kernel_theory_pair VALUES (?,?)",(self.project,aid))
                return {"status":status,"pair":aid,"candidate":sig}
        return None

    def result(self,sig):
        row=self.db.execute("SELECT body,state,proof FROM kernel_theory_candidate WHERE project=? AND signature=?",
                            (self.project,sig)).fetchone()
        if row is None:
            raise ValueError("unknown conjecture")
        body=json.loads(row[0])
        graph=body["graph"]
        if fingerprint(graph)!=sig:
            raise ValueError("corrupt conjecture graph")
        if row[1] not in ("proved","refuted"):
            return {"status":row[1],"graph":graph}
        item=self.memory.replay(row[2])
        expected=graph if row[1]=="proved" else negation(graph)
        if item["evidence"]["id"]!=ml.contract(expected)["id"]:
            raise ValueError("conjecture proof targets a different proposition")
        return {"status":row[1],"graph":graph,"proof":row[2],"evidence":item["evidence"]}

    def _work(self):
        row=self.db.execute("""SELECT signature,body,agenda,turns,height,sample
            FROM kernel_theory_candidate WHERE project=? AND state='pending'
            ORDER BY turns,seq LIMIT 1""",(self.project,)).fetchone()
        if row is None:
            return None
        sig,raw,job,turns,height,index=row
        body=json.loads(raw)
        graph=body["graph"]
        if fingerprint(graph)!=sig:
            raise ValueError("corrupt conjecture graph")
        snapshot=self.agenda._load(job)
        if snapshot[0]["graph"]!=graph:
            raise ValueError("agenda targets a different conjecture")
        names=_numeric_domains(graph)
        height,index=int(height),int(index)
        proof=None
        state="pending"
        if turns%2 and names:
            values,terms,total=_sample(names,height,index)
            try:
                proof=refute(self.memory,graph,terms)
            except tm.ReplayFailure as exc:
                status=exc.report.get("status","rejected")
            except ValueError:
                status="unresolved_sample"
            else:
                state,status="refuted","refuted"
                for candidate in refinements(graph,values):
                    self.propose(candidate,{"kind":"counterexample_refinement","parent":sig,
                                            "counterexample":proof})
            if status not in ("deferred","unavailable"):
                index+=1
                if index==total:
                    height,index=height+1,0
        else:
            event=self.agenda.step(job)
            status=event["status"]
            if status=="kernel_checked":
                proof=event["id"]
                self.add(proof)
                state,status="proved","proved"
            elif status=="unresolved":
                refreshed=self.agenda.add(graph)
                if refreshed!=job:
                    job=refreshed
                    status="snapshot_refreshed"
                elif not names:
                    state="unresolved"
        with self.db:
            self.db.execute("""UPDATE kernel_theory_candidate
                SET agenda=?,turns=?,height=?,sample=?,state=?,proof=?
                WHERE project=? AND signature=?""",
                (job,turns+1,str(height),str(index),state,proof,self.project,sig))
        return {"status":status,"candidate":sig,"proof":proof}

    def step(self):
        phase=self.db.execute("SELECT phase FROM kernel_theory_clock WHERE project=?",(self.project,)).fetchone()[0]
        methods=(self._expand,self._work) if phase==0 else (self._work,self._expand)
        event=methods[0]()
        if event is None:
            event=methods[1]()
        with self.db:
            self.db.execute("UPDATE kernel_theory_clock SET phase=? WHERE project=?",(1-phase,self.project))
        return event or {"status":"unresolved","scope":"current_theory_frontier"}
