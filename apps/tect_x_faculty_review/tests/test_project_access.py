"""Actual session/project authorization and separate stores; simulated kernel setup only."""
import json
import os
from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from app import create_app, create_user, init_db, DEFAULT_SEED, read_db, cli
import project_access as projects

pytestmark=pytest.mark.skipif(os.name!="posix",reason="private POSIX project stores")
PW="ProjectBoundaryTest2026!"
API="/api/research/v2/projects"


@pytest.fixture
def stores(tmp_path,monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    for key in ("TECTX_PUBLIC_URL","TECTX_ALLOWED_HOSTS","TECTX_HTTPS_ONLY"):
        monkeypatch.delenv(key,raising=False)
    from remetheon.memory.theorem_memory import TheoremMemory
    from remetheon.memory.universal_ir import obligation
    root=tmp_path/"private"
    root.mkdir(mode=0o700)
    review=root/"review.sqlite"
    init_db(review,DEFAULT_SEED)
    admin=create_user(review,"admin@example.org","Admin",PW,"admin")
    alice=create_user(review,"alice@example.org","Alice",PW,"reviewer")
    bob=create_user(review,"bob@example.org","Bob",PW,"editor")
    review.chmod(0o600)
    truth={"nodes":[{"op":"const","name":"True"}],"root":0}
    arrow={"nodes":[{"op":"const","name":"True"},{"op":"arrow","left":0,"right":0}],"root":1}
    term={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
    ident={"nodes":[{"op":"const","name":"True"},{"op":"var","binder":0},
                     {"op":"lambda","binder":0,"domain":0,"body":1}],"root":2}
    paths=[root/"alpha.sqlite",root/"beta.sqlite"]
    ids=[]
    with patch("remetheon.memory.general_theorem.check",side_effect=lambda g,**kw:
               {**obligation(g),"status":"kernel_checked"}):
        for path,goal,proof in zip(paths,(truth,arrow),(term,ident)):
            m=TheoremMemory(path)
            ids.append(m.admit(goal,{"kind":"term","term":proof}))
            m.close()
            path.chmod(0o600)
    config=root/"projects.json"
    body={"version":projects.VERSION,"projects":[
        {"id":"alpha","generation":"1"*32,"database":str(paths[0])},
        {"id":"beta","generation":"2"*32,"database":str(paths[1])}]}
    config.write_text(json.dumps(body))
    config.chmod(0o600)
    return review,config,body,paths,ids,(admin,alice,bob)


def login(client,email):
    r=client.post("/api/login",json={"email":email,"password":PW})
    assert r.status_code==200
    return {"X-CSRF-Token":r.json()["csrf"]}


def membership(project,user,action):
    return f"{API}/{project}/members/{user}/{action}"


def test_membership_no_implicit_admin_access_and_store_isolation(stores):
    review,config,_,paths,ids,users=stores
    admin,alice,bob=users
    before=[p.read_bytes() for p in paths]
    with TestClient(create_app(review,project_config=config)) as c:
        assert c.get(API).status_code==401
        h=login(c,"admin@example.org")
        assert c.get(API).json()["projects"]==[]
        assert c.get(API+"/alpha/status").status_code==404
        assert c.post(membership("alpha",alice,"grant")).status_code==403
        assert c.post(membership("alpha",alice,"grant"),headers=h).json()["changed"]
        assert not c.post(membership("alpha",alice,"grant"),headers=h).json()["changed"]
        assert c.post(membership("beta",bob,"grant"),headers=h).status_code==200
        assert c.get("/api/research/v1/status").status_code==503
        assert c.post("/api/research/v1/replay-requests/"+ids[0],headers=h).status_code==503
        h=login(c,"alice@example.org")
        r=c.get(API)
        assert r.json()["projects"]==[{"id":"alpha","access":"read"}]
        assert r.headers["cache-control"]=="private, no-store"
        for suffix in ("/status","/history","/evidence","/evidence/"+ids[1]):
            r=c.get(API+"/beta"+suffix)
            assert r.status_code==404 and r.headers["cache-control"]=="private, no-store"
        assert c.get(API+"/unknown/status").status_code==404
        assert c.get(API+"/alpha/status").json()["counts"]["stored_theorem_records"]==1
        assert c.get(API+"/alpha/history").json()["history_initialized"] is False
        assert [x["record_id"] for x in c.get(API+"/alpha/evidence",
               params={"path":str(paths[1]),"project_id":"beta","user_id":bob}).json()["records"]]==[ids[0]]
        assert c.get(API+"/alpha/evidence/"+ids[0]).json()["fresh_kernel_replay"] is False
        assert c.get(API+"/alpha/evidence/"+ids[1]).status_code==404
        assert c.post(membership("beta",alice,"grant"),headers=h).status_code==403
        # Project replay submission is now enabled, but cannot cross project boundaries.
        assert c.post(API+"/beta/replay-requests/"+ids[1],headers=h).status_code==404
        r=c.post(API+"/alpha/replay-requests/"+ids[0],headers=h)
        assert r.status_code==202 and r.json()["execution_started"] is False
        assert c.post(API+"/alpha/replay-requests/"+r.json()["id"]+"/cancel",headers=h).status_code==200
        login(c,"bob@example.org")
        assert c.get(API+"/alpha/status").status_code==404
        assert c.get(API+"/beta/evidence/"+ids[1]).status_code==200
        # Keep Alice's old session open across an administrator revocation.
        with TestClient(c.app) as peer:
            login(peer,"alice@example.org")
            h=login(c,"admin@example.org")
            assert c.post(membership("alpha",alice,"revoke"),headers=h).json()["changed"]
            assert peer.get(API+"/alpha/status").status_code==404
            assert peer.get(API).json()["projects"]==[]
    with read_db(review) as con:
        rows=con.execute("SELECT actor_id,subject_id,action FROM research_project_access_event ORDER BY seq").fetchall()
        assert [tuple(r) for r in rows]==[(admin,alice,"grant"),(admin,bob,"grant"),(admin,alice,"revoke")]
    assert [p.read_bytes() for p in paths]==before


def test_generation_restart_and_replacement(stores):
    review,config,body,paths,ids,users=stores
    _,alice,_=users
    with TestClient(create_app(review,project_config=config)) as c:
        h=login(c,"admin@example.org")
        c.post(membership("alpha",alice,"grant"),headers=h).raise_for_status()
    with TestClient(create_app(review,project_config=config)) as c:
        login(c,"alice@example.org")
        assert c.get(API+"/alpha/status").status_code==200
    body["projects"][0]["generation"]="3"*32
    config.write_text(json.dumps(body))
    with TestClient(create_app(review,project_config=config)) as c:
        login(c,"alice@example.org")
        assert c.get(API+"/alpha/status").status_code==404
        h=login(c,"admin@example.org")
        c.post(membership("alpha",alice,"grant"),headers=h).raise_for_status()
        login(c,"alice@example.org")
        backup=paths[0].with_suffix(".old")
        paths[0].rename(backup)
        paths[0].write_bytes(backup.read_bytes())
        paths[0].chmod(0o600)
        r=c.get(API+"/alpha/status")
        assert r.status_code==503 and str(paths[0]) not in r.text
    with TestClient(create_app(review,project_config=config)) as c:
        login(c,"alice@example.org")
        assert c.get(API+"/alpha/status").status_code==404


def test_catalog_validation_and_legacy_compatibility(stores,monkeypatch):
    review,config,body,paths,ids,users=stores
    with pytest.raises(ValueError):
        create_app(review,research_db=paths[0],project_config=config)
    with TestClient(create_app(review,research_db=paths[0])) as c:
        login(c,"admin@example.org")
        assert c.get(API).status_code==503
        assert c.get("/api/research/v1/status").status_code==200
    config.chmod(0o644)
    with pytest.raises(ValueError):
        projects.read_catalog(config,review)
    config.chmod(0o600)
    monkeypatch.setenv("TECTX_PUBLIC_URL","https://example.invalid")
    with pytest.raises(ValueError):
        create_app(review,project_config=config)
    monkeypatch.delenv("TECTX_PUBLIC_URL")
    original=json.dumps(body)
    for bad in (
        {**body,"unknown":True},
        {**body,"projects":[body["projects"][0],{**body["projects"][1],"database":str(paths[0])}]},
        {**body,"projects":[{**body["projects"][0],"database":str(review)}]},
        {**body,"projects":[{**body["projects"][0],"database":"relative.sqlite"}]},
    ):
        config.write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            projects.read_catalog(config,review)
    config.write_text(original)
    paths[0].chmod(0o644)
    with pytest.raises(ValueError):
        projects.read_catalog(config,review)
    paths[0].chmod(0o600)
    with pytest.raises(SystemExit):
        cli(["serve","--db",str(review),"--project-config",str(config),"--host","0.0.0.0"])
