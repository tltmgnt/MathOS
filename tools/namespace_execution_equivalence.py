"""Read-only source-checkout compatibility experiment; never authorizes release.

Use fresh interpreters for both namespace orders and both CLI pipelines.
The fixed public regression manifests are not new external/blind evidence.
"""
import argparse
from copy import deepcopy
import hashlib
import importlib
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys

from tools import brand_migration as bm

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "remetheon.research"
LEGACY = bm.OLD + ".research"
MODULES = ("pnp_evidence_benchmark", "pnp_evidence_scheduler", "pnp_failure_synthesis")
FILES = ("source.json", "scheduler.json", "failures.json")
MANIFESTS = (
    "5ca60d9c659533a9c2a712f05edb6bac6aa51e121f76853621ad34fc9fa07c4f",
    "703a9a3dccf82a44ddb6b0cd5c4b1da5a8c49ec1354e7229c7c3c28b3f56a2c0",
    "e82c60c972aafabce408d9304840417c58eb489278dba942d12afeaf8e097084",
)
BASELINE_ARTIFACT = 15743458706
TIMEOUT = 180


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode("ascii")).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def same(a, b):
    # Canonical JSON equality distinguishes e.g. true from 1.
    return digest(a) == digest(b)


def run(args, *, timeout=TIMEOUT):
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONPATH", None)
    proc = subprocess.run([sys.executable, *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=timeout, check=False)
    require(proc.returncode == 0, f"child failed ({proc.returncode}): {args}\n{proc.stderr[-4000:]}")
    return proc


def identity_worker(name, first):
    require(name in bm.RESEARCH_BRIDGES, "not a reviewed bridge")
    prefixes = (LEGACY, CANONICAL) if first == "legacy" else (CANONICAL, LEGACY)
    # This is a deliberate parameterized import site in an audit worker.
    # The raw consumer inventory must retain its signal; no scanner exemption.
    modules = [importlib.import_module(prefix + "." + name) for prefix in prefixes]
    canonical = CANONICAL + "." + name
    require(modules[0] is modules[1] is sys.modules[canonical]
            is sys.modules[LEGACY + "." + name], "module identity mismatch")
    module = modules[0]
    require(module.__name__ == canonical and module.__spec__.name == canonical
            and module.__package__ == CANONICAL, "canonical module metadata mismatch")
    require(Path(module.__file__).resolve() == ROOT / "remetheon" / "research" / (name + ".py"),
            "unexpected implementation origin")
    for prefix in prefixes:
        require(getattr(sys.modules[prefix], name) is module, "parent binding mismatch")
    serialization = []
    if name == "pnp_structural_kernel":
        for attr in ("Budget", "Exhausted"):
            cls = getattr(module, attr)
            require(pickle.loads(pickle.dumps(cls, protocol=0)) is cls,
                    "canonical class pickle mismatch")
            # This fixed, locally constructed GLOBAL record exercises the old
            # qualified name; never unpickle downloaded or user-supplied bytes.
            record = ("c" + LEGACY + "." + name + "\n" + attr + "\n.").encode("ascii")
            require(pickle.loads(record) is cls, "legacy qualified pickle mismatch")
            serialization.append(attr)
        budget = module.Budget(seconds=10, max_steps=100, max_cells=50)
        budget.tick(7)
        restored = pickle.loads(pickle.dumps(budget))
        require(type(restored) is module.Budget and vars(restored) == vars(budget),
                "Budget state pickle mismatch")
        serialization.append("Budget instance")
    return {"module": name, "first": first, "canonical": canonical,
            "identity": True, "serialization": serialization}


def bridge_checks():
    cli_names, identity, help_rows = [], [], []
    for name in sorted(bm.RESEARCH_BRIDGES):
        path = bm.OLD + "/research/" + name + ".py"
        raw = (ROOT / path).read_bytes()
        require(bm.research_bridge(path, raw), "unexpected bridge: " + name)
        if b"_implementation.main()" in raw:
            cli_names.append(name)
        for first in ("canonical", "legacy"):
            result = json.loads(run(["-m", "tools.namespace_execution_equivalence",
                                     "--identity-worker", name, "--first", first],
                                    timeout=30).stdout)
            require(result["module"] == name and result["first"] == first
                    and result["identity"] is True, "worker record mismatch")
            identity.append(result)
    require(len(identity) == 140 and len(cli_names) == 33, "bridge cardinality changed")
    for name in cli_names:
        results = []
        for prefix in (CANONICAL, LEGACY):
            proc = run(["-m", prefix + "." + name, "--help"], timeout=30)
            # Only normalize the exact qualified program name.
            results.append((proc.stdout.replace(prefix + "." + name, name),
                            proc.stderr.replace(prefix + "." + name, name)))
        require(results[0] == results[1] and bool(results[0][0].strip()),
                "CLI help forwarding mismatch: " + name)
        help_rows.append({"module": name, "stdout_sha256": digest(results[0][0]),
                          "stderr_sha256": digest(results[0][1]), "equal": True})
    return identity, help_rows


def load_pipeline(folder):
    return [json.loads((folder / name).read_text(encoding="utf-8")) for name in FILES]


def verify_links(pipeline):
    source, scheduler, failures = pipeline
    require(scheduler["source_sha256"] == digest(source), "scheduler source digest mismatch")
    require(failures["source_sha256"] == digest(source), "failure source digest mismatch")
    require(failures["scheduler_sha256"] == digest(scheduler), "failure scheduler digest mismatch")


def verify_frozen(pipeline):
    source, scheduler, failures = pipeline
    require((source["seed"], source["random_count"], source["per_plan_steps"],
             source["per_plan_seconds"]) == (11011, 24, 100000, 5), "benchmark configuration")
    require((scheduler["total_steps_per_case"], scheduler["seconds_per_case"]) ==
            (100000, 5), "scheduler configuration")
    require((failures["seed"], failures["count"], failures["steps"]) ==
            (13013, 24, 100000), "failure configuration")
    manifests = (digest([row["case"] for row in source["rows"]]),
                 digest([row["case"] for row in scheduler["rows"]]),
                 digest([row["case"] for row in failures["evaluation"]]))
    require(manifests == MANIFESTS and source["manifest_sha256"] == MANIFESTS[0],
            "frozen case manifest mismatch")
    require([len(source["rows"]), len(scheduler["rows"]), len(failures["evaluation"])]
            == [35, 12, 24], "case coverage mismatch")
    for report in pipeline:
        require(report["completion"] == "completed"
                and report["universal_obligation"] == "unresolved"
                and all(report[key] is False for key in ("p_equals_np_established",
                        "p_not_equals_np_established", "novel_theorem_verified")),
                "incomplete or changed governance")
    verify_links(pipeline)
    return manifests


def normalize(pipeline):
    """Only remove explicitly reviewed elapsed fields and verified digest links.

    Preserve all other keys and values: proofs, models, counts, policy,
    certificate bytes, work accounting, schemas and unknown decisions.
    """
    verify_links(pipeline)
    source, scheduler, failures = deepcopy(pipeline)
    removed = 0
    def elapsed(obj):
        nonlocal removed
        value = obj.pop("elapsed_ns")
        require(type(value) is int and value >= 0, "invalid elapsed observation")
        removed += 1

    for row in source["rows"]:
        for plan in row["plans"]:
            elapsed(plan)
    for row in scheduler["rows"]:
        for arm in ("baseline", "learned"):
            elapsed(row[arm])
    for arm in ("baseline", "learned"):
        elapsed(scheduler["summary"]["arms"][arm])

    # The exact raw links were checked before normalization. Rebind the
    # normalized copies rather than dropping arbitrary hash fields.
    scheduler["source_sha256"] = digest(source)
    failures["source_sha256"] = digest(source)
    failures["scheduler_sha256"] = digest(scheduler)
    return [source, scheduler, failures], removed


def compare(left, right):
    a, n = normalize(left)
    b, m = normalize(right)
    require(n == m, "different observation cardinality")
    require(len(a) == len(b) == len(FILES), "pipeline shape mismatch")
    result = []
    for name, x, y in zip(FILES, a, b):
        require(same(x, y), "nonvolatile evidence mismatch: " + name)
        result.append({"file": name, "normalized_sha256": digest(x), "equal": True})
    return {"files": result, "elapsed_fields_per_pipeline": n,
            "verified_rebound_links_per_pipeline": 3}


def generate(prefix, folder):
    folder.mkdir()
    args = (
        ["--seed", "11011", "--random-count", "24", "--steps", "100000", "--seconds", "5"],
        ["--benchmark", str(folder / FILES[0]), "--total-steps", "100000", "--seconds", "5"],
        ["--benchmark", str(folder / FILES[0]), "--scheduler", str(folder / FILES[1]),
         "--seed", "13013", "--count", "24", "--steps", "100000"],
    )
    for module, name, options in zip(MODULES, FILES, args):
        dest = folder / name
        proc = run(["-m", prefix + "." + module, *options, "--checkpoint", str(dest)])
        require(same(json.loads(proc.stdout), json.loads(dest.read_text(encoding="utf-8"))),
                "CLI stdout/checkpoint mismatch: " + name)
    pipeline = load_pipeline(folder)
    verify_frozen(pipeline)
    return pipeline


def audit_pipeline(prefix, folder):
    options = ([], ["--benchmark", str(folder / FILES[0])],
               ["--benchmark", str(folder / FILES[0]), "--scheduler", str(folder / FILES[1])])
    reports = {}
    before = [file_hash(folder / n) for n in FILES]
    for module, name, args in zip(MODULES, FILES, options):
        result = json.loads(run(["-m", prefix + "." + module, *args,
                                 "--audit", str(folder / name)]).stdout)
        require(result["status"] == "replayed" and result["universal_obligation"] == "unresolved",
                "audit did not replay: " + name)
        if module != MODULES[2]:
            require(result["complete"] is True, "incomplete audit: " + name)
        reports[name] = result
    require(before == [file_hash(folder / n) for n in FILES], "audit altered inputs")
    return reports


def experiment(output):
    require(not bm.git(ROOT, "status", "--porcelain", "--untracked-files=no"),
            "tracked checkout must be clean")
    subject = bm.git(ROOT, "rev-parse", "HEAD").decode().strip()
    tree = bm.git(ROOT, "rev-parse", "HEAD^{tree}").decode().strip()
    output = output.resolve()
    require(output.is_relative_to(ROOT / "artifacts"), "use a new artifacts subdirectory")
    output.mkdir(parents=True, exist_ok=False)
    identity, help_rows = bridge_checks()
    write_json(output / "bridge-checks.json", {"identity": identity, "cli_help": help_rows})
    canonical = generate(CANONICAL, output / "canonical")
    legacy = generate(LEGACY, output / "compatibility")
    comparison = compare(canonical, legacy)

    # Every serialized pipeline is replayed by both CLI namespaces, so the
    # two audit entrypoints receive the exact same bytes in each pair.
    audits = {}
    for label in ("canonical", "compatibility"):
        folder = output / label
        a = audit_pipeline(CANONICAL, folder)
        b = audit_pipeline(LEGACY, folder)
        require(same(a, b), "cross-namespace audit result mismatch: " + label)
        audits[label] = {"canonical": a, "compatibility": b}
    require(same(audits["canonical"]["canonical"], audits["compatibility"]["canonical"]),
            "audit summary mismatch between generated pipelines")
    require(not bm.git(ROOT, "status", "--porcelain", "--untracked-files=no"),
            "tracked checkout changed")
    summary = {
        "schema": "remetheon.namespace-execution-equivalence/1",
        "subject": subject, "tree": tree, "baseline_manifest_artifact": BASELINE_ARTIFACT,
        "manifest_sha256": list(MANIFESTS), "scope": "source-checkout public finite regression",
        "bridge_identity_checks": len(identity), "cli_help_pairs": len(help_rows),
        "serialization_checks": sum(len(r["serialization"]) for r in identity),
        "generation_commands": 6, "audit_commands": 12, "audits": audits,
        "comparison": comparison, "benchmark_cases_per_pipeline": 35,
        "scheduler_cases_per_pipeline": 12, "failure_cases_per_pipeline": 24,
        "alias_retirement_authorized": False, "release_disposition": "HOLD",
        "limitations": [
            "Not installed-package verification or external caller discovery.",
            "Public pinned finite inputs; not external blind evidence or general SAT completeness.",
            "Same repository replay implementations; not independent solver verification.",
            "Elapsed observations validated but not compared for equality.",
        ],
    }
    write_json(output / "equivalence.json", summary)
    paths = sorted(p for p in output.rglob("*") if p.is_file())
    (output / "SHA256SUMS").write_text("".join(
        file_hash(p) + "  " + p.relative_to(output).as_posix() + "\n" for p in paths),
        encoding="ascii")
    print(json.dumps(summary, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--identity-worker")
    parser.add_argument("--first", choices=("canonical", "legacy"))
    args = parser.parse_args()
    if args.identity_worker:
        require(args.first is not None, "worker order required")
        print(json.dumps(identity_worker(args.identity_worker, args.first), sort_keys=True))
    else:
        experiment(args.output)


if __name__ == "__main__":
    main()
