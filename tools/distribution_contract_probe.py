"""Standard build-backend rehearsal; no production distribution is defined."""
import argparse
import ast
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OLD = "math" + "os"
ROOTS = ("remetheon", OLD, "remetheonx")
DIST = "remetheon-distribution-contract-probe"
VERSION = "0.0.0"
SCRIPTS = {
    "probe-remetheon-workspace": "remetheon.workspace:main",
    "probe-remetheon-benchmark": "remetheon.research.pnp_evidence_benchmark:main",
    "probe-legacy-benchmark": OLD + ".research.pnp_evidence_benchmark:main",
}
BUILD_TOOLS = {"setuptools": "80.9.0", "wheel": "0.45.1"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def command(args, cwd, timeout=180):
    env = dict(os.environ, PYTHONPATH="", PIP_NO_INDEX="1",
               PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_CONFIG_FILE=os.devnull)
    for key in ("PYTHONHOME", "PYTHONOPTIMIZE", "PYTHONPATH"):
        env.pop(key, None)
    p = subprocess.run([str(a) for a in args], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=timeout)
    require(p.returncode == 0, f"command failed: {args}\n{p.stdout[-2000:]}\n{p.stderr[-4000:]}")
    return p.stdout


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def tracked_payload():
    require(not git("status", "--porcelain", "--untracked-files=no"), "tracked tree not clean")
    names = git("ls-files", "-z", "--", *ROOTS).decode().split("\0")[:-1]
    data = {}
    for name in names:
        p = ROOT / name
        require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT),
                "unsafe tracked file")
        data[name] = p.read_bytes()
    require(len(data) == len(names) and all(any(x.startswith(r + "/") for x in data)
                                           for r in ROOTS), "payload scope")
    return data


def package_layout(data):
    packages = sorted(name[:-12].replace("/", ".") for name in data
                      if name.endswith("/__init__.py"))
    data_files = defaultdict(list)
    for name in sorted(data):
        path = PurePosixPath(name)
        parent = path.parent.as_posix().replace("/", ".")
        if path.suffix == ".py":
            require(parent in packages, "Python file outside explicit package: " + name)
            continue
        owners = [p for p in packages if name.startswith(p.replace(".", "/") + "/")]
        require(bool(owners), "data without package: " + name)
        owner = max(owners, key=len)
        data_files[owner].append(name[len(owner) + 1:])
    return packages, dict(data_files)


def configuration(data):
    packages, assets = package_layout(data)
    lines = ["[build-system]",
             "requires = " + json.dumps([n + "==" + v for n, v in BUILD_TOOLS.items()]),
             'build-backend = "setuptools.build_meta"', "",
             "[project]", "name = " + json.dumps(DIST), "version = " + json.dumps(VERSION),
             'description = "Non-release packaging contract rehearsal"',
             'requires-python = ">=3.11"', 'license = "Apache-2.0"',
             'license-files = ["LICENSE"]', "dependencies = []", "",
             "[project.scripts]"]
    lines.extend(json.dumps(k) + " = " + json.dumps(v) for k, v in SCRIPTS.items())
    lines += ["", "[tool.setuptools]", "packages = " + json.dumps(packages),
              "include-package-data = false", "", "[tool.setuptools.package-data]"]
    lines.extend(json.dumps(k) + " = " + json.dumps(v) for k, v in sorted(assets.items()))
    return "\n".join(lines) + "\n"


def import_inventory(data, checkout_roots):
    """Static absolute import sites only; not a dependency lock or runtime closure."""
    sites = defaultdict(set)
    for name, raw in sorted(data.items()):
        if not name.endswith(".py"):
            continue
        for node in ast.walk(ast.parse(raw, filename=name)):
            if isinstance(node, ast.Import):
                imports = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                imports = [node.module]
            else:
                continue
            for target in imports:
                top = target.split(".")[0]
                if top in ROOTS or top in sys.stdlib_module_names:
                    continue
                sites[top].add((name, node.lineno, target))
    return {top: {"classification": "other_checkout_root" if top in checkout_roots
                  else "unresolved_or_external", "sites": [
                      {"file": name, "line": line, "import": target}
                      for name, line, target in sorted(rows)]}
            for top, rows in sorted(sites.items())}


