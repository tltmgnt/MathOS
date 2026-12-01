"""Durable scoped case obligations, using only existing theorem admission.

Each leaf and major is a closed conditional theorem. Internal joins compose
checked records, retaining their provenance. SQLite checkpoints are trusted
local single-writer scheduling state, not theorem evidence or authorization.
"""
import json

from mathos.memory.context_gap_analysis import context_gaps
from mathos.memory.contextual_composition import _forward_term
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.proof_discovery import subgraph
from mathos.memory.theorem_memory import ReplayFailure, _append, _contract, _digest, _id, _json
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _join_term(parent, major, left, right, budget):
    """Closed combinator: major -> left -> right -> parent, in that order."""
    nodes = []

    def emit(n):
        budget.tick()
        if len(nodes) >= budget.limits.max_nodes:
            raise ResourceLimitError("case join node limit exceeded")
        nodes.append(n)
        return len(nodes)-1

    def copy(g):
        budget.tick(len(g["nodes"]))
        if len(nodes)+len(g["nodes"]) > budget.limits.max_nodes:
            raise ResourceLimitError("case join node limit exceeded")
        return _append(nodes,g)

    # Binders 0..2 are closed conditional theorem arguments. All local
    # hypotheses follow them. The branch variable is fresh in each lambda.
    proof_domains = [copy(x.conditional_graph) for x in (major,left,right)]
    domains = [copy(g) for g in parent._hypotheses]
    args = [emit({"op":"var","binder":i+3}) for i in range(len(domains))]
    fns = [emit({"op":"var","binder":i}) for i in range(3)]
    fresh = len(domains)+3
    top = major._conclusion["nodes"][major._conclusion["root"]]
    disjuncts = [subgraph(major._conclusion,top[k]) for k in ("left","right")]

    def apply(fn, arguments):
        budget.tick(len(arguments))
        return emit({"op":"app","fn":fn,"args":arguments}) if arguments else fn

    def branch(fn, disjunct):
        d = copy(disjunct)
        arg = emit({"op":"var","binder":fresh})
        body = apply(fn,args+[arg])
        body = emit({"op":"ascribe","left":body,"right":copy(parent._conclusion)})
        return emit({"op":"lambda","binder":fresh,"domain":d,"body":body})

    a,b = (branch(fn,g) for fn,g in zip(fns[1:],disjuncts))
    fn = emit({"op":"const","name":"Or.elim"})
    root = apply(fn,[apply(fns[0],args),a,b])
    root = emit({"op":"ascribe","left":root,"right":copy(parent._conclusion)})
    for i,d in reversed(list(enumerate(proof_domains+domains))):
        root = emit({"op":"lambda","binder":i,"domain":d,"body":root})
    term = {"nodes":nodes,"root":root}
    _contract(parent.profile,term)
    return term


