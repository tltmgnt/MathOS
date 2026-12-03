"""Collect dependency review evidence; never grant production approval."""
import argparse
import base64
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import urllib.request
import zipfile

from tools import optional_feature_rehearsal as profile
from tools import distribution_contract_probe as build

OSV = "https://api.osv.dev/v1/query"
MAX_RESPONSE = 16 * 1024 * 1024
# Previously observed build and bootstrap versions, not wheel-locked here.
TOOLCHAIN = [("pip", "24.0"), ("setuptools", "79.0.1"),
             ("setuptools", "80.9.0"), ("wheel", "0.45.1")]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def utc():
    return datetime.now(timezone.utc).isoformat()


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8")


def expected_wheels():
    wheels, memberships = {}, {}
    for name in sorted(profile.PINS):
        locked = profile.locked_wheels(name)
        profile.locked_requirements(locked)
        for filename, row in locked.items():
            require(filename not in wheels or wheels[filename] == row, "inconsistent wheel lock")
            wheels[filename] = row
            memberships.setdefault(filename, []).append(name)
    return wheels, memberships


def safe_member(name):
    p = PurePosixPath(name)
    return (bool(p.parts) and not p.is_absolute() and ".." not in p.parts
            and "\\" not in name and ":" not in name
            and p.as_posix() == name.rstrip("/"))


def inspect_wheel(path, pin, profiles):
    require(path.is_file() and not path.is_symlink() and
            path.stat().st_size == pin["bytes"], "wheel size differs")
    require(build.sha(path.read_bytes()) == pin["sha256"], "wheel digest differs")
    expected_name, expected_version = path.name.split("-")[:2]
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        require(len(names) == len(set(names)) and all(safe_member(n) for n in names),
                "duplicate or unsafe wheel member")
        require(sum(i.file_size for i in infos) <= 512 * 1024 * 1024, "wheel expansion limit")
        require(z.testzip() is None, "wheel CRC")
        metadata = [n for n in names if n.endswith(".dist-info/METADATA") and n.count("/") == 1]
        require(len(metadata) == 1, "wheel metadata cardinality")
        raw = z.read(metadata[0])
        require(len(raw) <= 2 * 1024 * 1024, "metadata limit")
        meta = BytesParser(policy=policy.default).parsebytes(raw)
        require(len(meta.get_all("Name", [])) == len(meta.get_all("Version", [])) == 1,
                "ambiguous package identity")
        name, version = normalize(str(meta["Name"])), str(meta["Version"])
        require(name == normalize(expected_name) and version == expected_version,
                "wheel metadata identity differs")
        prefix = metadata[0].rsplit("/", 1)[0]
        notices, native = [], []
        # Record all declared license-file fields and candidate notice paths.
        # A file name is not itself evidence of legal compatibility.
        declared = [str(v) for v in meta.get_all("License-File", [])]
        for item in infos:
            n = item.filename
            if item.is_dir():
                continue
            base = PurePosixPath(n).name.lower()
            notice = (n.startswith(prefix + "/licenses/") or
                      bool(re.match(r"^(licen[cs]e|copying|notice|copyright|third[-_ ]party)", base)))
            binary = bool(re.search(r"\.(?:so(?:\.[0-9]+)*|pyd|dll|dylib|a)$", base))
            if notice or binary:
                with z.open(item) as f:
                    data = f.read(16 * 1024 * 1024 + 1) if notice else None
                    if notice:
                        require(len(data) <= 16 * 1024 * 1024, "notice file size limit")
                        notices.append({"path": n, "bytes": len(data),
                                        "sha256": build.sha(data),
                                        "base64": base64.b64encode(data).decode("ascii")})
                    if binary:
                        f.seek(0)
                        h = hashlib.sha256()
                        for chunk in iter(lambda: f.read(1024 * 1024), b""):
                            h.update(chunk)
                        native.append({"path": n, "bytes": item.file_size,
                                       "sha256": h.hexdigest()})
        missing = [n for n in declared if not any(
            r["path"] in (prefix + "/" + n, prefix + "/licenses/" + n)
            for r in notices)]
        return {"name": name, "version": version, "purl": f"pkg:pypi/{name}@{version}",
                "wheel": path.name, "wheel_sha256": pin["sha256"], "wheel_bytes": pin["bytes"],
                "profiles": profiles, "metadata_sha256": build.sha(raw),
                "requires_python": str(meta.get("Requires-Python", "")),
                "requires_dist": [str(v) for v in meta.get_all("Requires-Dist", [])],
                "license_expression": str(meta.get("License-Expression", "")),
                "legacy_license": str(meta.get("License", "")),
                "license_classifiers": [str(v) for v in meta.get_all("Classifier", [])
                                        if str(v).startswith("License ::")],
                "declared_license_files": declared, "missing_declared_notice_paths": missing,
                "notice_files": notices, "native_filename_candidates": native,
                "license_disposition": "manual_review_required"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("unexpected OSV redirect")


def request_osv(query):
    # Only public ecosystem/name/version and server pagination tokens leave CI.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(OSV, json.dumps(query).encode("utf-8"),
                                {"Content-Type": "application/json",
                                 "User-Agent": "remetheon-dependency-review/1"})
    with opener.open(req, timeout=20) as resp:
        require(resp.status == 200, "OSV HTTP response")
        raw = resp.read(MAX_RESPONSE + 1)
    require(len(raw) <= MAX_RESPONSE, "OSV response limit")
    return json.loads(raw)


