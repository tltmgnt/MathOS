"""End-to-end designed controls for portable research evidence."""
import argparse
import copy
import json
from itertools import product
from pathlib import Path

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.certified_integration import (
    _json, export_proof, verify_bundle, replay_and_admit, integrated_discovery,
)
from remetheon.memory.store import _h
from remetheon.memory.xor_transfer import PROVED


def corpus():
    chain = [[1, -2], [-1, 2], [2, -3], [-2, 3], [1, -1], [1, -2, -2]]
    def c(name, n, cnf, vs, rhs):
        return {"name": name, "n": n, "cnf": cnf,
                "goal": {"variables": vs, "rhs": rhs}}
    return [
        c("affine", 3, chain, ["x1", "x3"], 0),
        c("opposite", 3, chain, ["x1", "x3"], 1),
        c("nonaffine", 3, [[1, 2], [3]], ["x3"], 1),
        c("contradiction", 3, [[1], [-1]], ["x3"], 0),
        c("constant", 0, [], [], 0),
        c("free", 4, chain, ["x4"], 0),
    ]


def independent(case):
    count, counter = 0, 0
    for bits in product((0, 1), repeat=case["n"]):
        if not all(any(bits[abs(lit)-1] == int(lit > 0) for lit in cl)
                   for cl in case["cnf"]):
            continue
        count += 1
        g = case["goal"]
        counter += int(sum(bits[int(v[1:])-1] for v in g["variables"]) % 2 != g["rhs"])
    return "INCONSISTENT_AXIOMS" if not count else "COUNTERMODEL_FOUND" if counter else PROVED


def run():
    cases = corpus()
    source, destination = Knowledge(":memory:"), Knowledge(":memory:")
    try:
        frozen = source.memory.export()
        records = []
        for c in cases:
            b = export_proof(source, c["n"], c["cnf"], c["goal"])
            portable = json.loads(json.dumps(b))
            expected = independent(c)
            if b["body"]["source_status"] != expected or not verify_bundle(destination.registry, portable):
                raise RuntimeError("independent oracle or portable replay failed")
            lid = replay_and_admit(destination, portable)
            if destination.lookup(lid) is None:
                raise RuntimeError("imported decision unavailable")
            bad = copy.deepcopy(portable)
            bad["body"]["source_status"] = "INVALID_STATUS"
            bad["sha256"] = _h(_json(bad["body"]))
            if verify_bundle(destination.registry, bad):
                raise RuntimeError("rehashed tampering accepted")
            records.append({"case": c, "bundle": portable, "expected": expected, "admitted_id": lid})
        discovery = integrated_discovery(source, 3, cases[0]["cnf"], limit=14)
        for b in discovery["records"]:
            c = {"n": 3, "cnf": cases[0]["cnf"], "goal": b["body"]["goal"]}
            if b["body"]["source_status"] != independent(c) or not verify_bundle(destination.registry, b):
                raise RuntimeError("integrated discovery oracle or portable replay failed")
        if source.memory.export() != frozen:
            raise RuntimeError("export mutated verified memory")
        return {"schema_version": 1, "corpus_sha256": _h(_json(cases)),
                "records": records, "discovery": discovery,
                "summary": {"cases": len(records), "portable_replays": len(records),
                            "adversarial_rejections": len(records),
                            "discovery_evaluations": len(discovery["records"]),
                            "discovery_verified": discovery["verified"]},
                "scope": "designed bounded Boolean controls, no external holdout",
                "all_results_oracle_checked": True}
    finally:
        source.close()
        destination.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = json.dumps(run(), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
