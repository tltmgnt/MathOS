"""Data-only composition of generated, tactic and explicit Mathlib proofs.

A dependency is a local Lean theorem with its exact original type and proof,
never an axiom or a serialized assertion of kernel success. The whole
dependency DAG is regenerated once in the final checked declaration.
"""
from itertools import combinations

from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory.universal_ir import render

TACTICS={"propositional":"intros; tauto",
         "linear":"intros; linarith",
         "nonlinear":"intros; nlinarith",
         "simplify":"intros; simp_all",
         "assumption":"intros; assumption"}
CONSTRUCTORS={"and":("And.intro",2),"iff":("Iff.intro",2),
              "or_left":("Or.inl",1),"or_right":("Or.inr",1)}
GENERATED={
    "preordering":"kernel_algebraic",
    "root_cover":"kernel_root_cover",
    "univariate_qe":"kernel_univariate_qe",
    "polynomial_witness":"kernel_parameter_witnesses",
    "dependent_strategy":"kernel_dependent_strategies",
    "implicit_root_strategy":"kernel_implicit_root_strategies",
    "parameter_partition":"kernel_parameter_partitions",
}


def dependencies(recipe):
    if type(recipe) is not dict or recipe.get("kind")!="kernel_compose":
        raise ValueError("invalid composition recipe")
    rule=recipe.get("rule")
    if rule=="apply" and set(recipe)=={"kind","rule","function","arguments"}:
        args=recipe["arguments"]
        if type(args) is not list or not args:
            raise ValueError("application requires arguments")
        ids=[recipe["function"]]+args
    elif rule=="specialize" and set(recipe)=={"kind","rule","function","terms"}:
        if type(recipe["terms"]) is not list or not recipe["terms"]:
            raise ValueError("closed specialization terms required")
        for term in recipe["terms"]:
            ml.contract(term)
        ids=[recipe["function"]]
    elif rule=="counterexample" and set(recipe)=={"kind","rule","source","terms"}:
        if type(recipe["terms"]) is not list or not recipe["terms"]:
            raise ValueError("closed counterexample arguments required")
        for term in recipe["terms"]:
            ml.contract(term)
        ids=[recipe["source"]]
    elif rule=="semantic_transport" and set(recipe)=={"kind","rule","source","bridge"}:
        ids=[recipe["source"],recipe["bridge"]]
    elif rule=="algebraic_probe" and set(recipe)=={"kind","rule","carrier","operation","law"}:
        from remetheon.memory.kernel_invariant_theory import concrete_law
        concrete_law(recipe["carrier"],recipe["operation"],recipe["law"])
        ids=[]
    elif rule=="algebraic_guards" and set(recipe)=={"kind","rule","name","laws"}:
        from remetheon.memory.kernel_invariant_theory import abstract_invariant
        abstract_invariant(recipe["name"],recipe["laws"])
        ids=[]
    elif rule=="abstract_algebra" and set(recipe)=={"kind","rule","name"}:
        from remetheon.memory.kernel_invariant_theory import abstract_invariant
        if recipe["name"]!="homomorphism_idempotence":
            abstract_invariant(recipe["name"])
        ids=[]
    elif rule=="hierarchy_probe" and set(recipe)=={"kind","rule","probe","subject"}:
        from remetheon.memory.kernel_algebraic_hierarchy import probe_goal
        probe_goal(recipe["probe"],recipe["subject"])
        ids=[]
    elif rule=="hierarchy_generic" and set(recipe)=={"kind","rule","mode","levels"}:
        from remetheon.memory.kernel_algebraic_hierarchy import abstract_distributivity
        levels=recipe["levels"]
        if type(levels) is not list or len(levels)!=2:
            raise ValueError("two explicit universe levels required")
        abstract_distributivity(recipe["mode"],*levels)
        ids=[]
    elif rule=="hierarchy_countermodel" and set(recipe)=={"kind","rule","name","laws"}:
        from remetheon.memory.kernel_algebraic_hierarchy import countermodel_goal
        countermodel_goal(recipe["name"],recipe["laws"])
        ids=[]
    elif rule=="hierarchy_bundle" and set(recipe)=={"kind","rule","bundle","subject","arguments"}:
        from remetheon.memory.kernel_algebraic_hierarchy import bundle_parts
        parts=bundle_parts(recipe["bundle"],recipe["subject"])
        ids=recipe["arguments"]
        if type(ids) is not list or len(ids)!=len(parts):
            raise ValueError("invalid law bundle arguments")
    elif rule=="hierarchy_forget" and set(recipe)=={"kind","rule","carrier","child","parent","source"}:
        from remetheon.memory.kernel_algebraic_hierarchy import PARENTS, profile_goal
        profile_goal(recipe["carrier"],recipe["child"])
        if recipe["parent"] not in PARENTS[recipe["child"]]:
            raise ValueError("invalid direct hierarchy parent")
        ids=[recipe["source"]]
    elif rule=="categorical_finite" and set(recipe)=={"kind","rule","task","subject","arguments"}:
        from remetheon.memory.kernel_categorical_theory import requirements, goal
        parts=requirements(recipe["task"],recipe["subject"])
        goal(recipe["task"],recipe["subject"])
        ids=recipe["arguments"]
        if type(ids) is not list or len(ids)!=len(parts):
            raise ValueError("invalid categorical dependencies")
    elif rule=="categorical_abstract" and set(recipe)=={"kind","rule","property","levels"}:
        from remetheon.memory.kernel_categorical_abstraction import goal
        levels=recipe["levels"]
        if type(levels) is not list or len(levels)!=2:
            raise ValueError("two explicit universe levels required")
        goal(recipe["property"],*levels)
        ids=[]
    elif rule=="categorical_construction" and set(recipe)=={"kind","rule","construction","levels"}:
        from remetheon.memory.kernel_category_discovery import goal
        goal(recipe["construction"],recipe["levels"])
        ids=[]
    elif rule=="universal_structure" and set(recipe)=={"kind","rule","construction","levels"}:
        from remetheon.memory.kernel_universal_structures import goal
        goal(recipe["construction"],recipe["levels"])
        ids=[]
    elif rule=="type_adjunction" and set(recipe)=={"kind","rule","construction","levels"}:
        from remetheon.memory.kernel_type_adjunctions import goal
        goal(recipe["construction"],recipe["levels"])
        ids=[]
    elif rule=="higher_coherence" and set(recipe)=={"kind","rule","construction","levels"}:
        from remetheon.memory.kernel_higher_coherence import goal
        goal(recipe["construction"],recipe["levels"])
        ids=[]
    elif rule=="adjunction_finite" and set(recipe)=={"kind","rule","task","subject","arguments"}:
        from remetheon.memory.kernel_adjunction_theory import requirements, goal
        parts=requirements(recipe["task"],recipe["subject"])
        goal(recipe["task"],recipe["subject"])
        ids=recipe["arguments"]
        if type(ids) is not list or len(ids)!=len(parts):
            raise ValueError("invalid adjunction dependencies")
    elif rule=="yoneda_abstract" and set(recipe)=={"kind","rule","property","levels"}:
        from remetheon.memory.kernel_yoneda_theory import goal
        levels=recipe["levels"]
        if type(levels) is not list or len(levels)!=3:
            raise ValueError("three explicit universe levels required")
        goal(recipe["property"],*levels)
        ids=[]
    elif rule=="topos_finite" and set(recipe)=={"kind","rule","task","subject","arguments"}:
        from remetheon.memory.kernel_topos_logic import requirements, goal
        parts=requirements(recipe["task"],recipe["subject"])
        goal(recipe["task"],recipe["subject"])
        ids=recipe["arguments"]
        if type(ids) is not list or len(ids)!=len(parts):
            raise ValueError("invalid topos dependencies")
    elif rule=="heyting_finite" and set(recipe)=={"kind","rule","subject","source"}:
        from remetheon.memory.kernel_heyting_logic import goal
        subject=recipe["subject"]
        if type(subject) is not list or len(subject)!=2:
            raise ValueError("invalid Heyting subject")
        goal(*subject)
        ids=[recipe["source"]]
    elif rule=="heyting_countermodel" and set(recipe)=={"kind","rule","subject","element","source"}:
        from remetheon.memory.kernel_heyting_logic import countermodel_goal
        countermodel_goal(recipe["subject"],recipe["element"])
        ids=[recipe["source"]]
    elif rule=="heyting_abstract" and set(recipe)=={"kind","rule","name"}:
        from remetheon.memory.kernel_heyting_logic import abstract_goal
        abstract_goal(recipe["name"])
        ids=[]
    elif rule=="ordered_conjunction" and set(recipe)=={"kind","rule","arguments"}:
        ids=recipe["arguments"]
        if type(ids) is not list or not ids:
            raise ValueError("nonempty ordered conjunction required")
    elif rule=="construct" and set(recipe)=={"kind","rule","constructor","arguments"}:
        c=recipe["constructor"]
        args=recipe["arguments"]
        if type(c) is not str or c not in CONSTRUCTORS or type(args) is not list or len(args)!=CONSTRUCTORS[c][1]:
            raise ValueError("invalid proof constructor")
        ids=args
    elif rule=="project" and set(recipe)=={"kind","rule","source","path"}:
        path=recipe["path"]
        if type(path) is not list or not path or any(x not in ("left","right","mp","mpr") for x in path):
            raise ValueError("invalid projection path")
        ids=[recipe["source"]]
    elif rule=="transitivity" and set(recipe)=={"kind","rule","left","right"}:
        ids=[recipe["left"],recipe["right"]]
    elif rule=="congruence" and set(recipe)=={"kind","rule","context","equality"}:
        ml.contract(recipe["context"])
        ids=[recipe["equality"]]
    elif rule=="derive" and set(recipe)=={"kind","rule","strategy","premises"}:
        strategy=recipe["strategy"]
        if type(strategy) is not str or strategy not in TACTICS or type(recipe["premises"]) is not list:
            raise ValueError("unknown reviewed derivation")
        ids=recipe["premises"]
    else:
        raise ValueError("unknown composition rule")
    return list(dict.fromkeys(tm._id(rid) for rid in ids))


