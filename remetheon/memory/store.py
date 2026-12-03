"""Portable SQLite lemma memory, not a theorem prover or an authenticated store.

Trusted callbacks must bind the statement to the exact evidence and return True
only after replay. Dependencies are provenance, not extra proof assumptions.
Verified records are immutable through this API; audit is diagnostic only.
"""
import hashlib
import json
import sqlite3
import time
from typing import Callable, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS lemma(
  id TEXT PRIMARY KEY, statement TEXT NOT NULL, family TEXT,
  certificate TEXT NOT NULL, cert_hash TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('verified','rejected','unchecked')),
  checker TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS dep(
  lemma_id TEXT NOT NULL REFERENCES lemma(id),
  depends_on TEXT NOT NULL REFERENCES lemma(id),
  PRIMARY KEY(lemma_id, depends_on), CHECK(lemma_id != depends_on)
);
"""


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _json(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def _replay(statement, cert, checker):
    try:
        return checker(statement, json.loads(cert)) is True
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return False


class MathMemory:
    def __init__(self, path: str = "mathos_memory.db"):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def add(self, statement: str, certificate: dict, checker: Callable[[str, dict], bool],
            checker_name: str = "unnamed", family: Optional[str] = None,
            depends_on: tuple = ()) -> str:
        lid, ok = self._add(statement, certificate, checker, checker_name, family, depends_on)
        return lid

    def _add(self, statement, certificate, checker, checker_name, family, depends_on):
        if not isinstance(statement, str) or not statement or type(certificate) is not dict:
            raise ValueError("statement and JSON certificate required")
        lid = _h(statement)
        cert = _json(certificate)
        depends_on = tuple(sorted(set(depends_on)))
        ok = _replay(statement, cert, checker)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if lid in depends_on or not all(self._is_verified(d) for d in depends_on):
                raise ValueError("self or unverified dependency")
            # Failed or alternate submissions never overwrite accepted evidence.
            if not self._is_verified(lid):
                self.db.execute("DELETE FROM dep WHERE lemma_id=?", (lid,))
                self.db.execute("INSERT OR REPLACE INTO lemma VALUES(?,?,?,?,?,?,?,?)",
                                (lid, statement, family, cert, _h(cert),
                                 "verified" if ok else "rejected", checker_name, time.time()))
                if ok:
                    self.db.executemany("INSERT INTO dep VALUES(?,?)",
                                        [(lid, d) for d in depends_on])
        return lid, ok

    def get_verified(self, family: Optional[str] = None):
        q = "SELECT id,statement FROM lemma WHERE status='verified'"
        args = ()
        if family is not None:
            q += " AND family=?"
            args = (family,)
        return self.db.execute(q + " ORDER BY id", args).fetchall()

    def export(self) -> dict:
        rows = self.db.execute(
            "SELECT id,statement,family,certificate,cert_hash,status,checker FROM lemma "
            "WHERE status='verified' ORDER BY id").fetchall()
        deps = self.db.execute("SELECT lemma_id,depends_on FROM dep ORDER BY 1,2").fetchall()
        body = {"lemmas": [list(r) for r in rows], "deps": [list(d) for d in deps]}
        return {"body": body, "digest": _h(_json(body))}

    def import_(self, blob: dict, checker: Callable[[str, dict], bool],
                checker_name: str = "unnamed") -> dict:
        """Replay every incoming record, even if its ID is already stored."""
        body = blob["body"]
        if _h(_json(body)) != blob["digest"]:
            raise ValueError("export digest mismatch")
        rows = {}
        for row in body["lemmas"]:
            if len(row) != 7 or not all(isinstance(row[i], str) for i in (0, 1, 3, 4)):
                raise ValueError("invalid lemma row")
            if row[0] in rows:
                raise ValueError("duplicate lemma ID")
            rows[row[0]] = row
        deps = {lid: set() for lid in rows}
        for a, b in body["deps"]:
            if a not in rows or b not in rows:
                raise ValueError("export dependency outside bundle")
            deps[a].add(b)
        pending, accepted, skipped = set(rows), set(), []
        while pending:
            ready = sorted(lid for lid in pending if deps[lid] <= accepted)
            if not ready:
                break
            for lid in ready:
                pending.remove(lid)
                _, st, fam, cert, ch, _, _ = rows[lid]
                ok = False
                if _h(cert) == ch and _h(st) == lid:
                    try:
                        _, ok = self._add(st, json.loads(cert), checker, checker_name, fam, deps[lid])
                    except (ValueError, TypeError, RecursionError):
                        pass
                if ok:
                    accepted.add(lid)
                else:
                    skipped.append(lid)
        return {"imported": len(accepted), "skipped": sorted(skipped + list(pending))}

    def _is_verified(self, lid: str) -> bool:
        row = self.db.execute("SELECT status FROM lemma WHERE id=?", (lid,)).fetchone()
        return bool(row and row[0] == "verified")

    def stale(self, current_checker: str) -> list:
        return [r[0] for r in self.db.execute(
            "SELECT id FROM lemma WHERE status='verified' AND checker!=? ORDER BY id",
            (current_checker,))]

    def audit(self, checker: Callable[[str, dict], bool]) -> list:
        """Return corrupt/failed records and their dependents; do not change status."""
        rows = self.db.execute("SELECT id,statement,certificate,cert_hash FROM lemma "
                               "WHERE status='verified'").fetchall()
        ids = {r[0] for r in rows}
        bad = {lid for lid, st, cert, ch in rows
               if _h(st) != lid or _h(cert) != ch or not _replay(st, cert, checker)}
        edges = self.db.execute("SELECT lemma_id,depends_on FROM dep").fetchall()
        while True:
            extra = {a for a, b in edges if a in ids and (b not in ids or b in bad)} - bad
            if not extra:
                return sorted(bad)
            bad.update(extra)
