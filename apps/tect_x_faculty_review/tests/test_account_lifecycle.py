"""Local account changes using real sessions, queue, and private stores."""
from fastapi.testclient import TestClient
import pytest
from app import create_app,read_db,create_user
from test_project_access import stores,login,membership,API,PW
import account_lifecycle as life

NEW="SyntheticNewPassword2026!"


def test_disable_reset_reactivate(stores):
    review,config,body,paths,ids,users=stores
    admin,alice,bob=users
    app=create_app(review,project_config=config)
    with TestClient(app) as c,TestClient(app) as peer:
        h=login(c,"admin@example.org")
        assert c.post(membership("alpha",alice,"grant"),headers=h).status_code==200
        ah=login(peer,"alice@example.org")
        request=peer.post(API+"/alpha/replay-requests/"+ids[0],headers=ah)
        assert request.status_code==202
        rid=request.json()["id"]
        # Clients remain open to test old cookies; actual operators stop writers.
        before=paths[0].read_bytes()
        with pytest.raises(ValueError):
            life.apply(review,alice,"disable")
        result=life.apply(review,alice,"disable",approved=True)
        assert result["disabled"] and result["sessions_revoked"]==1
        assert result["memberships_removed"]==1 and result["pending_replays_invalidated"]==1
        assert peer.get("/api/me").json()["signed_in"] is False
        assert peer.get(API+"/alpha/status").status_code==401
        assert peer.post("/api/login",json={"email":"alice@example.org","password":PW}).status_code==401
        assert c.post(membership("alpha",alice,"grant"),headers=h).status_code==404
        with read_db(review) as db:
            assert db.execute("SELECT state FROM research_project_replay WHERE id=?",(rid,)).fetchone()[0]=="invalidated"
        with pytest.raises(ValueError):
            life.apply(review,alice,"reset-password",approved=True,password=NEW)
        life.apply(review,alice,"reactivate",approved=True,password=NEW)
        assert peer.post("/api/login",json={"email":"alice@example.org","password":NEW}).status_code==200
        assert peer.get(API+"/alpha/status").status_code==404
        assert c.post(membership("alpha",alice,"grant"),headers=h).status_code==200
        assert peer.get(API+"/alpha/status").status_code==200
        life.apply(review,alice,"reset-password",approved=True,password=PW)
        assert peer.get("/api/me").json()["signed_in"] is False
        assert peer.post("/api/login",json={"email":"alice@example.org","password":NEW}).status_code==401
        assert peer.post("/api/login",json={"email":"alice@example.org","password":PW}).status_code==200
        assert peer.get(API+"/alpha/status").status_code==404
        assert paths[0].read_bytes()==before
    with read_db(review) as db:
        rows=db.execute("SELECT actor_id,details_json FROM events WHERE action='ACCOUNT_LIFECYCLE'").fetchall()
        assert len(rows)==3 and all(row[0] is None for row in rows)
        assert all(NEW not in row[1] and PW not in row[1] for row in rows)


def test_last_admin_and_session_revocation(stores):
    review,config,_,paths,ids,users=stores
    admin,alice,_=users
    app=create_app(review,project_config=config)
    with TestClient(app) as c,TestClient(app) as peer:
        h=login(c,"admin@example.org")
        with pytest.raises(ValueError):
            life.apply(review,admin,"disable",approved=True)
        c.post(membership("alpha",alice,"grant"),headers=h).raise_for_status()
        login(peer,"alice@example.org")
        assert life.apply(review,alice,"revoke-sessions",approved=True)["sessions_revoked"]==1
        assert peer.get("/api/me").json()["signed_in"] is False
        login(peer,"alice@example.org")
        assert peer.get(API+"/alpha/status").status_code==200
        second=create_user(review,"second@example.org","Second admin",NEW,"admin")
        life.apply(review,admin,"disable",approved=True)
        assert c.get("/api/me").json()["signed_in"] is False
        with pytest.raises(ValueError):
            life.apply(review,second,"disable",approved=True)
        with pytest.raises(SystemExit):
            life.main(["disable","--db",str(review),"--user-id",str(second)])
