"""Bounded agentic improvement campaign for authored finite TGA models."""
import argparse
from copy import deepcopy
from itertools import combinations, product
import json
from pathlib import Path
import subprocess

from remetheon.proof_analysis.gap_analysis import Claim
from tools import tga_dual_certificate as check
from tools import tga_dual_suite as suite
from tools import tga_encoding_bridge as encoding
from tools import tga_closure_bridge as closure
from tools import tga_search_certificate as search
from tools import tga_refutation_bridge as refutation

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("baseline", "adversarial", "scale", "cost", "encoding", "closure", "search", "refutation")
PREREQUISITES = {"baseline": (), "adversarial": ("baseline",),
                 "scale": ("baseline",), "cost": ("baseline",), "encoding": ("baseline",),
                 "closure": ("baseline",), "search": ("encoding",),
                 "refutation": ("search", "encoding")}
MANUAL = {
    "formal": "Audit Lean semantics and mechanize remaining implementation refinement.",
    "external": "Obtain independently curated held-out models and equal-budget comparisons.",
    "usability": "Obtain independent gap-priority usefulness and accessibility assessment.",
    "release": "Resolve security, licensing, retention and independent release acceptance.",
}
DESCRIPTIONS = {
    "baseline": "Reproduce finite dual certificates and independent oracle cases.",
    "adversarial": "Reject omitted completions/blockers and tampered graph bindings.",
    "scale": "Check sparse 128/256/512-leaf and high-output 16-leaf controls.",
    "cost": "Compare weighted completion selection with exhaustive assignment oracle.",
    "encoding": "Check actual coverage clauses and search against finite assignment semantics.",
    "closure": "Check actual queue derivations and saturated sets against least closure.",
    "search": "Check SAT witnesses and complete UNSAT partitions independently.",
    "refutation": "Replay explicit conflict, unit and split rules; stress deeper partitions.",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args]).decode().strip()


def subject():
    require(not git("status", "--porcelain", "--untracked-files=no"),
            "tracked checkout must be clean")
    return {"commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}")}


def priority(advice):
    if (type(advice) is list and all(type(x) is str for x in advice)
            and len(advice) == len(ORDER) and set(advice) == set(ORDER)):
        return list(advice), "advisory"
    return list(ORDER), "deterministic"


def model_advice(model):
    """Explicit opt-in only; no source, logs, credentials, or private input sent."""
    from openai import OpenAI
    request = {"tasks": DESCRIPTIONS, "prerequisites": PREREQUISITES,
               "instruction": "Return only JSON {\"priority\": [all eight task IDs exactly once]}. "
                              "Recommend an order. Do not output commands or judgments."}
    with OpenAI(timeout=30, max_retries=0) as client:
        answer = client.responses.create(model=model, input=json.dumps(request, sort_keys=True),
                                         max_output_tokens=300, store=False)
    raw = answer.output_text
    require(isinstance(raw, str) and len(raw) <= 2048, "advisory response size")
    parsed = json.loads(raw)
    require(type(parsed) is dict and set(parsed) == {"priority"}, "advisory schema")
    proposed, mode = priority(parsed["priority"])
    require(mode == "advisory", "advisory permutation")
    return proposed


def graph_of(row):
    return {k: Claim(v["label"], v["state"], tuple(tuple(r) for r in v["routes"]), v["note"])
            for k, v in row["graph"].items()}


def baseline(_):
    rows = suite.suite()
    require(len(rows) == 269, "baseline suite coverage")
    require(sum(r["oracle_assignments"] for r in rows.values()) == 5012, "oracle coverage")
    return {"cases": rows, "case_count": len(rows), "oracle_assignments": 5012}


def reject(call, message):
    try:
        call()
    except ValueError as exc:
        require(message in str(exc), "wrong rejection reason")
        return
    raise ValueError("invalid certificate accepted")


def adversarial(results):
    rows = results["baseline"]["cases"]
    records = []
    for name, row in sorted(rows.items()):
        g, packet = graph_of(row), row["certificate"]
        for family in ("completions", "blockers"):
            if not packet[family]:
                continue
            mutant = deepcopy(packet)
            mutant[family].pop(0)
            reject(lambda: check.verify_packet(g, packet["target"], mutant), "incomplete")
            records.append({"case": name, "mutation": "omit_" + family,
                            "rejected": True, "mutant_sha256": check.digest(mutant)})
        mutant = deepcopy(packet)
        mutant["graph_sha256"] = "0" * 64
        reject(lambda: check.verify_packet(g, packet["target"], mutant), "binding")
        records.append({"case": name, "mutation": "wrong_graph_hash",
                        "rejected": True, "mutant_sha256": check.digest(mutant)})
    require(len(records) >= 538, "adversarial coverage")
    return {"mutations": records, "rejected_count": len(records)}


