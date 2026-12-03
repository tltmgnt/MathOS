"""Offline hierarchical composition of checked guarded consequences.

Replace a narrow consumer premise by a wide-guard producer's conclusion.
The macro is ordinary RUP, not a new inference rule.
"""
from itertools import permutations, product
from remetheon.research.pnp_proof_library import clause, mapped, verify_certificate, canonical_structure
from remetheon.research.pnp_library_canonical import canonical
from remetheon.research.pnp_library_ablation import independent_replay
from remetheon.research.pnp_evidence_benchmark import digest

PER_LEVEL=6
ATTEMPT_CAP=2048
MAX_SUPPORT=9


def alignments(a,b,premise,budget):
    """Enumerate signed injections with goal mapped exactly onto premise.

    Existing consumer variables are tried first. Fresh variables are
    introduced densely, with both signs; only bounded support is allowed.
    """
    goal=a["steps"][-1]
    if not 1<=len(goal)==len(premise)<=2:
        return
    goal_vars={abs(x) for x in goal}
    free=[v for v in range(1,a["n"]+1) if v not in goal_vars]
    for n in range(max(a["n"],b["n"]),min(MAX_SUPPORT,b["n"]+len(free))+1):
        for target in permutations(premise):
            fixed={abs(x):y if x>0 else -y for x,y in zip(goal,target)}
            available=[v for v in range(1,n+1) if v not in {abs(x) for x in target}]
            for labels in permutations(available,len(free)):
                budget.tick()
                if any(v not in labels for v in range(b["n"]+1,n+1)):
                    continue
                for signs in product((-1,1),repeat=len(free)):
                    budget.tick()
                    d={**fixed,**{v:x*s for v,x,s in zip(free,labels,signs)}}
                    yield n,tuple(d[v] for v in range(1,a["n"]+1))


def compose(a,b,premise,n,e,budget):
    """Checked substitution and premise discharge, with explicit proof."""
    if (not 0<=b["n"]<=n<=MAX_SUPPORT or len(e)!=a["n"]
            or any(type(x) is not int or not 0<abs(x)<=n for x in e)
            or len({abs(x) for x in e})!=len(e)):
        raise ValueError("invalid macro alignment")
    # Compare clauses by their canonical literal order, as mapped() does.
    premise=clause(premise)
    bg={clause(c) for c in b["axioms"]}
    if premise not in bg or not 1<=len(premise)<=2 or mapped(a["steps"][-1],e)!=premise:
        raise ValueError("consumer premise not supplied")
    if any(len(c)<3 for c in a["axioms"]):
        raise ValueError("producer not wide-guard")
    guards=tuple(sorted((bg-{premise})|{mapped(c,e) for c in a["axioms"]}))
    steps=tuple(mapped(c,e) for c in a["steps"])+tuple(tuple(c) for c in b["steps"])
    if len(guards)>48 or len(steps)>64:
        return None
    t={"n":n,"axioms":guards,"steps":steps,"edges":()}
    verify_certificate(n,guards,steps,budget,contradiction=False)
    independent_replay(n,list(guards)+[(-x,) for x in steps[-1]],list(steps)+[()])
    return t


def key(t,budget):
    c=canonical(t,budget)
    return ("orbit",c["key"]) if c["status"]=="exact" else ("labelled",canonical_structure(t,budget))


def build(base,budget):
    """Two bounded levels. Level two consumes a level-one macro."""
    frozen=digest(base)
    library=list(base)
    seen={key(t,budget) for t in base}
    producers=[i for i,t in enumerate(base) if 1<=len(t["steps"][-1])<=2
               and t["axioms"] and all(len(c)>=3 for c in t["axioms"])]
    producers.sort(key=lambda i:(len(base[i]["axioms"]),len(base[i]["steps"]),i))
    consumers=list(range(len(base)))
    lineage=[]
    stats=[]
    for depth in (1,2):
        new=[]
        attempts=0
        duplicates=0
        consumers.sort(key=lambda i:(sum(len(c)<3 for c in library[i]["axioms"]),
                                     len(library[i]["axioms"]),i))
        for j in consumers:
            if len(new)>=PER_LEVEL or attempts>=ATTEMPT_CAP:
                break
            b=library[j]
            for premise in sorted({clause(c) for c in b["axioms"] if 1<=len(c)<=2}):
                if len(new)>=PER_LEVEL or attempts>=ATTEMPT_CAP:
                    break
                for i in producers:
                    if len(new)>=PER_LEVEL or attempts>=ATTEMPT_CAP:
                        break
                    a=library[i]
                    if len(a["steps"][-1])!=len(premise):
                        continue
                    for n,e in alignments(a,b,premise,budget):
                        if len(new)>=PER_LEVEL or attempts>=ATTEMPT_CAP:
                            break
                        attempts+=1
                        t=compose(a,b,premise,n,e,budget)
                        if t is None:
                            continue
                        k=key(t,budget)
                        if k in seen:
                            duplicates+=1
                            continue
                        seen.add(k)
                        idx=len(library)
                        library.append(t)
                        new.append(idx)
                        lineage.append({"id":idx,"level":depth,"producer":i,"consumer":j,
                                        "premise":premise,"embedding":e,"support":n,
                                        "sha256":digest(t),
                                        "narrow_before":sum(len(c)<3 for c in b["axioms"]),
                                        "narrow_after":sum(len(c)<3 for c in t["axioms"])})
        stats.append({"level":depth,"attempts":attempts,"duplicates":duplicates,
                      "admitted":len(new),"pure_wide":sum(all(len(c)>=3 for c in library[i]["axioms"]) for i in new)})
        consumers=new
    if digest(base)!=frozen:
        raise AssertionError("base mutation")
    return tuple(library),lineage,stats
