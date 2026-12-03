"""Shared-budget guarded-schema/library portfolio with optional proof handoff."""
from remetheon.research.pnp_structural_kernel import Exhausted
from remetheon.research.pnp_guarded_paths import guarded_prefix,verify_prefix
from remetheon.research.pnp_composite_paths import propose as composite,verify_recipe as verify_composite
from remetheon.research.pnp_proof_library import reuse,reconstruct,verify_certificate

SCHEMA="mathos-pnp-guarded-library-portfolio/1"


def verify(n,formula,index,recipe,budget):
    """Reconstruct the complete proof against the original input."""
    if recipe.get("schema")!=SCHEMA:
        raise ValueError("wrong portfolio schema")
    kind=recipe["kind"]
    records=recipe["prefix"]
    if kind=="library":
        if records or recipe["tail"] is not None:
            raise ValueError("unexpected library prefix or tail")
        proof=reconstruct(n,formula,index,recipe["transfers"],budget)
    elif kind=="schema":
        if recipe["transfers"] or recipe["tail"] is None:
            raise ValueError("unexpected schema recipe")
        prefix=verify_prefix(n,formula,records,budget)
        proof=prefix+verify_composite(n,list(formula)+prefix,recipe["tail"],budget)
    elif kind=="handoff":
        if not records or not recipe["transfers"] or recipe["tail"] is not None:
            raise ValueError("missing handoff records")
        prefix=verify_prefix(n,formula,records,budget)
        proof=prefix+reconstruct(n,list(formula)+prefix,index,recipe["transfers"],budget)
    else:
        raise ValueError("unknown portfolio route")
    verify_certificate(n,formula,proof,budget)
    return proof


def solve(n,formula,index,budget,*,cooperate):
    """Run identical schema phases, then raw or augmented finite retrieval.

    One shared cooperative budget includes final replay. No recursive
    conditioning, generic solver fallback, or persistent target learning.
    """
    attempts=[]
    records=[]
    prefix=[]
    def finish(kind,transfers,tail):
        recipe={"schema":SCHEMA,"kind":kind,
                "prefix":records if kind!="library" else [],
                "transfers":transfers,"tail":tail}
        proof=verify(n,formula,index,recipe,budget)
        return {"status":"verified","recipe":recipe,"proof":proof,
                "attempts":attempts,"guard_units":len(records)}
    try:
        start=budget.steps
        records,prefix,_=guarded_prefix(n,formula,budget)
        attempts.append({"route":"guarded_prefix","status":"complete_wave",
                         "work":budget.steps-start})
        start=budget.steps
        r=composite(n,list(formula)+prefix,budget)
        attempts.append({"route":"composite","status":r["status"],"work":budget.steps-start})
        if r["status"]=="verified":
            return finish("schema",[],r["recipe"])
        if r["status"]=="resource_exhausted":
            return {"status":"resource_exhausted","attempts":attempts,"guard_units":len(records)}
        use_prefix=bool(prefix) and cooperate
        start=budget.steps
        r=reuse(n,list(formula)+prefix if use_prefix else formula,index,budget,shared_replay=True)
        kind="handoff" if use_prefix else "library"
        attempts.append({"route":kind,"status":r["status"],"work":budget.steps-start})
        if r["status"]=="verified":
            return finish(kind,r["transfers"],None)
        return {"status":r["status"],"attempts":attempts,"guard_units":len(records)}
    except Exhausted:
        return {"status":"resource_exhausted","attempts":attempts,"guard_units":len(records)}