def scale(_):
    rows = {}
    for n in (128, 256, 512):
        leaves = [f"x{i:03d}" for i in range(n)]
        for kind in ("and", "or"):
            g = {k: Claim(k, "open") for k in leaves}
            g["t"] = suite.derived(*( [tuple(leaves)] if kind == "and"
                                      else [(x,) for x in leaves]))
            cs, bs = ([leaves], [[x] for x in leaves]) if kind == "and" else (
                [[x] for x in leaves], [leaves])
            rows[f"{kind}-{n}"] = check.verify(g, "t", cs, bs)
    g = {f"x{i:02d}": Claim(str(i), "open") for i in range(16)}
    for i in range(8):
        g[f"p{i}"] = suite.derived((f"x{2*i:02d}",), (f"x{2*i+1:02d}",))
    g["t"] = suite.derived(tuple(f"p{i}" for i in range(8)))
    cs = sorted([list(v) for v in product(*[(f"x{2*i:02d}", f"x{2*i+1:02d}")
                                           for i in range(8)])])
    bs = [[f"x{2*i:02d}", f"x{2*i+1:02d}"] for i in range(8)]
    rows["eight-pair-product"] = check.verify(g, "t", cs, bs)
    # A deliberately too-small budget must not return a partial success.
    try:
        check.verify(g, "t", cs, bs, limits=check.Limits(max_work=10))
    except check.VerificationLimitError:
        pass
    else:
        raise ValueError("expected bounded exhaustion")
    return {"cases": rows, "case_count": len(rows), "budget_failure_observed": True,
            "max_open_leaves": max(r["open_leaves"] for r in rows.values())}


def direct_truth(g, target, chosen):
    known = set(chosen) | {k for k,c in g.items() if c.state == "established_external"}
    while True:
        new = known | {k for k,c in g.items() if c.state == "derived"
                       and any(set(route) <= known for route in c.routes)}
        if new == known:
            return target in known
        known = new


def cost(results):
    """Positive integer intervention costs; not mathematical difficulty scores."""
    rows = []
    for name, row in sorted(results["baseline"]["cases"].items()):
        if not name.startswith(("dag-", "recursive-")):
            continue
        g, packet = graph_of(row), row["certificate"]
        leaves = sorted(k for k,c in g.items() if c.state == "open")
        costs = {k: 1 + ((i*7 + len(name)) % 11) for i,k in enumerate(leaves)}
        weight = lambda s: sum(costs[k] for k in s)
        # Compare every tied minimum as well as optimum cost.
        candidates = packet["completions"]
        optimum = min(map(weight, candidates), default=None)
        selected = sorted(s for s in candidates if weight(s) == optimum)
        all_true = [list(s) for n in range(len(leaves)+1) for s in combinations(leaves,n)
                    if direct_truth(g, packet["target"], s)]
        expected = min(map(weight, all_true), default=None)
        expected_sets = sorted(s for s in all_true if weight(s) == expected)
        require(optimum == expected and selected == expected_sets, "weighted optimum mismatch")
        rows.append({"case": name, "costs": costs, "optimum": optimum,
                     "selected": selected, "assignments": 2**len(leaves)})
    require(len(rows) == 256, "cost coverage")
    return {"cases": rows, "case_count": len(rows),
            "assignments_checked": sum(r["assignments"] for r in rows),
            "scope": "synthetic additive positive costs, not calibrated scientific utility"}


TASKS = {"baseline": baseline, "adversarial": adversarial, "scale": scale, "cost": cost,
         "encoding": lambda results: encoding.run(results["baseline"]["cases"]),
         "closure": lambda results: closure.run(results["baseline"]["cases"]),
         "search": lambda results: search.run(results["encoding"]),
         "refutation": lambda results: refutation.run(results["search"], results["encoding"])}


