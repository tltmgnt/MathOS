"""Offline installation rehearsal, not a supported release distribution.

Build a temporary pure-Python wheel from tracked package bytes, install it in
a fresh virtual environment, and test from outside the checkout with -I.
Never publish the wheel or infer a production distribution contract from it.
"""
import argparse
import base64
import csv
import hashlib
import importlib
import importlib.metadata
import importlib.resources
import io
import json
import os
from pathlib import Path, PurePosixPath
import pickle
import subprocess
import sys
import tempfile
import zipfile

OLD = "math" + "os"
NEW = "remetheon"
ROOT = Path(__file__).resolve().parents[1]
DIST = "remetheon-compatibility-probe"
INFO = "remetheon_compatibility_probe-0.0.0.dist-info"
WHEEL = "remetheon_compatibility_probe-0.0.0-py3-none-any.whl"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def record_hash(data):
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")


def build_wheel(dest, payload):
    require(bool(payload), "empty wheel payload")
    files = dict(payload)
    for name, data in files.items():
        p = PurePosixPath(name)
        require(p.parts and p.parts[0] in (OLD, NEW) and len(p.parts) > 1
                and p.as_posix() == name and not p.is_absolute()
                and ".." not in p.parts and "\\" not in name
                and isinstance(data, bytes), "invalid payload member: " + name)
    files[INFO + "/METADATA"] = (
        "Metadata-Version: 2.1\nName: " + DIST + "\nVersion: 0.0.0\n"
        "Summary: Local non-release namespace installation rehearsal\n\n").encode("ascii")
    files[INFO + "/WHEEL"] = b"Wheel-Version: 1.0\nGenerator: remetheon-local-probe\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    record = INFO + "/RECORD"
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    for name, data in sorted(files.items()):
        writer.writerow((name, record_hash(data), len(data)))
    writer.writerow((record, "", ""))
    files[record] = stream.getvalue().encode("utf-8")
    with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED)
    return sha(dest.read_bytes())


def child(python, cwd, args, *, timeout=120):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0",
               PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
               PIP_CONFIG_FILE=os.devnull)
    for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(key, None)
    p = subprocess.run([str(python), "-I", *args], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=timeout)
    require(p.returncode == 0, f"child failed ({p.returncode}): {args}\n{p.stderr[-4000:]}")
    return p.stdout, p.stderr


def check_environment(site, checkout):
    require(sys.flags.isolated == 1 and sys.prefix != sys.base_prefix, "not isolated venv")
    require(not Path.cwd().resolve().is_relative_to(checkout), "working directory in checkout")
    require(all(not Path(p).resolve().is_relative_to(checkout) for p in sys.path if p),
            "checkout leaked onto import path")
    require(site.is_relative_to(Path(sys.prefix).resolve()), "site outside virtual environment")
    dist = importlib.metadata.distribution(DIST)
    require(dist.version == "0.0.0" and Path(dist.locate_file("")).resolve() == site,
            "probe distribution mismatch")


def identity(name, first, site):
    # Deliberate audit import site; not an operational legacy dependency.
    prefixes = (OLD, NEW) if first == "legacy" else (NEW, OLD)
    modules = [importlib.import_module(prefix + ".research." + name) for prefix in prefixes]
    canonical = NEW + ".research." + name
    legacy = OLD + ".research." + name
    module = modules[0]
    require(module is modules[1] is sys.modules[canonical] is sys.modules[legacy],
            "alias identity mismatch")
    require(module.__name__ == canonical and module.__spec__.name == canonical
            and module.__package__ == NEW + ".research", "canonical metadata mismatch")
    require(Path(module.__file__).resolve() == site / NEW / "research" / (name + ".py"),
            "module did not load from installed wheel")
    for prefix in prefixes:
        require(getattr(sys.modules[prefix + ".research"], name) is module,
                "parent binding mismatch")
    serialization = 0
    if name == "pnp_structural_kernel":
        for attr in ("Budget", "Exhausted"):
            cls = getattr(module, attr)
            require(pickle.loads(pickle.dumps(cls, protocol=0)) is cls, "canonical pickle")
            # Fixed locally constructed GLOBAL reference, never external pickle bytes.
            record = ("c" + legacy + "\n" + attr + "\n.").encode("ascii")
            require(pickle.loads(record) is cls, "legacy qualified pickle")
            serialization += 2
        budget = module.Budget(seconds=10, max_steps=100, max_cells=50)
        budget.tick(7)
        restored = pickle.loads(pickle.dumps(budget))
        require(type(restored) is module.Budget and vars(restored) == vars(budget),
                "budget state mismatch")
        serialization += 1
    return {"module": name, "first": first, "origin": str(Path(module.__file__).relative_to(site)),
            "identity": True, "serialization_checks": serialization}


def installed_files(site, manifest):
    expected = json.loads(manifest.read_text(encoding="utf-8"))
    dist = importlib.metadata.distribution(DIST)
    recorded = {str(p) for p in dist.files or ()}
    resources = 0
    for path, digest in expected.items():
        actual = site / path
        require(path in recorded and actual.is_file() and sha(actual.read_bytes()) == digest,
                "installed bytes mismatch: " + path)
        if path.startswith(OLD + "/research/") and path.endswith(".json"):
            data = importlib.resources.files(OLD + ".research").joinpath(Path(path).name).read_bytes()
            require(sha(data) == digest, "resource loader mismatch: " + path)
            resources += 1
    found = {p.relative_to(site).as_posix() for root in (NEW, OLD)
             for p in (site / root).rglob("*") if p.is_file()
             and "__pycache__" not in p.parts}
    require(found == set(expected), "unexpected or missing installed payload files")
    return {"payload_files": len(expected), "legacy_json_resources": resources,
            "all_payload_hashes_match": True}


