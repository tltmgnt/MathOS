"""Verify retained original Actions ZIP bytes; recover only the pinned baseline."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

BASELINE = 15746154354
BASELINE_SHA = "85603ca3f5cec2e4c0c3d40ba048166216650ab3d4141a53644b7635f867c11b"
BASELINE_MANIFEST = "4588767b5d4470770bcbd952050d90bbda976f8c18eda19b12a2a3282ab671d9"
BASELINE_FILES = {"source.json", "scheduler.json", "failures.json", "report.json",
                  "audit.json", "FROZEN_ENGINE_SHA", "HARNESS_SHA"}
MAX_EXPANDED = 256_000_000
HEX = re.compile(r"[0-9a-f]{64}\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe(name):
    p = PurePosixPath(name)
    return (bool(p.parts) and not p.is_absolute() and p.as_posix() == name
            and ".." not in p.parts and "\\" not in name and ":" not in name)


def verify(path, entry):
    require(path.is_file() and path.stat().st_size == entry["size_bytes"], "ZIP size mismatch")
    require(sha(path.read_bytes()) == entry["archive_sha256"], "ZIP digest mismatch")
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        require(len(names) == len(set(names)) == entry["member_count"], "member count/duplicate")
        require(all(safe(i.filename) and not i.is_dir() and
                    ((i.external_attr >> 16) & 0o170000) in (0, 0o100000)
                    for i in infos), "unsafe ZIP member")
        require(sum(i.file_size for i in infos) <= MAX_EXPANDED, "expanded size limit")
        require(z.testzip() is None, "ZIP CRC mismatch")
        manifest_digest = entry["inner_manifest_sha256"]
        checked = 0
        if manifest_digest is not None:
            manifest = z.read("SHA256SUMS")
            require(sha(manifest) == manifest_digest, "inner manifest digest mismatch")
            seen = set()
            for line in manifest.decode("ascii").splitlines():
                digest, name = line.split("  ", 1)
                require(HEX.fullmatch(digest) and name in names and name != "SHA256SUMS"
                        and name not in seen, "invalid manifest member")
                require(sha(z.read(name)) == digest, "inner digest mismatch: " + name)
                seen.add(name)
            require(seen == set(names) - {"SHA256SUMS"}, "incomplete inner manifest")
            checked = len(seen)
        else:
            require("SHA256SUMS" not in names, "unexpected inner manifest")
    return {"artifact_id": entry["artifact_id"], "archive_sha256": entry["archive_sha256"],
            "members": len(names), "inner_hashes_checked": checked}


def load_catalog(path):
    catalog = json.loads(path.read_text(encoding="utf-8"))
    require(catalog["schema"] == "remetheon.retained-evidence/1", "catalog schema")
    entries = catalog["artifacts"]
    require(len({e["artifact_id"] for e in entries}) == len(entries) > 0, "duplicate artifact IDs")
    require(len({e["archive_sha256"] for e in entries}) == len(entries), "duplicate archive digest")
    for e in entries:
        require(HEX.fullmatch(e["archive_sha256"]) and type(e["size_bytes"]) is int
                and 0 < e["size_bytes"] <= MAX_EXPANDED, "invalid catalog entry")
    return entries


def archive_path(store, entry):
    return store / (entry["archive_sha256"] + ".zip")


def restore(store, entries, dest):
    e = next(e for e in entries if e["artifact_id"] == BASELINE)
    require(e["archive_sha256"] == BASELINE_SHA and
            e["inner_manifest_sha256"] == BASELINE_MANIFEST, "baseline pin changed")
    path = archive_path(store, e)
    verify(path, e)
    with zipfile.ZipFile(path) as z:
        require(set(z.namelist()) == BASELINE_FILES | {"SHA256SUMS"}, "baseline members")
        data = {name: z.read(name) for name in z.namelist()}
    require(data["FROZEN_ENGINE_SHA"].strip() == b"837e2083970b9af0a873a399b9035aa474eda9fe"
            and data["HARNESS_SHA"].strip() == b"9ea17bc93a08988ff6349cb149a957007df62637",
            "baseline revisions")
    dest.mkdir(parents=True, exist_ok=False)
    for name, raw in data.items():
        (dest / name).write_bytes(raw)
    return {"restored_artifact": BASELINE, "files": len(data), "destination": str(dest)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--restore-baseline", type=Path)
    a = p.parse_args()
    entries = load_catalog(a.catalog)
    result = {"verified": [verify(archive_path(a.store, e), e) for e in entries]}
    if a.restore_baseline:
        result["restoration"] = restore(a.store, entries, a.restore_baseline)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
