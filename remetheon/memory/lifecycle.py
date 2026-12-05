"""Durable, monotonic quarantine and replay-only rebuild for Knowledge.

The legacy MathMemory API does not enforce these policy records. Callers must
use Knowledge. Single trusted writer only; direct SQL is outside the boundary.
"""
from pathlib import Path

MAX_RECORDS = 1000


def initialize(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS quarantine ("
                   "id TEXT PRIMARY KEY, reason TEXT NOT NULL)")


def _ids(knowledge):
    rows = knowledge.memory.db.execute(
        "SELECT id FROM lemma WHERE status='verified' ORDER BY id LIMIT ?",
        (MAX_RECORDS + 1,)).fetchall()
    if len(rows) > MAX_RECORDS:
        raise ValueError("lifecycle scan exceeds record limit")
    return [r[0] for r in rows]


def _commit_quarantine(knowledge, reasons):
    with knowledge.memory.db:
        knowledge.memory.db.executemany(
            "INSERT OR IGNORE INTO quarantine VALUES (?,?)", sorted(reasons.items()))


def quarantine(knowledge, lemma_id, reason="operator_revoked"):
    """Persist explicit revocation; dependent reads immediately fail closed."""
    if (type(lemma_id) is not str or len(lemma_id) != 64 or
            any(c not in "0123456789abcdef" for c in lemma_id)):
        raise ValueError("invalid lemma ID")
    if type(reason) is not str or not 1 <= len(reason) <= 200:
        raise ValueError("invalid quarantine reason")
    _commit_quarantine(knowledge, {lemma_id: reason})


def revalidate(knowledge):
    """Replay all records; persist failures including affected dependents.

    A missing checker/toolchain is unavailable evidence, not disproof.
    No automatic unquarantine; this operation can be called on version change.
    """
    ids = _ids(knowledge)
    invalid = {lid: "replay_or_provenance_unavailable" for lid in ids
               if knowledge.lookup(lid) is None}
    _commit_quarantine(knowledge, invalid)
    return {"examined": len(ids), "available": len(ids) - len(invalid),
            "quarantined": sorted(invalid)}


def rebuild(source, destination):
    """Re-admit currently valid records in a new database, in dependency order.

    Preserve quarantine tombstones, including IDs not currently present.
    Never rewrite statement identities or silently upgrade unknown versions.
    """
    from remetheon.memory.knowledge import Knowledge
    ids = _ids(source)
    target_path = Path(destination)
    # Exclusive creation prevents replacing an existing database.
    with target_path.open("xb"):
        pass
    target = Knowledge(str(target_path))
    try:
        blocked = source.memory.db.execute(
            "SELECT id,reason FROM quarantine ORDER BY id").fetchall()
        _commit_quarantine(target, dict(blocked))
        records = {lid: source.lookup(lid) for lid in ids}
        pending = {lid for lid in ids if records[lid] is not None}
        accepted = set()
        while pending:
            ready = sorted(lid for lid in pending
                           if set(records[lid]["dependencies"]) <= accepted)
            if not ready:
                break
            for lid in ready:
                pending.remove(lid)
                item = records[lid]
                try:
                    new_id = target.admit(item["statement"], item["certificate"],
                                          dependencies=item["dependencies"])
                    if new_id != lid:
                        raise RuntimeError("statement identity changed")
                    accepted.add(lid)
                except ValueError:
                    pass
        skipped = sorted(set(ids) - accepted)
        _commit_quarantine(target, {lid: "rebuild_replay_unavailable" for lid in skipped})
        return {"imported": len(accepted), "skipped": skipped}
    finally:
        target.close()
