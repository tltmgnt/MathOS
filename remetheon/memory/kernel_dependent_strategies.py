"""Proof-producing dependent polynomial strategies for alternating real games.

Each winning move is a polynomial in free parameters and preceding opponent
coordinates only. All terminal claims reduce to exact implication certificates.
Search is lazy and fair, not a decision procedure for general Skolem synthesis.
"""
from fractions import Fraction as Q
from itertools import count, product
from remetheon.memory import kernel_parameter_witnesses as k
from remetheon.memory import kernel_algebraic as ka
from remetheon.memory import mathlib_adapter as ml
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research import semialgebraic_certificates as s


def _problem(free,quantifiers,polynomials,formula,guards,guard_formula,truth):
    if (type(free) is not int or free<0 or type(quantifiers) is not list or
            not quantifiers or any(q not in ("exists","forall") for q in quantifiers)
            or type(truth) is not bool):
        raise ValueError("invalid quantified game")
    fs=k._input(free+len(quantifiers),polynomials,formula,[])
    gs=k._input(free,guards,guard_formula,[])
    owner="exists" if truth else "forall"
    dimensions=[]
    d=free
    for q in quantifiers:
        if q==owner:
            dimensions.append(d)
        else:
            d+=1
    return fs,gs,owner,dimensions,d


def _plan(free,quantifiers,owner,dimensions,d,w):
    if type(w) is not list or len(w)!=len(dimensions):
        raise ValueError("one polynomial per winning move required")
    terms=[{p._monomial(d,(i,)):Q(1)} for i in range(free)]
    moves=[]
    i,j=free,0
    for q in quantifiers:
        if q==owner:
            f=p.read(w[j],dimensions[j])
            terms.append(k._pad(f,d-i))
            moves.append(f)
            j+=1
        else:
            terms.append({p._monomial(d,(i,)):Q(1)})
            moves.append(None)
            i+=1
    return terms,moves


def obligations(free,quantifiers,polynomials,formula,guards,guard_formula,truth,witnesses):
    fs,gs,owner,dimensions,d=_problem(free,quantifiers,polynomials,formula,guards,guard_formula,truth)
    if type(witnesses) is not list or len(witnesses)!=len(guard_formula):
        raise ValueError("one strategy per guard clause required")
    tasks=[]
    for guard,w in zip(guard_formula,witnesses):
        terms,_=_plan(free,quantifiers,owner,dimensions,d,w)
        body=[k._substitute(f,terms,d) for f in fs]
        phi=[[[j+len(gs),r] for j,r in clause] for clause in formula]
        # For a counterstrategy prove that guard AND the substituted
        # original body is impossible, rather than trusting a dual formula.
        A=[guard] if truth else [guard+clause for clause in phi]
        B=phi if truth else []
        tasks.append({"dimension":d,"polynomials":[p.rows(f) for f in
                         [k._pad(g,d-free) for g in gs]+body],
                      "antecedent":A,"consequent":B})
    return tasks


def translate(recipe):
    fields={"version","free","quantifiers","polynomials","formula","guards",
            "guard_formula","truth","witnesses","certificates"}
    if type(recipe) is not dict or set(recipe)!=fields or recipe["version"]!="dependent-polynomial-strategy/v1":
        raise ValueError("invalid strategy recipe")
    data={x:v for x,v in recipe.items() if x not in ("version","certificates")}
    tasks=obligations(**data)
    certs=recipe["certificates"]
    if type(certs) is not list or len(certs)!=len(tasks):
        raise ValueError("one terminal proof package per guard clause required")
    free=recipe["free"]
    q=recipe["quantifiers"]
    phi=recipe["formula"]
    guards=recipe["guard_formula"]
    truth=recipe["truth"]
    fs,gs,owner,dimensions,d=_problem(free,q,recipe["polynomials"],phi,
                                        recipe["guards"],guards,truth)
    G=ka._Graph(free+len(q))
    root=k._formula(G,fs,phi)
    for i in reversed(range(len(q))):
        root=G.node(q[i],binder=free+i,domain=G.real,body=root)
    if not truth:
        root=G.node("not",arg=root)
    root=G.node("arrow",left=k._formula(G,gs,guards),right=root)
    for i in reversed(range(free)):
        root=G.node("forall",binder=i,domain=G.real,body=root)
    graph={"nodes":G.nodes,"root":root}
    steps=["classical"]
    for i,(task,c) in enumerate(zip(tasks,certs)):
        g,proof=k.implication(**task,certificates=c)
        lines=proof.splitlines()
        steps+=["have leaf"+str(i)+" : "+ml.contract(g)["goal"]+" := "+lines[0]]+lines[1:]
    params=["v"+str(i) for i in range(free)]
    steps+=["intro "+" ".join(params+["hg"])]
    for i,(guard,w,task) in enumerate(zip(guards,recipe["witnesses"],tasks)):
        _,moves=_plan(free,q,owner,dimensions,d,w)
        variables=params[:]
        all_terms=params[:]
        branch=[]
        hgame="hgame"
        if not truth:
            branch+=["intro hgame"]
        for j,(quantifier,f) in enumerate(zip(q,moves)):
            name="opponent"+str(j)
            if quantifier==owner:
                value=k._render(f,variables)
                all_terms.append(value)
                if truth:
                    branch+=["refine ⟨"+value+", ?_⟩"]
                else:
                    next_h="game"+str(j)
                    branch+=["have "+next_h+" := "+hgame+" ("+value+")"]
                    hgame=next_h
            else:
                variables.append(name)
                all_terms.append(name)
                if truth:
                    branch+=["intro "+name]
                else:
                    next_h="game"+str(j)
                    branch+=["obtain ⟨"+name+", "+next_h+"⟩ := "+hgame]
                    hgame=next_h
        normalized=[p.read(f,d) for f in task["polynomials"][len(gs):]]
        names=[]
        for j,(f,g) in enumerate(zip(fs,normalized)):
            name="subst_eq"+str(j)
            names.append(name)
            branch+=["have "+name+" : "+k._render(f,all_terms)+" = "+k._render(g,variables)+" := by ring"]
        call="leaf"+str(i)+"".join(" ("+v+")" for v in variables)
        if truth:
            branch+=["have hs := "+call+" (Or.inl hc)"]
            branch+=["simpa only ["+", ".join(names)+"] using hs" if names else "exact hs"]
        else:
            branch+=["have hb : "+k._text(normalized,phi,variables)+" := by",
                     "  "+("simpa only ["+", ".join(names)+"] using "+hgame if names else "exact "+hgame),
                     "exact "+call+" (by tauto)"]
        steps+=["rcases hg with hc | hg","· "+branch[0]]+k._indent(branch[1:])
    steps+=["exact hg.elim"]
    return graph,"by\n  "+"\n  ".join(steps)


