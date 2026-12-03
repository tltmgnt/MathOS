"""Execute an explicitly approved ATGA-R candidate campaign in disposable isolation.

Experimental validation only. No production repair, checkout mutation, gate
closure, model calls, publication or deployment is authorized.
"""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from remetheon.research import atga_repair as planner

PINS = {"toporepair.py": planner.TRU_BLOB,
        "repair.py": "ef303f8df32fa09c05b21ac4c03dc5ef70c8a31e",
        "isolation.py": "2c5309e3e9fa0bcdc24bafad87144b434a3ea137"}
GATES = ("regression", "security", "independent-check")
STEPS = ("baseline-regression", *GATES)
MAX_FILE = 1024 * 1024
MAX_TOTAL = 8 * MAX_FILE
MAX_CANDIDATES = 4
MAX_OUTPUT = 8 * MAX_FILE
# Trusted, fixed launcher; no user-provided command or module search path.
LAUNCH = "import runpy,sys; p=sys.argv.pop(1); sys.path.insert(0,p.rsplit('/',1)[0]); runpy.run_path(p,run_name='__main__')"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return sha(planner.canonical(value).encode("utf-8"))


def read_json(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("JSON input too large")
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("Duplicate JSON key")
            result[k] = v
        return result
    result = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    planner.canonical(result)  # rejects nonfinite values
    return result


def valid_path(name):
    return (type(name) is str and len(name) <= 200
            and all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", p)
                    for p in name.split("/")))


def valid_sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def read_source(root, name, limit=MAX_FILE):
    if not valid_path(name):
        raise ValueError("Invalid relative path")
    path = root
    for part in name.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError("Symlink rejected")
    if not path.is_file():
        raise ValueError("Nonregular source")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Source size limit")
    return data


def validate_campaign(campaign, approved, planning):
    if not valid_sha(approved) or fingerprint(campaign) != approved:
        raise ValueError("Explicit approval of exact campaign required")
    keys = {"schema", "planning_digest", "gate", "files", "target", "old", "replacements", "gates"}
    if type(campaign) is not dict or set(campaign) != keys or campaign["schema"] != "mathos.atga-campaign/1":
        raise ValueError("Invalid campaign schema")
    if campaign["planning_digest"] != planning["digest"]:
        raise ValueError("Stale planning report")
    ready = {t["gate"]: t for t in planning["body"]["tasks"] if t["status"] == "review-required"}
    gate = campaign["gate"]
    if type(gate) is not str or gate not in ready:
        raise ValueError("Gate is not on current actionable frontier")
    files, target, gates = (campaign[k] for k in ("files", "target", "gates"))
    if (type(files) is not dict or not 1 <= len(files) <= 64
            or any(not valid_path(k) or not valid_sha(v) for k, v in files.items())
            or not valid_path(target) or target not in files or target != ready[gate]["source"]
            or type(gates) is not dict or set(gates) != set(GATES)
            or any(not valid_path(v) or v not in files or not v.endswith(".py") or v == target
                   for v in gates.values()) or len(set(gates.values())) != len(GATES)):
        raise ValueError("Invalid source manifest, target or gate scripts")
    old, replacements = campaign["old"], campaign["replacements"]
    if (type(old) is not str or not old or len(old.encode()) > MAX_FILE
            or type(replacements) is not list or not 1 <= len(replacements) <= MAX_CANDIDATES
            or any(type(v) is not str or v == old or len(v.encode()) > MAX_FILE for v in replacements)
            or len(set(replacements)) != len(replacements)):
        raise ValueError("Invalid bounded replacements")


def snapshot(root, files):
    root = Path(root).resolve(strict=True)
    result = {}
    total = 0
    for name, expected in sorted(files.items()):
        data = read_source(root, name)
        total += len(data)
        if total > MAX_TOTAL or sha(data) != expected:
            raise ValueError("Snapshot exceeds limit or differs from approval")
        result[name] = data
    return result