def _prefix(graph):
    nodes=graph["nodes"]
    root=graph["root"]
    prefix=[]
    while nodes[root]["op"] in ("forall","arrow"):
        node=nodes[root]
        prefix.append(node)
        root=node["body"] if node["op"]=="forall" else node["right"]
    return prefix,root


def projection(graph,path):
    """Extract a conjunct or direction of an iff, preserving its hypotheses."""
    ml.contract(graph)
    if type(path) is not list or not path:
        raise ValueError("nonempty projection path required")
    prefix,root=_prefix(graph)
    nodes=[dict(n) for n in graph["nodes"]]
    selectors=[]
    for i,direction in enumerate(path):
        node=nodes[root]
        if node["op"]=="and" and direction in ("left","right"):
            root=node[direction]
            selectors.append("1" if direction=="left" else "2")
        elif node["op"]=="iff" and direction in ("mp","mpr") and i==len(path)-1:
            left,right=node["left"],node["right"]
            if direction=="mpr":
                left,right=right,left
            root=len(nodes)
            nodes.append({"op":"arrow","left":left,"right":right})
            selectors.append(direction)
        else:
            raise ValueError("projection path does not match theorem structure")
    for node in reversed(prefix):
        new=dict(node)
        new["body" if node["op"]=="forall" else "right"]=root
        root=len(nodes)
        nodes.append(new)
    result={"nodes":nodes,"root":root}
    ml.contract(result)
    return result,len(prefix),selectors


