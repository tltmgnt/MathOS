"""Inspect reported fix candidates without installing or approving them."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from tools import dependency_review_evidence as review
from tools import distribution_contract_probe as build

ROOT = build.ROOT
PLAN = ROOT / "evidence/distribution/dependency-remediation-plan.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def numeric_release(version):
    """Only plain numeric versions are accepted in this four-candidate plan."""
    require(isinstance(version, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", version),
            "not a numeric release")
    fields = [int(x) for x in version.split(".")]
    while len(fields) > 1 and fields[-1] == 0:
        fields.pop()
    return tuple(fields)


def load_plan(path=PLAN):
    plan = json.loads(path.read_text(encoding="utf-8"))
    require(plan["schema"] == "remetheon.dependency-remediation-plan/1"
            and plan["production_dependencies_approved"] is False, "plan schema")
    candidates = plan["candidates"]
    require(set(candidates) == {"pillow", "pip", "setuptools", "wheel"}, "candidate scope")
    for name, row in candidates.items():
        require(review.normalize(name) == name, "candidate name")
        target = numeric_release(row["target"])
        require(all(numeric_release(v) < target for v in row["affected_versions"]),
                "candidate must advance affected releases")
    return plan


def inspect_candidate(name, target, folder):
    files = list(folder.iterdir())
    require(len(files) == 1 and files[0].is_file() and files[0].suffix == ".whl"
            and not files[0].is_symlink(), "candidate wheel cardinality")
    wheel = files[0]
    pin = {"bytes": wheel.stat().st_size, "sha256": build.sha(wheel.read_bytes())}
    component = review.inspect_wheel(wheel, pin, ["unapproved_remediation_candidate"])
    require(component["name"] == name
            and numeric_release(component["version"]) == numeric_release(target),
            "resolved candidate identity differs")
    return component


def collect(name, target, folder):
    # No installation, source builds, or dependency execution. The newly observed
    # hash is not an independently authenticated supply-chain pin.
    folder.mkdir()
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "--isolated", "download", "--no-deps",
         "--only-binary=:all:", "--dest", str(folder), name + "==" + target],
        capture_output=True, text=True, timeout=300)
    if proc.returncode:
        return {"name": name, "target": target, "status": "download_failed",
                "returncode": proc.returncode, "diagnostic": proc.stderr[-3000:]}
    component = inspect_candidate(name, target, folder)
    advisory = review.query_package(name, component["version"])
    return {"name": name, "target": target, "status": "collected",
            "component": component, "advisory": advisory,
            "reported_advisories": bool(advisory["advisory_ids"]),
            "production_approved": False}


def run(output):
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 11)
            and __import__("platform").machine() == "x86_64", "candidate platform")
    plan = load_plan()
    output = output.resolve()
    require(output.is_relative_to(ROOT / "artifacts"), "output path")
    output.mkdir(parents=True, exist_ok=False)
    results = []
    with tempfile.TemporaryDirectory(prefix="remetheon-remediation-candidates-") as tmp:
        for name, item in sorted(plan["candidates"].items()):
            try:
                result = collect(name, item["target"], Path(tmp) / name)
            except Exception as exc:
                result = {"name": name, "target": item["target"], "status": "incomplete",
                          "error_type": type(exc).__name__}
            results.append(result)
            review.write(output / "candidates.json", results)
    complete = all(r["status"] == "collected" for r in results)
    reported = [r["name"] for r in results if r.get("reported_advisories")]
    summary = {"schema": "remetheon.dependency-remediation-candidates/1",
               "subject": build.git("rev-parse", "HEAD").decode().strip(),
               "tree": build.git("rev-parse", "HEAD^{tree}").decode().strip(),
               "plan_sha256": build.sha(PLAN.read_bytes()),
               "finished_at_utc": datetime.now(timezone.utc).isoformat(),
               "candidate_count": len(results),
               "complete_candidates": sum(r["status"] == "collected" for r in results),
               "candidates_with_advisories": reported,
               "collection_complete": complete, "candidate_installation_performed": False,
               "production_dependencies_approved": False, "security_approved": False,
               "license_approved": False, "release_disposition": "HOLD"}
    review.write(output / "summary.json", summary)
    (output / "SHA256SUMS").write_text("".join(
        build.sha(p.read_bytes()) + "  " + p.name + "\n" for p in sorted(output.iterdir())),
        encoding="ascii")
    print(json.dumps(summary, sort_keys=True))
    require(complete, "candidate collection incomplete; inspect artifact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
