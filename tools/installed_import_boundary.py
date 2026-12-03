"""Diagnostic import/resource boundaries for the non-release distribution probe."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from tools import distribution_contract_probe as build

ROOT = build.ROOT
OLD = build.OLD
LEDGER = ROOT / "evidence/distribution/absolute-import-review.json"
IMPORT_REVIEW = ROOT / "evidence/distribution/installed-import-review.json"
REQUIRED = {
    "remetheon", OLD, "remetheonx", "remetheon.math_engine",
    "remetheon.agents", "remetheon.core", "remetheon.workspace",
    "remetheon.workspace_tutor", "remetheon.workspace_verify",
    "remetheon.workspace_practice", "remetheon.workspace_evidence",
    "remetheon.workspace_ocr", "remetheon.ai_engine",
    "remetheon.research.pnp_evidence_benchmark",
    OLD + ".research.pnp_evidence_benchmark",
    "remetheon.research.pnp_external_satlib",
}
MANIFEST_LOADERS = (
    "pnp_external_satlib", "pnp_bucket_cdcl_external", "pnp_color_domain_external",
    "pnp_coloring_external", "pnp_domain_first_external", "pnp_focused_sat_external",
    "pnp_indexed_rup_external",
)
MARKER = "REMETHEON_BOUNDARY_RESULT="


def require(ok, message):
    if not ok:
        raise ValueError(message)


def modules(data):
    result = {}
    for path in sorted(data):
        if not path.endswith(".py"):
            continue
        name = path.removesuffix(".py").replace("/", ".")
        if name.endswith(".__init__"):
            name = name.removesuffix(".__init__")
        require(all(part.isidentifier() for part in name.split(".")), "invalid module: " + path)
        require(name not in result, "duplicate module: " + name)
        result[name] = path
    return result


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")


# Only reviewed repository code is executed. Audit hooks are an observation /
# accidental-side-effect guard, not a hostile-code security sandbox.
WORKER = r"""
import hashlib
import importlib
import importlib.util
import importlib.resources
import json
import os
from pathlib import Path
import resource
import sys
import sysconfig

marker = "REMETHEON_BOUNDARY_RESULT="
checkout = Path(sys.argv[1]).resolve()
target = sys.argv[2]
site = Path(sysconfig.get_path("purelib")).resolve()
if not sys.flags.isolated or not sys.dont_write_bytecode or sys.prefix == sys.base_prefix:
    raise RuntimeError("worker not isolated")
if not site.is_relative_to(Path(sys.prefix).resolve()):
    raise RuntimeError("invalid installed location")
if any(Path(p).resolve().is_relative_to(checkout) for p in sys.path if p):
    raise RuntimeError("checkout on import path")
if Path.cwd().resolve().is_relative_to(checkout):
    raise RuntimeError("checkout working directory")
resource.setrlimit(resource.RLIMIT_CPU, (4, 5))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)
resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024,) * 2)
resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))

class BoundaryDenied(RuntimeError):
    pass

blocked = []
allowed_read = (site, Path(sys.base_prefix).resolve(), Path(sys.prefix).resolve(),
                Path.cwd().resolve())
mutations = {"os.mkdir", "os.rmdir", "os.remove", "os.rename", "os.link",
             "os.symlink", "os.chmod", "os.chown", "os.truncate", "os.utime",
             "os.chdir", "os.fchdir", "os.fork", "os.forkpty", "os.posix_spawn",
             "os.exec", "os.system", "os.kill", "os.killpg", "subprocess.Popen",
             "ctypes.dlopen", "ctypes.dlsym", "os.putenv", "os.unsetenv"}

def deny(event):
    blocked.append(event)
    raise BoundaryDenied(event)

def guard(event, args):
    if event in mutations or event.startswith("socket."):
        deny(event)
    if event == "open":
        path, mode, flags = args
        if isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT |
                                                os.O_TRUNC | os.O_APPEND):
            deny("open:write")
        if isinstance(path, (str, bytes, os.PathLike)):
            p = Path(os.fsdecode(path)).resolve()
            if p.is_relative_to(checkout):
                deny("open:checkout")
            if p != Path("/dev/null") and not any(p.is_relative_to(root) for root in allowed_read):
                deny("open:outside")
sys.addaudithook(guard)