def run_probe(output):
    from tools import brand_migration as bm

    checkout = ROOT
    require(not bm.git(checkout, "status", "--porcelain", "--untracked-files=no"),
            "tracked checkout must be clean")
    subject = bm.git(checkout, "rev-parse", "HEAD").decode().strip()
    tree = bm.git(checkout, "rev-parse", "HEAD^{tree}").decode().strip()
    output = output.resolve()
    require(output.is_relative_to(checkout / "artifacts"), "use artifacts subdirectory")
    output.mkdir(parents=True, exist_ok=False)
    tracked = bm.git(checkout, "ls-files", "-z", "--", NEW, OLD).decode().split("\0")[:-1]
    payload = {}
    for name in tracked:
        path = checkout / name
        require(path.is_file() and not path.is_symlink()
                and path.resolve().is_relative_to(checkout), "invalid tracked member")
        payload[name] = path.read_bytes()
    require(len(payload) == len(tracked), "duplicate tracked paths")
    bridges = sorted(bm.RESEARCH_BRIDGES)
    cli = []
    for name in bridges:
        path = OLD + "/research/" + name + ".py"
        require(bm.research_bridge(path, payload[path]), "unexpected bridge body")
        if b"_implementation.main()" in payload[path]:
            cli.append(name)
    require(len(bridges) == 70 and len(cli) == 33, "bridge cardinality changed")
    hashes = {path: sha(data) for path, data in sorted(payload.items())}
    identity_rows, help_rows = [], []
    with tempfile.TemporaryDirectory(prefix="remetheon-install-probe-") as tmp:
        work = Path(tmp).resolve()
        require(not work.is_relative_to(checkout), "temporary location in checkout")
        wheel = work / WHEEL
        wheel_digest = build_wheel(wheel, payload)
        manifest = work / "payload.json"
        manifest.write_text(json.dumps(hashes, sort_keys=True), encoding="utf-8")
        worker = work / "probe.py"
        worker.write_bytes(Path(__file__).read_bytes())
        child(sys.executable, work, ["-m", "venv", str(work / "venv")])
        python = work / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        child(python, work, ["-m", "pip", "install", "--no-index", "--no-deps",
                             "--no-compile", str(wheel)])
        site = Path(json.loads(child(python, work, ["-c",
            "import json,sysconfig;print(json.dumps(sysconfig.get_path('purelib')))"])[0])).resolve()
        options = [str(worker), "--site", str(site), "--checkout", str(checkout)]
        file_result = json.loads(child(python, work, [*options, "--manifest", str(manifest)])[0])
        for name in bridges:
            for first in ("canonical", "legacy"):
                row = json.loads(child(python, work, [*options, "--worker", name,
                                                      "--first", first], timeout=30)[0])
                require(row["module"] == name and row["first"] == first
                        and row["identity"] is True, "identity worker result mismatch")
                identity_rows.append(row)
        for name in cli:
            outputs = []
            for prefix in (NEW, OLD):
                module = prefix + ".research." + name
                out, err = child(python, work, ["-m", module, "--help"], timeout=30)
                outputs.append((out.replace(module, name), err.replace(module, name)))
            require(outputs[0] == outputs[1] and outputs[0][0].strip(),
                    "installed help mismatch: " + name)
            help_rows.append({"module": name, "equal": True,
                              "stdout_sha256": sha(outputs[0][0].encode()),
                              "stderr_sha256": sha(outputs[0][1].encode())})
        # Recheck payload after all imports and CLI invocations.
        require(file_result == json.loads(child(python, work, [*options, "--manifest",
                    str(manifest)])[0]), "installed payload changed")
    require(not bm.git(checkout, "status", "--porcelain", "--untracked-files=no"),
            "tracked checkout changed")
    summary = {"schema": "remetheon.installed-namespace-probe/1", "subject": subject,
               "tree": tree, "distribution": DIST, "version": "0.0.0",
               "wheel_sha256": wheel_digest, "scope": "temporary offline two-package wheel",
               "payload": file_result, "identity_checks": len(identity_rows),
               "cli_help_pairs": len(help_rows),
               "serialization_checks": sum(r["serialization_checks"] for r in identity_rows),
               "alias_retirement_authorized": False, "release_disposition": "HOLD",
               "limitations": ["No approved distribution metadata or dependency lock.",
                   "No package-index publication, production wheel, or console-script entrypoints.",
                   "No full application, optional-dependency, external consumer or solver certification."]}
    for name, obj in (("summary.json", summary), ("payload-sha256.json", hashes),
                      ("identity.json", identity_rows), ("cli-help.json", help_rows)):
        (output / name).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output / "SHA256SUMS").write_text("".join(
        sha(p.read_bytes()) + "  " + p.name + "\n" for p in sorted(output.iterdir())),
        encoding="ascii")
    print(json.dumps(summary, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--worker")
    group.add_argument("--manifest", type=Path)
    parser.add_argument("--first", choices=("canonical", "legacy"))
    parser.add_argument("--site", type=Path)
    parser.add_argument("--checkout", type=Path)
    args = parser.parse_args()
    if args.output:
        run_probe(args.output)
        return
    require(args.site is not None and args.checkout is not None, "worker environment required")
    check_environment(args.site, args.checkout)
    if args.manifest:
        result = installed_files(args.site, args.manifest)
    else:
        require(args.first is not None, "worker import order required")
        result = identity(args.worker, args.first, args.site)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
