"""Durable scoped case obligations, using only existing theorem admission.

Each leaf and major is a closed conditional theorem. Internal joins compose
checked records, retaining their provenance. SQLite checkpoints are trusted
local single-writer scheduling state, not theorem evidence or authorization.
"""
import json

from mathos.memory.context_gap_analysis import context_gaps
from mathos.memory.contextual_composition import _forward_term, prove_with_records
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.contextual_minimization import minimize_records
from mathos.memory.proof_discovery import ProofDiscovery, subgraph
from mathos.memory.theorem_memory import ReplayFailure, _append, _contract, _digest, _id, _json
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError, ordered, sorted_sets


def aggregate_completion_families(families, *, limits=None):
    """Exact finite conjunction and singleton impact, not proof evidence.

    Each input is an independent-obligation family after local discharge.
    An empty list of branches has unit family [[]]; an impossible branch
    has empty family []. Never identify local hypotheses across scopes.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(families) is not dict:
        raise ValueError("expected branch families")
    if len(families) > budget.limits.max_nodes:
        raise ResourceLimitError("case family count limit exceeded")
    normalized, occurrences, singleton = {}, {}, {}
    retained = 0
    for path, family in sorted(families.items()):
        if type(path) is not str or any(c not in "LR" for c in path):
            raise ValueError("invalid branch path")
        if type(family) is not list:
            raise ValueError("expected completion family")
        frontier = set()
        for row in family:
            budget.tick()
            if type(row) is not list:
                raise ValueError("expected completion set")
            for leaf in row:
                budget.tick()
                if type(leaf) is not str or not leaf.startswith("independent:formula:"):
                    raise ValueError("only independent formula obligations may be shared")
            budget.insert(frontier, frozenset(row))
        retained += len(frontier)
        if retained > budget.limits.max_retained_sets:
            raise ResourceLimitError("case retained-set limit exceeded")
        normalized[path] = frontier
        seen = set()
        for row in frontier:
            budget.tick(1 + len(row))
            seen.update(row)
        for leaf in sorted(seen):
            budget.tick()
            occurrences.setdefault(leaf, []).append(path)
            if frozenset() not in frontier and frozenset([leaf]) in frontier:
                singleton.setdefault(leaf, []).append(path)
        if len(occurrences) > budget.limits.max_nodes:
            raise ResourceLimitError("case obligation count limit exceeded")

    combined = {frozenset()}
    for frontier in normalized.values():
        joined = set()
        for left in ordered(combined):
            for right in ordered(frontier):
                budget.tick(1 + len(left) + len(right))
                budget.insert(joined, left | right)
        if retained + len(joined) > budget.limits.max_retained_sets:
            raise ResourceLimitError("case retained-set limit exceeded")
        combined = joined

    impacts = [{"obligation": leaf, "branches": paths,
                "singleton_closes": singleton.get(leaf, [])}
               for leaf, paths in sorted(occurrences.items())]
    impacts.sort(key=lambda x: (-len(x["singleton_closes"]),
                               -len(x["branches"]), x["obligation"]))
    def priority(path):
        frontier = normalized[path]
        if not frontier:
            return (2, 0, 0, path)
        if frozenset() in frontier:
            return (0, 0, 0, path)
        shared = 0
        for row in frontier:
            for leaf in row:
                budget.tick()
                shared = max(shared, len(occurrences[leaf]))
        return (1, -shared, min(map(len, frontier)), path)

    return {"remaining_independent_sets": sorted_sets(combined),
            "branch_families": {p: sorted_sets(f) for p, f in normalized.items()},
            "obligation_impacts": impacts,
            "branch_priority": sorted(normalized, key=priority),
            "work_units": budget.work,
            "mathematical_certification": "NOT_CERTIFIED"}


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
        CREATE TABLE IF NOT EXISTS case_research_acquisition(
          project TEXT NOT NULL REFERENCES case_research_project(id),
          obligation TEXT NOT NULL, graph TEXT NOT NULL, status TEXT NOT NULL,
          proof TEXT, PRIMARY KEY(project,obligation));
        CREATE TABLE IF NOT EXISTS case_research_alternative(
          project TEXT NOT NULL REFERENCES case_research_project(id),
          path TEXT NOT NULL, goal TEXT NOT NULL, attempts INTEGER NOT NULL,
          outcome TEXT NOT NULL, PRIMARY KEY(project,path,goal));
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

    def step(self,*,limits=None,max_replays=1000,scheduling="lexical",max_diagnostics=32):
        """One durable split, leaf proof, join, or finalization action."""
        self._idle()
        if type(max_replays) is not int or max_replays<1:
            raise ValueError("max_replays must be positive")
        if scheduling not in ("lexical", "gap") or type(max_diagnostics) is not int or max_diagnostics < 1:
            raise ValueError("invalid case scheduling policy or diagnostic limit")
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
            if scheduling == "gap":
                aggregate = self._aggregate(state, contexts, budget, max_replays, max_diagnostics)
                path = next(p for p in aggregate["branch_priority"] if p in pending)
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

    def _aggregate(self, state, contexts, budget, max_replays, max_diagnostics, acquired=()):
        tree = state["nodes"]
        leaves = [p for p, n in sorted(tree.items())
                  if n["status"] in ("pending", "unresolved")]
        if len(leaves) > max_diagnostics:
            raise ResourceLimitError("case diagnostic count limit exceeded")
        # A checkpoint is not evidence. Recheck all omitted obligations,
        # including majors and checked joins, before reporting the residual.
        checks = len(self.records) + len(acquired) + sum(
            int("major" in n) + int(n["status"] == "checked")
            for n in tree.values()) + int(state["final"] is not None)
        if checks > max_replays:
            raise ResourceLimitError("aggregate case replay limit exceeded")
        for path, node in sorted(tree.items()):
            ctx, _ = contexts[path]
            if "major" in node:
                budget.tick()
                major = ContextualDiscovery(self.memory, ctx._hypotheses,
                                            node["major"], profile=ctx.profile)
                major._checked(node["major_proof"], major._conditional)
            if node["status"] == "checked":
                budget.tick()
                ctx._checked(node["proof"], ctx._conditional)
        if state["final"] is not None:
            budget.tick()
            self.context._checked(state["final"], self.context._conditional)
        families, formulas, graphs = {}, {}, {}
        for path in leaves:
            budget.tick()
            ctx, _ = contexts[path]
            gap = context_gaps(self.memory, ctx._hypotheses, ctx._conclusion,
                               profile=ctx.profile, limits=budget.limits,
                               records=list(acquired), max_replays=max_replays)
            if gap["unusable_records"]:
                raise ValueError("acquired record unavailable in branch model")
            family = gap["remaining_independent_sets"]
            for row in family:
                for leaf in row:
                    budget.tick()
                    entry = gap["independent_obligations"][leaf]
                    formula = entry["formula"]
                    graphs.setdefault(leaf, entry["graph"])
                    if formulas.setdefault(leaf, formula) != formula:
                        raise ValueError("case obligation identity collision")
            families[path] = family
        result = aggregate_completion_families(families, limits=budget.limits)
        budget.tick(result["work_units"])
        return {**result, "schema": "mathos.aggregate-case-gap/v1",
                "project": self.project, "checkpoint": _digest(state),
                "branch_statuses": {p: tree[p]["status"] for p in leaves},
                "obligation_formulas": formulas,
                "obligation_graphs": graphs, "acquired_records": list(acquired),
                "model_status": ("MODEL_CLOSED_WITH_CONTEXT"
                                 if result["remaining_independent_sets"] == [[]]
                                 else "MODEL_ADDITIONAL_PROOFS")}

    def aggregate_gap_snapshot(self, *, limits=None, max_replays=1000,
                               max_diagnostics=32):
        """Read-only exact residual of the current fixed branch models.

        Single-writer checkpoint contract; replay, each contextual solver
        and aggregation have separate limits, not a global wall-time bound.
        A stale proof or exceeded limit raises; no partial report is returned.
        """
        self._idle()
        if any(type(x) is not int or x < 1 for x in
               (max_replays, max_diagnostics)):
            raise ValueError("case diagnostic limits must be positive integers")
        budget = Budget(Limits() if limits is None else limits)
        state = self._state()
        _, root = self._root(budget, max_replays)
        contexts = self._contexts(state, root, budget)
        return self._aggregate(state, contexts, budget, max_replays, max_diagnostics)

    def _obligation_key(self, graph):
        return "independent:formula:" + _digest({
            "profile": self.context.profile,
            "goal": _contract(self.context.profile, graph)["goal"]})

    def _acquisition_rows(self, budget, max_replays):
        rows, proofs = {}, []
        for leaf, raw, status, proof in self.db.execute(
                "SELECT obligation,graph,status,proof FROM case_research_acquisition "
                "WHERE project=? ORDER BY obligation", (self.project,)):
            budget.tick()
            if len(rows) >= max_replays:
                raise ResourceLimitError("case acquisition row limit exceeded")
            graph = json.loads(raw)
            budget.tick(len(graph["nodes"]))
            if self._obligation_key(graph) != leaf or status not in (
                    "active", "unresolved", "deferred", "withdrawn", "checked"):
                raise ValueError("invalid acquisition row")
            if status == "checked":
                _id(proof)
                self.context._checked(proof, graph)
                proofs.append(proof)
            elif proof is not None:
                raise ValueError("unchecked acquisition has proof pointer")
            rows[leaf] = (graph, status, proof)
        return rows, list(dict.fromkeys(proofs))

    def _refinement_event(self, status, *, state=None, previous=None, **detail):
        event = {"project": self.project, "goal": self.context.goal_id,
                 "status": status, **detail}
        with self.db:
            if state is not None:
                cur = self.db.execute("UPDATE case_research_project SET checkpoint=?,checksum=? "
                                      "WHERE id=? AND checksum=?",
                                      (_json(state), _digest(state), self.project, previous))
                if cur.rowcount != 1:
                    raise ValueError("case checkpoint changed concurrently")
            self.db.execute("INSERT INTO case_research_attempt(project,detail) VALUES(?,?)",
                            (self.project, _json(event)))
        return event

    def refinement_snapshot(self, *, limits=None, max_replays=1000, max_diagnostics=32):
        """Read-only scoped residual under freshly replayed independent acquisitions."""
        self._idle()
        if any(type(x) is not int or x < 1 for x in (max_replays, max_diagnostics)):
            raise ValueError("case diagnostic limits must be positive integers")
        budget = Budget(Limits() if limits is None else limits)
        state = self._state()
        _, root = self._root(budget, max_replays)
        contexts = self._contexts(state, root, budget)
        rows, acquired = self._acquisition_rows(budget, max_replays)
        result = self._aggregate(state, contexts, budget, max_replays, max_diagnostics, acquired)
        return {**result, "acquisition_statuses": {k: v[1] for k, v in rows.items()}}

    def step_refine(self, *, limits=None, max_replays=1000, max_diagnostics=32,
                    dependency_policy="all", max_dependency_trials=16):
        """One ordinary case action, closed-goal acquisition, or leaf refinement.

        First exhaust pending structural work and ready joins. Independent
        obligations are discovered without branch hypotheses. Acquisitions
        never change the original project identity or scope. Checked branch
        proofs use explicit theorem composition with replayed source IDs.
        Optional deletion policy retains only a freshly replayed incumbent.
        Failed deletion attempts do not establish necessity. The trial cap
        bounds extra synthesis calls for this branch, not transitive replay.
        Per-stage bounds are not a global kernel/time budget. Single writer.
        """
        self._idle()
        if dependency_policy not in ("all", "delete"):
            raise ValueError("unknown case dependency policy")
        if type(max_dependency_trials) is not int or max_dependency_trials < 0:
            raise ValueError("dependency trial cap must be a nonnegative integer")
        if any(type(x) is not int or x < 1 for x in (max_replays, max_diagnostics)):
            raise ValueError("case diagnostic limits must be positive integers")
        limits = Limits() if limits is None else limits
        budget = Budget(limits)
        state = self._state()
        tree = state["nodes"]
        if (state["final"] is not None or tree[""]["status"] == "checked"
                or any(n["status"] == "pending" for n in tree.values())
                or any(n["status"] == "split" and all(
                    tree[p+s]["status"] == "checked" for s in ("L", "R"))
                       for p, n in tree.items())):
            return self.step(limits=limits, max_replays=max_replays)
        try:
            _, root = self._root(budget, max_replays)
            contexts = self._contexts(state, root, budget)
            rows, acquired = self._acquisition_rows(budget, max_replays)
            report = self._aggregate(state, contexts, budget, max_replays,
                                     max_diagnostics, acquired)
            # A model-closed leaf is only a candidate; re-prove its original
            # conditional goal with explicit independent record dependencies.
            if acquired:
                for path in report["branch_priority"]:
                    if report["branch_families"][path] != [[]]:
                        continue
                    ctx, _ = contexts[path]
                    result = prove_with_records(ctx, acquired, limits=limits,
                                                max_replays=max_replays)
                    if result["status"] != "kernel_checked":
                        return self._refinement_event("deferred", path=path,
                                                     reason="modeled_leaf_not_checked")
                    rid = result["proof"]
                    selected = list(acquired)
                    optimization = {"optimization_status": "not_requested",
                                    "trials": [], "minimality_certification": "NOT_CERTIFIED"}
                    if dependency_policy == "delete":
                        optimization = minimize_records(
                            ctx, rid, limits=limits, max_trials=max_dependency_trials,
                            max_replays=max_replays)
                        if optimization["status"] != "kernel_checked":
                            return self._refinement_event("deferred", path=path,
                                                         reason="dependency_incumbent_unusable")
                        rid = optimization["proof"]
                        selected = optimization["selected_records"]
                        if (optimization["original_records"] != acquired
                                or selected != [r for r in acquired if r in selected]):
                            raise ValueError("invalid optimized acquisition subset")
                    item = ctx._checked(rid, ctx._conditional)
                    recipe = item["record"]["recipe"]
                    if selected:
                        if recipe["kind"] != "apply" or recipe["arguments"] != selected:
                            raise ValueError("refinement dependency mismatch")
                    elif recipe["kind"] != "term" or item["record"]["dependencies"]:
                        raise ValueError("empty acquisition selection must be independent")
                    previous = _digest(state)
                    tree[path].update(status="checked", proof=rid)
                    return self._refinement_event(
                        "branch_refined", state=state, previous=previous, path=path,
                        proof=rid, acquired_records=acquired, selected_records=selected,
                        dependency_policy=dependency_policy,
                        direct_count_before=len(acquired), direct_count_after=len(selected),
                        optimization_status=optimization["optimization_status"],
                        dependency_trials=len(optimization["trials"]),
                        minimality_certification="NOT_CERTIFIED")
            # Prefer shared singleton closures, then branch occurrence count.
            # Failed agendas are skipped until an explicit retry.
            for impact in report["obligation_impacts"]:
                leaf = impact["obligation"]
                if leaf in rows and rows[leaf][1] != "active":
                    continue
                graph = rows[leaf][0] if leaf in rows else report["obligation_graphs"][leaf]
                if self._obligation_key(graph) != leaf:
                    raise ValueError("independent obligation identity mismatch")
                if leaf not in rows and len(rows) >= max_replays:
                    raise ResourceLimitError("case acquisition row limit exceeded")
                # Existing durable closed-goal agenda; no scoped assumptions.
                plan = ProofDiscovery(self.memory, graph, profile=self.context.profile)
                event = plan.step_omega(limits=limits, max_replays=max_replays)
                outcome, proof = event["status"], None
                status = "active"
                if outcome in ("proved", "proved_goal") and event["goal"] == plan.root:
                    proof = event["proof"]
                    self.context._checked(proof, graph)
                    status = "checked"
                elif outcome in ("unresolved", "deferred"):
                    status = outcome
                with self.db:
                    self.db.execute("INSERT INTO case_research_acquisition VALUES(?,?,?,?,?) "
                                    "ON CONFLICT(project,obligation) DO UPDATE SET "
                                    "status=excluded.status,proof=excluded.proof",
                                    (self.project, leaf, _json(graph), status, proof))
                return self._refinement_event(
                    "obligation_acquired" if proof is not None else "acquisition_attempted",
                    obligation=leaf, acquisition_status=status, discovery_status=outcome,
                    proof=proof)
            return self._refinement_event("unresolved", reason="no_available_acquisition")
        except ResourceLimitError:
            return self._refinement_event("deferred", reason="resource_limit")
        except (ValueError, ReplayFailure):
            return self._refinement_event("deferred", reason="acquisition_or_replay_unusable")

    def repair_quarantine(self, *, limits=None, max_replays=1000,
                          max_dependency_visits=10000):
        """Reconcile a checkpoint with explicit transitive quarantine.

        No proof is admitted or unquarantined. Retained pointers are freshly
        replayed. An unusable immutable source or non-quarantine replay error
        blocks repair. A bad major discards its dependent scheduling subtree,
        not theorem records. Invalid acquisition rows become explicitly
        retryable. The single-writer checkpoint and row changes commit together.
        Visit/replay limits are not bounds on kernel time or transitive replay.
        """
        self._idle()
        if any(type(x) is not int or x < 1 for x in
               (max_replays, max_dependency_visits)):
            raise ValueError("repair limits must be positive integers")
        budget = Budget(Limits() if limits is None else limits)
        state = self._state()
        previous = _digest(state)
        tree = state["nodes"]
        visits = checks = 0

        def tainted(rid):
            nonlocal visits
            seen, todo = set(), [rid]
            while todo:
                current = todo.pop()
                budget.tick()
                if current in seen:
                    continue
                seen.add(current)
                visits += 1
                if visits > max_dependency_visits:
                    raise ResourceLimitError("repair dependency visit limit exceeded")
                _id(current)
                if self.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?",
                                   (current,)).fetchone():
                    return True
                body = self.memory._load(current)
                budget.tick(len(body["dependencies"]))
                todo.extend(body["dependencies"])
            return False

        def verify(ctx, rid, graph):
            nonlocal checks
            checks += 1
            if checks > max_replays:
                raise ResourceLimitError("repair replay limit exceeded")
            budget.tick()
            if tainted(rid):
                return False
            ctx._checked(rid, graph)
            return True

        def outcome(status, **detail):
            return {"project": self.project, "goal": self.context.goal_id,
                    "status": status, **detail}

        try:
            for rid in self.records:
                checks += 1
                if checks > max_replays:
                    raise ResourceLimitError("repair replay limit exceeded")
                if tainted(rid):
                    return outcome("blocked", reason="immutable_source_quarantined",
                                   source=rid)
            _, root = self._root(budget, max_replays)
            contexts = self._contexts(state, root, budget)
            invalid_acquisitions = []
            for leaf, raw, status, proof in self.db.execute(
                    "SELECT obligation,graph,status,proof FROM case_research_acquisition "
                    "WHERE project=? ORDER BY obligation", (self.project,)):
                budget.tick()
                graph = json.loads(raw)
                budget.tick(len(graph["nodes"]))
                if self._obligation_key(graph) != leaf or status not in (
                        "active", "unresolved", "deferred", "withdrawn", "checked"):
                    raise ValueError("invalid acquisition row")
                if status == "checked":
                    if not verify(self.context, proof, graph):
                        invalid_acquisitions.append((leaf, proof))
                elif proof is not None:
                    raise ValueError("unchecked acquisition has proof pointer")

            removed, reopened = [], []
            # Top-down: only retain descendants of a replayed major.
            for path in sorted(tree, key=lambda p: (len(p), p)):
                budget.tick()
                if path not in tree:
                    continue
                node = tree[path]
                ctx, _ = contexts[path]
                if "major" in node:
                    major = ContextualDiscovery(self.memory, ctx._hypotheses,
                                                node["major"], profile=ctx.profile)
                    if not verify(major, node["major_proof"], major._conditional):
                        for child in list(tree):
                            budget.tick()
                            if child != path and child.startswith(path):
                                removed.append(child)
                                del tree[child]
                        tree[path] = {"status": "pending"}
                        reopened.append(path)
            # Bottom-up: a checked join cannot survive a reopened child.
            for path in sorted(tree, key=lambda p: (-len(p), p)):
                budget.tick()
                node = tree[path]
                if node["status"] != "checked":
                    continue
                ctx, _ = contexts[path]
                valid = verify(ctx, node["proof"], ctx._conditional)
                split = "major" in node
                if split and any(tree[path+s]["status"] != "checked" for s in ("L", "R")):
                    valid = False
                if not valid:
                    del node["proof"]
                    node["status"] = "split" if split else "unresolved"
                    reopened.append(path)

            final_cleared = False
            if state["final"] is not None:
                valid = verify(self.context, state["final"], self.context._conditional)
                if not valid or tree[""]["status"] != "checked":
                    state["final"] = None
                    final_cleared = True
            self._contexts(state, root, budget)
            event = outcome("repaired" if (invalid_acquisitions or reopened or final_cleared)
                            else "unchanged",
                            reopened=sorted(reopened), discarded_paths=sorted(removed),
                            invalid_acquisitions=[leaf for leaf, _ in invalid_acquisitions],
                            final_cleared=final_cleared, dependency_visits=visits,
                            replay_checks=checks)
            if event["status"] == "unchanged":
                return event
            with self.db:
                cur = self.db.execute(
                    "UPDATE case_research_project SET checkpoint=?,checksum=? "
                    "WHERE id=? AND checksum=?",
                    (_json(state), _digest(state), self.project, previous))
                if cur.rowcount != 1:
                    raise ValueError("case checkpoint changed concurrently")
                for leaf, proof in invalid_acquisitions:
                    cur = self.db.execute(
                        "UPDATE case_research_acquisition SET status='deferred',proof=NULL "
                        "WHERE project=? AND obligation=? AND status='checked' AND proof=?",
                        (self.project, leaf, proof))
                    if cur.rowcount != 1:
                        raise ValueError("case acquisition changed concurrently")
                self.db.execute("INSERT INTO case_research_attempt(project,detail) VALUES(?,?)",
                                (self.project, _json(event)))
            return event
        except ResourceLimitError:
            return outcome("deferred", reason="resource_limit")
        except (ValueError, ReplayFailure):
            return outcome("deferred", reason="non_quarantine_replay_or_checkpoint_error")

    def retry_obligation(self, obligation):
        """Refresh an exhausted/deferred/withdrawn closed-goal agenda, preserving case tree.

        Discovery agendas are shared by exact closed goal in this database.
        Refresh resets that goal's discovery search, not theorem records.
        """
        self._idle()
        row = self.db.execute("SELECT graph,status FROM case_research_acquisition "
                              "WHERE project=? AND obligation=?",
                              (self.project, obligation)).fetchone()
        if row is None or row[1] not in ("unresolved", "deferred", "withdrawn"):
            raise ValueError("only unresolved, deferred or withdrawn acquisitions are retryable")
        graph = json.loads(row[0])
        if self._obligation_key(graph) != obligation:
            raise ValueError("invalid acquisition identity")
        ProofDiscovery(self.memory, graph, profile=self.context.profile).refresh()
        with self.db:
            self.db.execute("UPDATE case_research_acquisition SET status='active',proof=NULL "
                            "WHERE project=? AND obligation=?", (self.project, obligation))
        return self._refinement_event("acquisition_retried", obligation=obligation)

    def _withdrawn(self, rid, budget):
        """Positive quarantine reachability via validated immutable recipes.

        Missing/corrupt records are not evidence of withdrawal. The index is
        not an authority; load and validate each non-quarantined record.
        """
        pending, seen = [rid], set()
        while pending:
            budget.tick()
            current = pending.pop()
            if current in seen:
                continue
            _id(current)
            seen.add(current)
            if len(seen) > budget.limits.max_nodes:
                raise ResourceLimitError("repair dependency limit exceeded")
            if self.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?",
                               (current,)).fetchone():
                return True
            body = self.memory._load(current)
            budget.tick(len(body["dependencies"]))
            pending.extend(body["dependencies"])
        return False

    def repair_checkpoint(self, *, limits=None, max_replays=1000):
        """Atomically reopen positively withdrawn proof obligations.

        All retained proof pointers are freshly checked. Unavailable kernel,
        malformed records, resource exhaustion and immutable input withdrawal
        defer the entire repair; none is treated as a mathematical refutation.
        If a major is withdrawn its dependent scoped subtree is discarded.
        Other subtrees survive with their exact original proof pointers.
        """
        self._idle()
        if type(max_replays) is not int or max_replays < 1:
            raise ValueError("max_replays must be positive")
        budget = Budget(Limits() if limits is None else limits)
        state = self._state()
        previous = _digest(state)
        tree = state["nodes"]
        try:
            _, root = self._root(budget, max_replays)
            contexts = self._contexts(state, root, budget)
            rows = self.db.execute(
                "SELECT obligation,graph,status,proof FROM case_research_acquisition "
                "WHERE project=? ORDER BY obligation LIMIT ?",
                (self.project, max_replays + 1)).fetchall()
            checks = len(self.records) + len(rows) + sum(
                int("major" in n) + int(n["status"] == "checked")
                for n in tree.values()) + int(state["final"] is not None)
            if checks > max_replays:
                raise ResourceLimitError("repair replay limit exceeded")

            def usable(ctx, graph, rid):
                budget.tick()
                if self._withdrawn(rid, budget):
                    return False
                ctx._checked(rid, graph)
                return True

            invalid_acquisitions = []
            for leaf, raw, status, proof in rows:
                graph = json.loads(raw)
                budget.tick(len(graph["nodes"]))
                if self._obligation_key(graph) != leaf or status not in (
                        "active", "unresolved", "deferred", "withdrawn", "checked"):
                    raise ValueError("invalid repair acquisition row")
                if status == "checked":
                    if not usable(self.context, graph, proof):
                        invalid_acquisitions.append(leaf)
                elif proof is not None:
                    raise ValueError("unchecked acquisition has proof pointer")

            invalid_majors, invalid_proofs = set(), set()
            for path, node in sorted(tree.items()):
                ctx, _ = contexts[path]
                if "major" in node:
                    major = ContextualDiscovery(self.memory, ctx._hypotheses,
                                                node["major"], profile=ctx.profile)
                    if not usable(major, major._conditional, node["major_proof"]):
                        invalid_majors.add(path)
                if node["status"] == "checked" and not usable(
                        ctx, ctx._conditional, node["proof"]):
                    invalid_proofs.add(path)

            final_invalid = state["final"] is not None and not usable(
                self.context, self.context._conditional, state["final"])
            reopened, discarded = [], []
            # Top-down: a withdrawn major changes the justified case split.
            # Descendant scopes are not reused under a different major.
            for path in sorted(invalid_majors, key=lambda p: (len(p), p)):
                if path not in tree:
                    continue
                for child in list(tree):
                    budget.tick()
                    if child != path and child.startswith(path):
                        discarded.append(child)
                        del tree[child]
                tree[path] = {"status": "pending"}
                reopened.append(path)
            # Bottom-up: remove stale joins while retaining checked siblings.
            for path in sorted(tree, key=lambda p: (-len(p), p)):
                budget.tick()
                node = tree[path]
                if node["status"] != "checked":
                    continue
                split = "major" in node
                if path in invalid_proofs or (split and any(
                        tree[path+s]["status"] != "checked" for s in ("L", "R"))):
                    node.pop("proof")
                    node["status"] = "split" if split else "unresolved"
                    reopened.append(path)
            cleared_final = state["final"] is not None and (
                final_invalid or tree[""]["status"] != "checked")
            if cleared_final:
                state["final"] = None
            event = {"project": self.project, "goal": self.context.goal_id,
                     "status": "checkpoint_repaired", "reopened": sorted(reopened),
                     "discarded": sorted(discarded), "withdrawn_acquisitions": invalid_acquisitions,
                     "cleared_final": cleared_final,
                     "preserved_checked": sorted(p for p, n in tree.items()
                                                 if n["status"] == "checked"),
                     "work_units": budget.work}
            if not (reopened or discarded or invalid_acquisitions or cleared_final):
                return {**event, "status": "checkpoint_clean"}
            with self.db:
                cur = self.db.execute("UPDATE case_research_project SET checkpoint=?,checksum=? "
                                      "WHERE id=? AND checksum=?",
                                      (_json(state), _digest(state), self.project, previous))
                if cur.rowcount != 1:
                    raise ValueError("case checkpoint changed concurrently")
                for leaf in invalid_acquisitions:
                    self.db.execute("UPDATE case_research_acquisition SET status='withdrawn',proof=NULL "
                                    "WHERE project=? AND obligation=?", (self.project, leaf))
                self.db.execute("INSERT INTO case_research_attempt(project,detail) VALUES(?,?)",
                                (self.project, _json(event)))
            return event
        except ResourceLimitError:
            return self._refinement_event("deferred", reason="repair_resource_limit")
        except (ValueError, ReplayFailure):
            return self._refinement_event("deferred", reason="repair_replay_unusable")

    def step_recover(self, *, limits=None, max_replays=1000, max_diagnostics=32,
                     dependency_policy="delete", max_dependency_trials=16,
                     alternative_routes=False, max_alternative_steps=16):
        """Repair first; otherwise retry one relevant withdrawn acquisition or refine.

        No automatic retry of merely exhausted/deferred discovery. A directly
        quarantined deterministic recipe may need an alternative supplied by
        the caller. Immutable project input IDs cannot be changed in place.
        """
        if type(alternative_routes) is not bool or type(max_alternative_steps) is not int or max_alternative_steps < 1:
            raise ValueError("invalid alternative route policy or step cap")
        if type(max_diagnostics) is not int or max_diagnostics < 1:
            raise ValueError("max_diagnostics must be positive")
        if dependency_policy not in ("all", "delete"):
            raise ValueError("unknown case dependency policy")
        if type(max_dependency_trials) is not int or max_dependency_trials < 0:
            raise ValueError("dependency trial cap must be nonnegative")
        repair = self.repair_checkpoint(limits=limits, max_replays=max_replays)
        if repair["status"] != "checkpoint_clean":
            return repair
        state = self._state()
        if state["final"] is None and state["nodes"][""]["status"] != "checked":
            try:
                report = self.refinement_snapshot(limits=limits, max_replays=max_replays,
                                                  max_diagnostics=max_diagnostics)
                for impact in report["obligation_impacts"]:
                    leaf = impact["obligation"]
                    if report["acquisition_statuses"].get(leaf) == "withdrawn":
                        return self.retry_obligation(leaf)
            except ResourceLimitError:
                return self._refinement_event("deferred", reason="repair_snapshot_limit")
            except (ValueError, ReplayFailure):
                return self._refinement_event("deferred", reason="repair_snapshot_unusable")
        result = self.step_refine(limits=limits, max_replays=max_replays,
                                  max_diagnostics=max_diagnostics,
                                  dependency_policy=dependency_policy,
                                  max_dependency_trials=max_dependency_trials)
        if alternative_routes and result.get("reason") in (
                "case_replay_or_candidate_unusable", "modeled_leaf_not_checked",
                "no_available_acquisition"):
            # The ordinary attempt did not advance the checkpoint. The
            # fallback may perform one closed-goal discovery operation.
            return self.step_alternative(result.get("path"), limits=limits,
                                         max_replays=max_replays,
                                         max_alternative_steps=max_alternative_steps)
        return result

    def step_alternative(self, path=None, *, limits=None, max_replays=1000,
                         max_alternative_steps=16):
        """One bounded closed-goal discovery step for an unresolved scoped leaf.

        No local assumption is admitted as an independent theorem. The exact
        discharged goal enters the existing durable discovery agenda. A new
        checked proof can use a genuinely different theorem route, but no
        proof is manufactured by relabeling a quarantined record. Internal
        joins still require both branches and the major.
        """
        self._idle()
        if type(max_alternative_steps) is not int or max_alternative_steps < 1:
            raise ValueError("alternative step cap must be positive")
        repair = self.repair_checkpoint(limits=limits, max_replays=max_replays)
        if repair["status"] != "checkpoint_clean":
            return repair
        budget = Budget(Limits() if limits is None else limits)
        state = self._state()
        previous = _digest(state)
        tree = state["nodes"]
        try:
            _, root = self._root(budget, max_replays)
            contexts = self._contexts(state, root, budget)
            eligible = [p for p, n in tree.items()
                        if n["status"] in ("pending", "unresolved")]
            if path is not None and path not in eligible:
                raise ValueError("alternative discovery requires an unresolved leaf")
            candidates = []
            for p in eligible if path is None else [path]:
                budget.tick()
                ctx, _ = contexts[p]
                row = self.db.execute(
                    "SELECT attempts,outcome FROM case_research_alternative "
                    "WHERE project=? AND path=? AND goal=?",
                    (self.project, p, ctx.goal_id)).fetchone()
                count, outcome = row if row is not None else (0, "active")
                if count >= max_alternative_steps or outcome == "unresolved":
                    continue
                candidates.append((count, p))
            if not candidates:
                return self._refinement_event("unresolved", reason="alternative_frontier_exhausted")
            count, path = min(candidates)
            ctx, _ = contexts[path]
            plan = ProofDiscovery(self.memory, ctx.conditional_graph, profile=ctx.profile)
            _, pointer = plan._read(plan.root)
            if pointer is not None and self._withdrawn(pointer, budget):
                # Only confirmed withdrawal triggers automatic refresh.
                plan.refresh()
                outcome, proof = "withdrawn_pointer_refreshed", None
            else:
                result = plan.step_omega(limits=budget.limits, max_replays=max_replays)
                outcome, proof = result["status"], None
                if outcome in ("proved", "proved_goal") and result["goal"] == plan.root:
                    proof = result["proof"]
                    ctx._checked(proof, ctx._conditional)
                    if self._withdrawn(proof, budget):
                        raise ValueError("alternative depends on withdrawn theorem")
                    tree[path].update(status="checked", proof=proof)
            event = {"project": self.project, "goal": self.context.goal_id,
                     "status": "branch_alternative_checked" if proof else "alternative_attempted",
                     "path": path, "conditional_goal": ctx.goal_id,
                     "discovery_status": outcome, "attempt": count + 1}
            if proof is not None:
                event["proof"] = proof
            with self.db:
                if proof is not None:
                    cur = self.db.execute("UPDATE case_research_project SET checkpoint=?,checksum=? "
                                          "WHERE id=? AND checksum=?",
                                          (_json(state), _digest(state), self.project, previous))
                    if cur.rowcount != 1:
                        raise ValueError("case checkpoint changed concurrently")
                self.db.execute("INSERT INTO case_research_alternative VALUES(?,?,?,?,?) "
                                "ON CONFLICT(project,path,goal) DO UPDATE SET "
                                "attempts=excluded.attempts,outcome=excluded.outcome",
                                (self.project, path, ctx.goal_id, count + 1,
                                 "checked" if proof else outcome))
                self.db.execute("INSERT INTO case_research_attempt(project,detail) VALUES(?,?)",
                                (self.project, _json(event)))
            return event
        except ResourceLimitError:
            return self._refinement_event("deferred", reason="alternative_resource_limit")
        except (ValueError, ReplayFailure):
            return self._refinement_event("deferred", reason="alternative_replay_unusable")

    def retry_alternative(self, path, *, limits=None, max_replays=1000):
        """Explicitly reset the bounded search round for an unresolved leaf.

        The exact-goal discovery agenda is shared with other research users
        of this database. Refresh does not edit admitted theorem evidence.
        """
        self._idle()
        budget = Budget(Limits() if limits is None else limits)
        state = self._state()
        if path not in state["nodes"] or state["nodes"][path]["status"] not in (
                "pending", "unresolved"):
            raise ValueError("alternative retry requires an unresolved leaf")
        _, root = self._root(budget, max_replays)
        ctx, _ = self._contexts(state, root, budget)[path]
        ProofDiscovery(self.memory, ctx.conditional_graph, profile=ctx.profile).refresh()
        with self.db:
            self.db.execute("DELETE FROM case_research_alternative "
                            "WHERE project=? AND path=? AND goal=?",
                            (self.project, path, ctx.goal_id))
        return self._refinement_event("alternative_retried", path=path,
                                     conditional_goal=ctx.goal_id)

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
