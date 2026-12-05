"""Opt-in local project research read access; not a multi-tenant service.

Operator-selected separate SQLite stores. Existing session identities and
explicit per-project memberships. No client-selected filesystem paths.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat

VERSION = "remetheon-projects/v1"
MAX_PROJECTS = 16
MAX_CONFIG_BYTES = 32768
PROJECT = re.compile(r"[a-z][a-z0-9-]{0,47}\Z")
GENERATION = re.compile(r"[0-9a-f]{32}\Z")
RECORD = re.compile(r"[0-9a-f]{64}\Z")


def private_store(value):
    if os.name != "posix":
        raise ValueError("private project stores require POSIX")
    if not isinstance(value,(str,Path)):
        raise ValueError("invalid store path")
    path=Path(value)
    if not path.is_absolute() or path.resolve(strict=True)!=path:
        raise ValueError("existing canonical absolute path required")
    parent=path.parent.stat()
    owner=os.geteuid()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid!=owner or parent.st_mode & 0o077:
        raise ValueError("private operator-owned store directory required")
    for candidate in (path,*(Path(str(path)+suffix) for suffix in
                  ("-wal","-shm","-journal") if os.path.lexists(str(path)+suffix))):
        info=candidate.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid!=owner
                or info.st_mode & 0o077 or info.st_nlink!=1):
            raise ValueError("private regular single-link store required")
    info=path.stat()
    return path,(info.st_dev,info.st_ino)


@dataclass(frozen=True)
class Project:
    id: str
    path: Path
    identity: tuple[int,int]
    binding: str

    def checked_path(self):
        path,identity=private_store(self.path)
        if identity!=self.identity:
            raise ValueError("configured project store replaced")
        return path


def _distinct(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:
            raise ValueError("duplicate configuration field")
        obj[key]=value
    return obj


def read_catalog(config,review_db):
    # Configuration is operator-controlled and may contain private paths.
    config_path,_=private_store(config)
    with config_path.open("rb") as stream:
        raw=stream.read(MAX_CONFIG_BYTES+1)
    if len(raw)>MAX_CONFIG_BYTES:
        raise ValueError("configuration exceeds limit")
    data=json.loads(raw,object_pairs_hook=_distinct)
    if (type(data) is not dict or set(data)!={"version","projects"}
            or data["version"]!=VERSION or type(data["projects"]) is not list
            or not 1<=len(data["projects"])<=MAX_PROJECTS):
        raise ValueError("invalid project configuration")
    review,review_identity=private_store(review_db)
    # Require an existing identity store; do not initialize a wrong/empty DB.
    with closing(sqlite3.connect(review.as_uri()+"?mode=ro",uri=True,timeout=0.25)) as db:
        db.execute("SELECT id,role FROM users LIMIT 0")
        db.execute("SELECT token_hash,user_id FROM sessions LIMIT 0")
        if db.execute("SELECT 1 FROM users WHERE role='admin' LIMIT 1").fetchone() is None:
            raise ValueError("existing administrator required")
    used={review_identity}
    result={}
    for entry in data["projects"]:
        if type(entry) is not dict or set(entry)!={"id","generation","database"}:
            raise ValueError("invalid project entry")
        pid,generation=entry["id"],entry["generation"]
        if (type(pid) is not str or not PROJECT.fullmatch(pid) or pid in result
                or type(generation) is not str or not GENERATION.fullmatch(generation)
                or type(entry["database"]) is not str):
            raise ValueError("invalid project identity")
        path,identity=private_store(entry["database"])
        if identity in used:
            raise ValueError("project stores must be distinct")
        used.add(identity)
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=0.25)) as db:
            for sql in ("SELECT id,profile,goal_id,body FROM theorem_record LIMIT 0",
                        "SELECT parent,child FROM theorem_dependency LIMIT 0",
                        "SELECT id,reason FROM theorem_quarantine LIMIT 0"):
                db.execute(sql)
        # A new generation or store replacement invalidates prior membership.
        binding=hashlib.sha256(json.dumps([pid,generation,str(path),*identity],
                                      separators=(",",":")).encode()).hexdigest()
        result[pid]=Project(pid,path,identity,binding)
    return result


def initialize(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS research_project_member (
        project_id TEXT NOT NULL,
        user_id INTEGER NOT NULL REFERENCES users(id),
        binding TEXT NOT NULL,
        PRIMARY KEY(project_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS research_project_access_event (
        seq INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id TEXT NOT NULL,
        subject_id INTEGER NOT NULL REFERENCES users(id),
        actor_id INTEGER NOT NULL REFERENCES users(id),
        binding TEXT NOT NULL,
        action TEXT NOT NULL CHECK(action IN ('grant','revoke')),
        created_at INTEGER NOT NULL
    );
    """)


def member(con,project,user_id):
    return con.execute("""SELECT 1 FROM research_project_member
        WHERE project_id=? AND user_id=? AND binding=? AND NOT EXISTS
        (SELECT 1 FROM account_disabled d WHERE d.user_id=research_project_member.user_id)""",
        (project.id,user_id,project.binding)).fetchone() is not None


def change(con,project,user_id,actor_id,grant,now):
    """Caller owns a write transaction; admin authorization is at API boundary."""
    if con.execute("SELECT 1 FROM users WHERE id=?",(user_id,)).fetchone() is None:
        return None
    if grant and con.execute("SELECT 1 FROM account_disabled WHERE user_id=?",(user_id,)).fetchone():
        return None
    previous=con.execute("SELECT binding FROM research_project_member WHERE project_id=? AND user_id=?",
                         (project.id,user_id)).fetchone()
    if grant:
        changed=con.execute("""INSERT INTO research_project_member(project_id,user_id,binding)
            VALUES(?,?,?) ON CONFLICT(project_id,user_id) DO UPDATE SET binding=excluded.binding
            WHERE binding<>excluded.binding""",(project.id,user_id,project.binding)).rowcount
    else:
        # Delete even a stale binding so a withdrawn grant cannot revive.
        changed=con.execute("DELETE FROM research_project_member WHERE project_id=? AND user_id=?",
                            (project.id,user_id)).rowcount
    if changed:
        con.execute("""INSERT INTO research_project_access_event
            (project_id,subject_id,actor_id,binding,action,created_at) VALUES(?,?,?,?,?,?)""",
            (project.id,user_id,actor_id,project.binding if grant else previous[0],
             "grant" if grant else "revoke",now))
    return bool(changed)
