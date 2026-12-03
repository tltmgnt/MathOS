"""ATGA-R: deterministic, offline repair planning; never executes a repair."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from remetheon.research import interface_gaps as gaps
from remetheon.proof_analysis.tga_level6 import digest

TRU_COMMIT = "65d04ec12495374a79572614496fec4020a3a27e"
TRU_BLOB = "be0eb13336571fc8cca02f1e1762e3dc0447034b"
MAX_BYTES = 1024 * 1024
ACCEPTANCE = {
    "workspace": "Exercise responsive navigation, session isolation and keyboard access.",
    "notation": "Round-trip fractions, matrices and symbols; verify parsed expressions.",
    "capture": "Test image upload limits, OCR corrections and explicit user confirmation.",
    "canvas": "Test pointer/stylus editing, undo, region selection and keyboard alternative.",
    "voice": "Test permission denial, transcript confirmation and nonvoice alternative.",
    "tutor": "Test context retention, progressive hints and unsupported problem handling.",
    "verification": "Replay supported steps; distinguish unchecked and rejected results.",
    "learning": "Test curriculum grounding, private progress and instructor review boundaries.",
    "privacy": "Obtain independent security, accessibility and privacy acceptance.",
    "research": "Test access-controlled evidence navigation and explicit proof scope.",
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def blob_id(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def pinned_source(checkout):
    root = Path(checkout).resolve(strict=True)
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                          check=True, capture_output=True, text=True, timeout=10).stdout.strip()
    if head != TRU_COMMIT:
        raise ValueError("TopoRepair checkout does not match reviewed commit")
    path = root / "toporepair.py"
    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid TopoRepair source")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or blob_id(data) != TRU_BLOB:
        raise ValueError("TopoRepair source fingerprint mismatch")
    return data


def impact(graph, changed):
    """Independent finite fixed-point check of downstream closure."""
    found = set(changed)
    while True:
        expanded = found | {k for k, deps in graph.items() if found.intersection(deps)}
        if expanded == found:
            return found
        found = expanded


def prerequisites(nodes):
    found = set(nodes)
    while True:
        expanded = found | {p for k in found for p in gaps.PREREQUISITES[k]}
        if expanded == found:
            return found
        found = expanded


def tru_analyze(source, graph, changed):
    """Execute only the pinned stdlib planning module, not target/gate code."""
    if blob_id(source) != TRU_BLOB:
        raise ValueError("Unpinned planner")
    request = {"graph": graph, "changed": sorted(changed), "diagnostic": ""}
    with tempfile.TemporaryDirectory(prefix="atga-plan-") as tmp:
        root = Path(tmp)
        script = root / "toporepair.py"
        script.write_bytes(source)
        fixture = root / "incident.json"
        fixture.write_text(canonical(request), encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", "-B", str(script), str(fixture)],
                                cwd=root, check=True, capture_output=True, timeout=15)
    if len(result.stdout) > MAX_BYTES:
        raise ValueError("Planner response exceeds limit")
    packet = json.loads(result.stdout)
    body = packet["report"]
    if (set(packet) != {"report", "sha256"}
            or hashlib.sha256(canonical(body).encode()).hexdigest() != packet["sha256"]
            or body["execution_authorized"] is not False
            or body["status"] != "review-required"
            or body["recommended_action"] != "review-manually"
            or body["model_suggestion"] is not None):
        raise ValueError("Invalid advisory report")
    order = body["affected"]
    if (type(order) is not list or len(order) != len(set(order))
            or set(order) != impact(graph, changed)):
        raise ValueError("Independent impact check failed")
    positions = {key: i for i, key in enumerate(order)}
    if any(positions[p] >= positions[k] for k in order for p in graph[k] if p in positions):
        raise ValueError("Invalid impact order")
    return packet


def plan(checkout, target="unified", *, costs=None, risk_weight=1):
    """Rank exact completion routes after closing scheduling prerequisites.

    Costs are integer planning units, not measured effort. Risk is the count
    of distinct affected gates, not a failure probability.
    """
    if target not in gaps.TARGETS:
        raise ValueError("Unknown target")
    if costs is None:
        costs = {k: 1 for k in gaps.GATES}
    if (type(costs) is not dict or set(costs) != set(gaps.GATES)
            or any(type(v) is not int or not 0 <= v <= 1000000 for v in costs.values())
            or type(risk_weight) is not int or not 0 <= risk_weight <= 1000000):
        raise ValueError("Expected bounded integer cost per gate and risk weight")
    source = pinned_source(checkout)
    tga = gaps.analyze()
    graph = {k: sorted(v) for k, v in gaps.PREREQUISITES.items()}
    routes = []
    for route in tga["body"]["reports"][target]["minimal_completion_sets"]:
        scheduled = prerequisites(route)
        advisory = tru_analyze(source, graph, scheduled)
        footprint = advisory["report"]["affected"]
        cost = sum(costs[k] for k in scheduled)
        routes.append({"completion_set": route, "scheduled_set": sorted(scheduled),
                       "cost": cost, "impact_count": len(footprint),
                       "score": cost + risk_weight * len(footprint),
                       "advisory": advisory})
    routes.sort(key=lambda r: (r["score"], r["scheduled_set"], r["completion_set"]))
    selected = routes[0]
    # A route is not executable until prerequisites pass independent acceptance.
    tasks = [{"gate": k, "source": gaps.GATES[k][2], "acceptance": ACCEPTANCE[k],
              "prerequisites": graph[k], "status": "blocked" if graph[k] else "review-required",
              "execution_authorized": False}
             for k in selected["advisory"]["report"]["affected"] if k in selected["scheduled_set"]]
    body = {"schema": "mathos.atga-repair-plan/1", "target": target,
            "tga_digest": tga["digest"], "tru_commit": TRU_COMMIT, "tru_blob": TRU_BLOB,
            "costs": costs, "risk_weight": risk_weight, "routes": routes,
            "selected": selected, "tasks": tasks,
            "verified_gate_count": 0, "open_gates": sorted(gaps.GATES),
            "release_disposition": "HOLD", "execution_authorized": False,
            "scope": "Offline planning only; no source edits, model calls or gate closure"}
    return {"body": body, "digest": digest(body)}


def verify(checkout, packet, *, target="unified", costs=None, risk_weight=1):
    """Recompute from independently supplied configuration, not packet claims."""
    return canonical(packet) == canonical(plan(checkout, target, costs=costs, risk_weight=risk_weight))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path, help="Local reviewed TopoRepair checkout")
    p.add_argument("--target", choices=sorted(gaps.TARGETS), default="unified")
    p.add_argument("--costs", type=Path)
    p.add_argument("--risk-weight", type=int, default=1)
    p.add_argument("--verify", type=Path)
    args = p.parse_args()
    costs = json.loads(args.costs.read_text()) if args.costs else None
    if args.verify:
        if not verify(args.checkout, json.loads(args.verify.read_text()), target=args.target,
                      costs=costs, risk_weight=args.risk_weight):
            p.exit(1, "Plan did not reproduce\n")
        print("ATGA-R plan reproduced; release HOLD")
    else:
        print(json.dumps(plan(args.checkout, args.target, costs=costs,
                              risk_weight=args.risk_weight), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
