"""Score shared open dependencies on a frozen, project-authored graph corpus."""
import hashlib
import json
from pathlib import Path

from remetheon.proof_review import review_packet

CORPUS = Path(__file__).resolve().parents[1] / "benchmarks/proof_review/frozen_graphs_v1.json"
DIGEST = "fac0597cbc944842e063c2e00147e7cecc29406b26b2ef7f414543d7860defb3"


def score(cases, predict):
    rows = []
    for case in cases:
        truth = set(case["expected_shared"])
        actual = set(predict(case["graph"], case["target"]))
        rows.append({"case": case["id"], "missed": sorted(truth - actual),
                     "spurious": sorted(actual - truth)})
    return {"cases": rows, "missed": sum(len(r["missed"]) for r in rows),
            "spurious": sum(len(r["spurious"]) for r in rows)}


def evaluate():
    data = CORPUS.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("frozen corpus digest mismatch")
    cases = json.loads(data)
    return {"corpus_sha256": DIGEST,
            "analyzer": score(cases, lambda g, t: review_packet(g, t)["shared_obligations"]),
            "comparator_direct_open_inputs": score(cases, lambda g, t: {
                n for route in g[t]["routes"] for n in route if g[n]["state"] == "open"})}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
