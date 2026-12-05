"""Read-only, bounded theorem-memory evidence projection for local operators.

The underlying record identity is content-addressed. Displayed direct edges
are not a kernel replay, a transitive quarantine check, or a proof of a goal.
Never open TheoremMemory here: its constructor creates tables and indexes.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3

from remetheon.memory.theorem_memory import _digest, _id

MAX_BODY_BYTES = 262144
MAX_DIRECT_EDGES = 100
MAX_PAGE = 50
SCOPE = "stored theorem-memory metadata and direct references only"


@contextmanager
def _read(path):
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True, timeout=2)
    try:
        db.execute("BEGIN")
        yield db
    finally:
        db.close()


def _initialized(db):
    tables = {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND "
        "name IN ('theorem_record','theorem_dependency','theorem_quarantine')")}
    if tables and len(tables) != 3:
        raise ValueError("incomplete theorem memory schema")
    return bool(tables)


def _metadata(row):
    rid, profile, goal, quarantined = row
    _id(rid)
    _id(goal)
    if type(profile) is not str or not 1 <= len(profile) <= 128:
        raise ValueError("invalid stored profile")
    return {"record_id": rid, "profile": profile, "goal_id": goal,
            "directly_quarantined": bool(quarantined)}


def _envelope(version, **fields):
    return {"version": version, "scope": SCOPE, "fresh_kernel_replay": False,
            "transitive_dependencies_checked": False, **fields}


def list_evidence(path, *, after="", limit=25):
    if after != "":
        _id(after)
    if type(limit) is not int or not 1 <= limit <= MAX_PAGE:
        raise ValueError("invalid evidence page size")
    with _read(path) as db:
        initialized = _initialized(db)
        rows = db.execute(
            """SELECT r.id,r.profile,r.goal_id,q.id IS NOT NULL
            FROM theorem_record r LEFT JOIN theorem_quarantine q ON q.id=r.id
            WHERE r.id>? ORDER BY r.id LIMIT ?""", (after, limit + 1)
        ).fetchall() if initialized else []
        records = [_metadata(row) for row in rows[:limit]]
        return _envelope("theorem-evidence-list/v1", initialized=initialized,
                         records=records, next_after=records[-1]["record_id"]
                         if len(rows) > limit else None)


def inspect_evidence(path, record_id):
    _id(record_id)
    with _read(path) as db:
        if not _initialized(db):
            return None
        row = db.execute(
            """SELECT r.id,r.profile,r.goal_id,q.id IS NOT NULL,
            CASE WHEN length(CAST(r.body AS BLOB))<=? THEN r.body END
            FROM theorem_record r LEFT JOIN theorem_quarantine q ON q.id=r.id
            WHERE r.id=?""", (MAX_BODY_BYTES, record_id)).fetchone()
        if row is None:
            return None
        meta = _metadata(row[:4])
        if type(row[4]) is not str:
            raise ValueError("record exceeds inspection budget or is malformed")
        body = json.loads(row[4])
        if (type(body) is not dict or set(body) !=
                {"version", "profile", "graph", "recipe", "dependencies"}
                or body["version"] != "theorem-memory/v1"
                or body["profile"] != meta["profile"]
                or _digest(body) != record_id
                or type(body["dependencies"]) is not list
                or len(body["dependencies"]) > MAX_DIRECT_EDGES
                or type(body["recipe"]) is not dict
                or type(body["recipe"].get("kind")) is not str
                or not 1 <= len(body["recipe"]["kind"]) <= 128):
            raise ValueError("invalid stored record identity or inspection budget")
        deps = [_id(dep) for dep in body["dependencies"]]
        if len(set(deps)) != len(deps):
            raise ValueError("duplicate stored dependency")
        indexed = [r[0] for r in db.execute(
            "SELECT child FROM theorem_dependency WHERE parent=? ORDER BY child LIMIT ?",
            (record_id, MAX_DIRECT_EDGES + 1))]
        if len(indexed) > MAX_DIRECT_EDGES:
            raise ValueError("dependency index exceeds inspection budget")
        indexed = [_id(dep) for dep in indexed]
        refs = []
        for dep in deps:
            found = db.execute(
                """SELECT r.id,q.id IS NOT NULL FROM theorem_record r
                LEFT JOIN theorem_quarantine q ON q.id=r.id WHERE r.id=?""",
                (dep,)).fetchone()
            refs.append({"record_id": dep, "present": found is not None,
                         "directly_quarantined": bool(found[1]) if found else None})
        return _envelope("theorem-evidence-detail/v1", record=meta,
                         content_identity_matches=True,
                         goal_identity_rederived=False,
                         recipe_semantics_checked=False,
                         recipe_kind=body["recipe"]["kind"],
                         direct_dependency_index_matches=set(indexed) == set(deps),
                         indexed_dependency_ids=indexed,
                         direct_dependencies=refs)