def projections(graph):
    """Lazy traversal of all extractable conjunctions and equivalence directions."""
    ml.contract(graph)
    _,root=_prefix(graph)
    nodes=graph["nodes"]
    pending=[(root,[])]
    while pending:
        i,path=pending.pop()
        node=nodes[i]
        if path:
            yield path,projection(graph,path)[0]
        if node["op"]=="and":
            pending.append((node["right"],path+["right"]))
            pending.append((node["left"],path+["left"]))
        elif node["op"]=="iff":
            for direction in ("mp","mpr"):
                yield path+[direction],projection(graph,path+[direction])[0]


def _proof(graph,recipe,names,bodies):
    dependencies(recipe)
    rule=recipe["rule"]
    if rule=="apply":
        return "exact "+names[recipe["function"]]+"".join(" "+names[rid] for rid in recipe["arguments"])
    if rule=="specialize":
        return "exact "+names[recipe["function"]]+"".join(
            " ("+render(term,allowed_constants=ml.MATHLIB_CONSTANTS)+")" for term in recipe["terms"])
    if rule=="counterexample":
        from remetheon.memory.autonomous_kernel_theory import instance, negation
        node=graph["nodes"][graph["root"]]
        if node["op"]!="not":
            raise ValueError("counterexample requires negated universal target")
        original={"nodes":graph["nodes"],"root":node["arg"]}
        expected=negation(instance(original,recipe["terms"]))
        from remetheon.memory.theorem_schema import alpha_equal
        if not alpha_equal(
                expected,bodies[recipe["source"]]["graph"],profile=tm.MATHLIB_PROFILE):
            raise ValueError("counterexample source targets a different instance")
        args="".join(" ("+render(t,allowed_constants=ml.MATHLIB_CONSTANTS)+")" for t in recipe["terms"])
        # A single proof term works both at the top level and inside a
        # replayed dependency, without indentation-sensitive tactic sequencing.
        return "exact (fun hall => "+names[recipe["source"]]+" (hall"+args+"))"
    if rule=="semantic_transport":
        from remetheon.memory.semantic_kernel_theory import transport_proof
        source,bridge=recipe["source"],recipe["bridge"]
        return transport_proof(graph,bodies[source]["graph"],bodies[bridge]["graph"],names[source],names[bridge])
    if rule=="algebraic_probe":
        from remetheon.memory.kernel_invariant_theory import probe_proof
        return probe_proof(graph,recipe["carrier"],recipe["operation"],recipe["law"])
    if rule=="algebraic_guards":
        from remetheon.memory.kernel_invariant_theory import guard_proof
        return guard_proof(graph,recipe["name"],recipe["laws"])
    if rule=="abstract_algebra":
        from remetheon.memory.kernel_invariant_theory import abstract_proof
        return abstract_proof(graph,recipe["name"])
    if rule=="hierarchy_probe":
        from remetheon.memory.kernel_algebraic_hierarchy import probe_proof
        return probe_proof(graph,recipe["probe"],recipe["subject"])
    if rule=="hierarchy_generic":
        from remetheon.memory.kernel_algebraic_hierarchy import generic_proof
        return generic_proof(graph,recipe["mode"],*recipe["levels"])
    if rule=="hierarchy_countermodel":
        from remetheon.memory.kernel_algebraic_hierarchy import countermodel_proof
        return countermodel_proof(graph,recipe["name"],recipe["laws"])
    if rule=="hierarchy_bundle":
        from remetheon.memory.kernel_algebraic_hierarchy import bundle_proof
        return bundle_proof(graph,recipe["bundle"],recipe["subject"],recipe["arguments"],names,bodies)
    if rule=="hierarchy_forget":
        from remetheon.memory.kernel_algebraic_hierarchy import forget_proof
        return forget_proof(graph,recipe["carrier"],recipe["child"],recipe["parent"],recipe["source"],names,bodies)
    if rule=="categorical_finite":
        from remetheon.memory.kernel_categorical_theory import proof
        return proof(graph,recipe["task"],recipe["subject"],recipe["arguments"],names,bodies)
    if rule=="categorical_abstract":
        from remetheon.memory.kernel_categorical_abstraction import proof
        return proof(graph,recipe["property"],*recipe["levels"])
    if rule=="categorical_construction":
        from remetheon.memory.kernel_category_discovery import proof
        return proof(graph,recipe["construction"],recipe["levels"])
    if rule=="universal_structure":
        from remetheon.memory.kernel_universal_structures import proof
        return proof(graph,recipe["construction"],recipe["levels"])
    if rule=="type_adjunction":
        from remetheon.memory.kernel_type_adjunctions import proof
        return proof(graph,recipe["construction"],recipe["levels"])
    if rule=="higher_coherence":
        from remetheon.memory.kernel_higher_coherence import proof
        return proof(graph,recipe["construction"],recipe["levels"])
    if rule=="adjunction_finite":
        from remetheon.memory.kernel_adjunction_theory import proof
        return proof(graph,recipe["task"],recipe["subject"],recipe["arguments"],names,bodies)
    if rule=="yoneda_abstract":
        from remetheon.memory.kernel_yoneda_theory import proof
        return proof(graph,recipe["property"],*recipe["levels"])
    if rule=="topos_finite":
        from remetheon.memory.kernel_topos_logic import proof
        return proof(graph,recipe["task"],recipe["subject"],recipe["arguments"],names,bodies)
    if rule=="heyting_finite":
        from remetheon.memory.kernel_heyting_logic import proof
        return proof(graph,recipe["subject"],recipe["source"],names,bodies)
    if rule=="heyting_countermodel":
        from remetheon.memory.kernel_heyting_logic import countermodel_proof
        return countermodel_proof(graph,recipe["subject"],recipe["element"],recipe["source"],names,bodies)
    if rule=="heyting_abstract":
        from remetheon.memory.kernel_heyting_logic import abstract_proof
        return abstract_proof(graph,recipe["name"])
    if rule=="ordered_conjunction":
        from mathos.research.composed_operator_trace import bundle_proof
        return bundle_proof(graph,recipe["arguments"],names,bodies)
    if rule=="construct":
        return "exact "+CONSTRUCTORS[recipe["constructor"]][0]+"".join(" "+names[rid] for rid in recipe["arguments"])
    if rule=="transitivity":
        return "exact Eq.trans "+names[recipe["left"]]+" "+names[recipe["right"]]
    if rule=="congruence":
        context=render(recipe["context"],allowed_constants=ml.MATHLIB_CONSTANTS)
        return "exact congrArg ("+context+") "+names[recipe["equality"]]
    if rule=="derive":
        # Tactics may use the selected dependencies and their full
        # declared transitive closure, all regenerated in this proof.
        return TACTICS[recipe["strategy"]]
    source=recipe["source"]
    expected,n,selectors=projection(bodies[source]["graph"],recipe["path"])
    if expected!=graph:
        raise ValueError("projection targets a different exact graph")
    args=["proj_arg"+str(i) for i in range(n)]
    value="("+names[source]+"".join(" "+x for x in args)+")"
    # Keep the tactic sequence on one line so it replays at either nesting level.
    return ("intro "+" ".join(args)+"; " if args else "")+"exact "+value+"".join("."+x for x in selectors)


