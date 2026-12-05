"""Cooperatively quota-limited scheduling with a protected replay reserve.

Search phases charge the parent immediately, including incomplete phases.
No persistent target learning or generic solver fallback.
"""
from remetheon.research.pnp_structural_kernel import Exhausted
from remetheon.research.pnp_proof_abstraction import _original_clauses
from remetheon.research.pnp_guarded_paths import guarded_prefix,verify_prefix
from remetheon.research.pnp_composite_paths import propose as composite,verify_recipe as verify_composite
from remetheon.research.pnp_proof_library import reuse,reconstruct,verify_certificate

SCHEMA="mathos-pnp-budget-scheduler/1"
POLICIES=("raw_first","augmented_first","adaptive")


class Slice:
    """Local step quota; every successful tick also charges the parent."""
    def __init__(self,parent,quota):
        self.parent=parent
        self.max_steps=quota
        self.steps=0
        self.max_cells=parent.max_cells
        self.deadline=parent.deadline

    def tick(self,count=1):
        if self.steps+count>self.max_steps:
            raise Exhausted("route quota")
        self.parent.tick(count)
        self.steps+=count

    def cells(self,count):
        self.tick()
        if count>self.max_cells:
            raise Exhausted("route cell cap")


def plan(n,formula,index,prefix,policy,budget):
    if policy not in POLICIES:
        raise ValueError("unknown schedule")
    if not prefix:
        return ("raw",),{"new_cores":0,"new_units":0}
    original=_original_clauses(n,formula)
    augmented=original|set(prefix)
    budget.tick(1+sum(map(len,original))+sum(map(len,prefix)))
    raw=set(index.retrieve(original))
    extended=set(index.retrieve(augmented))
    budget.tick(1+len(raw)+len(extended))
    new_cores=sum(not index.templates[i]["steps"][-1] for i in extended-raw)
    new_units=sum(len(c)==1 for c in augmented-original)
    prefer=policy=="augmented_first" or (policy=="adaptive" and new_cores>0 and new_units>0)
    return (("augmented","raw") if prefer else ("raw","augmented")),{
        "new_cores":new_cores,"new_units":new_units}


def verify(n,formula,index,recipe,budget):
    if recipe.get("schema")!=SCHEMA:
        raise ValueError("invalid scheduler recipe")
    kind=recipe["kind"]
    records=recipe["prefix"]
    if kind=="raw":
        if records or recipe["tail"] is not None:
            raise ValueError("unexpected raw prefix")
        proof=reconstruct(n,formula,index,recipe["transfers"],budget)
    elif kind=="augmented":
        if not records or not recipe["transfers"] or recipe["tail"] is not None:
            raise ValueError("missing augmented proof")
        prefix=verify_prefix(n,formula,records,budget)
        proof=prefix+reconstruct(n,list(formula)+prefix,index,recipe["transfers"],budget)
    elif kind=="schema":
        if recipe["transfers"] or recipe["tail"] is None:
            raise ValueError("invalid schema proof")
        prefix=verify_prefix(n,formula,records,budget)
        proof=prefix+verify_composite(n,list(formula)+prefix,recipe["tail"],budget)
    else:
        raise ValueError("unknown proof route")
    verify_certificate(n,formula,proof,budget)
    return proof


def gate_bucket(features):
    return "units%d_cores%d" % (bool(features["new_units"]),bool(features["new_cores"]))


def solve(n,formula,index,budget,*,policy="adaptive",skip_buckets=None):
    if policy not in POLICIES:
        raise ValueError("unknown schedule")
    initial=budget.max_steps-budget.steps
    reserve=max(1,initial//8)
    ceiling=budget.max_steps-reserve
    attempts=[]
    records=[]
    prefix=[]
    order=()
    features=None
    bucket=None
    def left():
        return max(0,ceiling-budget.steps)
    def route(name,quota,fn):
        child=Slice(budget,min(left(),quota))
        try:
            result=fn(child)
        except Exhausted:
            result={"status":"resource_exhausted"}
        attempts.append({"route":name,"status":result["status"],
                         "quota":child.max_steps,"work":child.steps})
        return result
    def output(status,**extra):
        return {"status":status,"policy":policy,"reserve":reserve,
                "initial":initial,"attempts":attempts,"order":order,
                "features":features,"guard_units":len(records),
                **({"gate_bucket":bucket} if skip_buckets is not None else {}),**extra}
    def finish(kind,transfers,tail):
        recipe={"schema":SCHEMA,"kind":kind,"prefix":records if kind!="raw" else [],
                "transfers":transfers,"tail":tail}
        before=budget.steps
        try:
            proof=verify(n,formula,index,recipe,budget)
        except Exhausted:
            return output("resource_exhausted",replay_work=budget.steps-before)
        return output("verified",recipe=recipe,proof=proof,replay_work=budget.steps-before)
    if not left():
        return output("resource_exhausted")
    def prefix_route(b):
        rs,ps,_=guarded_prefix(n,formula,b)
        return {"status":"complete_wave","records":rs,"proof":ps}
    p=route("prefix",max(1,initial//8),prefix_route)
    if p["status"]=="complete_wave":
        records,prefix=p["records"],p["proof"]
    if left():
        r=route("schema",max(1,initial//8),
                lambda b:composite(n,list(formula)+prefix,b))
        if r["status"]=="verified":
            return finish("schema",[],r["recipe"])
    if not left():
        return output("resource_exhausted")
    # Charge identical feature computation in all arms.
    def planner(b):
        o,f=plan(n,formula,index,prefix,policy,b)
        if skip_buckets is not None:
            b.tick()
        return {"status":"planned","order":o,"features":f}
    p=route("plan",left(),planner)
    if p["status"]!="planned":
        return output("resource_exhausted")
    order,features=p["order"],p["features"]
    if skip_buckets is not None:
        bucket=gate_bucket(features)
        if bucket in skip_buckets:
            return output("abstained")
    for j,name in enumerate(order):
        if not left():
            break
        # Reserve half of remaining search ticks for the second route.
        quota=max(1,left()//(len(order)-j))
        f=list(formula)+prefix if name=="augmented" else formula
        r=route(name,quota,lambda b:reuse(n,f,index,b,shared_replay=True))
        if r["status"]=="verified":
            return finish(name,r["transfers"],None)
    return output("not_found" if left() and all(a["status"]!="resource_exhausted" for a in attempts)
                  else "resource_exhausted")
