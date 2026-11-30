"""Private local SQLite backup and new-file recovery; no deployment or upload.

The operator must stop writers for a cross-database consistent recovery point.
Each backup uses SQLite's online backup API, including committed WAL contents.
Bundles contain secrets and unpublished data: use a trusted private filesystem.
Hashes detect accidental corruption, not a maliciously replaced bundle.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import time

VERSION = "mathos-local-recovery/v1"
KINDS = {
    "review": {"users","sessions","invitations","claims","reviews","decisions","events"},
    "research": {"theorem_record","theorem_dependency","theorem_quarantine","theorem_feature"},
}
MAX_MANIFEST = 16384
BACKUP_SECONDS = 120


def _now():
    return datetime.now(timezone.utc).isoformat()


def _ro(path):
    return sqlite3.connect(Path(path).resolve(strict=True).as_uri()+"?mode=ro",
                           uri=True, timeout=2)


def _digest(path):
    h=hashlib.sha256()
    size=0
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
            size+=len(chunk)
    return h.hexdigest(),size


def _check(db,kind):
    if kind not in KINDS:
        raise ValueError("unknown database kind")
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not KINDS[kind] <= tables:
        raise ValueError("database does not match required kind")
    if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
        raise ValueError("SQLite integrity check failed")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("SQLite foreign key check failed")
    if kind=="review":
        for table,columns in (("sessions",{"token_hash","user_id"}),
                              ("invitations",{"token_hash","used_at"})):
            actual={r[1] for r in db.execute("PRAGMA table_info("+table+")")}
            if not columns <= actual:
                raise ValueError("unsupported review authentication schema")


def _exclusive_file(path):
    # No overwrite or following an existing destination symlink.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    return os.fdopen(fd,"wb")


def _private_directory(path):
    if os.name!="posix":
        raise ValueError("private local recovery requires POSIX permissions")
    p=Path(path)
    p.mkdir(mode=0o700,parents=False,exist_ok=False)
    return p


def _clean(path):
    # Only invoked for files created by this invocation in a trusted directory.
    for suffix in ("","-journal","-wal","-shm"):
        Path(str(path)+suffix).unlink(missing_ok=True)


def backup(source,bundle,kind):
    if kind not in KINDS:
        raise ValueError("unknown database kind")
    source=Path(source).resolve(strict=True)
    bundle=_private_directory(bundle)
    dest=bundle/"database.sqlite"
    manifest=bundle/"manifest.json"
    try:
        with _exclusive_file(dest):
            pass
        deadline=time.monotonic()+BACKUP_SECONDS
        def progress(status,remaining,total):
            if time.monotonic()>deadline:
                raise TimeoutError("SQLite backup deadline exhausted")
        with closing(_ro(source)) as src, closing(sqlite3.connect(dest,timeout=2)) as out:
            src.backup(out,pages=256,progress=progress,sleep=0.05)
            # Standalone backup, not dependent on external WAL/SHM files.
            if out.execute("PRAGMA journal_mode=DELETE").fetchone()[0]!="delete":
                raise ValueError("could not finalize standalone backup")
            _check(out,kind)
        digest,size=_digest(dest)
        body={"version":VERSION,"kind":kind,"created_at":_now(),
              "database":"database.sqlite","sha256":digest,"bytes":size,
              "sqlite_version":sqlite3.sqlite_version,
              "integrity_checked":True,"foreign_keys_checked":True,
              "scope":"single database snapshot; no mathematical replay or independent attestation"}
        with _exclusive_file(manifest) as f:
            f.write((json.dumps(body,sort_keys=True,indent=2)+"\n").encode("utf-8"))
        return body
    except BaseException:
        _clean(dest)
        manifest.unlink(missing_ok=True)
        bundle.rmdir()
        raise


def _manifest(bundle):
    with (Path(bundle)/"manifest.json").open("rb") as f:
        raw=f.read(MAX_MANIFEST+1)
    if len(raw)>MAX_MANIFEST:
        raise ValueError("manifest exceeds budget")
    body=json.loads(raw)
    if (type(body) is not dict or set(body)!={"version","kind","created_at","database",
            "sha256","bytes","sqlite_version","integrity_checked","foreign_keys_checked","scope"}
            or body["version"]!=VERSION or body["kind"] not in KINDS
            or body["database"]!="database.sqlite"
            or type(body["sha256"]) is not str
            or not re.fullmatch(r"[0-9a-f]{64}",body["sha256"])
            or type(body["bytes"]) is not int or body["bytes"]<=0
            or body["integrity_checked"] is not True or body["foreign_keys_checked"] is not True):
        raise ValueError("invalid recovery manifest")
    return body


def restore(bundle,destination,kind):
    if os.name!="posix":
        raise ValueError("private local recovery requires POSIX permissions")
    bundle=Path(bundle).resolve(strict=True)
    body=_manifest(bundle)
    if body["kind"]!=kind:
        raise ValueError("backup kind mismatch")
    source=bundle/"database.sqlite"
    target=Path(destination)
    # Reject existing sidecars too: never attach a stale WAL to restored data.
    for suffix in ("-wal","-shm","-journal"):
        if os.path.lexists(str(target)+suffix):
            raise FileExistsError("destination sidecar exists")
    created=False
    try:
        with _exclusive_file(target) as out:
            created=True
            h=hashlib.sha256()
            size=0
            with source.open("rb") as src:
                for chunk in iter(lambda:src.read(1024*1024),b""):
                    size+=len(chunk)
                    if size>body["bytes"]:
                        raise ValueError("backup size mismatch")
                    h.update(chunk)
                    out.write(chunk)
            if size!=body["bytes"] or h.hexdigest()!=body["sha256"]:
                raise ValueError("backup digest or size mismatch")
        with closing(_ro(target)) as check:
            _check(check,kind)
        revoked_sessions=revoked_invitations=0
        if kind=="review":
            # Do not resurrect sessions or unused invitations from an older DB.
            # Preserve invitation history and all user/review/learner rows.
            with closing(sqlite3.connect(target,timeout=2)) as db:
                db.execute("PRAGMA foreign_keys=ON")
                with db:
                    revoked_sessions=db.execute("DELETE FROM sessions").rowcount
                    revoked_invitations=db.execute(
                        "UPDATE invitations SET used_at=? WHERE used_at IS NULL",
                        (int(time.time()),)).rowcount
                _check(db,kind)
        digest,size=_digest(target)
        return {"version":VERSION,"kind":kind,"source_sha256":body["sha256"],
                "restored_sha256":digest,"restored_bytes":size,
                "restored_at":_now(),"integrity_checked":True,
                "foreign_keys_checked":True,"sessions_revoked":revoked_sessions,
                "unused_invitations_revoked":revoked_invitations,
                "fresh_kernel_replay":False,"independent_review":False,
                "resume_authorized":False,
                "worker_key_rotation_required":kind=="research",
                "post_snapshot_revocation_reconciliation_required":True,
                "scope":"new local file; not a production recovery attestation"}
    except BaseException:
        if created:
            _clean(target)
        raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    b=sub.add_parser("backup")
    b.add_argument("--source",required=True)
    b.add_argument("--bundle",required=True)
    b.add_argument("--kind",choices=tuple(KINDS),required=True)
    b.add_argument("--approve-local-backup",action="store_true")
    r=sub.add_parser("restore")
    r.add_argument("--bundle",required=True)
    r.add_argument("--destination",required=True)
    r.add_argument("--kind",choices=tuple(KINDS),required=True)
    r.add_argument("--approve-local-restore",action="store_true")
    a=parser.parse_args(argv)
    if not (a.approve_local_backup if a.command=="backup" else a.approve_local_restore):
        parser.error("explicit local operator approval required")
    try:
        result=(backup(a.source,a.bundle,a.kind) if a.command=="backup"
                else restore(a.bundle,a.destination,a.kind))
    except (OSError,sqlite3.Error,ValueError,TypeError,RecursionError):
        parser.error("recovery operation failed; verify private paths, database kind and integrity")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
