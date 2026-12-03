"""Paired migration regression on the already-scored external sample.

Never modify the historical harness, manifest, engines or acceptance workflow.
Only four bridge imports in a temporary copy of the migrated probe vary.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OLD = "math" + "os"
PROBE = ROOT / "tests/independent_pnp_v18_external_probe.py"
PROBE_BLOB = "d561037c5fcbfe03e76dceac055ffe92784301fb"
MANIFEST_BLOB = "ed8b5a119e4875b7000bb83f9c69e324a86284f3"
CORPUS_SHA = "fc0e735aff48989326f256121b5ed6fc585858c3"
ENGINE_SHA = "837e2083970b9af0a873a399b9035aa474eda9fe"
HARNESS_SHA = "9ea17bc93a08988ff6349cb149a957007df62637"
BASELINE_MANIFEST_SHA = "4588767b5d4470770bcbd952050d90bbda976f8c18eda19b12a2a3282ab671d9"
BASELINE_ARTIFACT = 15746154354
BASELINE_RUN = 47146610425
ARMS = ("candidate", "previous", "bucket", "main_portfolio", "glucose4")
FILES = ("source.json", "scheduler.json", "failures.json")
ENVELOPE = {"steps": 25000, "cooperative_seconds": 1.25, "hard_wall_seconds": 3,
            "hard_cpu_seconds": 3, "address_space_bytes": 536870912, "cores": 1, "repeats": 3}
BRIDGE_LINES = (
    "from " + OLD + ".research import pnp_external_satlib as corpus",
    "from " + OLD + ".research.pnp_evidence_scheduler import train",
    "from " + OLD + ".research.pnp_failure_synthesis import audit as audit_v13",
    "from " + OLD + ".research.pnp_structural_kernel import Budget,Exhausted",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(("blob %d\0" % len(data)).encode("ascii") + data).hexdigest()


def read(path):
    require(path.is_file() and path.stat().st_size <= 128_000_000, "invalid report size")
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")


def baseline_inputs(folder):
    manifest = folder / "SHA256SUMS"
    require(sha(manifest.read_bytes()) == BASELINE_MANIFEST_SHA, "historical manifest digest")
    expected = set(FILES) | {"report.json", "audit.json", "FROZEN_ENGINE_SHA", "HARNESS_SHA"}
    seen = set()
    for line in manifest.read_text(encoding="ascii").splitlines():
        value, name = line.split("  ", 1)
        require(name in expected and name not in seen, "historical manifest member")
        require(sha((folder / name).read_bytes()) == value, "historical member digest: " + name)
        seen.add(name)
    require(seen == expected, "historical manifest coverage")
    require((folder / "FROZEN_ENGINE_SHA").read_text().strip() == ENGINE_SHA
            and (folder / "HARNESS_SHA").read_text().strip() == HARNESS_SHA, "historical revision")
    source, scheduler, failures = [read(folder / f) for f in FILES]
    require(scheduler["source_sha256"] == digest(source)
            and failures["source_sha256"] == digest(source)
            and failures["scheduler_sha256"] == digest(scheduler), "upstream links")
    historical = read(folder / "report.json")
    require(historical["upstream"] == [digest(x) for x in (source, scheduler, failures)],
            "historical report provenance")
    audit = read(folder / "audit.json")
    require(audit["cases"] == 24 and audit["reports"] == 360
            and audit["summary"] == historical["summary"], "historical audit coverage")
    return historical


def variant(source, canonical):
    require(blob(source) == PROBE_BLOB, "reviewed migrated probe changed")
    lines = source.decode("utf-8").splitlines(keepends=True)
    for original in BRIDGE_LINES:
        require(sum(line.rstrip("\n") == original for line in lines) == 1,
                "unexpected import site: " + original)
    if canonical:
        lines = [line.replace(OLD + ".research", "remetheon.research", 1)
                 if line.rstrip("\n") in BRIDGE_LINES else line for line in lines]
    return "".join(lines).encode("utf-8")


def stage(folder, canonical):
    tests = folder / "tests"
    tests.mkdir(parents=True)
    script = tests / PROBE.name
    script.write_bytes(variant(PROBE.read_bytes(), canonical))
    manifests = ROOT / OLD / "research"
    name = "pnp_v18_frozen_external_manifest.json"
    raw = (manifests / name).read_bytes()
    require(blob(raw) == MANIFEST_BLOB, "preregistered manifest changed")
    data = json.loads(raw)
    target = folder / OLD / "research"
    target.mkdir(parents=True)
    for member in [name, *data["exclusions"]]:
        require(Path(member).name == member, "invalid manifest member")
        shutil.copyfile(manifests / member, target / member)
    return script, data


def invoke(script, corpus, inputs, mode, report):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ROOT), str(ROOT / "tests"))))
    env.pop("PYTHONOPTIMIZE", None)
    require(not sys.flags.optimize, "assertions must remain enabled")
    p = subprocess.run([sys.executable, str(script), "--corpus", str(corpus),
                        "--benchmark", str(inputs / FILES[0]),
                        "--scheduler", str(inputs / FILES[1]),
                        "--failures", str(inputs / FILES[2]), mode, str(report)],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    require(p.returncode == 0, f"probe failed ({p.returncode}): {p.stderr[-4000:]}")
    return json.loads(p.stdout) if mode == "--audit" else read(report)


def normalize_record(record, arm):
    """Preserve all proof data, verdicts, work counts and unreviewed fields.

    Only external clock observations and previously observed fallback-clock
    paths are normalized. The enclosing audit has checked allocation rules.
    """
    obj = deepcopy(record)
    for k in ("wall_ns", "solver_ns", "replay_ns"):
        v = obj.pop(k)
        require((k != "wall_ns" and v is None) or
                (type(v) is int and v >= 0), "invalid observed time")
    if arm == "main_portfolio" and obj["payload"] is not None:
        node = obj["payload"]
        require(node["seconds"] == ENVELOPE["cooperative_seconds"], "top-level budget changed")
        upper = node["seconds"]
        for depth in range(1, 7):
            node = node.get("fallback")
            if node is None:
                break
            v = node["seconds"]
            require(type(v) in (float, int) and math.isfinite(v) and 0 < v <= upper,
                    "invalid fallback budget")
            upper = v
            # Remaining cooperative seconds depend on actual clock readings.
            node["seconds"] = "validated_remaining_clock_budget"
            if depth == 6:
                for item in [node, *(a["payload"] for a in node.get("attempts", [])
                                     if isinstance(a.get("payload"), dict))]:
                    if "elapsed_ns" in item:
                        t = item["elapsed_ns"]
                        require(type(t) is int and t >= 0, "invalid nested elapsed time")
                        item["elapsed_ns"] = "validated_elapsed_observation"
    return obj


def validate(report, historical):
    require(report["manifest"] == historical["manifest"]
            and report["normalized_external_collisions"] == historical["normalized_external_collisions"]
            and digest(report["library"]) == digest(historical["library"])
            and report["upstream"] == historical["upstream"]
            and report["envelope"] == ENVELOPE, "report binding mismatch")
    cases = historical["manifest"]["cases"]
    require(len(cases) == len(report["rows"]) == 24, "case coverage")
    for case, row in zip(cases, report["rows"]):
        require(row["case"] == case and set(row["arms"]) == set(ARMS), "case or arm binding")
        for arm, rr in row["arms"].items():
            require(len(rr) == 3, "repeat coverage")
            for r in rr:
                require(r["decision"] in ("unknown", case["expected"])
                        and r["claimed"] in ("unknown", case["expected"]), "false verdict")
                normalize_record(r, arm)


def compare(a, b):
    mismatches = []
    equal = 0
    require(len(a["rows"]) == len(b["rows"]) == 24, "case coverage")
    for x, y in zip(a["rows"], b["rows"]):
        require(x["case"] == y["case"] and (x["n"], x["m"]) == (y["n"], y["m"]),
                "case dimension mismatch")
        for arm in ARMS:
            require(len(x["arms"][arm]) == len(y["arms"][arm]) == 3, "repeat coverage")
            for i, (u, v) in enumerate(zip(x["arms"][arm], y["arms"][arm])):
                hu, hv = digest(normalize_record(u, arm)), digest(normalize_record(v, arm))
                if hu == hv:
                    equal += 1
                else:
                    mismatches.append({"case": x["case"]["path"], "arm": arm, "repeat": i,
                                       "left_sha256": hu, "right_sha256": hv,
                                       "left_decision": u["decision"], "right_decision": v["decision"],
                                       "left_status": u["status"], "right_status": v["status"]})
    return {"equal_records": equal, "total_records": 360, "mismatches": mismatches}


def experiment(corpus, inputs, output):
    from tools import brand_migration as bm

    require(not bm.git(ROOT, "status", "--porcelain", "--untracked-files=no"), "dirty checkout")
    require(bm.git(corpus, "rev-parse", "HEAD").decode().strip() == CORPUS_SHA, "corpus revision")
    historical = baseline_inputs(inputs)
    validate(historical, historical)
    output = output.resolve()
    require(output.is_relative_to(ROOT / "artifacts"), "use artifacts subdirectory")
    output.mkdir(parents=True, exist_ok=False)
    before = {p.name: sha(p.read_bytes()) for p in inputs.iterdir() if p.is_file()}
    reports, audits, variants = {}, {}, {}
    with tempfile.TemporaryDirectory(prefix="remetheon-external-regression-") as temp:
        scripts = {}
        for label in ("compatibility", "canonical"):
            script, manifest = stage(Path(temp) / label, label == "canonical")
            require(manifest == historical["manifest"], "different input manifest")
            scripts[label] = script
            variants[label] = sha(script.read_bytes())
        # Historical evidence is replayed before any new search, by both variants.
        for label, script in scripts.items():
            audits["historical_" + label] = invoke(script, corpus, inputs, "--audit",
                                                    inputs / "report.json")
            write(output / ("historical-" + label + "-audit.json"), audits["historical_" + label])
        for label, script in scripts.items():
            path = output / (label + ".json")
            reports[label] = invoke(script, corpus, inputs, "--report", path)
            validate(reports[label], historical)
        # Both variants must audit both newly generated reports.
        for label in reports:
            for auditor, script in scripts.items():
                key = label + "_" + auditor
                audits[key] = invoke(script, corpus, inputs, "--audit", output / (label + ".json"))
                require(audits[key]["reports"] == 360
                        and audits[key]["summary"] == reports[label]["summary"], "replay coverage")
                write(output / (key + "-audit.json"), audits[key])
        require(digest(audits["canonical_canonical"]) == digest(audits["canonical_compatibility"])
                and digest(audits["compatibility_canonical"]) ==
                digest(audits["compatibility_compatibility"]), "cross-audit result mismatch")
        require(digest(audits["historical_canonical"]) == digest(audits["historical_compatibility"])
                == digest(read(inputs / "audit.json")), "historical replay differs")
    require(before == {p.name: sha(p.read_bytes()) for p in inputs.iterdir() if p.is_file()},
            "historical evidence changed")
    comparisons = {"namespace_pair": compare(reports["canonical"], reports["compatibility"]),
                   "historical_to_canonical": compare(historical, reports["canonical"]),
                   "historical_to_compatibility": compare(historical, reports["compatibility"])}
    ok = all(not c["mismatches"] for c in comparisons.values())
    require(not bm.git(ROOT, "status", "--porcelain", "--untracked-files=no"), "checkout changed")
    summary = {"schema": "remetheon.external-migration-regression/1",
               "subject": bm.git(ROOT, "rev-parse", "HEAD").decode().strip(),
               "tree": bm.git(ROOT, "rev-parse", "HEAD^{tree}").decode().strip(),
               "historical_run": BASELINE_RUN, "historical_artifact": BASELINE_ARTIFACT,
               "historical_manifest_sha256": BASELINE_MANIFEST_SHA,
               "probe_blob": PROBE_BLOB, "variant_sha256": variants,
               "corpus_revision": CORPUS_SHA, "new_executions": 720,
               "audit_commands": 6, "comparisons": comparisons,
               "status": "matched" if ok else "diagnostic_required",
               "scope": "public previously scored migration regression; four bridge imports vary",
               "alias_retirement_authorized": False, "release_disposition": "HOLD"}
    write(output / "comparison.json", summary)
    (output / "SHA256SUMS").write_text("".join(
        sha(p.read_bytes()) + "  " + p.name + "\n" for p in sorted(output.iterdir())),
        encoding="ascii")
    print(json.dumps(summary, sort_keys=True))
    # Keep evidence on any mismatch; no acceptance based merely on counts.
    require(ok, "nonvolatile evidence differs; inspect comparison artifact")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for x in ("corpus", "inputs", "output"):
        p.add_argument("--" + x, type=Path, required=True)
    a = p.parse_args()
    experiment(a.corpus.resolve(), a.inputs.resolve(), a.output)


if __name__ == "__main__":
    main()
