"""Unified local coordinator: typed domain jobs and existing Lean theorem jobs.

Domain evidence is content addressed, centrally replayed and separately stored.
The existing theorem queue remains the sole route to kernel-checked admission.
SQLite workers are trusted processes on one host; lease fencing is not an
authentication mechanism against direct database access.
"""
import json
import uuid

from remetheon.memory.parallel_research import ResearchQueue, _positive, execute_task
from remetheon.memory.theorem_memory import INIT_PROFILE, _digest, _json
from mathos.research import domain_router as router


class UnifiedResearch(ResearchQueue):
    def __init__(self,path,**kwargs):
        super().__init__(path,**kwargs)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS domain_task (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT UNIQUE NOT NULL, body TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'queued',
            token TEXT, worker TEXT, expires REAL,
            attempts INTEGER NOT NULL DEFAULT 0,
            candidate TEXT, evidence TEXT
        );
        CREATE INDEX IF NOT EXISTS domain_ready ON domain_task(state,seq);
        CREATE TABLE IF NOT EXISTS domain_evidence (
            id TEXT PRIMARY KEY, obligation TEXT NOT NULL, body TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS domain_quarantine (
            id TEXT PRIMARY KEY, reason TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS domain_frontier (
            parent TEXT NOT NULL, child TEXT NOT NULL,
            PRIMARY KEY(parent,child)
        );
        """)

    def enqueue(self,body):
        """Domain or formal envelope, routed by a closed version tag.

        Formal requests explicitly supply a UMIR graph, profile, method
        and optional work budget. Domain requests never become theorems.
        """
        if type(body) is not dict:
            raise ValueError("invalid research envelope")
        if body.get("version")=="theorem-obligation/v1":
            if set(body)!={"version","graph","profile","method","work_budget"}:
                raise ValueError("invalid theorem envelope")
            rid=self.submit(body["graph"],profile=body["profile"],
                            method=body["method"],work_budget=body["work_budget"])
            return {"kind":"theorem","id":rid}
        rid=router.obligation_id(body)
        with self._write():
            self._insert_domain(rid,body)
        return {"kind":"domain","id":rid}

    def _insert_domain(self,rid,body):
        self.db.execute("INSERT OR IGNORE INTO domain_task(id,body) VALUES (?,?)",
                        (rid,_json(body)))

    def claim_domain(self,worker,*,lease=300,domains=None):
        _positive(lease)
        if type(worker) is not str or not worker:
            raise ValueError("worker name required")
        allowed=None if domains is None else set(domains)
        with self._write():
            now=self.clock()
            rows=self.db.execute("""SELECT id,body FROM domain_task
                WHERE state='queued' OR (state='leased' AND expires<=?) ORDER BY seq""",(now,))
            for rid,raw in rows:
                body=json.loads(raw)
                if router.obligation_id(body)!=rid:
                    raise ValueError("corrupt domain task")
                if allowed is not None and body["domain"] not in allowed:
                    continue
                token=uuid.uuid4().hex
                self.db.execute("""UPDATE domain_task SET state='leased',token=?,
                    worker=?,expires=?,attempts=attempts+1,candidate=NULL,evidence=NULL WHERE id=?""",
                    (token,worker,now+lease,rid))
                return {"id":rid,"token":token,"body":body}
        return None

    def _domain_live(self,task):
        row=self.db.execute("""SELECT body FROM domain_task WHERE id=? AND
            token=? AND state='leased' AND expires>?""",
            (task["id"],task["token"],self.clock())).fetchone()
        if row is None:
            raise ValueError("expired or stale domain lease")
        body=json.loads(row[0])
        if body!=task["body"] or router.obligation_id(body)!=task["id"]:
            raise ValueError("task identity mismatch")

    def renew_domain(self,task,*,lease=300):
        _positive(lease)
        with self._write():
            self._domain_live(task)
            self.db.execute("UPDATE domain_task SET expires=? WHERE id=?",
                            (self.clock()+lease,task["id"]))

    def report_domain(self,task,candidate=None):
        """Worker may stage data or defer; it cannot mark a job verified."""
        raw=None if candidate is None else _json(router._data(candidate))
        with self._write():
            self._domain_live(task)
            self.db.execute("UPDATE domain_task SET state=?,candidate=?,expires=NULL WHERE id=?",
                            ("deferred" if raw is None else "staged",raw,task["id"]))

    def work_domain(self,worker,*,lease=300,domains=None):
        task=self.claim_domain(worker,lease=lease,domains=domains)
        if task is None:
            return None
        try:
            candidate=router.compute(task["body"])
        except (ValueError,ArithmeticError,TypeError):
            # Failure to compute is not a negative mathematical result.
            candidate=None
        # Expired lease raises; another worker may reclaim.
        self.report_domain(task,candidate)
        return {"id":task["id"],"status":"deferred" if candidate is None else "staged"}

    def accept_domain(self):
        """Independent central replay before admitting typed evidence."""
        row=self.db.execute("""SELECT id,body,token,candidate FROM domain_task
            WHERE state='staged' ORDER BY seq LIMIT 1""").fetchone()
        if row is None:
            return None
        rid,raw,token,candidate=row
        body=json.loads(raw)
        if router.obligation_id(body)!=rid:
            raise ValueError("corrupt domain task")
        evidence=router.verify(body,json.loads(candidate))
        eid=None if evidence is None else _digest(evidence)
        with self._write():
            state="rejected"
            if evidence is not None:
                if self.db.execute("SELECT 1 FROM domain_quarantine WHERE id=?",(eid,)).fetchone():
                    eid=None
                else:
                    self.db.execute("INSERT OR IGNORE INTO domain_evidence VALUES (?,?,?)",
                                    (eid,rid,_json(evidence)))
                    stored=self.db.execute("SELECT obligation,body FROM domain_evidence WHERE id=?",
                                           (eid,)).fetchone()
                    if stored!=(rid,_json(evidence)):
                        raise ValueError("evidence identity mismatch")
                    state="verified" if evidence["resolved"] else "inconclusive"
            changed=self.db.execute("""UPDATE domain_task SET state=?,evidence=?
                WHERE id=? AND token=? AND state='staged'""",(state,eid,rid,token)).rowcount
            if changed!=1:
                raise ValueError("staged job changed during replay")
        return {"id":rid,"status":state,"evidence":eid}

    def replay_domain(self,eid):
        """Replay exact evidence against its stored obligation, not status flags."""
        row=self.db.execute("""SELECT e.obligation,e.body,t.body FROM domain_evidence e
            JOIN domain_task t ON e.obligation=t.id WHERE e.id=? AND NOT EXISTS
            (SELECT 1 FROM domain_quarantine q WHERE q.id=e.id)""",(eid,)).fetchone()
        if row is None:
            raise ValueError("missing or quarantined domain evidence")
        rid,raw,task=row
        body,evidence=json.loads(task),json.loads(raw)
        if (router.obligation_id(body)!=rid or _digest(evidence)!=eid
                or router.verify(body,evidence["certificate"])!=evidence):
            raise ValueError("domain evidence replay failed")
        return evidence

    def domain_status(self,rid):
        row=self.db.execute("SELECT state,evidence,attempts,body FROM domain_task WHERE id=?",
                            (rid,)).fetchone()
        if row is None:
            raise ValueError("unknown domain task")
        state,eid,attempts,raw=row
        if router.obligation_id(json.loads(raw))!=rid:
            raise ValueError("corrupt domain task")
        if eid is not None:
            try:
                evidence=self.replay_domain(eid)
                if evidence["obligation"]!=rid:
                    raise ValueError("wrong evidence obligation")
                state="verified" if evidence["resolved"] else "inconclusive"
            except (ValueError,KeyError,ArithmeticError):
                state,eid="verification_deferred",None
        elif state in ("verified","inconclusive"):
            state="verification_deferred"
        return {"id":rid,"status":state,"evidence":eid,"attempts":attempts}

    def retry_domain(self,rid):
        with self._write():
            changed=self.db.execute("""UPDATE domain_task SET state='queued',evidence=NULL
                WHERE id=? AND state IN ('deferred','rejected','inconclusive')""",(rid,)).rowcount
            if changed!=1:
                raise ValueError("job is not retryable")

    def quarantine_domain(self,eid,reason):
        if type(reason) is not str or not reason.strip():
            raise ValueError("quarantine requires a reason")
        with self._write():
            if self.db.execute("SELECT 1 FROM domain_evidence WHERE id=?",(eid,)).fetchone() is None:
                raise ValueError("unknown evidence")
            self.db.execute("INSERT OR IGNORE INTO domain_quarantine VALUES (?,?)",(eid,reason))

    def expand(self,eid):
        """Generate reviewed follow-up tasks atomically, deduplicated by ID.

        Frontier edges are research provenance, not logical proof dependencies.
        Follow-ups are independently replayed on their own inputs.
        """
        evidence=self.replay_domain(eid)
        body=json.loads(self.db.execute("SELECT body FROM domain_task WHERE id=?",
                                      (evidence["obligation"],)).fetchone()[0])
        children=list(router.followups(body,evidence))
        with self._write():
            if self.db.execute("SELECT 1 FROM domain_quarantine WHERE id=?",(eid,)).fetchone():
                raise ValueError("source quarantined during expansion")
            for child in children:
                rid=router.obligation_id(child)
                self._insert_domain(rid,child)
                self.db.execute("INSERT OR IGNORE INTO domain_frontier VALUES (?,?)",(eid,rid))
        return [router.obligation_id(c) for c in children]

    def work_theorem(self,worker,memory,*,lease=300,profiles=None):
        task=self.claim(worker,lease=lease,profiles=profiles)
        if task is None:
            return None
        return {"id":task["id"],"status":execute_task(self,task,memory)}

    def run_domain(self,worker,*,work_budget=None,expand=False,lease=300):
        """Single-process convenience loop; parallel callers use separate connections.

        Stops at a currently empty frontier or caller budget. Unbounded
        refinement needs an external resource policy and can run forever.
        """
        if work_budget is not None and (type(work_budget) is not int or work_budget<0):
            raise ValueError("invalid work budget")
        count=0
        while work_budget is None or count<work_budget:
            event=self.accept_domain()
            if event is None:
                event=self.work_domain(worker,lease=lease)
            if event is None:
                return
            if expand and event.get("evidence") is not None:
                event["children"]=self.expand(event["evidence"])
            yield event
            count+=1


def theorem_request(graph,*,profile=INIT_PROFILE,method="adaptive",work_budget=None):
    return {"version":"theorem-obligation/v1","graph":graph,"profile":profile,
            "method":method,"work_budget":work_budget}