def wheel_payload(path, expected):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and z.testzip() is None, "wheel integrity")
        actual = {name: sha(z.read(name)) for name in names
                  if name.split("/")[0] in ROOTS and not name.endswith("/")}
        require(actual == expected, "wheel package payload differs")
        info = [n for n in names if n.endswith(".dist-info/METADATA")]
        require(len(info) == 1, "wheel metadata")
        prefix = info[0].rsplit("/", 1)[0]
        meta = z.read(info[0]).decode()
        require("Name: " + DIST + "\n" in meta and "Version: 0.0.0\n" in meta
                and "Requires-Dist:" not in meta, "probe metadata differs")
        require(z.read(prefix + "/licenses/LICENSE") == (ROOT / "LICENSE").read_bytes(),
                "wheel license differs")
        scripts = z.read(prefix + "/entry_points.txt").decode()
        require(all(k + " = " + v in scripts for k, v in SCRIPTS.items()), "entry points missing")
    return {"sha256": sha(path.read_bytes()), "payload_files": len(actual)}


def unpack_sdist(path, target, expected):
    with tarfile.open(path, "r:gz") as tar:
        members = tar.getmembers()
        roots = {PurePosixPath(m.name).parts[0] for m in members}
        require(len(roots) == 1, "sdist root")
        require(sum(m.size for m in members) <= 64_000_000, "sdist expanded cap")
        seen, files = set(), {}
        for m in members:
            p = PurePosixPath(m.name)
            require(not p.is_absolute() and ".." not in p.parts and "\\" not in m.name
                    and m.name not in seen and (m.isfile() or m.isdir()), "unsafe sdist member")
            seen.add(m.name)
            rel = "/".join(p.parts[1:])
            if m.isfile():
                require(bool(rel), "missing relative path")
                files[rel] = tar.extractfile(m).read()
        actual = {k: sha(v) for k, v in files.items() if k.split("/")[0] in ROOTS}
        require(actual == expected, "sdist package payload differs")
        require(files["LICENSE"] == (ROOT / "LICENSE").read_bytes(), "sdist license differs")
        for rel, raw in files.items():
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
    return {"sha256": sha(path.read_bytes()), "payload_files": len(actual)}


def backend(stage, out, kind):
    out.mkdir()
    method = "build_" + kind
    command([sys.executable, "-c",
             "from setuptools import build_meta as b; getattr(b," + repr(method) +
             ")(" + repr(str(out)) + ")"], stage)
    matches = list(out.glob("*.whl" if kind == "wheel" else "*.tar.gz"))
    require(len(matches) == 1, "backend output cardinality")
    return matches[0]


def normalized_help(raw, program):
    """Normalize argparse's program-specific usage wrapping, not the help body."""
    usage, separator, body = raw.partition("\n\n")
    words = usage.split()
    require(separator and body.strip() and words[:2] == ["usage:", program],
            "unexpected console-script help format")
    return ["usage:", "probe-benchmark", *words[2:]], body


