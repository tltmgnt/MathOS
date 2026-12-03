"""Optional normalized theorem archive; historical records are not proof authority.

Store shared graphs and recipes once, reconstruct exact native record IDs,
and replay reachable closures using the existing trusted verifier. Native
theorem storage is unchanged. Use a trusted local writer and local disk.
"""
import json
import sqlite3

from remetheon.memory.theorem_memory import (
    TheoremMemory, _contract, _dependencies, _digest, _id, _json,
)
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from remetheon.memory.theorem_memory import ReplayFailure


def _validate(rid,body):
    _id(rid)
    if (type(body) is not dict or set(body)!={"version","profile","graph","recipe","dependencies"}
            or body["version"]!="theorem-memory/v1" or _digest(body)!=rid
            or _dependencies(body["recipe"])!=body["dependencies"]):
        raise ValueError("invalid archive record")
    return _contract(body["profile"],body["graph"])


class ProofArchive:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS proof_archive_blob (
            id TEXT PRIMARY KEY, body TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS proof_archive_record (
            id TEXT PRIMARY KEY, profile TEXT NOT NULL, goal TEXT NOT NULL,
            graph TEXT NOT NULL REFERENCES proof_archive_blob(id),
            recipe TEXT NOT NULL REFERENCES proof_archive_blob(id)
        );
        CREATE INDEX IF NOT EXISTS proof_archive_exact
            ON proof_archive_record(profile,goal,id);
        CREATE TABLE IF NOT EXISTS proof_archive_quarantine (
            id TEXT PRIMARY KEY
        );
        """)

    def close(self):
        self.db.close()

    def _blob(self,value):
        raw=_json(value)
        bid=_digest(value)
        self.db.execute("INSERT OR IGNORE INTO proof_archive_blob VALUES (?,?)",(bid,raw))
        row=self.db.execute("SELECT body FROM proof_archive_blob WHERE id=?",(bid,)).fetchone()
        if row!=(raw,):
            raise ValueError("archive blob identity mismatch")
        return bid

    def _read_blob(self,bid):
        row=self.db.execute("SELECT body FROM proof_archive_blob WHERE id=?",(bid,)).fetchone()
        if row is None:
            raise ValueError("missing archive blob")
        value=json.loads(row[0])
        if _digest(value)!=bid:
            raise ValueError("corrupt archive blob")
        return value

    def _put(self,rid,body):
        claim=_validate(rid,body)
        if self._quarantined(rid):
            raise ValueError("quarantined archive record")
        graph=self._blob(body["graph"])
        recipe=self._blob(body["recipe"])
        row=(rid,body["profile"],claim["id"],graph,recipe)
        self.db.execute("INSERT OR IGNORE INTO proof_archive_record VALUES (?,?,?,?,?)",row)
        stored=self.db.execute("SELECT * FROM proof_archive_record WHERE id=?",(rid,)).fetchone()
        if stored!=row:
            raise ValueError("archive record identity mismatch")

    def stage(self,rid,body):
        """Structurally validate candidate data; never call this proof admission."""
        with self.db:
            self._put(rid,json.loads(_json(body)))
        return rid

    def _quarantined(self,rid):
        return self.db.execute("SELECT 1 FROM proof_archive_quarantine WHERE id=?",(rid,)).fetchone() is not None

    def quarantine(self,rid):
        """Retain a withdrawal tombstone even when the record is absent."""
        _id(rid)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO proof_archive_quarantine VALUES (?)",(rid,))

    def _load(self,rid):
        _id(rid)
        if self._quarantined(rid):
            raise ValueError("quarantined archive record")
        row=self.db.execute("SELECT profile,goal,graph,recipe FROM proof_archive_record WHERE id=?",(rid,)).fetchone()
        if row is None:
            raise ValueError("missing archive record")
        profile,goal,g,r=row
        graph,recipe=self._read_blob(g),self._read_blob(r)
        body={"version":"theorem-memory/v1","profile":profile,"graph":graph,
              "recipe":recipe,"dependencies":_dependencies(recipe)}
        if _validate(rid,body)["id"]!=goal:
            raise ValueError("archive goal mismatch")
        return body

    def candidates(self,graph,*,profile,after=None,page_size=100):
        """Keyset pagination of exact retrieval hints, not usable proofs."""
        if type(page_size) is not int or page_size<=0:
            raise ValueError("positive page size required")
        if after is not None:
            _id(after)
        goal=_contract(profile,graph)["id"]
        rows=self.db.execute("""SELECT r.id FROM proof_archive_record r
            WHERE r.profile=? AND r.goal=? AND r.id>? AND NOT EXISTS
              (SELECT 1 FROM proof_archive_quarantine q WHERE q.id=r.id)
            ORDER BY r.id LIMIT ?""",(profile,goal,after or "",page_size))
        return [rid for rid, in rows]

    def copy_page(self,source,*,after=None,page_size=100,work_cap):
        """Copy one atomic page from a stable, trusted source snapshot.

        IDs sort lexicographically; source insertions behind a cursor are
        missed until a new scan. Use an immutable snapshot for complete copy.
        Quarantined source IDs become archive tombstones. Copy is structural,
        not fresh mathematical verification. A failed page commits nothing.
        """
        if not isinstance(source,TheoremMemory):
            raise ValueError("expected theorem memory")
        if type(page_size) is not int or page_size<=0:
            raise ValueError("positive page size required")
        if after is not None:
            _id(after)
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
            try:
                rows=source.db.execute("SELECT id FROM theorem_record WHERE id>? ORDER BY id LIMIT ?",
                                       (after or "",page_size)).fetchall()
                copied=withdrawn=0
                with self.db:
                    for rid, in rows:
                        charge_work(1)
                        if source.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?",(rid,)).fetchone():
                            self.db.execute("INSERT OR IGNORE INTO proof_archive_quarantine VALUES (?)",(rid,))
                            withdrawn+=1
                        elif self._quarantined(rid):
                            withdrawn+=1
                        else:
                            self._put(rid,source._load(rid))
                            copied+=1
                result={"status":"page_copied","copied":copied,"withdrawn":withdrawn,
                        "next":rows[-1][0] if rows else after,"exhausted":len(rows)<page_size}
            except ResourceLimitError:
                result={"status":"deferred","next":after,"reason":"resource_limit"}
            usage=allowance.snapshot()
        return {**result,"usage":usage}

    def replay(self,verifier,rid,*,work_cap,check_cap):
        """Freshly replay exact closure, without admitting records to verifier.

        Archive and verifier tombstones are checked at every dependency.
        Quarantine in a separate source store must be synchronized by the
        operator or that source must be supplied as verifier.
        """
        if not isinstance(verifier,TheoremMemory):
            raise ValueError("expected trusted theorem verifier")
        _id(rid)
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                resolved,active,stack={},set(),[(rid,None)]
                while stack:
                    identity,body=stack.pop()
                    if identity in resolved:
                        continue
                    charge_work(1)
                    if body is not None:
                        resolved[identity]=verifier._verify(body,resolved)
                        active.remove(identity)
                        continue
                    if identity in active:
                        raise ValueError("cyclic archive dependencies")
                    if verifier.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?",(identity,)).fetchone():
                        raise ValueError("quarantined verifier record")
                    body=self._load(identity)
                    active.add(identity)
                    stack.append((identity,body))
                    stack.extend((d,None) for d in reversed(body["dependencies"]))
                result={"status":"kernel_checked_archive","proof":rid,
                        "records_checked":len(resolved),"evidence":resolved[rid]["evidence"]}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except ReplayFailure as exc:
                result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown"))}
            except (ValueError,KeyError,TypeError) as exc:
                result={"status":"rejected","reason":str(exc)}
            usage=allowance.snapshot()
        return {**result,"usage":usage}

    def stats(self):
        """Logical storage accounting, not total disk or measured savings."""
        count=self.db.execute("SELECT COUNT(*) FROM proof_archive_record").fetchone()[0]
        blobs,bytes_=self.db.execute("""SELECT COUNT(*),COALESCE(SUM(length(CAST(body AS BLOB))),0)
                                      FROM proof_archive_blob""").fetchone()
        pages=self.db.execute("PRAGMA page_count").fetchone()[0]
        size=self.db.execute("PRAGMA page_size").fetchone()[0]
        return {"records":count,"unique_blobs":blobs,"blob_payload_bytes":bytes_,
                "sqlite_logical_page_bytes":pages*size}