def query_package(name, version, fetch=request_osv):
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) and
            re.fullmatch(r"[A-Za-z0-9_.+]+", version), "invalid query identity")
    query = {"package": {"ecosystem": "PyPI", "name": name}, "version": version}
    pages, ids, tokens = [], set(), set()
    for _ in range(10):
        page = fetch(dict(query))
        require(isinstance(page, dict) and set(page) <= {"vulns", "next_page_token"},
                "unexpected advisory response")
        vulns = page.get("vulns", [])
        require(isinstance(vulns, list), "invalid vulnerability list")
        for v in vulns:
            require(isinstance(v, dict) and isinstance(v.get("id"), str)
                    and bool(v["id"]), "missing advisory identifier")
            ids.add(v["id"])
        pages.append(page)
        token = page.get("next_page_token")
        if token is None or token == "":
            return {"name": name, "version": version, "queried_at_utc": utc(),
                    "status": "complete", "advisory_ids": sorted(ids), "pages": pages}
        require(isinstance(token, str) and len(token) <= 4096 and token not in tokens,
                "invalid pagination")
        tokens.add(token)
        query["page_token"] = token
    raise ValueError("advisory pagination cap")


def stage(folder):
    folder.mkdir(parents=True, exist_ok=False)
    wheels, _ = expected_wheels()
    _, req = profile.locked_requirements(wheels)
    requirements = folder.parent / "review-requirements.txt"
    requirements.write_text(req, encoding="ascii")
    # Download each exact wheel without installation or dependency code execution.
    subprocess.run([sys.executable, "-m", "pip", "--isolated", "download", "--no-deps",
                    "--only-binary=:all:", "--require-hashes", "--dest", str(folder),
                    "-r", str(requirements)], check=True, timeout=600)
    require(profile.wheelhouse_manifest(folder) == wheels, "downloaded wheel set differs")


def run(folder, output):
    output = output.resolve()
    require(output.is_relative_to(build.ROOT / "artifacts"), "output path")
    output.mkdir(parents=True, exist_ok=False)
    wheels, memberships = expected_wheels()
    require(profile.wheelhouse_manifest(folder) == wheels, "wheelhouse differs")
    components = [inspect_wheel(folder / n, pin, memberships[n])
                  for n, pin in sorted(wheels.items())]
    pairs = {(r["name"], r["version"]) for r in components}
    require(len(pairs) == len(components), "duplicate component identity")
    write(output / "wheel-components.json", {
        "schema": "remetheon.dependency-components/1", "components": components})
    queries = sorted(pairs | set(TOOLCHAIN))
    started = utc()
    results = []
    for name, version in queries:
        try:
            result = query_package(name, version)
        except Exception as exc:
            # No transport error is treated as a clean advisory result.
            result = {"name": name, "version": version, "status": "incomplete",
                      "error_type": type(exc).__name__}
        result["scope"] = "feature_wheel" if (name, version) in pairs else "toolchain_version_only"
        results.append(result)
        write(output / "osv-results.json", {"endpoint": OSV, "started_at_utc": started,
                                            "results": results})
    complete = all(r["status"] == "complete" for r in results)
    summary = {"schema": "remetheon.dependency-review-evidence/1",
               "subject": build.git("rev-parse", "HEAD").decode().strip(),
               "tree": build.git("rev-parse", "HEAD^{tree}").decode().strip(),
               "lock_sha256": build.sha(profile.LOCK.read_bytes()), "finished_at_utc": utc(),
               "feature_wheels": len(components), "query_count": len(queries),
               "complete_queries": sum(r["status"] == "complete" for r in results),
               "packages_with_advisories": sum(bool(r.get("advisory_ids")) for r in results),
               "advisory_ids": sorted({i for r in results for i in r.get("advisory_ids", [])}),
               "license_review_required": len(components),
               "native_filename_candidates": sum(len(c["native_filename_candidates"]) for c in components),
               "missing_declared_notice_paths": sum(len(c["missing_declared_notice_paths"]) for c in components),
               "collection_complete": complete, "security_approved": False,
               "license_approved": False, "release_disposition": "HOLD"}
    write(output / "summary.json", summary)
    (output / "SHA256SUMS").write_text("".join(
        build.sha(p.read_bytes()) + "  " + p.name + "\n" for p in sorted(output.iterdir())),
        encoding="ascii")
    print(json.dumps(summary, sort_keys=True))
    require(complete, "advisory collection incomplete")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheelhouse", type=Path, required=True)
    p.add_argument("--output", type=Path)
    p.add_argument("--stage", action="store_true")
    a = p.parse_args()
    if a.stage:
        stage(a.wheelhouse.resolve())
    else:
        require(a.output is not None, "output required")
        run(a.wheelhouse.resolve(), a.output)