def stage(root, files):
    root.mkdir()
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def pinned_modules(checkout):
    planner.pinned_source(checkout)
    root = Path(checkout).resolve(strict=True)
    result = {}
    for name, pin in PINS.items():
        data = read_source(root, name)
        if planner.blob_id(data) != pin:
            raise ValueError("Unpinned repair module")
        result[name] = data
    return result


def invoke(modules, script, args, timeout):
    # Only pinned launcher code executes on host. Gate scripts execute via bwrap.
    with tempfile.TemporaryDirectory(prefix="atga-call-") as tmp:
        root = Path(tmp)
        stage(root / "runner", modules)
        home = root / "home"
        home.mkdir()
        command = [sys.executable, "-I", "-B", "-c", LAUNCH,
                   str(root / "runner" / script), *map(str, args)]
        completed = subprocess.run(command, cwd=root,
                                   env={"PATH": os.defpath, "HOME": str(home), "TMPDIR": str(home)},
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        if len(completed.stdout) > MAX_OUTPUT:
            raise ValueError("Runner output exceeds limit")
        try:
            body = json.loads(completed.stdout)
        except (ValueError, UnicodeError):
            raise ValueError("Runner failed without structured evidence") from None
        return completed.returncode, body


def candidate_patch(original, old, new, target):
    text = original.decode("utf-8")
    start = text.find(old)
    if start < 0 or text.find(old, start + 1) >= 0:
        raise ValueError("Replacement absent or ambiguous")
    updated = text.replace(old, new, 1)
    if any("\r" in v or "\0" in v or not v.endswith("\n") for v in (text, updated)):
        raise ValueError("Expected LF-terminated UTF-8")
    data = updated.encode()
    if len(data) > MAX_FILE:
        raise ValueError("Candidate exceeds limit")
    patch = "".join(difflib.unified_diff(
        [v + "\n" for v in text.split("\n")[:-1]],
        [v + "\n" for v in updated.split("\n")[:-1]], "a/" + target, "b/" + target))
    return data, patch


def check_report(code, packet, plan, expected_data, expected_patch):
    if (type(packet) is not dict or set(packet) != {"report", "sha256"}
            or not isinstance(packet["report"], dict)
            or fingerprint(packet["report"]) != packet["sha256"]):
        raise ValueError("Invalid repair evidence digest")
    body = packet["report"]
    required = {"schema", "plan_sha256", "results", "status", "execution_authorized", "execution_mode"}
    if (body.get("schema") != 3 or body.get("plan_sha256") != fingerprint(plan)
            or body.get("execution_mode") != "bubblewrap-required"
            or body.get("execution_authorized") is not False
            or not isinstance(body.get("results"), dict) or set(body["results"]) != set(STEPS)):
        raise ValueError("Wrong repair scope")
    passed = True
    for index, step in enumerate(STEPS):
        row = body["results"][step]
        expected = 42 if index == 0 else 0
        if not isinstance(row, dict):
            raise ValueError("Invalid gate row")
        if not passed:
            if row != {"status": "blocked"}:
                raise ValueError("Unexpected gate after failure")
        elif row == {"status": "passed", "exit_code": expected, "expected_exit_code": expected}:
            if type(row["exit_code"]) is not int or type(row["expected_exit_code"]) is not int:
                raise ValueError("Invalid gate exit type")
        else:
            failed_exit = (set(row) == {"status", "exit_code", "expected_exit_code"}
                           and row["status"] == "failed"
                           and type(row["exit_code"]) is int and row["exit_code"] != expected
                           and type(row["expected_exit_code"]) is int and row["expected_exit_code"] == expected)
            failed_reason = (set(row) == {"status", "reason"} and row["status"] == "failed"
                             and row["reason"] in ("runner-error-or-timeout", "workspace-mutated"))
            if not (failed_exit or failed_reason):
                raise ValueError("Invalid failed gate")
            passed = False
    if passed:
        if (code != 0 or body["status"] != "candidate-review-required"
                or set(body) != required | {"patch", "patch_sha256", "candidate_sha256"}
                or body["patch"] != expected_patch or body["patch_sha256"] != sha(expected_patch.encode())
                or body["candidate_sha256"] != sha(expected_data)):
            raise ValueError("Repair candidate did not independently reproduce")
    elif code != 1 or body["status"] != "failed" or set(body) != required:
        raise ValueError("Failed repair published unexpected evidence")
    return passed


def execute(checkout, source, campaign, approved, *, allow_run=False):
    """Try approved alternatives in order, stopping at first independently checked pass.

    All candidates start from the same approved baseline. The real checkout
    is never passed to the repair process. HOLD applies to operational use.
    """
    if allow_run is not True:
        raise ValueError("Explicit experimental execution opt-in required")
    return _execute_planned(checkout, source, campaign, approved, planner.plan(checkout))


def _execute_planned(checkout, source, campaign, approved, planning):
    """Internal mechanism; callers must freshly derive planning from trusted inputs.

    Never expose this helper as an authorization boundary for untrusted plans.
    The public baseline entry and review-driven cycle both recompute planning.
    """
    validate_campaign(campaign, approved, planning)
    modules = pinned_modules(checkout)
    baseline = snapshot(source, campaign["files"])
    target = campaign["target"]
    candidates = [candidate_patch(baseline[target], campaign["old"], new, target)
                  for new in campaign["replacements"]]
    if any(sum(map(len, baseline.values())) - len(baseline[target]) + len(data) > MAX_TOTAL
           for data, _ in candidates):
        raise ValueError("Candidate snapshot exceeds limit")
    code, probe = invoke(modules, "isolation.py", ["--probe"], 30)
    if (code != 0 or probe != {"backend": "bubblewrap-required", "probe_passed": True,
                              "probe_status": "passed", "execution_authorized": False}
            or probe["probe_passed"] is not True or probe["execution_authorized"] is not False):
        raise ValueError("Required isolation probe failed; no candidate executed")
    attempts = []
    selected = None
    with tempfile.TemporaryDirectory(prefix="atga-snapshot-") as tmp:
        root = Path(tmp)
        for index, (data, patch) in enumerate(candidates):
            staged = root / ("source-" + str(index))
            stage(staged, baseline)
            plan = {k: campaign[k] for k in ("files", "target", "old", "gates")}
            plan["new"] = campaign["replacements"][index]
            path = root / ("plan-" + str(index) + ".json")
            path.write_text(planner.canonical(plan), encoding="utf-8")
            code, packet = invoke(modules, "repair.py",
                                  [staged, path, "--approve-sha256", fingerprint(plan),
                                   "--allow-run", "--require-isolation"], 100)
            if snapshot(staged, campaign["files"]) != baseline:
                raise ValueError("Staged baseline changed")
            passed = check_report(code, packet, plan, data, patch)
            attempts.append({"index": index, "evidence": packet})
            if passed:
                selected = index
                break
    if snapshot(source, campaign["files"]) != baseline:
        raise ValueError("Original approved source changed during experiment")
    body = {"schema": "mathos.atga-execution/1", "campaign_sha256": approved,
            "planning_digest": planning["digest"], "tru_commit": planner.TRU_COMMIT,
            "module_pins": PINS, "isolation_probe": probe, "attempts": attempts,
            "selected_index": selected,
            "status": "candidate-review-required" if selected is not None else "no-passing-candidate",
            "verified_gate_count": 0, "release_disposition": "HOLD",
            "execution_authorized": False, "source_mutation_authorized": False,
            "scope": "Experimental candidate validation; no independent acceptance or deployment"}
    return {"body": body, "digest": fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("campaign", type=Path)
    p.add_argument("--approve-sha256", required=True)
    p.add_argument("--allow-experimental-run", action="store_true")
    args = p.parse_args()
    try:
        packet = execute(args.checkout, args.source, read_json(args.campaign),
                         args.approve_sha256, allow_run=args.allow_experimental_run)
        print(json.dumps(packet, indent=2, sort_keys=True))
        return 0 if packet["body"]["selected_index"] is not None else 1
    except (OSError, ValueError, TypeError, KeyError, UnicodeError, subprocess.SubprocessError):
        p.exit(1, "Execution rejected; no patch published\n")


if __name__ == "__main__":
    raise SystemExit(main())
