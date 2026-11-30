"""Project workspace authorization and combined staging regression."""
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app import create_app
import staging
from test_project_access import stores,login,membership,API,PW

ADMIN="/api/research/v2/admin/projects"


def test_workspace_and_bounded_admin_roster(stores):
    review,config,_,paths,ids,users=stores
    admin,alice,bob=users
    with TestClient(create_app(review,project_config=config)) as c:
        assert c.get("/research/projects").status_code==401
        assert c.get("/static/projects.html").status_code==404
        assert c.get(ADMIN).status_code==401
        login(c,"alice@example.org")
        assert c.get("/api/me").json()["research_mode"]=="projects"
        assert c.get("/api/me").headers["cache-control"]=="private, no-store"
        assert c.get("/research/projects").status_code==200
        assert c.get(ADMIN).status_code==403
        assert c.get(ADMIN+"/alpha/members").status_code==403
        h=login(c,"admin@example.org")
        assert c.get(ADMIN).json()["projects"]==["alpha","beta"]
        assert c.get(API+"/alpha/status").status_code==404
        assert c.post(membership("alpha",alice,"grant"),headers=h).status_code==200
        p=c.get(ADMIN+"/alpha/members",params={"limit":1}).json()
        assert len(p["accounts"])==1 and p["next_after"]
        p2=c.get(ADMIN+"/alpha/members",params={"after":p["next_after"],"limit":50}).json()
        accounts={int(x["user_id"]):x for x in p["accounts"]+p2["accounts"]}
        assert accounts[alice]["membership"]=="granted"
        assert accounts[bob]["membership"]=="none"
        assert "email" not in accounts[alice] and "binding" not in accounts[alice]
        assert c.get(ADMIN+"/alpha/members?limit=51").status_code==422
        assert c.get(ADMIN+"/unknown/members").status_code==404
        assert c.get(ADMIN+"/alpha/members").headers["cache-control"]=="private, no-store"
    # Existing grants become stale when the catalog generation changes.
    body=json.loads(config.read_text())
    body["projects"][0]["generation"]="5"*32
    config.write_text(json.dumps(body))
    with TestClient(create_app(review,project_config=config)) as c:
        login(c,"admin@example.org")
        rows=c.get(ADMIN+"/alpha/members").json()["accounts"]
        assert next(r for r in rows if r["user_id"]==str(alice))["membership"]=="stale"
    with TestClient(create_app(review,research_db=paths[0])) as c:
        login(c,"admin@example.org")
        assert c.get("/research/projects").status_code==503
        assert c.get("/api/me").json()["research_mode"]=="legacy"


def test_staging_project_config_and_binding_change(stores,tmp_path):
    review,config,body,paths,ids,users=stores
    cfg=staging.Config(review,None,8765,config)
    assert staging.preflight(cfg)["project_configured"] is True
    path=tmp_path/"stage.json"
    path.write_text(json.dumps({"version":staging.VERSION,"profile":"local-staging",
        "review_db":str(review),"research_db":None,"port":8765,"project_config":str(config)}))
    assert staging.read_config(path)==cfg
    with pytest.raises(ValueError):
        staging.preflight(staging.Config(review,paths[0],8765,config))
    import asyncio,httpx
    app=staging.create_staging_app(cfg)
    async def run():
        transport=httpx.ASGITransport(app=app,client=("127.0.0.1",12345))
        async with httpx.AsyncClient(transport=transport,base_url="http://127.0.0.1:8765") as c:
            assert (await c.get("/healthz/ready")).status_code==200
            assert (await c.get("/research/projects")).status_code==401
            assert (await c.post("/api/login",json={"email":"admin@example.org","password":PW})).status_code==200
            assert (await c.get(ADMIN)).status_code==200
            assert (await c.get("/api/research/v1/status")).status_code==503
            body["projects"][0]["generation"]="4"*32
            config.write_text(json.dumps(body))
            r=await c.get("/healthz/ready")
            assert r.status_code==503 and str(config) not in r.text
            assert (await c.get("/healthz/live")).status_code==200
    asyncio.run(run())
