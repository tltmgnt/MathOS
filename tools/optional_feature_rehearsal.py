"""Build and exercise one optional-feature profile, offline after dependency staging."""
import argparse
import importlib.metadata
import json
import os
import re
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from tools import distribution_contract_probe as build

ROOT = build.ROOT
LOCK = ROOT / "evidence/distribution/optional-wheel-lock.json"
PINS = {
    "baseline": (),
    "ai": ("openai==2.51.0",),
    "ocr": ("Pillow==12.0.0",),
    "sat": ("python-sat==1.8.dev24",),
    "linear": ("z3-solver==4.13.3.0",),
    "numerical": ("numpy==2.3.5", "scipy==1.17.0"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")


def wheelhouse_manifest(folder):
    require(folder.is_dir() and not folder.is_symlink(), "wheelhouse directory")
    result = {}
    for p in sorted(folder.iterdir()):
        require(p.is_file() and not p.is_symlink() and p.suffix == ".whl", "non-wheel input")
        result[p.name] = {"sha256": build.sha(p.read_bytes()), "bytes": p.stat().st_size}
    return result


def check_pins(profile, installed):
    names = {r["name"].lower().replace("_", "-"): r["version"] for r in installed}
    require(len(names) == len(installed), "duplicate installed distribution")
    for pin in PINS[profile]:
        name, version = pin.split("==")
        require(names.get(name.lower()) == version, "dependency pin differs: " + name)
    # Do not permit other profiles' top-level packages to bleed into this profile.
    other = {p.split("==")[0].lower() for k, pins in PINS.items() if k != profile for p in pins}
    require(not other.intersection(names), "unexpected other-profile dependency")


def locked_wheels(profile):
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    require(lock["schema"] == "remetheon.optional-rehearsal-wheel-lock/1"
            and lock["production_dependencies_approved"] is False
            and set(lock["profiles"]) == set(PINS), "wheel lock schema")
    require(sys.version_info[:2] == (3, 11) and sys.platform == "linux"
            and platform.machine() == "x86_64", "wheel lock platform")
    return lock["profiles"][profile]["wheelhouse"]


def locked_requirements(wheels):
    versions = {}
    lines = []
    for filename, row in sorted(wheels.items()):
        require(re.fullmatch(r"[A-Za-z0-9_.+-]+\.whl", filename) is not None,
                "invalid locked wheel filename")
        fields = filename.split("-")
        require(len(fields) >= 5 and re.fullmatch(r"[A-Za-z0-9_]+", fields[0])
                and re.fullmatch(r"[A-Za-z0-9_.+]+", fields[1]), "invalid wheel name/version")
        name, version = fields[0].lower().replace("_", "-"), fields[1]
        require(name not in versions and re.fullmatch(r"[0-9a-f]{64}", row["sha256"])
                and type(row["bytes"]) is int and row["bytes"] > 0, "invalid wheel pin")
        versions[name] = version
        lines.append(f'{name}=={version} --hash=sha256:{row["sha256"]}')
    return versions, "".join(line + "\n" for line in lines)


def check_locked_install(installed, expected):
    actual = {r["name"].lower().replace("_", "-"): r["version"] for r in installed}
    require(len(actual) == len(installed), "duplicate distributions")
    for name in ("pip", "setuptools", "remetheon-distribution-contract-probe"):
        require(name in actual, "missing bootstrap/probe distribution")
    require(actual.pop("remetheon-distribution-contract-probe") == "0.0.0", "probe version")
    # Bootstrap versions are recorded, not locked by this feature-wheel catalog.
    actual.pop("pip")
    actual.pop("setuptools")
    require(actual == expected, "installed feature distribution closure differs")


def run(profile, wheelhouse, output):
    for name, version in build.BUILD_TOOLS.items():
        require(importlib.metadata.version(name) == version, "build backend pin")
    files = build.tracked_payload()
    expected = {k: build.sha(v) for k, v in sorted(files.items())}
    wheels = wheelhouse_manifest(wheelhouse)
    require(bool(wheels) == bool(PINS[profile]), "wheelhouse/profile mismatch")
    require(wheels == locked_wheels(profile), "wheelhouse differs from observed lock")
    expected_versions, requirements = locked_requirements(wheels)
    output = output.resolve()
    require(output.is_relative_to(ROOT / "artifacts"), "output path")
    output.mkdir(parents=True, exist_ok=False)
    write(output / "wheelhouse.json", wheels)
    write(output / "payload-sha256.json", expected)
    status = "failed"
    try:
        with tempfile.TemporaryDirectory(prefix="remetheon-optional-feature-") as tmp:
            work = Path(tmp).resolve()
            require(not work.is_relative_to(ROOT), "work inside checkout")
            stage = work / "source"
            stage.mkdir()
            for name, raw in files.items():
                dest = stage / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
            (stage / "LICENSE").write_bytes((ROOT / "LICENSE").read_bytes())
            (stage / "README.md").write_text("Non-release optional-feature probe.\n")
            (stage / "pyproject.toml").write_text(build.configuration(files))
            wheel = build.backend(stage, work / "wheel", "wheel")
            wheel_report = build.wheel_payload(wheel, expected)
            env = work / "venv"
            build.command([sys.executable, "-m", "venv", env], work)
            python = env / "bin/python"
            build.command([python, "-I", "-m", "pip", "install", "--no-index", "--no-deps",
                           "--no-compile", wheel], work)
            if PINS[profile]:
                req = work / "requirements-locked.txt"
                req.write_text(requirements, encoding="ascii")
                build.command([python, "-I", "-m", "pip", "install", "--no-index",
                               "--find-links", wheelhouse, "--no-compile", "--require-hashes",
                               "-r", req], work, timeout=300)
            installed = json.loads(build.command([python, "-I", "-m", "pip", "list",
                                                  "--format=json"], work))
            check_pins(profile, installed)
            check_locked_install(installed, expected_versions)
            write(output / "installed-distributions.json", installed)
            pip_check = build.command([python, "-I", "-m", "pip", "check"], work)
            isolated = work / "isolated"
            isolated.mkdir()
            script = work / "worker.py"
            shutil.copyfile(ROOT / "tools/optional_feature_worker.py", script)
            clean_env = {"PATH": str(python.parent) + ":/usr/bin:/bin",
                         "HOME": str(isolated), "TMPDIR": str(isolated),
                         "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
                         "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1",
                         "MKL_NUM_THREADS": "1"}
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                proc = subprocess.run([python, "-I", "-B", script, "--profile", profile,
                                       "--checkout", ROOT], cwd=isolated, env=clean_env,
                                      stdout=stdout, stderr=stderr, timeout=60)
                stdout.seek(0)
                stderr.seek(0)
                raw = stdout.read(4*1024**2)
                diagnostic = stderr.read(256*1024).decode("utf-8", errors="replace")
            if proc.returncode:
                write(output / "worker-failure.json", {"returncode": proc.returncode,
                      "stderr": diagnostic, "stdout": raw.decode("utf-8", errors="replace")})
                raise ValueError("optional-feature worker failed; inspect diagnostics")
            result = json.loads(raw)
            require(result["profile"] == profile and result["status"] == "passed"
                    and result["blocked_events"] == [], "worker result")
            require(all(p in expected for p in result["installed_module_origins"].values()),
                    "untracked loaded module")
            write(output / "feature-result.json", result)
            site = env / "lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"
            actual = {p.relative_to(site).as_posix(): build.sha(p.read_bytes())
                      for root in build.ROOTS for p in (site/root).rglob("*")
                      if p.is_file() and "__pycache__" not in p.parts}
            require(actual == expected, "installed payload differs")
            require(wheels == wheelhouse_manifest(wheelhouse), "wheelhouse changed")
            require(not build.git("status", "--porcelain", "--untracked-files=no"), "checkout changed")
            status = "passed"
            write(output / "summary.json", {
                "schema": "remetheon.optional-feature-rehearsal/1",
                "subject": build.git("rev-parse", "HEAD").decode().strip(),
                "tree": build.git("rev-parse", "HEAD^{tree}").decode().strip(),
                "profile": profile, "status": status, "pins": PINS[profile],
                "wheel": wheel_report, "payload_files": len(actual),
                "wheelhouse_files": len(wheels), "wheel_lock_sha256": build.sha(LOCK.read_bytes()),
                "pip_check": pip_check.strip(),
                "worker_sha256": build.sha(script.read_bytes()),
                "production_dependencies_approved": False, "release_disposition": "HOLD"})
    finally:
        if status != "passed":
            write(output / "incomplete.json", {"profile": profile, "status": "failed",
                  "release_disposition": "HOLD"})
        (output / "SHA256SUMS").write_text("".join(
            build.sha(p.read_bytes()) + "  " + p.name + "\n" for p in sorted(output.iterdir())),
            encoding="ascii")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", choices=PINS, required=True)
    p.add_argument("--wheelhouse", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    run(a.profile, a.wheelhouse.resolve(), a.output)