class CaseResearch:
    def __init__(self, context, *, records=None, inferred=True):
        if not isinstance(context,ContextualDiscovery) or type(inferred) is not bool:
            raise ValueError("invalid case research context or policy")
        if records is None:
            records = []
        if type(records) is not list:
            raise ValueError("records must be a list")
        for rid in records:
            _id(rid)
        self.context = ContextualDiscovery(context.memory,context._hypotheses,
                                           context._conclusion,profile=context.profile)
        self.memory,self.db = context.memory,context.memory.db
        self.records = list(dict.fromkeys(records))
        self.contract = {"policy":"context-case-tree/v1","profile":context.profile,
                         "hypotheses":self.context._hypotheses,
                         "conclusion":self.context._conclusion,
                         "records":self.records,"inferred":inferred}
        self.project = _digest(self.contract)
        self._idle()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS case_research_project(
          id TEXT PRIMARY KEY, contract TEXT NOT NULL, checkpoint TEXT NOT NULL,
          checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS case_research_attempt(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,
          project TEXT NOT NULL REFERENCES case_research_project(id),
          detail TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS case_research_history
          ON case_research_attempt(project,seq);
        """)
        initial = {"nodes":{"":{"status":"pending"}},"final":None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO case_research_project VALUES(?,?,?,?)",
                            (self.project,_json(self.contract),_json(initial),_digest(initial)))
        self._state()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("case research requires no active transaction")

    def _state(self):
        row = self.db.execute("SELECT contract,checkpoint,checksum FROM case_research_project WHERE id=?",
                              (self.project,)).fetchone()
        if row is None or row[0] != _json(self.contract):
            raise ValueError("case research contract mismatch")
        state = json.loads(row[1])
        if _digest(state) != row[2] or set(state) != {"nodes","final"}:
            raise ValueError("case checkpoint checksum or shape mismatch")
        if type(state["nodes"]) is not dict or "" not in state["nodes"]:
            raise ValueError("invalid case tree")
        if state["final"] is not None:
            _id(state["final"])
        return state

    def _root(self,budget,max_replays):
        if len(self.records)>min(max_replays,budget.limits.max_nodes):
            raise ResourceLimitError("case record pool limit exceeded")
        graphs=[]
        for rid in self.records:
            budget.tick()
            item=self.memory.replay(rid)
            r=item["record"]
            if (item["id"]!=rid or r["profile"]!=self.context.profile or item["term"] is None
                or item["evidence"].get("status")!="kernel_checked"
                or any(item["evidence"].get(k)!=v for k,v in _contract(self.context.profile,r["graph"]).items())):
                raise ValueError("unusable case source")
            graphs.append(r["graph"])
        combined=ContextualDiscovery(self.memory,graphs+self.context._hypotheses,
                                    self.context._conclusion,profile=self.context.profile)
        hs=list(combined._hypotheses)
        goal=combined._conclusion
        while goal["nodes"][goal["root"]]["op"]=="arrow":
            budget.tick(len(goal["nodes"]))
            top=goal["nodes"][goal["root"]]
            hs.append(subgraph(goal,top["left"]))
            goal=subgraph(goal,top["right"])
        root=ContextualDiscovery(self.memory,hs,goal,profile=self.context.profile)
        if _contract(root.profile,root._conditional)["goal"]!=_contract(root.profile,combined._conditional)["goal"]:
            raise ValueError("case normalization changed rendered goal")
        return combined,root

    def _contexts(self,state,root,budget):
        """Reconstruct all scopes from root and exact parent disjuncts."""
        tree=state["nodes"]
        if len(tree)>min(budget.limits.max_nodes,budget.limits.max_retained_sets):
            raise ResourceLimitError("case tree limit exceeded")
        contexts={"":(root,frozenset())}
        for path in sorted(tree,key=lambda p:(len(p),p)):
            budget.tick(1+len(path))
            if any(c not in "LR" for c in path) or path not in contexts:
                raise ValueError("orphan case path")
            node=tree[path]
            ctx,used=contexts[path]
            status=node.get("status")
            if status not in ("pending","unresolved","split","checked"):
                raise ValueError("invalid case node status")
            split="major" in node
            if split != ("major_proof" in node) or (status=="split" and not split):
                raise ValueError("incomplete case split")
            if split and status not in ("split","checked"):
                raise ValueError("invalid split status")
            if status=="checked":
                _id(node["proof"])
            elif "proof" in node:
                raise ValueError("nonchecked node has proof pointer")
            if split:
                _id(node["major_proof"])
                g=node["major"]
                budget.tick(len(g["nodes"]))
                name=_contract(ctx.profile,g)["goal"]
                top=g["nodes"][g["root"]]
                if top["op"]!="or" or name in used:
                    raise ValueError("invalid or repeated case major")
                for side,k in (("L","left"),("R","right")):
                    child=path+side
                    if child not in tree:
                        raise ValueError("missing case child")
                    h=subgraph(g,top[k])
                    contexts[child]=(ContextualDiscovery(self.memory,ctx._hypotheses+[h],
                                      ctx._conclusion,profile=ctx.profile),used|{name})
            elif any(path+s in tree for s in ("L","R")):
                raise ValueError("child without split")
            if split and status=="checked" and any(tree[path+s]["status"]!="checked" for s in ("L","R")):
                raise ValueError("checked join lacks checked children")
        return contexts

    def _admit(self,ctx,term):
        rid=self.memory.admit(ctx.conditional_graph,{"kind":"term","term":term},profile=ctx.profile)
        ctx._checked(rid,ctx._conditional)
        return rid

    def _finish(self,combined,root,rid,budget):
        root._checked(rid,root._conditional)
        if root.goal_id!=combined.goal_id:
            # Exact rendered proposition agrees; retype via a checked
            # identity combinator rather than dropping the root dependency.
            bridge=ContextualDiscovery(self.memory,[root.conditional_graph],
                                       combined.conditional_graph,profile=root.profile)
            nodes=[]
            budget.tick(len(root._conditional["nodes"])+2)
            if len(root._conditional["nodes"])+2>budget.limits.max_nodes:
                raise ResourceLimitError("case conversion node limit exceeded")
            d=_append(nodes,root._conditional)
            nodes.append({"op":"var","binder":0})
            nodes.append({"op":"lambda","binder":0,"domain":d,"body":len(nodes)-1})
            fn=self._admit(bridge,{"nodes":nodes,"root":len(nodes)-1})
            rid=self.memory.compose(combined.conditional_graph,fn,[rid],profile=root.profile)
        combined._checked(rid,combined._conditional)
        if self.records:
            rid=self.memory.compose(self.context.conditional_graph,rid,self.records,profile=root.profile)
        self.context._checked(rid,self.context._conditional)
        return rid

    def step(self,*,limits=None,max_replays=1000):
        """One durable split, leaf proof, join, or finalization action."""
        self._idle()
        if type(max_replays) is not int or max_replays<1:
            raise ValueError("max_replays must be positive")
        budget=Budget(Limits() if limits is None else limits)
        state=self._state()
        previous=_digest(state)
        tree=state["nodes"]

        def report(status,path=None,proof=None,reason=None,save=False):
            result={"project":self.project,"goal":self.context.goal_id,"status":status,
                    "path":path,"work_units":budget.work}
            if proof is not None:
                result["proof"]=proof
            if reason is not None:
                result["reason"]=reason
            with self.db:
                if save:
                    cur=self.db.execute("UPDATE case_research_project SET checkpoint=?,checksum=? "
                                        "WHERE id=? AND checksum=?",
                                        (_json(state),_digest(state),self.project,previous))
                    if cur.rowcount!=1:
                        raise ValueError("case checkpoint changed concurrently")
                self.db.execute("INSERT INTO case_research_attempt(project,detail) VALUES(?,?)",
                                (self.project,_json(result)))
            return result

        try:
            combined,root=self._root(budget,max_replays)
            contexts=self._contexts(state,root,budget)
            if state["final"] is not None:
                self.context._checked(state["final"],self.context._conditional)
                return {"project":self.project,"goal":self.context.goal_id,
                        "status":"kernel_checked","proof":state["final"]}
            if tree[""]["status"]=="checked":
                rid=self._finish(combined,root,tree[""]["proof"],budget)
                state["final"]=rid
                return report("kernel_checked","",rid,save=True)
            ready=[p for p,n in tree.items() if n["status"]=="split" and
                   all(tree[p+s]["status"]=="checked" for s in ("L","R"))]
            if ready:
                path=min(ready,key=lambda p:(-len(p),p))
                node=tree[path]
                ctx,_=contexts[path]
                left,right=(contexts[path+s][0] for s in ("L","R"))
                major=ContextualDiscovery(self.memory,ctx._hypotheses,node["major"],profile=ctx.profile)
                ids=[node["major_proof"],tree[path+"L"]["proof"],tree[path+"R"]["proof"]]
                for sub,rid in zip((major,left,right),ids):
                    budget.tick()
                    sub._checked(rid,sub._conditional)
                # A checked combinator takes the three independently replayed
                # conditional records as explicit premises.
                join=ContextualDiscovery(self.memory,[x.conditional_graph for x in (major,left,right)],
                                         ctx.conditional_graph,profile=ctx.profile)
                fn=self._admit(join,_join_term(ctx,major,left,right,budget))
                rid=self.memory.compose(ctx.conditional_graph,fn,ids,profile=ctx.profile)
                ctx._checked(rid,ctx._conditional)
                node.update(status="checked",proof=rid)
                return report("joined",path,rid,save=True)
            pending=sorted(p for p,n in tree.items() if n["status"]=="pending")
            if not pending:
                return report("unresolved",reason="no_ready_obligation")
            path=pending[0]
            ctx,used=contexts[path]
            derived=None
            if self.contract["inferred"]:
                term,derived=_forward_term(ctx,budget,split_used=used)
            else:
                term=_forward_term(ctx,budget)
            if term is not None:
                rid=self._admit(ctx,term)
                tree[path].update(status="checked",proof=rid)
                return report("branch_checked",path,rid,save=True)
            graph=None
            for h in ctx._hypotheses:
                budget.tick(len(h["nodes"]))
                if h["nodes"][h["root"]]["op"]=="or" and _contract(ctx.profile,h)["goal"] not in used:
                    graph=h
                    break
            if graph is not None:
                major=ContextualDiscovery(self.memory,ctx._hypotheses,graph,profile=ctx.profile)
                term=_forward_term(major,budget)
            elif derived is not None:
                _,graph,term=derived
                major=ContextualDiscovery(self.memory,ctx._hypotheses,graph,profile=ctx.profile)
            if graph is None:
                tree[path]["status"]="unresolved"
                return report("branch_unresolved",path,save=True)
            if len(tree)+2>min(budget.limits.max_nodes,budget.limits.max_retained_sets):
                raise ResourceLimitError("case tree limit exceeded")
            if term is None:
                raise ValueError("missing major proof proposal")
            rid=self._admit(major,term)
            tree[path].update(status="split",major=graph,major_proof=rid)
            tree[path+"L"]={"status":"pending"}
            tree[path+"R"]={"status":"pending"}
            return report("split",path,save=True)
        except ResourceLimitError:
            return report("deferred",reason="resource_limit")
        except (ValueError,ReplayFailure):
            return report("deferred",reason="case_replay_or_candidate_unusable")

    def gap_snapshot(self,path="",*,limits=None,max_replays=1000):
        """Read-only diagnostics for one exact scoped node, not proof evidence."""
        self._idle()
        if type(max_replays) is not int or max_replays<1:
            raise ValueError("max_replays must be positive")
        limits=Limits() if limits is None else limits
        budget=Budget(limits)
        state=self._state()
        _,root=self._root(budget,max_replays)
        contexts=self._contexts(state,root,budget)
        if path not in contexts:
            raise ValueError("unknown case path")
        ctx,_=contexts[path]
        node=state["nodes"][path]
        # Scope includes replayed record propositions as explicit combinator
        # hypotheses. No disjunct is supplied to a sibling's context.
        status="not_checked"
        if node["status"]=="checked":
            try:
                ctx._checked(node["proof"],ctx._conditional)
                status="kernel_checked"
            except (ValueError,ReplayFailure):
                status="unusable"
        return {"schema":"mathos.case-gap/v1","project":self.project,"path":path,
                "goal":ctx.goal_id,"checkpoint_status":node["status"],
                "branch_proof_status":status,
                "scope_hypotheses":ctx._hypotheses,
                "children":[path+s for s in ("L","R") if path+s in contexts],
                "gap":context_gaps(self.memory,ctx._hypotheses,ctx._conclusion,
                                   profile=ctx.profile,limits=limits,max_replays=max_replays),
                "mathematical_certification":"NOT_CERTIFIED"}

    def history(self):
        yield from (json.loads(d) for (d,) in self.db.execute(
            "SELECT detail FROM case_research_attempt WHERE project=? ORDER BY seq",(self.project,)))