def _affine_hints(fs,phi,free,quantifiers,owner):
    """Extract y = polynomial(earlier opponents) from explicit equalities.

    Only constant nonzero coefficients of the chosen coordinate are solved.
    Later and earlier winning variables are excluded in these fast hints.
    Exhaustive rational enumeration below handles more general candidates.
    """
    opponents=list(range(free))
    hints=[]
    for j,q in enumerate(quantifiers,free):
        if q!=owner:
            opponents.append(j)
            continue
        d=len(opponents)
        choices=[]
        if owner=="exists":
            for clause in phi:
                for index,rel in clause:
                    if rel!="=":
                        continue
                    f=fs[index]
                    c=Q(0)
                    rest={}
                    for powers,z in f.items():
                        if powers[j]==1 and sum(powers)==1:
                            c=z
                        elif powers[j] or any(e for i,e in enumerate(powers) if i not in opponents):
                            break
                        else:
                            rest[tuple(powers[i] for i in opponents)]=z
                    else:
                        if c:
                            value=p.rows(p.scale(rest,-1/c))
                            if value not in choices:
                                choices.append(value)
        for value in [[]]+[[{"powers":list(p._monomial(d,(i,))),"coefficient":"1"}] for i in range(d)]:
            if value not in choices:
                choices.append(value)
        hints.append(choices)
    return hints


def candidates(free,quantifiers,polynomials,formula,guards,guard_formula,truth):
    """Enumerate piecewise dependent rational polynomial strategies fairly.

    Start with equation-derived and coordinate hints; then enumerate by
    common denominator, integer numerator height, and total degree.
    Every finite rational polynomial strategy appears at finite height.
    """
    fs,_,owner,dimensions,_=_problem(free,quantifiers,polynomials,formula,guards,guard_formula,truth)
    hints=_affine_hints(fs,formula,free,quantifiers,owner)
    import json
    seen=set()
    def emit(table):
        key=json.dumps(table,sort_keys=True,separators=(",",":"))
        if key not in seen:
            seen.add(key)
            return table
        return None
    slots=len(dimensions)
    def tables(choices):
        for row in product(*choices):
            table=[list(row[i:i+slots]) for i in range(0,len(row),slots)] if slots else [[] for _ in guard_formula]
            yield table
    if not guard_formula or not slots:
        yield [[] for _ in guard_formula]
        return
    for table in tables(hints*len(guard_formula)):
        result=emit(table)
        if result is not None:
            yield result
    for height in count(1):
        keys=[list(s.monomials(d,height)) for d in dimensions]*len(guard_formula)
        size=sum(map(len,keys))
        for den in range(1,height+1):
            for nums in product(range(-height,height+1),repeat=size):
                at=0
                row=[]
                for basis in keys:
                    row.append(p.rows({tuple(k):Q(z,den) for k,z in
                                       zip(basis,nums[at:at+len(basis)]) if z}))
                    at+=len(basis)
                table=[row[i:i+slots] for i in range(0,len(row),slots)]
                result=emit(table)
                if result is not None:
                    yield result


def discover(free,quantifiers,polynomials,formula,guards,guard_formula,truth):
    """Dovetail strategy proposals and terminal certificate search.

    Yield progress and finally a data-only recipe, not a kernel proof claim.
    """
    data=dict(free=free,quantifiers=quantifiers,polynomials=polynomials,formula=formula,
              guards=guards,guard_formula=guard_formula,truth=truth)
    source=iter(candidates(**data))
    active=[]
    for stage in count():
        w=next(source,None)
        if w is not None:
            tasks=obligations(**data,witnesses=w)
            active.append((stage,w,[(i,k.search(**t)) for i,t in enumerate(tasks)],{},len(tasks)))
            yield {"status":"candidate","candidate":stage,"witnesses":w}
        remaining=[]
        for cid,w,jobs,found,total in active:
            pending=[]
            for i,it in jobs:
                step=next(it,None)
                if step is None:
                    continue
                if step.get("status")=="certificates_found":
                    found[i]=step["certificates"]
                else:
                    pending.append((i,it))
                yield {"status":"terminal_search","candidate":cid,"guard":i,"attempt":step}
            if len(found)==total:
                recipe={"version":"dependent-polynomial-strategy/v1",**data,"witnesses":w,
                        "certificates":[found[i] for i in range(total)]}
                translate(recipe)
                yield {"status":"recipe_found","recipe":recipe}
                return
            if pending:
                remaining.append((cid,w,pending,found,total))
        active=remaining
        if w is None and not active:
            return


def admit(memory,recipe):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(recipe)
    return memory.admit(graph,{"kind":"dependent_strategy","certificate":recipe},profile=MATHLIB_PROFILE)
