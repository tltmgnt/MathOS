"""Project queue policy with actual sessions/stores; replay adapter mocked here."""
import json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import pytest
from app import create_app,write_db,read_db
from test_project_access import stores,login,membership,API
import project_replay as q

def submit(c,headers,record,project="alpha"):
    return c.post(f"{API}/{project}/replay-requests/{record}",headers=headers)

def url(rid,project="alpha"):
    return f"{API}/{project}/replay-requests/{rid}"

def grant(c,users):
    _,alice,bob=users
    h=login(c,"admin@example.org")
    assert c.post(membership("alpha",alice,"grant"),headers=h).status_code==200
    assert c.post(membership("beta",bob,"grant"),headers=h).status_code==200
    return h

def test_scoped_submission_cancel_and_operator_receipt(stores):
    from mathos.research import local_replay
    review,config,_,paths,ids,users=stores
    before=[p.read_bytes() for p in paths]
    with TestClient(create_app(review,project_config=config)) as c:
        assert submit(c,{},ids[0]).status_code==401
        grant(c,users)
        h=login(c,"alice@example.org")
        assert submit(c,{},ids[0]).status_code==403
        assert submit(c,h,ids[1],"beta").status_code==404
        assert submit(c,h,ids[1]).status_code==404
        with patch.object(local_replay,"run_bounded") as run:
            res=submit(c,h,ids[0])
            assert res.status_code==202
            item=res.json()
            assert item["execution_started"] is False and item["state"]=="pending"
            assert res.headers["cache-control"]=="private, no-store"
            run.assert_not_called()
        rid=item["id"]
        assert submit(c,h,ids[0]).status_code==409
        assert c.get(url(rid)).json()["state"]=="pending"
        assert c.get(API+"/alpha/replay-requests").json()["requests"][0]["id"]==rid
        login(c,"bob@example.org")
        assert c.get(url(rid)).status_code==404
        assert c.get(url(rid,"beta")).status_code==404
        with pytest.raises(ValueError):
            q.execute(review,config,rid)
        def runner(fixed,path,**kwargs):
            assert path==paths[0]
            plan=local_replay._read_request(fixed)
            assert plan["body"]["record_id"]==ids[0]
            return local_replay._receipt(plan,"unavailable")
        with patch.object(local_replay,"run_bounded",side_effect=runner) as run:
            r=q.execute(review,config,rid,approved=True)
            assert r["state"]=="finished"
            assert r["receipt"]["body"]["local_receipt"]["body"]["status"]=="unavailable"
            assert q.execute(review,config,rid,approved=True)["execution_started"] is False
            assert run.call_count==1
        h=login(c,"alice@example.org")
        item=c.get(url(rid)).json()
        assert item["receipt"]["body"]["project_id"]=="alpha"
        assert item["receipt"]["body"]["independent_review"] is False
        assert item["receipt"]["body"]["local_receipt"]["body"]["fresh_kernel_replay"] is False
        second=submit(c,h,ids[0]).json()["id"]
        assert c.post(url(second)+"/cancel",headers=h).status_code==200
        assert q.execute(review,config,second,approved=True)["execution_started"] is False
    assert [p.read_bytes() for p in paths]==before

def test_revoked_regranted_expired_and_replaced_requests(stores):
    from mathos.research import local_replay
    review,config,body,paths,ids,users=stores
    _,alice,_=users
    with TestClient(create_app(review,project_config=config)) as c:
        grant(c,users)
        h=login(c,"alice@example.org")
        rid=submit(c,h,ids[0]).json()["id"]
        admin=login(c,"admin@example.org")
        assert c.post(membership("alpha",alice,"revoke"),headers=admin).status_code==200
        assert c.post(membership("alpha",alice,"grant"),headers=admin).status_code==200
        h=login(c,"alice@example.org")
        assert c.get(url(rid)).status_code==404
        with patch.object(local_replay,"run_bounded") as run:
            # Revocation invalidates pending work immediately, not at operator pickup.
            with read_db(review) as db:
                assert db.execute("SELECT state FROM research_project_replay WHERE id=?",(rid,)).fetchone()[0]=="invalidated"
            assert not q.execute(review,config,rid,approved=True)["execution_started"]
            expired=submit(c,h,ids[0]).json()["id"]
            with write_db(review) as db:
                db.execute("UPDATE research_project_replay SET expires_at=0 WHERE id=?",(expired,))
            assert not q.execute(review,config,expired,approved=True)["execution_started"]
            replaced=submit(c,h,ids[0]).json()["id"]
            body["projects"][0]["generation"]="6"*32
            config.write_text(json.dumps(body))
            assert not q.execute(review,config,replaced,approved=True)["execution_started"]
            run.assert_not_called()
    with read_db(review) as db:
        states={r["id"]:r["state"] for r in db.execute("SELECT id,state FROM research_project_replay")}
        assert states[rid]=="invalidated" and states[expired]=="expired" and states[replaced]=="invalidated"

def test_revocation_during_execution_and_abandoned_running(stores):
    from mathos.research import local_replay
    review,config,_,paths,ids,users=stores
    _,alice,_=users
    with TestClient(create_app(review,project_config=config)) as c:
        admin=grant(c,users)
        with TestClient(c.app) as peer:
            h=login(peer,"alice@example.org")
            rid=submit(peer,h,ids[0]).json()["id"]
            def runner(fixed,path,**kwargs):
                assert c.post(membership("alpha",alice,"revoke"),headers=admin).status_code==200
                return local_replay._receipt(local_replay._read_request(fixed),"unavailable")
            with patch.object(local_replay,"run_bounded",side_effect=runner):
                r=q.execute(review,config,rid,approved=True)
                assert r["state"]=="invalidated" and r["receipt"] is None
            assert peer.get(url(rid)).status_code==404
            assert c.post(membership("alpha",alice,"grant"),headers=admin).status_code==200
            pending=submit(peer,h,ids[0]).json()["id"]
            with write_db(review) as db:
                db.execute("UPDATE research_project_replay SET state='running' WHERE id=?",(pending,))
            with pytest.raises(ValueError):
                q.abandon(review,config,pending)
            assert q.abandon(review,config,pending,approved=True)["state"]=="abandoned"
            assert peer.get(url(pending)).json()["state"]=="abandoned"


def test_actual_local_subprocess_unavailable_receipt(stores,monkeypatch):
    # CI runs from the app folder; the approved CLI runs from repository root.
    monkeypatch.chdir(Path(__file__).resolve().parents[3])
    review,config,_,paths,ids,users=stores
    with TestClient(create_app(review,project_config=config)) as c:
        grant(c,users)
        h=login(c,"alice@example.org")
        rid=submit(c,h,ids[0]).json()["id"]
        # Real existing bounded runner, no Lean backend authorized or installed
        # by this test. This is an unavailable outcome, not a kernel proof.
        result=q.execute(review,config,rid,approved=True)
        assert result["state"]=="finished"
        assert result["receipt"]["body"]["local_receipt"]["body"]["status"]=="unavailable"
        assert c.get(url(rid)).json()["receipt"]==result["receipt"]