def installed_smoke(wheel, work, expected, output):
    env = work / "venv"
    command([sys.executable, "-m", "venv", str(env)], work)
    python = env / "bin/python"
    command([python, "-I", "-m", "pip", "install", "--no-index", "--no-deps",
             "--no-compile", wheel], work)
    worker = r"""
import hashlib, importlib, importlib.metadata, json, sys, sysconfig
from pathlib import Path
import remetheon.workspace as workspace
from remetheon.research import pnp_external_satlib as satlib
site = Path(sysconfig.get_path("purelib")).resolve()
assert sys.flags.isolated and sys.prefix != sys.base_prefix
assert site.is_relative_to(Path(sys.prefix).resolve())
old = "math" + "os"
roots = ("remetheon", old, "remetheonx")
assert all(Path(importlib.import_module(n).__file__).resolve().is_relative_to(site) for n in roots)
assert importlib.import_module(old + ".research.pnp_evidence_benchmark") is importlib.import_module("remetheon.research.pnp_evidence_benchmark")
assert importlib.metadata.version("remetheon-distribution-contract-probe") == "0.0.0"
assert satlib.manifest() and workspace.ASSETS.joinpath("index.html").is_file()
result = workspace.solve_problem({"problem":"2x + 5 = 13"})
assert result["verification_status"] == "verified"
assert result["answer"] in ("x = 4", "4", 4)
files = {p.relative_to(site).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
         for r in roots for p in (site/r).rglob("*") if p.is_file() and "__pycache__" not in p.parts}
print(json.dumps(files, sort_keys=True))
"""
    actual = json.loads(command([python, "-I", "-c", worker], work))
    require(actual == expected, "installed payload differs")
    raw_help = {}
    for name in SCRIPTS:
        path = env / "bin" / name
        require(path.is_file() and os.access(path, os.X_OK), "missing console script")
        if name.endswith("-benchmark"):
            raw_help[name] = command([path, "--help"], work)
    (output / "console-help.json").write_text(json.dumps(raw_help, indent=2, sort_keys=True) + "\n")
    scripts = [normalized_help(raw, name) for name, raw in raw_help.items()]
    require(len(scripts) == 2 and scripts[0] == scripts[1],
            "console-script help mismatch after usage-only normalization")
    return {"payload_files": len(actual), "console_scripts_present": len(SCRIPTS),
            "benchmark_help_pairs": 1, "local_workspace_equation": "verified",
            "workspace_server_launched": False}


def run(output):
    import importlib.metadata
    for n, v in BUILD_TOOLS.items():
        require(importlib.metadata.version(n) == v, "build backend version differs: " + n)
    data = tracked_payload()
    expected = {name: sha(raw) for name, raw in sorted(data.items())}
    roots = {p.name for p in ROOT.iterdir() if p.is_dir()}
    inventory = import_inventory(data, roots)
    config = configuration(data)
    output = output.resolve()
    require(output.is_relative_to(ROOT / "artifacts"), "use artifacts output directory")
    output.mkdir(parents=True, exist_ok=False)
    # Preserve the exact static inventory and configuration even if a build fails.
    for name, obj in (("payload-sha256.json", expected),
                      ("absolute-import-inventory.json", inventory)):
        (output / name).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    (output / "probe-pyproject.toml").write_text(config)
    with tempfile.TemporaryDirectory(prefix="remetheon-distribution-probe-") as tmp:
        work = Path(tmp).resolve()
        require(not work.is_relative_to(ROOT), "stage in checkout")
        stage = work / "source"
        stage.mkdir()
        for name, raw in data.items():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        (stage / "pyproject.toml").write_text(config, encoding="utf-8")
        (stage / "LICENSE").write_bytes((ROOT / "LICENSE").read_bytes())
        (stage / "README.md").write_text("Non-release distribution contract probe.\n")
        direct = backend(stage, work / "wheel", "wheel")
        direct_report = wheel_payload(direct, expected)
        sdist = backend(stage, work / "sdist", "sdist")
        extracted = work / "extracted"
        extracted.mkdir()
        sdist_report = unpack_sdist(sdist, extracted, expected)
        rebuilt = backend(extracted, work / "rebuilt", "wheel")
        rebuild_report = wheel_payload(rebuilt, expected)
        install = installed_smoke(rebuilt, work, expected, output)
    require(not git("status", "--porcelain", "--untracked-files=no"), "tracked checkout changed")
    report = {"schema": "remetheon.distribution-contract-probe/1",
              "subject": git("rev-parse", "HEAD").decode().strip(),
              "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
              "probe_distribution": DIST, "version": VERSION,
              "build_tools": BUILD_TOOLS, "package_roots": ROOTS,
              "payload_files": len(data), "python_files": sum(k.endswith(".py") for k in data),
              "direct_wheel": direct_report, "sdist": sdist_report,
              "wheel_from_sdist": rebuild_report, "installation": install,
              "absolute_import_inventory_groups": len(inventory),
              "production_metadata_approved": False, "release_disposition": "HOLD"}
    (output / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (output / "SHA256SUMS").write_text("".join(sha(p.read_bytes()) + "  " + p.name + "\n"
                                            for p in sorted(output.iterdir())))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