def _ordinary(body,resolved):
    """Rebuild legacy explicit terms or reviewed generated tactic proofs."""
    recipe=body["recipe"]
    kind=recipe["kind"]
    graph=body["graph"]
    term=None
    if kind=="term":
        term=recipe["term"]
    elif kind=="apply":
        term=tm._application(recipe,resolved)
    elif kind=="construct":
        term=tm._construction(recipe,resolved)
    elif kind=="specialize":
        term=tm._specialization(recipe,resolved)
    elif kind in ("congruence","transitivity"):
        term=tm._equality_composition(recipe,resolved)
    elif kind=="strategy":
        strategy=recipe["strategy"]
        if type(strategy) is not str or strategy not in ml.MATHLIB_STRATEGIES:
            raise ValueError("unknown reviewed Mathlib strategy")
        return None,"by\n  "+ml.MATHLIB_STRATEGIES[strategy]
    elif kind in GENERATED:
        import importlib
        translate=importlib.import_module("remetheon.memory."+GENERATED[kind]).translate
        args=[recipe["certificate"]]+([recipe["decision"]] if kind=="root_cover" else [])
        expected,proof=translate(*args)
        if graph!=expected:
            raise ValueError("dependency certificate targets a different graph")
        return None,proof
    else:
        raise ValueError("unsupported dependency recipe")
    return term,render(term,allowed_constants=ml.MATHLIB_CONSTANTS)


