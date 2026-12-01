"""Operator-only bounded read-only operational inspection of project stores."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, closing
import json
from pathlib import Path
import sqlite3
import time

if __package__:
    from . import project_access as projects
else:
    import project_access as projects

VERSION="remetheon-operations/v1"
LOCK_SECONDS=0.25
QUERY_SECONDS=2
STALE_RUNNING_SECONDS=180
QUEUE_LIMIT=16
LEASE_LIMIT=4


@contextmanager
def reader(path):
    path,_=projects.private_store(path)
    deadline=time.monotonic()+QUERY_SECONDS
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,
                                 timeout=LOCK_SECONDS)) as db:
        db.execute("PRAGMA query_only=ON")
        db.set_progress_handler(lambda: int(time.monotonic()>=deadline),1000)
        db.execute("BEGIN")
        yield db


def table(db,name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                      (name,)).fetchone() is not None


def count(db,sql,args=()):
    return db.execute(sql,args).fetchone()[0]


def queue(db,catalog,now):
    if not table(db,"research_project_replay"):
        return {"initialized":False}
    states=dict(db.execute("SELECT state,count(*) FROM research_project_replay GROUP BY state"))
    allowed={"pending","running","finished","invalidated","expired","cancelled","abandoned","failed"}
    if not set(states)<=allowed:
        raise ValueError("unexpected queue state")
    live=count(db,"SELECT count(*) FROM research_project_replay WHERE state='pending' AND expires_at>?",(now,))
    expired=count(db,"SELECT count(*) FROM research_project_replay WHERE state='pending' AND expires_at<=?",(now,))
    overdue=count(db,"""SELECT count(*) FROM research_project_replay WHERE state='running'
                         AND (started_at IS NULL OR started_at<=?)""",(now-STALE_RUNNING_SECONDS,))
    current=0
    for p in catalog.values():
        current+=count(db,"""SELECT count(*) FROM research_project_replay
            WHERE state IN ('pending','running') AND project_id=? AND binding=?""",(p.id,p.binding))
    return {"initialized":True,"stored_states":{k:states.get(k,0) for k in sorted(allowed)},
            "pending_unexpired":live,"pending_expired_not_reconciled":expired,
            "running_overdue":overdue,
            "active_rows_outside_current_catalog":states.get("pending",0)+states.get("running",0)-current}


def inspect_project(project,now):
    with reader(project.checked_path()) as db:
        records=count(db,"SELECT count(*) FROM theorem_record")
        quarantine=count(db,"SELECT count(*) FROM theorem_quarantine")
        agenda=None
        if table(db,"acceleration_gap"):
            agenda={"stored_jobs":count(db,"SELECT count(*) FROM acceleration_gap"),
                    "jobs_with_stored_pointer":count(db,"SELECT count(*) FROM acceleration_gap WHERE proof IS NOT NULL")}
        has_generations=table(db,"managed_worker_generation")
        has_leases=table(db,"managed_worker_lease")
        if has_generations!=has_leases:
            raise ValueError("incomplete managed worker schema")
        workers=None
        if has_leases:
            workers={"active_generations":count(db,"SELECT count(*) FROM managed_worker_generation WHERE active=1"),
                "issued_unexpired":count(db,"SELECT count(*) FROM managed_worker_lease WHERE state='issued' AND expires>?",(now,)),
                "issued_expired_not_reconciled":count(db,"SELECT count(*) FROM managed_worker_lease WHERE state='issued' AND expires<=?",(now,)),
                "duplicate_live_jobs":count(db,"""SELECT count(*) FROM (SELECT job FROM managed_worker_lease
                    WHERE state='issued' AND expires>? GROUP BY job HAVING count(*)>1)""",(now,)),
                "live_leases_without_active_generation":count(db,"""SELECT count(*) FROM managed_worker_lease l
                    LEFT JOIN managed_worker_generation g ON l.worker=g.worker AND l.epoch=g.epoch
                    WHERE l.state='issued' AND l.expires>? AND (g.active IS NULL OR g.active<>1)""",(now,))}
        return {"project_id":project.id,"status":"observed","stored_records":records,
                "direct_quarantine_rows":quarantine,"agenda":agenda,"workers":workers}


def snapshot(review,config,*,now=None):
    now=int(time.time()) if now is None else now
    if type(now) is not int or not 0<=now<2**63:
        raise ValueError("invalid clock")
    catalog=projects.read_catalog(config,review)
    alerts=[]
    with reader(review) as db:
        replay=queue(db,catalog,now)
    if not replay["initialized"]:
        alerts.append({"code":"replay_queue_uninitialized"})
    else:
        for field,code in (("pending_expired_not_reconciled","expired_pending"),
                           ("running_overdue","overdue_running"),
                           ("active_rows_outside_current_catalog","stale_catalog_queue_rows")):
            if replay[field]:
                alerts.append({"code":code,"count":replay[field]})
        if replay["stored_states"]["pending"]>QUEUE_LIMIT or replay["stored_states"]["running"]>1:
            alerts.append({"code":"replay_queue_ceiling_exceeded"})
    rows=[]
    for project in sorted(catalog.values(),key=lambda p:p.id):
        try:
            item=inspect_project(project,now)
        except (OSError,ValueError,sqlite3.Error,TypeError):
            rows.append({"project_id":project.id,"status":"unavailable"})
            alerts.append({"code":"project_inspection_unavailable","project_id":project.id})
            continue
        rows.append(item)
        workers=item["workers"]
        if workers is not None:
            for field,code in (("issued_expired_not_reconciled","expired_worker_leases"),
                               ("duplicate_live_jobs","duplicate_live_job_leases"),
                               ("live_leases_without_active_generation","inactive_worker_generation_leases")):
                if workers[field]:
                    alerts.append({"code":code,"project_id":project.id,"count":workers[field]})
            if workers["issued_unexpired"]>LEASE_LIMIT:
                alerts.append({"code":"worker_lease_ceiling_exceeded","project_id":project.id})
    return {"version":VERSION,"observed_at":now,"status":"attention" if alerts else "observed",
            "replay_queue":replay,"projects":rows,"alerts":alerts,
            "fresh_kernel_replay":False,"worker_heartbeat_observed":False,
            "independent_review":False,
            "scope":"local stored operational metadata; separate database snapshots"}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review-db",type=Path,required=True)
    p.add_argument("--project-config",type=Path,required=True)
    p.add_argument("--approve-local-inspection",action="store_true")
    a=p.parse_args(argv)
    if not a.approve_local_inspection:
        p.error("explicit local inspection approval required")
    try:
        result=snapshot(a.review_db,a.project_config)
    except (OSError,ValueError,TypeError,sqlite3.Error,RecursionError):
        print(json.dumps({"version":VERSION,"status":"unavailable"},sort_keys=True))
        return 1
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 2 if result["alerts"] else 0


if __name__=="__main__":
    raise SystemExit(main())
