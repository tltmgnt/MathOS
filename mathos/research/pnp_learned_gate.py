"""Empirical abstention policy for expensive fallback retrieval.

No certificate is inferred from abstention; it is an explicit unknown.
"""
from remetheon.research.pnp_budget_scheduler import gate_bucket

TRAIN_MIN=6
DISCOVERY_MIN=3


def learn(rows):
    """Candidate buckets with no observed fallback successes in training."""
    stats={}
    for row in rows:
        v=row["arms"]["adaptive"]
        if v["features"] is None:
            continue
        key=gate_bucket(v["features"])
        t=stats.setdefault(key,{"cases":0,"verified":0,"fallback_work":0})
        t["cases"]+=1
        t["verified"]+=v["status"]=="verified"
        t["fallback_work"]+=sum(a["work"] for a in v["attempts"]
                                if a["route"] in ("raw","augmented"))
    candidates=tuple(sorted(k for k,t in stats.items()
                      if t["cases"]>=TRAIN_MIN and not t["verified"] and t["fallback_work"]>0))
    return candidates,stats


def validate(candidates,rows):
    """Keep only candidates with observed savings and zero paired loss."""
    stats={k:{"abstained":0,"loss":0,"saved_work":0,"mismatch":0} for k in candidates}
    for row in rows:
        a,b=row["arms"]["ungated"],row["arms"]["gated"]
        k=a["gate_bucket"]
        if k not in stats:
            continue
        t=stats[k]
        if b["gate_bucket"]!=k or b["status"]!="abstained":
            t["mismatch"]+=1
            continue
        t["abstained"]+=1
        t["loss"]+=a["status"]=="verified"
        t["saved_work"]+=a["work"]-b["work"]
    selected=tuple(sorted(k for k,t in stats.items()
                   if t["abstained"]>=DISCOVERY_MIN and not t["loss"]
                   and not t["mismatch"] and t["saved_work"]>0))
    return selected,stats