try:
    old = "math" + "os"
    if target == "@resources":
        data = json.loads(sys.stdin.read())
        if any(importlib.util.find_spec(n) is not None for n in data["absent"]):
            raise RuntimeError("unexpected dependency in isolated environment")
        checked = {}
        for path, digest in data["assets"].items():
            root, member = path.split("/", 1)
            item = importlib.resources.files(root).joinpath(*member.split("/"))
            raw = item.read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise RuntimeError("asset digest mismatch: " + path)
            if path.endswith(".json"):
                json.loads(raw)
            checked[path] = digest
        manifests = {}
        for name in data["loaders"]:
            mod = importlib.import_module("remetheon.research." + name)
            obj = mod.manifest()
            if not isinstance(obj, dict) or not obj:
                raise RuntimeError("manifest shape: " + name)
            manifests[name] = hashlib.sha256(json.dumps(
                obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True
            ).encode("ascii")).hexdigest()
        from remetheon import workspace
        answer = workspace.solve_problem({"problem": "2x + 5 = 13"})
        if answer["verification_status"] != "verified" or answer["answer"] not in ("x = 4", "4", 4):
            raise RuntimeError("workspace equation")
        if not workspace.ASSETS.resolve().is_relative_to(site):
            raise RuntimeError("workspace resource origin")
        if blocked:
            raise BoundaryDenied("caught blocked operation")
        result = {"status": "passed", "assets": checked, "manifest_loaders": manifests,
                  "absent_dependencies": data["absent"], "workspace_equation": "verified"}
    else:
        mod = importlib.import_module(target)
        origin = Path(mod.__file__).resolve()
        if not origin.is_relative_to(site):
            raise RuntimeError("module outside installed package")
        if blocked:
            raise BoundaryDenied("caught blocked operation")
        result = {"status": "imported", "origin": origin.relative_to(site).as_posix(),
                  "resolved_name": mod.__name__}
except ModuleNotFoundError as exc:
    result = {"status": "missing_import", "missing": exc.name}
except BoundaryDenied:
    result = {"status": "blocked_operation"}
except BaseException as exc:
    result = {"status": "import_error", "exception": type(exc).__name__}