def campaign(current, max_tasks=len(ORDER), advice=None):
    """Run only fixed tasks; stop at first failure; no arbitrary model execution."""
    require(type(max_tasks) is int and 1 <= max_tasks <= len(ORDER), "task budget")
    order, mode = priority(advice)
    events, results = [], {}
    failure = None
    while len(results) < max_tasks:
        ready = [k for k in order if k not in results and
                 all(p in results for p in PREREQUISITES[k])]
        if not ready:
            break
        task = ready[0]
        events.append({"phase": "plan", "ready": ready, "selected": task})
        try:
            # Normalize tuple/list representations before journaling and disk replay.
            result = json.loads(json.dumps(TASKS[task](results), allow_nan=False))
        except Exception as exc:
            failure = {"task": task, "error_type": type(exc).__name__,
                       "diagnostic": str(exc)[:500],
                       "next_action": "Review failing evidence and prepare a separately approved correction."}
            events.append({"phase": "stop", "task": task, "status": "failed"})
            break
        results[task] = result
        events.append({"phase": "verify", "task": task, "status": "passed",
                       "result_sha256": check.digest(result)})
    remaining = [k for k in ORDER if k not in results]
    body = {"schema": "remetheon.tga.improvement-agent/1", "subject": current,
            "max_tasks": max_tasks, "priority": order, "planner": mode,
            "events": events, "results": results, "failure": failure,
            "remaining_automated": remaining, "manual_review_required": MANUAL,
            "status": "FAILED_REVIEW_REQUIRED" if failure else
                      "AUTOMATED_PROFILE_COMPLETE" if not remaining else "TASK_BUDGET_REACHED",
            "mathematical_certification": "NOT_CERTIFIED", "perfect_rating_earned": False,
            "source_mutation_authorized": False, "release_disposition": "HOLD"}
    return {"body": body, "sha256": check.digest(body)}


def replay(packet, current):
    require(type(packet) is dict and set(packet) == {"body", "sha256"}, "packet schema")
    b = packet["body"]
    require(type(b) is dict and check.digest(b) == packet["sha256"]
            and b["schema"] == "remetheon.tga.improvement-agent/1"
            and b["subject"] == current, "packet binding")
    # An advisory order is data, never replay a provider request.
    advice = b["priority"] if b["planner"] == "advisory" else None
    fresh = campaign(current, b["max_tasks"], advice)
    require(fresh == packet, "campaign replay differs")
    return {"reproduced": True, "status": b["status"], "sha256": packet["sha256"],
            "release_disposition": "HOLD"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path)
    p.add_argument("--max-tasks", type=int, default=len(ORDER))
    p.add_argument("--advice", type=Path, help="JSON task-order list, no commands")
    p.add_argument("--model", help="operator-selected OpenAI model")
    p.add_argument("--allow-live-model", action="store_true")
    p.add_argument("--replay", type=Path)
    a = p.parse_args()
    current = subject()
    if a.replay:
        require(not any((a.output, a.advice, a.model, a.allow_live_model)),
                "replay is offline only")
        require(a.replay.stat().st_size <= 32*1024*1024, "packet size")
        print(json.dumps(replay(json.loads(a.replay.read_text()), current), sort_keys=True))
        return
    require(a.output is not None and not (a.advice and a.model), "output/advice options")
    require(bool(a.model) == a.allow_live_model, "explicit live-model opt-in required")
    require(1 <= a.max_tasks <= len(ORDER), "task budget")
    out = a.output.resolve()
    require(out.is_relative_to(ROOT / "artifacts"), "output path")
    out.mkdir(parents=True, exist_ok=False)
    if a.advice:
        require(a.advice.stat().st_size <= 4096, "advice size")
    advice = json.loads(a.advice.read_text()) if a.advice else None
    if a.model:
        advice = model_advice(a.model)
    packet = campaign(current, a.max_tasks, advice)
    require(subject() == current, "source changed during campaign")
    (out / "campaign.json").write_text(json.dumps(packet, indent=2, sort_keys=True) + "\n")
    body = packet["body"]
    print(json.dumps({"status": body["status"], "completed": sorted(body["results"]),
                      "remaining": body["remaining_automated"], "failure": body["failure"],
                      "sha256": packet["sha256"], "release_disposition": "HOLD"}, sort_keys=True))
    require(body["failure"] is None, "campaign failed; inspect evidence")


if __name__ == "__main__":
    main()
