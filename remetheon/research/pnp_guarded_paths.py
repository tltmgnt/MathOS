"""Length-parameterized guarded implication paths on original CNF.

Condition on the falsity of one literal, use only binary residual clauses,
and lift a checked opposite-path witness back into the original formula.
No branching search or recursive conditioning.
"""
from collections import Counter
from remetheon.research.pnp_structural_kernel import validate,Exhausted
from remetheon.research.pnp_proof_library import clause,verify_certificate
from remetheon.research.pnp_implication_paths import propose as paths,verify_paths
from remetheon.research.pnp_composite_paths import propose as composite,verify_recipe as verify_tail
from remetheon.research.pnp_semantic_implication import closure,replay_closure

GUARD_CAP=64
SCHEMA="mathos-pnp-guarded-paths/1"


def residual(n,formula,g,budget):
    """Binary subformula after assigning g false; never assume g is false globally."""
    if type(g) is not int or not 0<abs(g)<=n:
        raise ValueError("invalid guard")
    out=set()
    for raw in validate(n,formula):
        budget.tick(1+len(raw))
        c=set(raw)
        if any(-x in c for x in c) or -g in c:
            continue
        c.discard(g)
        if len(c)<=2:
            out.add(clause(c))
    return sorted(out)


def lift(n,formula,record,budget):
    """Check residual path membership, then lift the three RUP additions."""
    g=record["guard"]
    binary=residual(n,formula,g,budget)
    p=verify_paths(n,binary,record["paths"],budget)
    result=[clause(set(c)|{g}) for c in p]
    if any(any(-x in c for x in c) for c in result):
        raise ValueError("guard appears in residual proof")
    if result[-1]!=(g,):
        raise ValueError("missing derived guard")
    verify_certificate(n,formula,result,budget,contradiction=False)
    return result


def guarded_prefix(n,formula,budget):
    """One wave on original clauses; candidate guards ordered by frequency."""
    known=set()
    counts=Counter()
    for raw in validate(n,formula):
        budget.tick(1+len(raw))
        c=clause(raw)
        if any(-x in c for x in c):
            continue
        known.add(c)
        if len(c)==3:
            counts.update(c)
    records=[]
    proof=[]
    checked=0
    for g in sorted(counts,key=lambda x:(-counts[x],abs(x),x))[:GUARD_CAP]:
        if (g,) in known:
            continue
        checked+=1
        binary=residual(n,formula,g,budget)
        r=paths(n,binary,budget)
        if r["status"]=="resource_exhausted":
            raise Exhausted("conditional paths exhausted")
        if r["status"]!="verified":
            continue
        record={"guard":g,"paths":r["certificate"]}
        additions=lift(n,formula,record,budget)
        records.append(record)
        proof.extend(additions)
        known.update(additions)
        if (-g,) in known:
            break
    return records,proof,checked


def verify_prefix(n,formula,records,budget):
    if not isinstance(records,(list,tuple)) or len(records)>GUARD_CAP:
        raise ValueError("invalid guard record count")
    seen=set()
    proof=[]
    for record in records:
        g=record["guard"]
        if type(g) is not int or g in seen:
            raise ValueError("duplicate or invalid guard")
        part=lift(n,formula,record,budget)
        seen.add(g)
        proof.extend(part)
    return proof


def verify_recipe(n,formula,recipe,budget):
    if recipe.get("schema")!=SCHEMA:
        raise ValueError("wrong recipe schema")
    mode=recipe["mode"]
    if mode=="plain":
        if recipe["prefix"] is not None:
            raise ValueError("unexpected prefix")
        prefix=[]
    elif mode=="guarded":
        prefix=verify_prefix(n,formula,recipe["prefix"],budget)
    elif mode=="wave":
        r=recipe["prefix"]
        if r["width"]!=2:
            raise ValueError("wrong one-wave width")
        replay_closure(n,formula,r,budget)
        prefix=[tuple(s["clause"]) for s in r["steps"]]
    else:
        raise ValueError("unknown mode")
    tail=verify_tail(n,list(formula)+prefix,recipe["tail"],budget)
    proof=prefix+tail
    verify_certificate(n,formula,proof,budget)
    return proof


def solve(n,formula,budget,*,mode="guarded"):
    if mode not in ("plain","wave","guarded"):
        raise ValueError("unknown mode")
    records=None
    prefix=[]
    checked=0
    try:
        if mode=="guarded":
            records,prefix,checked=guarded_prefix(n,formula,budget)
        elif mode=="wave":
            records=closure(n,formula,budget,width=2)
            if records["status"]=="resource_exhausted":
                raise Exhausted("resolution wave exhausted")
            replay_closure(n,formula,records,budget)
            prefix=[tuple(s["clause"]) for s in records["steps"]]
        r=composite(n,list(formula)+prefix,budget)
        metrics={"guards_checked":checked,"guard_units":len(records) if mode=="guarded" else 0,
                 "prefix_steps":len(prefix)}
        if r["status"]!="verified":
            return {"status":r["status"],**metrics}
        recipe={"schema":SCHEMA,"mode":mode,"prefix":records,"tail":r["recipe"]}
        proof=verify_recipe(n,formula,recipe,budget)
        return {"status":"verified","recipe":recipe,"proof":proof,**metrics}
    except Exhausted:
        return {"status":"resource_exhausted","guards_checked":checked,
                "guard_units":len(records) if mode=="guarded" and records is not None else 0,
                "prefix_steps":len(prefix)}
