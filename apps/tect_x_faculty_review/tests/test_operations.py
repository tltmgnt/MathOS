"""Actual project stores and queue metadata; no worker execution."""
import json
import sqlite3
import time
from fastapi.testclient import TestClient
import pytest
from app import create_app,write_db
from test_project_access import stores,login,membership,API
import operations as ops


def test_operational_snapshot_read_only_and_no_secret_fields(stores,capsys):
    review,config,body,paths,ids,users=stores
    with TestClient(create_app(review,project_config=config)) as c:
        admin=login(c,"admin@example.org")
        c.post(membership("alpha",users[1],"grant"),headers=admin).raise_for_status()
        h=login(c,"alice@example.org")
        item=c.post(API+"/alpha/replay-requests/"+ids[0],headers=h).json()
    before=[p.read_bytes() for p in [review,*paths]]
    result=ops.snapshot(review,config)
    assert result["status"]=="observed"
    assert result["replay_queue"]["pending_unexpired"]==1
    assert len(result["projects"])==2
    assert result["projects"][0]["stored_records"]==1
    assert result["projects"][0]["workers"] is None
    assert not result["worker_heartbeat_observed"] and not result["fresh_kernel_replay"]
    assert [p.read_bytes() for p in [review,*paths]]==before
    raw=json.dumps(result)
    for secret in (str(review),str(paths[0]),ids[0],item["id"],"alice@example.org"):
        assert secret not in raw
    args=["--review-db",str(review),"--project-config",str(config)]
    with pytest.raises(SystemExit):
        ops.main(args)
    assert ops.main(args+["--approve-local-inspection"])==0
    assert json.loads(capsys.readouterr().out)["status"]=="observed"


def test_expired_overdue_stale_and_lease_alerts(stores):
    from remetheon.memory.theorem_memory import TheoremMemory
    from mathos.research.research_acceleration import GapAgenda
    from mathos.research.managed_workers import ManagedWorkers
    review,config,body,paths,ids,users=stores
    with TestClient(create_app(review,project_config=config)) as c:
        admin=login(c,"admin@example.org")
        for uid in users[1:]:
            c.post(membership("alpha",uid,"grant"),headers=admin).raise_for_status()
        h=login(c,"alice@example.org")
        pending=c.post(API+"/alpha/replay-requests/"+ids[0],headers=h).json()["id"]
        h=login(c,"bob@example.org")
        running=c.post(API+"/alpha/replay-requests/"+ids[0],headers=h).json()["id"]
    now=int(time.time())
    with write_db(review) as db:
        db.execute("UPDATE research_project_replay SET expires_at=? WHERE id=?",(now-1,pending))
        db.execute("UPDATE research_project_replay SET state='running',started_at=? WHERE id=?",(now-181,running))
    memory=TheoremMemory(paths[0])
    try:
        agenda=GapAgenda(memory)
        job=agenda.submit("Navier-Stokes","weak_compactness",{"nodes":[{"op":"const","name":"True"}],"root":0})
        reg=ManagedWorkers(agenda)
        key=bytes(range(32))
        reg.register("fixture-worker",key)
        reg.issue(job,"fixture-worker",key,actions=1,lifetime=1,now=now-2)
    finally:
        memory.close()
    body["projects"][0]["generation"]="9"*32
    config.write_text(json.dumps(body))
    before=[p.read_bytes() for p in [review,*paths]]
    result=ops.snapshot(review,config,now=now)
    codes={x["code"] for x in result["alerts"]}
    assert {"expired_pending","overdue_running","stale_catalog_queue_rows","expired_worker_leases"}<=codes
    assert result["replay_queue"]["active_rows_outside_current_catalog"]==2
    assert result["projects"][0]["workers"]["issued_expired_not_reconciled"]==1
    assert result["status"]=="attention"
    assert [p.read_bytes() for p in [review,*paths]]==before


def test_invalid_catalog_and_partial_registry(stores,capsys):
    review,config,body,paths,ids,users=stores
    create_app(review,project_config=config)
    with sqlite3.connect(paths[0]) as db:
        db.execute("CREATE TABLE managed_worker_generation(worker TEXT)")
    result=ops.snapshot(review,config)
    assert result["projects"][0]=={"project_id":"alpha","status":"unavailable"}
    args=["--review-db",str(review),"--project-config",str(config),"--approve-local-inspection"]
    assert ops.main(args)==2
    assert str(paths[0]) not in capsys.readouterr().out
    config.write_text("{}")
    assert ops.main(args)==1
    assert json.loads(capsys.readouterr().out)["status"]=="unavailable"
