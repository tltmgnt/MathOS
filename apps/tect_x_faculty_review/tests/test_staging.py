"""Local staging preflight, real SQLite dependencies, ASGI access boundaries."""
import asyncio
import json
import os
from pathlib import Path
import sqlite3

import httpx
import pytest

from app import init_db, create_user, DEFAULT_SEED
import staging

pytestmark=pytest.mark.skipif(os.name!="posix",reason="POSIX private staging")
PW="StagingOnlyExample2026!"
PORT=8765


@pytest.fixture
def config(tmp_path,monkeypatch):
    for key in ("TECTX_PUBLIC_URL","TECTX_ALLOWED_HOSTS","TECTX_HTTPS_ONLY"):
        monkeypatch.delenv(key,raising=False)
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    folder=tmp_path/"private"
    folder.mkdir(mode=0o700)
    review=folder/"review.sqlite"
    init_db(review,DEFAULT_SEED)
    create_user(review,"admin@example.org","Staging admin",PW,"admin")
    review.chmod(0o600)
    from remetheon.memory.theorem_memory import TheoremMemory
    research=folder/"research.sqlite"
    m=TheoremMemory(research)
    m.close()
    research.chmod(0o600)
    return staging.Config(review,research,PORT)


def test_read_only_preflight_and_private_permissions(config,monkeypatch):
    old_review=config.review_db.read_bytes()
    old_research=config.research_db.read_bytes()
    assert staging.preflight(config)["research_configured"] is True
    assert config.review_db.read_bytes()==old_review
    assert config.research_db.read_bytes()==old_research
    config.research_db.chmod(0o644)
    with pytest.raises(ValueError):
        staging.preflight(config)
    config.research_db.chmod(0o600)
    monkeypatch.setenv("TECTX_PUBLIC_URL","https://example.org")
    with pytest.raises(ValueError):
        staging.preflight(config)
    monkeypatch.delenv("TECTX_PUBLIC_URL")
    with pytest.raises(ValueError):
        staging.preflight(staging.Config(config.review_db,config.review_db,PORT))
    absent=config.review_db.parent/"absent.sqlite"
    with pytest.raises(OSError):
        staging.preflight(staging.Config(absent,None,PORT))
    assert not absent.exists()


def test_strict_config_and_approval(config,tmp_path,capsys):
    path=tmp_path/"config.json"
    obj={"version":staging.VERSION,"profile":"local-staging",
         "review_db":str(config.review_db),"research_db":str(config.research_db),"port":PORT}
    path.write_text(json.dumps(obj))
    assert staging.read_config(path)==config
    assert staging.main(["check","--config",str(path)])==0
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="ready"
    assert str(config.review_db) not in json.dumps(result)
    with pytest.raises(SystemExit):
        staging.main(["serve","--config",str(path)])
    for bad in ({**obj,"host":"0.0.0.0"},{**obj,"profile":"production"},
                {**obj,"review_db":"relative.sqlite"},{**obj,"port":True},
                {**obj,"provider_key":"not-supported"}):
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            staging.read_config(path)
    path.write_text(json.dumps(obj)[:-1]+',"port":8766}')
    with pytest.raises(ValueError):
        staging.read_config(path)


def test_loopback_health_authenticated_routes_and_failure(config):
    app=staging.create_staging_app(config)
    async def exercise():
        transport=httpx.ASGITransport(app=app,client=("127.0.0.1",12345))
        async with httpx.AsyncClient(transport=transport,base_url=f"http://127.0.0.1:{PORT}") as c:
            for route,status in (("/healthz/live","live"),("/healthz/ready","ready")):
                r=await c.get(route)
                assert r.status_code==200 and r.json()=={"version":staging.VERSION,"status":status}
                assert r.headers["cache-control"]=="private, no-store"
            for route in ("/api/research/v1/status","/api/scholar/v1/course","/research/evidence"):
                assert (await c.get(route)).status_code==401
            r=await c.post("/api/login",json={"email":"admin@example.org","password":PW})
            assert r.status_code==200
            csrf=r.json()["csrf"]
            assert r.headers["cache-control"]=="private, no-store"
            assert (await c.get("/api/research/v1/status")).status_code==200
            assert (await c.get("/api/scholar/v1/course")).status_code==200
            assert (await c.get("/healthz/ready",headers={"host":"evil.example"})).status_code==403
            for header in ("forwarded","x-forwarded-for","x-real-ip"):
                assert (await c.get("/healthz/ready",headers={header:"127.0.0.1"})).status_code==403
            assert (await c.post("/api/logout",headers={"X-CSRF-Token":csrf})).status_code==200
            config.research_db.rename(config.research_db.with_suffix(".missing"))
            r=await c.get("/healthz/ready")
            assert r.status_code==503 and r.json()["status"]=="not_ready"
            assert r.headers["cache-control"]=="private, no-store"
            assert str(config.research_db) not in r.text
            assert (await c.get("/healthz/live")).status_code==200
        remote=httpx.ASGITransport(app=app,client=("192.0.2.1",12345))
        async with httpx.AsyncClient(transport=remote,base_url=f"http://127.0.0.1:{PORT}") as c:
            assert (await c.get("/healthz/live")).status_code==403
            assert (await c.get("/")).status_code==403
    asyncio.run(exercise())


def test_review_only_and_wrong_schema(config):
    review_only=staging.Config(config.review_db,None,PORT)
    assert staging.preflight(review_only)["research_configured"] is False
    wrong=config.review_db.parent/"wrong.sqlite"
    with sqlite3.connect(wrong) as db:
        db.execute("CREATE TABLE wrong(id INTEGER)")
    wrong.chmod(0o600)
    with pytest.raises(sqlite3.Error):
        staging.preflight(staging.Config(config.review_db,wrong,PORT))


def test_launcher_fixed_local_runtime(config,tmp_path,monkeypatch):
    path=tmp_path/"config.json"
    path.write_text(json.dumps({"version":staging.VERSION,"profile":"local-staging",
        "review_db":str(config.review_db),"research_db":None,"port":PORT}))
    import uvicorn
    called=[]
    monkeypatch.setattr(uvicorn,"run",lambda app,**kw: called.append((app,kw)))
    old=os.umask(0o077)
    try:
        assert staging.main(["serve","--config",str(path),"--approve-local-staging"])==0
    finally:
        os.umask(old)
    assert len(called)==1
    app,kw=called[0]
    assert isinstance(app,staging.LocalBoundary)
    assert kw["host"]=="127.0.0.1" and kw["port"]==PORT and kw["workers"]==1
    assert kw["proxy_headers"] is False and kw["access_log"] is False
    assert kw["ws"]=="none" and kw["reload"] is False
    assert kw["limit_concurrency"]==16 and kw["timeout_graceful_shutdown"]==30
