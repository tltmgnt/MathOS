"""Export a self-contained, read-only ATGA-R dashboard.

Imported digests check consistency, not provenance or reviewer acceptance.
No browser server, network, trust policy, receipt keys, execution or mutation.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path

from remetheon.research import interface_gaps as gaps
from remetheon.research import atga_repair as planner
from remetheon.research import atga_execute as ex

MAX_REPORT = 16 * 1024 * 1024
MAX_ROUNDS = 20
MAX_PATCH = 128 * 1024
TEMPLATE = Path(__file__).with_name("atga_dashboard.html")


def read_packet(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_REPORT + 1)
    if len(data) > MAX_REPORT:
        raise ValueError("Report exceeds size limit")
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError("Duplicate JSON key")
            obj[k] = v
        return obj
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def unpack(packet, schemas):
    if (type(packet) is not dict or set(packet) != {"body", "digest"}
            or type(packet["body"]) is not dict
            or not ex.valid_sha(packet["digest"])
            or ex.fingerprint(packet["body"]) != packet["digest"]):
        raise ValueError("Report digest mismatch")
    body = packet["body"]
    if (body.get("schema") not in schemas or body.get("release_disposition") != "HOLD"
            or body.get("execution_authorized") is not False):
        raise ValueError("Unsupported report or unsafe disposition")
    return body


def gate_set(values):
    if (type(values) is not list or any(type(v) is not str or v not in gaps.GATES for v in values)
            or len(set(values)) != len(values)):
        raise ValueError("Invalid gate collection")
    return set(values)


def project_plan(packet):
    if packet is None:
        baseline = gaps.analyze()["body"]
        return {"origin": "Locally recomputed baseline", "target": "unified",
                "accepted": [], "blocked_reviews": [], "revoked": [], "subject": None,
                "routes": [], "frontier": [v["gate"] for v in baseline["frontier"]],
                "scheduled": sorted(gaps.GATES), "risk_weight": None, "digest": None}
    body = unpack(packet, {"mathos.atga-repair-plan/1", "mathos.atga-replan/1"})
    target = body["target"]
    if target not in gaps.TARGETS:
        raise ValueError("Unknown target")
    accepted = body.get("accepted_reviews", {})
    blocked = body.get("blocked_reviews", {})
    for mapping in (accepted, blocked):
        if type(mapping) is not dict or any(k not in gaps.GATES or not ex.valid_sha(v) for k, v in mapping.items()):
            raise ValueError("Invalid review summary")
    if set(accepted) & set(blocked) or any(not set(gaps.PREREQUISITES[k]) <= set(accepted) for k in accepted):
        raise ValueError("Inconsistent review prerequisites")
    if gate_set(body["open_gates"]) != set(gaps.GATES) - set(accepted):
        raise ValueError("Inconsistent open gates")
    revoked = body.get("revoked", [])
    if type(revoked) is not list or len(revoked) > 1000 or any(not ex.valid_sha(v) for v in revoked):
        raise ValueError("Invalid revocation summary")
    if set(accepted.values()) & set(revoked):
        raise ValueError("Accepted review is revoked")
    routes = []
    costs, weight = body["costs"], body["risk_weight"]
    if (type(costs) is not dict or set(costs) != set(gaps.GATES)
            or any(type(v) is not int or not 0 <= v <= 1000000 for v in costs.values())
            or type(weight) is not int or not 0 <= weight <= 1000000):
        raise ValueError("Invalid route costs")
    graph = gaps.PREREQUISITES
    if type(body["routes"]) is not list or not 1 <= len(body["routes"]) <= 1024:
        raise ValueError("Invalid route collection")
    for row in body["routes"]:
        completion = gate_set(row["completion_set"])
        scheduled = gate_set(row["scheduled_set"])
        if scheduled != planner.prerequisites(completion) - set(accepted):
            raise ValueError("Invalid scheduling closure")
        affected = gate_set(row["advisory"]["report"]["affected"])
        cost = sum(costs[k] for k in scheduled)
        if (affected != planner.impact(graph, scheduled) or row["cost"] != cost
                or row["impact_count"] != len(affected) or row["score"] != cost + weight * len(affected)):
            raise ValueError("Route score or impact mismatch")
        routes.append({"completion": sorted(completion), "scheduled": sorted(scheduled),
                       "affected": sorted(affected), "cost": cost, "impact": len(affected),
                       "score": cost + weight * len(affected)})
    ordered = sorted(routes, key=lambda r: (r["score"], r["scheduled"], r["completion"]))
    if routes != ordered or body["selected"] != body["routes"][0]:
        raise ValueError("Invalid route ranking")
    scheduled = set(routes[0]["scheduled"])
    frontier = sorted(k for k in scheduled if set(graph[k]) <= set(accepted))
    subject = body.get("subject")
    if subject is not None and (type(subject) is not dict or set(subject) != {"commit", "tree"}
                                or any(type(v) is not str or len(v) != 40 or
                                       any(c not in "0123456789abcdef" for c in v) for v in subject.values())):
        raise ValueError("Invalid subject")
    return {"origin": "Imported report: digest and structural checks only", "target": target,
            "accepted": sorted(accepted), "blocked_reviews": sorted(blocked),
            "revoked": revoked, "subject": subject, "routes": routes,
            "frontier": frontier, "scheduled": sorted(scheduled),
            "risk_weight": weight, "digest": packet["digest"]}


def project_execution(packet, include_patches=False):
    body = unpack(packet, {"mathos.atga-execution/1"})
    attempts = body["attempts"]
    if type(attempts) is not list or not 1 <= len(attempts) <= ex.MAX_CANDIDATES:
        raise ValueError("Invalid attempts")
    selected = body["selected_index"]
    if selected is not None and (type(selected) is not int or selected != len(attempts) - 1):
        raise ValueError("Invalid selected candidate")
    rows = []
    for i, attempt in enumerate(attempts):
        evidence = attempt["evidence"]
        r = evidence["report"]
        if (attempt["index"] != i or not ex.valid_sha(evidence["sha256"])
                or ex.fingerprint(r) != evidence["sha256"] or r.get("schema") != 3
                or r.get("execution_mode") != "bubblewrap-required"
                or r.get("execution_authorized") is not False or set(r["results"]) != set(ex.STEPS)):
            raise ValueError("Invalid attempt evidence")
        success = i == selected
        if r["status"] != ("candidate-review-required" if success else "failed"):
            raise ValueError("Inconsistent candidate status")
        statuses = [r["results"][step]["status"] for step in ex.STEPS]
        if success:
            if (statuses != ["passed"] * len(ex.STEPS) or type(r["patch"]) is not str
                    or ex.sha(r["patch"].encode()) != r["patch_sha256"]
                    or not ex.valid_sha(r["candidate_sha256"])):
                raise ValueError("Invalid candidate patch")
        else:
            if "patch" in r or "failed" not in statuses:
                raise ValueError("Invalid failed attempt")
            failed = statuses.index("failed")
            if statuses != ["passed"] * failed + ["failed"] + ["blocked"] * (len(ex.STEPS) - failed - 1):
                raise ValueError("Invalid failed gate order")
        rows.append({"index": i, "selected": success,
                     "gates": dict(zip(ex.STEPS, statuses)),
                     "candidate_sha256": r.get("candidate_sha256") if success else None,
                     "patch": r["patch"][:MAX_PATCH] if success and include_patches else None,
                     "patch_truncated": success and include_patches and len(r["patch"]) > MAX_PATCH})
    if body["status"] != ("candidate-review-required" if selected is not None else "no-passing-candidate"):
        raise ValueError("Inconsistent execution status")
    return {"digest": packet["digest"], "status": body["status"], "attempts": rows}


def project_history(packets, include_patches=False, *, nested=False):
    rows = []
    for packet in packets:
        body = unpack(packet, {"mathos.atga-round/1", "mathos.atga-cycle/1", "mathos.atga-execution/1"})
        if body["schema"] == "mathos.atga-cycle/1":
            children = body["rounds"]
            if nested or type(children) is not list or not 1 <= len(children) <= 3:
                raise ValueError("Invalid cycle")
            rows.extend(project_history(children, include_patches, nested=True))
        elif body["schema"] == "mathos.atga-round/1":
            if body["gate"] not in gaps.GATES or body["target"] not in gaps.TARGETS:
                raise ValueError("Unknown round gate or target")
            execution = project_execution(body["execution"], include_patches)
            if execution["status"] != body["status"]:
                raise ValueError("Round status mismatch")
            previous = body["previous_digest"]
            if previous is not None and not ex.valid_sha(previous):
                raise ValueError("Invalid checkpoint link")
            commit = body["subject"]["commit"]
            if type(commit) is not str or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
                raise ValueError("Invalid commit")
            rows.append({"previous": previous,
                         "gate": body["gate"], "commit": commit, **execution,
                         "digest": packet["digest"]})
        else:
            rows.append({"gate": None, "commit": None, "previous": None,
                         **project_execution(packet, include_patches)})
        if len(rows) > MAX_ROUNDS:
            raise ValueError("Too many history entries")
    if len({r["digest"] for r in rows}) != len(rows):
        raise ValueError("Duplicate history entry")
    return rows


def model(plan=None, history=(), *, include_patches=False):
    return {"plan": project_plan(plan),
            "gates": [{"id": k, "label": v[0], "source": v[2], "observation": v[1],
                       "prerequisites": list(gaps.PREREQUISITES[k]),
                       "acceptance": planner.ACCEPTANCE[k]} for k, v in gaps.GATES.items()],
            "history": project_history(history, include_patches),
            "patches_included": include_patches}


def render(data):
    template = TEMPLATE.read_text(encoding="utf-8")
    # The data block is inert. Escape HTML closing tags and JS separators.
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    script = template.split("<script id=\"app\">", 1)[1].split("</script>", 1)[0]
    script_hash = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return template.replace("__SCRIPT_HASH__", script_hash).replace("__REPORT_DATA__", payload)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path)
    p.add_argument("--history", type=Path, action="append", default=[])
    p.add_argument("--include-patches", action="store_true", help="May expose private source in output")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        if len(args.history) > MAX_ROUNDS:
            raise ValueError("Too many history inputs")
        data = model(read_packet(args.plan) if args.plan else None,
                     [read_packet(p) for p in args.history], include_patches=args.include_patches)
        with args.output.open("x", encoding="utf-8") as out:
            out.write(render(data))
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        p.exit(1, "Dashboard export rejected\n")


if __name__ == "__main__":
    main()