result["blocked_events"] = blocked
print(marker + json.dumps(result, sort_keys=True), flush=True)
"""


def worker(python, work, name, request=None):
    # Each worker receives only these environment variables, never runner tokens,
    # provider credentials, PYTHONPATH or the invoking user's HOME.
    env = {"PATH": str(python.parent) + ":/usr/bin:/bin", "HOME": str(work),
           "TMPDIR": str(work), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            p = subprocess.run([str(python), "-I", "-B", "-c", WORKER, str(ROOT), name],
                               cwd=work, env=env, input=json.dumps(request or {}),
                               text=True, stdout=out, stderr=err, timeout=8)
        except subprocess.TimeoutExpired:
            return {"status": "timeout"}
        out.seek(0)
        lines = out.read(1024 * 1024).decode("utf-8", errors="replace").splitlines()
        matches = [line[len(MARKER):] for line in lines if line.startswith(MARKER)]
        if p.returncode or len(matches) != 1:
            return {"status": "worker_failure", "returncode": p.returncode}
        try:
            row = json.loads(matches[0])
            require(isinstance(row, dict) and isinstance(row.get("status"), str), "worker result")
            return row
        except (ValueError, TypeError):
            return {"status": "invalid_worker_result"}


def disposition(row, groups):
    if row["status"] == "imported":
        return "importable"
    if row["status"] == "missing_import":
        name = (row.get("missing") or "").split(".")[0]
        if name in groups:
            category = groups[name]["classification"]
            return "missing_" + category
    return "unresolved_" + row["status"]


def report_digest(obj):
    return build.sha((json.dumps(obj, indent=2, sort_keys=True, allow_nan=False)
                      + "\n").encode("utf-8"))


def review_errors(rows, payload, review):
    """Exact reviewed Linux/Python 3.11 snapshot; any drift requires re-review."""
    require(review["schema"] == "remetheon.installed-import-review/1"
            and review["production_metadata_approved"] is False, "import review schema")
    errors = []
    actual_failures = [r for r in rows if r["status"] != "imported"]
    fields = ("module", "source", "status", "missing", "disposition")
    failures = review["known_failures"]
    expected = [{k: r[k] for k in fields} for r in failures]
    actual = [{k: r.get(k) for k in fields} for r in actual_failures]
    if actual != expected:
        errors.append("known failure set differs")
    for r in failures:
        if payload.get(r["source"]) != r["source_sha256"]:
            errors.append("reviewed failure source changed: " + r["source"])
    if len(rows) != review["module_count"] or len(rows)-len(actual_failures) != review["imported_count"]:
        errors.append("reviewed module counts differ")
    if any(r.get("blocked_events") != [] for r in rows):
        errors.append("blocked or unreported operations")
    if report_digest(rows) != review["module_results_sha256"]:
        errors.append("complete import report differs")
    if report_digest(payload) != review["payload_sha256"]:
        errors.append("complete payload ledger differs")
    return errors


def run(output):
    for name, version in build.BUILD_TOOLS.items():
        require(importlib.metadata.version(name) == version, "build backend pin")
    data = build.tracked_payload()
    names = modules(data)
    expected = {k: build.sha(v) for k, v in sorted(data.items())}
    ledger = json.loads(LEDGER.read_text())
    groups = ledger["groups"]
    inventory = build.import_inventory(data, {p.name for p in ROOT.iterdir() if p.is_dir()})
    require(set(groups) == set(inventory), "dependency review changed")
    for name, group in groups.items():
        require([{k: s[k] for k in ("file", "line", "import")} for s in group["sites"]]
                == inventory[name]["sites"], "dependency sites changed")
        for site in group["sites"]:
            import hashlib
            raw = data[site["file"]]
            require(hashlib.sha1(("blob %d\0" % len(raw)).encode("ascii") + raw).hexdigest()
                    == site["source_blob"], "dependency source changed")
    require(REQUIRED <= set(names), "required module absent")
    output = output.resolve()
    require(output.is_relative_to(ROOT / "artifacts"), "output path")
    output.mkdir(parents=True, exist_ok=False)
    assets = {k: v for k, v in expected.items() if not k.endswith(".py")}
    with tempfile.TemporaryDirectory(prefix="remetheon-import-boundary-") as tmp:
        work = Path(tmp).resolve()
        require(not work.is_relative_to(ROOT), "work inside checkout")
        stage = work / "source"
        stage.mkdir()
        for name, raw in data.items():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        (stage / "LICENSE").write_bytes((ROOT / "LICENSE").read_bytes())
        (stage / "README.md").write_text("Non-release boundary probe.\n")
        (stage / "pyproject.toml").write_text(build.configuration(data))
        wheel = build.backend(stage, work / "wheel", "wheel")
        wheel_report = build.wheel_payload(wheel, expected)
        env = work / "venv"
        build.command([sys.executable, "-m", "venv", str(env)], work)
        python = env / "bin/python"
        build.command([python, "-I", "-m", "pip", "install", "--no-index", "--no-deps",
                       "--no-compile", wheel], work)
        isolated = work / "isolated"
        isolated.mkdir()
        # No generated source files or checkout path are in the worker cwd.
        def check(name):
            row = worker(python, isolated, name)
            return {"module": name, "source": names[name], **row,
                    "disposition": disposition(row, groups)}
        with ThreadPoolExecutor(max_workers=4) as executor:
            rows = list(executor.map(check, sorted(names)))
        resource_result = worker(python, isolated, "@resources",
                                 {"assets": assets, "loaders": MANIFEST_LOADERS,
                                  "absent": sorted(groups)})
        site = env / "lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"
        actual = {p.relative_to(site).as_posix(): build.sha(p.read_bytes())
                  for root in build.ROOTS for p in (site / root).rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts}
        require(actual == expected, "installed payload changed")
    require(not build.git("status", "--porcelain", "--untracked-files=no"), "checkout changed")
    by_name = {r["module"]: r for r in rows}
    required_failures = sorted(name for name in REQUIRED if by_name[name]["status"] != "imported")
    # Diagnostic outcomes outside this narrow feature set do not certify or reject
    # a production package. Report all of them without suppressing the failures.
    passed = (not required_failures and resource_result["status"] == "passed"
              and resource_result.get("assets") == assets)
    review = json.loads(IMPORT_REVIEW.read_text())
    errors = review_errors(rows, expected, review)
    report = {"schema": "remetheon.installed-import-boundary/1",
              "subject": build.git("rev-parse", "HEAD").decode().strip(),
              "tree": build.git("rev-parse", "HEAD^{tree}").decode().strip(),
              "wheel": wheel_report, "module_count": len(names),
              "dispositions": dict(Counter(r["disposition"] for r in rows)),
              "required_modules": sorted(REQUIRED), "required_failures": required_failures,
              "resource_checks": resource_result, "installed_payload_files": len(actual),
              "narrow_profile_passed": passed, "reviewed_import_snapshot_passed": not errors,
              "import_review_errors": errors, "production_metadata_approved": False,
              "scope": "fresh-process imports and finite resources; diagnostic only",
              "release_disposition": "HOLD"}
    write(output / "module-results.json", rows)
    write(output / "summary.json", report)
    write(output / "payload-sha256.json", expected)
    (output / "SHA256SUMS").write_text("".join(
        build.sha(p.read_bytes()) + "  " + p.name + "\n" for p in sorted(output.iterdir())))
    print(json.dumps(report, sort_keys=True))
    require(passed, "narrow installed feature profile failed; inspect diagnostic artifact")
    require(not errors, "reviewed import snapshot differs; inspect diagnostic artifact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