def translate(graph,recipe,records):
    """Regenerate a closed proof from dependency-first immutable records.

    Every record identity, exact dependency list and graph is validated.
    Records must be precisely the transitive closure of the final recipe.
    No caller source or claimed verification flag is accepted.
    """
    ml.contract(graph)
    roots=dependencies(recipe)
    if type(records) is not list:
        raise ValueError("dependency record list required")
    bodies={}
    for record in records:
        if type(record) is not dict or set(record)!={"id","body"}:
            raise ValueError("invalid dependency record")
        rid=tm._id(record["id"])
        body=record["body"]
        if (type(body) is not dict or set(body)!={"version","profile","graph","recipe","dependencies"}
                or body["version"]!="theorem-memory/v1" or body["profile"]!=tm.MATHLIB_PROFILE
                or tm._digest(body)!=rid or tm._dependencies(body["recipe"])!=body["dependencies"]
                or rid in bodies or any(d not in bodies for d in body["dependencies"])):
            raise ValueError("invalid or out-of-order dependency record")
        ml.contract(body["graph"])
        bodies[rid]=body
    needed=set()
    pending=list(roots)
    while pending:
        rid=pending.pop()
        if rid not in needed:
            if rid not in bodies:
                raise ValueError("missing dependency record")
            needed.add(rid)
            pending.extend(bodies[rid]["dependencies"])
    if needed!=set(bodies):
        raise ValueError("extra dependency record")
    names={}
    resolved={}
    lines=["classical"]
    for i,(rid,body) in enumerate(bodies.items()):
        name="stored_proof_"+str(i)
        goal=ml.contract(body["graph"])["goal"]
        if body["recipe"]["kind"]=="kernel_compose":
            term=None
            proof="by\n  "+_proof(body["graph"],body["recipe"],names,bodies)
        else:
            term,proof=_ordinary(body,resolved)
        text=proof.splitlines()
        lines+=["have "+name+" : "+goal+" := "+text[0]]+text[1:]
        names[rid]=name
        resolved[rid]={"record":body,"term":term}
    lines+=_proof(graph,recipe,names,bodies).splitlines()
    return "by\n  "+"\n  ".join(lines)


