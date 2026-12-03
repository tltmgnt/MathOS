"""Project-bound, operator-run replay queue. No HTTP execution or admission."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import secrets
import sqlite3
import tempfile
import time

if __package__:
    from . import project_access as projects
else:
    import project_access as projects

VERSION="remetheon-project-replay/v1"
LIFETIME=900
MAX_PENDING=16
MAX_LIST=25


def initialize(con):
    con.execute("""CREATE TABLE IF NOT EXISTS research_project_replay (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL, binding TEXT NOT NULL,
        user_id INTEGER NOT NULL REFERENCES users(id), grant_seq INTEGER NOT NULL,
        record_id TEXT NOT NULL, plan_json TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN
            ('pending','running','finished','invalidated','expired','cancelled','abandoned','failed')),
        created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
        started_at INTEGER, finished_at INTEGER, receipt_json TEXT
    )""")
    con.execute("""CREATE INDEX IF NOT EXISTS project_replay_owner
        ON research_project_replay(project_id,user_id,id)""")
    # Across the review DB, at most one operator replay may be in flight.
    con.execute("""CREATE UNIQUE INDEX IF NOT EXISTS project_replay_running
        ON research_project_replay(state) WHERE state='running'""")


def _grant(con,project,user):
    if not projects.member(con,project,user):
        return None
    row=con.execute("""SELECT seq,action,binding FROM research_project_access_event
        WHERE project_id=? AND subject_id=? ORDER BY seq DESC LIMIT 1""",
        (project.id,user)).fetchone()
    if row is None or row[1]!="grant" or row[2]!=project.binding:
        return None
    return row[0]


def _expire(con,now):
    con.execute("""UPDATE research_project_replay SET state='expired',finished_at=?
        WHERE state='pending' AND expires_at<=?""",(now,now))


def _public(row,now,*,receipt=True):
    state=row["state"]
    if state=="pending" and row["expires_at"]<=now:
        state="expired"
    return {"version":VERSION,"id":row["id"],"project_id":row["project_id"],
            "record_id":row["record_id"],"state":state,
            "created_at":row["created_at"],"expires_at":row["expires_at"],
            "started_at":row["started_at"],"finished_at":row["finished_at"],
            "operator_approval_required":True,
            "receipt":json.loads(row["receipt_json"]) if receipt and row["receipt_json"] else None,
            "scope":"local exact replay; no admission or independent attestation"}


def enqueue(con,project,user,record,now):
    from mathos.research import local_replay
    grant=_grant(con,project,user)
    if grant is None:
        raise PermissionError("project membership unavailable")
    _expire(con,now)
    if con.execute("""SELECT 1 FROM research_project_replay
            WHERE project_id=? AND user_id=? AND state IN ('pending','running')""",
            (project.id,user)).fetchone():
        raise OverflowError("existing active request")
    if con.execute("SELECT count(*) FROM research_project_replay WHERE state='pending'").fetchone()[0]>=MAX_PENDING:
        raise OverflowError("queue full")
    plan=local_replay.make_request(project.checked_path(),record)
    if plan is None:
        return None
    rid=secrets.token_hex(32)
    con.execute("""INSERT INTO research_project_replay
        (id,project_id,binding,user_id,grant_seq,record_id,plan_json,state,created_at,expires_at)
        VALUES(?,?,?,?,?,?,?,'pending',?,?)""",
        (rid,project.id,project.binding,user,grant,record,
         json.dumps(plan,sort_keys=True,allow_nan=False),now,now+LIFETIME))
    return _public(con.execute("SELECT * FROM research_project_replay WHERE id=?",(rid,)).fetchone(),now)


def owned(con,project,user,now,request_id=None,after=""):
    grant=_grant(con,project,user)
    if grant is None:
        raise PermissionError("project membership unavailable")
    project.checked_path()
    args=(project.id,project.binding,user,grant)
    scope="project_id=? AND binding=? AND user_id=? AND grant_seq=?"
    if request_id is not None:
        row=con.execute("SELECT * FROM research_project_replay WHERE "+scope+" AND id=?",
                        (*args,request_id)).fetchone()
        return _public(row,now) if row is not None else None
    rows=con.execute("SELECT * FROM research_project_replay WHERE "+scope+" AND id>? ORDER BY id LIMIT ?",
                     (*args,after,MAX_LIST+1)).fetchall()
    return {"version":VERSION,"project_id":project.id,
            "requests":[_public(r,now,receipt=False) for r in rows[:MAX_LIST]],
            "next_after":rows[MAX_LIST-1]["id"] if len(rows)>MAX_LIST else None}


def cancel(con,project,user,request_id,now):
    grant=_grant(con,project,user)
    if grant is None:
        raise PermissionError("project membership unavailable")
    _expire(con,now)
    cur=con.execute("""UPDATE research_project_replay SET state='cancelled',finished_at=?
        WHERE id=? AND project_id=? AND binding=? AND user_id=? AND grant_seq=? AND state='pending'""",
        (now,request_id,project.id,project.binding,user,grant))
    return cur.rowcount==1


def invalidate_pending(con,project,user,now):
    con.execute("""UPDATE research_project_replay SET state='invalidated',finished_at=?
        WHERE project_id=? AND user_id=? AND state='pending'""",(now,project.id,user))


def _claim(con,catalog,request_id,now):
    from mathos.research import local_replay
    _expire(con,now)
    row=con.execute("SELECT * FROM research_project_replay WHERE id=?",(request_id,)).fetchone()
    if row is None or row["state"]!="pending":
        return None,None
    project=catalog.get(row["project_id"])
    if (project is None or project.binding!=row["binding"]
            or _grant(con,project,row["user_id"])!=row["grant_seq"]):
        con.execute("UPDATE research_project_replay SET state='invalidated',finished_at=? WHERE id=?",
                    (now,request_id))
        return None,None
    if con.execute("SELECT 1 FROM research_project_replay WHERE state='running'").fetchone():
        return None,None
    path=project.checked_path()
    plan=json.loads(row["plan_json"])
    local_replay.validate_request(plan)
    if plan["body"]["record_id"]!=row["record_id"] or local_replay.make_request(path,row["record_id"])!=plan:
        con.execute("UPDATE research_project_replay SET state='invalidated',finished_at=? WHERE id=?",
                    (now,request_id))
        return None,None
    con.execute("UPDATE research_project_replay SET state='running',started_at=? WHERE id=?",
                (now,request_id))
    return dict(row),project


def _receipt(row,plan,result):
    from remetheon.memory.theorem_memory import _digest
    from mathos.research.local_replay import MAX_REPORT_BYTES
    if type(result) is not dict or set(result)!={"body","receipt_id"}:
        raise ValueError("invalid local receipt")
    body=result["body"]
    if (type(body) is not dict or result["receipt_id"]!=_digest(body)
            or body["version"]!="local-replay-receipt/v1"
            or body["request_id"]!=plan["request_id"] or body["record_id"]!=row["record_id"]
            or body["independent_review"] is not False
            or body["fresh_kernel_replay"] is not (body["status"]=="kernel_checked")
            or len(json.dumps(result,allow_nan=False).encode())>MAX_REPORT_BYTES):
        raise ValueError("receipt binding mismatch")
    wrapped={"version":"project-replay-receipt/v1","queue_id":row["id"],
             "project_id":row["project_id"],"record_id":row["record_id"],
             "local_receipt":result,"independent_review":False,
             "scope":"project-bound local execution; not a signed attestation"}
    return {"body":wrapped,"receipt_id":_digest(wrapped)}


def execute(review,config,request_id,*,approved=False,lean=None,mathlib_root=None):
    if not approved or not projects.RECORD.fullmatch(request_id):
        raise ValueError("explicit approval and valid request ID required")
    if lean is not None and not Path(lean).is_absolute():
        raise ValueError("absolute trusted Lean path required")
    if __package__:
        from .app import write_db,now
    else:
        from app import write_db,now
    from mathos.research import local_replay
    catalog=projects.read_catalog(config,review)
    with write_db(review) as con:
        row,project=_claim(con,catalog,request_id,now())
    if row is None:
        return {"version":VERSION,"state":"not_started","execution_started":False}
    plan=json.loads(row["plan_json"])
    receipt=None
    state="failed"
    try:
        with tempfile.TemporaryDirectory(prefix="mathos-project-replay-") as directory:
            fixed=Path(directory)/"request.json"
            fixed.write_text(json.dumps(plan,allow_nan=False),encoding="utf-8")
            result=local_replay.run_bounded(fixed,project.checked_path(),
                    lean=lean,mathlib_root=mathlib_root)
            receipt=_receipt(row,plan,result)
        state="finished"
    except (OSError,ValueError,TypeError,KeyError,RecursionError,sqlite3.Error):
        pass
    # Reload configuration and recheck grant sequence after the run. Do not
    # publish a receipt through the API for a revoked or replaced project.
    try:
        current=projects.read_catalog(config,review).get(project.id)
        binding_ok=current is not None and current.binding==project.binding
    except (OSError,ValueError,TypeError,sqlite3.Error,RecursionError):
        binding_ok=False
    with write_db(review) as con:
        if not binding_ok or _grant(con,project,row["user_id"])!=row["grant_seq"]:
            state="invalidated"
            receipt=None
        changed=con.execute("""UPDATE research_project_replay SET state=?,finished_at=?,receipt_json=?
            WHERE id=? AND state='running'""",
            (state,now(),json.dumps(receipt,allow_nan=False) if receipt else None,request_id)).rowcount
        if changed!=1:
            return {"version":VERSION,"state":"not_published","execution_started":True}
    return {"version":VERSION,"state":state,"execution_started":True,
            "receipt":receipt}


def abandon(review,config,request_id,*,approved=False):
    """Operator only after independently confirming old process group is stopped."""
    if not approved or not projects.RECORD.fullmatch(request_id):
        raise ValueError("explicit stopped-process approval required")
    if __package__:
        from .app import write_db,now
    else:
        from app import write_db,now
    projects.read_catalog(config,review)
    with write_db(review) as con:
        changed=con.execute("""UPDATE research_project_replay SET state='abandoned',finished_at=?
            WHERE id=? AND state='running'""",(now(),request_id)).rowcount
    return {"version":VERSION,"state":"abandoned" if changed else "not_changed"}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("run","abandon"))
    p.add_argument("--review-db",type=Path,required=True)
    p.add_argument("--project-config",type=Path,required=True)
    p.add_argument("--request-id",required=True)
    p.add_argument("--lean")
    p.add_argument("--mathlib-root")
    p.add_argument("--approve-local-replay",action="store_true")
    p.add_argument("--confirm-process-stopped",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.command=="run":
            result=execute(a.review_db,a.project_config,a.request_id,approved=a.approve_local_replay,
                           lean=a.lean,mathlib_root=a.mathlib_root)
        else:
            result=abandon(a.review_db,a.project_config,a.request_id,approved=a.confirm_process_stopped)
    except (OSError,ValueError,TypeError,sqlite3.Error,RecursionError):
        p.error("project replay unavailable or approval missing")
    print(json.dumps(result,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