def admit(memory,graph,recipe):
    return memory.admit(graph,recipe,profile=tm.MATHLIB_PROFILE)


def extract(memory,source):
    """Replay source and admit reusable projections one by one."""
    item=memory.replay(source)
    if item["record"]["profile"]!=tm.MATHLIB_PROFILE:
        raise ValueError("Mathlib source required")
    for path,graph in projections(item["record"]["graph"]):
        recipe={"kind":"kernel_compose","rule":"project","source":source,"path":path}
        try:
            rid=admit(memory,graph,recipe)
        except tm.ReplayFailure as exc:
            yield {"status":exc.report.get("status","rejected"),"path":path,"graph":graph}
        else:
            yield {"status":"kernel_checked","path":path,"graph":graph,"id":rid}


def search(memory,graph):
    """Search the finite current theorem snapshot without a fixed subset cap.

    Feature-ranked candidates are hints. Include every remaining record in
    the same profile. All finite subsets and reviewed tactics are tried;
    an exhausted snapshot is unresolved, not false.
    """
    ml.contract(graph)
    exact=memory.reuse_exact(graph,profile=tm.MATHLIB_PROFILE)
    if exact is not None:
        yield {"status":"kernel_checked","id":exact["id"]}
        return
    ids=list(dict.fromkeys(rid for rid,_ in memory.candidates(graph,profile=tm.MATHLIB_PROFILE)))
    ids=list(dict.fromkeys(ids+[rid for rid, in memory.db.execute(
        "SELECT id FROM theorem_record WHERE profile=? ORDER BY id",(tm.MATHLIB_PROFILE,))]))
    for size in range(len(ids)+1):
        for group in combinations(ids,size):
            for strategy in TACTICS:
                recipe={"kind":"kernel_compose","rule":"derive","strategy":strategy,"premises":list(group)}
                try:
                    rid=admit(memory,graph,recipe)
                except tm.ReplayFailure as exc:
                    yield {"status":exc.report.get("status","rejected"),"recipe":recipe}
                except ValueError:
                    yield {"status":"unavailable_dependency","recipe":recipe}
                else:
                    yield {"status":"kernel_checked","id":rid,"recipe":recipe}
                    return
    yield {"status":"unresolved","scope":"finite_theorem_snapshot"}
