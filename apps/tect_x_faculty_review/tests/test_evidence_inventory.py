"""Local evidence inspection: real storage contract, simulated kernel only."""
from pathlib import Path
import json
import sqlite3
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from app import create_app, create_user, DEFAULT_SEED, SOURCE_DOCX, init_db

PW = "EvidenceInspectionTest2026!"
URI = "/api/research/v1/evidence"


@pytest.fixture()
def evidence_store(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    from remetheon.memory.theorem_memory import TheoremMemory
    from remetheon.memory.universal_ir import obligation
    def graph(*nodes):
        return {"nodes": list(nodes), "root": len(nodes)-1}
    goal = graph({"op":"const","name":"True"})
    term = graph({"op":"const","name":"True.intro"})
    arrow = graph({"op":"const","name":"True"},{"op":"arrow","left":0,"right":0})
    identity = graph({"op":"const","name":"True"},{"op":"var","binder":0},
                     {"op":"lambda","binder":0,"domain":0,"body":1})
    def simulated(goal, **kwargs):
        return {**obligation(goal), "status": "kernel_checked"}
    research = tmp_path / "research.sqlite"
    with patch("remetheon.memory.general_theorem.check", side_effect=simulated):
        memory = TheoremMemory(research)
        a = memory.admit(goal, {"kind":"term","term":term})
        f = memory.admit(arrow, {"kind":"term","term":identity})
        b = memory.compose(goal, f, [a])
        memory.quarantine(a, "test withdrawal")
        memory.close()
    review = tmp_path / "review.sqlite"
    init_db(review, DEFAULT_SEED)
    create_user(review, "admin@example.org", "Admin", PW, "admin")
    create_user(review, "reviewer@example.org", "Reviewer", PW, "reviewer")
    return research, review, a, f, b


def login(client, email):
    assert client.post("/api/login", json={"email":email,"password":PW}).status_code == 200


def test_evidence_auth_paging_and_references(evidence_store):
    research, review, a, f, b = evidence_store
    before = research.read_bytes()
    with TestClient(create_app(review, DEFAULT_SEED, SOURCE_DOCX, research_db=research)) as client:
        for url in (URI, URI+"/"+b, "/research/evidence"):
            assert client.get(url).status_code == 401
        assert client.get("/static/evidence.html").status_code == 404
        login(client, "reviewer@example.org")
        assert client.get(URI).status_code == 403
        assert client.get(URI+"/"+b).status_code == 403
        assert client.get("/research/evidence").status_code == 403
        login(client, "admin@example.org")
        assert client.get("/research/evidence").status_code == 200
        response = client.get(URI, params={"limit":2})
        assert response.headers["cache-control"] == "private, no-store"
        page = response.json()
        first = [r["record_id"] for r in page["records"]]
        assert first == sorted([a,f,b])[:2]
        last = client.get(URI, params={"after":page["next_after"],"limit":2}).json()
        assert first+[r["record_id"] for r in last["records"]] == sorted([a,f,b])
        assert last["next_after"] is None
        res = client.get(URI+"/"+b)
        assert res.status_code == 200
        data = res.json()
        assert data["content_identity_matches"] is True
        assert data["fresh_kernel_replay"] is False
        assert data["goal_identity_rederived"] is False
        assert data["transitive_dependencies_checked"] is False
        assert data["direct_dependency_index_matches"] is True
        assert data["record"]["directly_quarantined"] is False
        refs = {r["record_id"]:r for r in data["direct_dependencies"]}
        assert refs[a]["directly_quarantined"] is True
        assert refs[f]["directly_quarantined"] is False
        assert client.get(URI+"/"+a).json()["record"]["directly_quarantined"] is True
        assert client.get(URI+"/"+("0"*64)).status_code == 404
        assert client.get(URI+"/bad").status_code == 422
        assert client.get(URI,params={"limit":51}).status_code == 422
        assert client.get(URI,params={"after":"bad"}).status_code == 422
        assert client.get(URI,params={"path":str(review)}).json()["initialized"] is True
    assert research.read_bytes() == before


def test_evidence_index_and_body_tamper(evidence_store):
    research, review, a, f, b = evidence_store
    with TestClient(create_app(review, DEFAULT_SEED, SOURCE_DOCX, research_db=research)) as client:
        login(client,"admin@example.org")
        with sqlite3.connect(research) as db:
            db.execute("DELETE FROM theorem_dependency WHERE parent=? AND child=?", (b,a))
        result=client.get(URI+"/"+b).json()
        assert result["direct_dependency_index_matches"] is False
        assert a in [r["record_id"] for r in result["direct_dependencies"]]
        with sqlite3.connect(research) as db:
            raw=db.execute("SELECT body FROM theorem_record WHERE id=?", (b,)).fetchone()[0]
            body=json.loads(raw)
            body["dependencies"]=[]
            db.execute("UPDATE theorem_record SET body=? WHERE id=?", (json.dumps(body),b))
        response=client.get(URI+"/"+b)
        assert response.status_code == 503
        assert str(research) not in response.text
        assert response.headers["cache-control"] == "private, no-store"


def test_evidence_disabled_and_missing_schema(evidence_store, tmp_path):
    research, review, a, f, b = evidence_store
    with TestClient(create_app(review, DEFAULT_SEED, SOURCE_DOCX)) as client:
        login(client,"admin@example.org")
        assert client.get(URI).status_code == 503
    empty=tmp_path/"empty.sqlite"
    sqlite3.connect(empty).close()
    with TestClient(create_app(review, DEFAULT_SEED, SOURCE_DOCX, research_db=empty)) as client:
        login(client,"admin@example.org")
        assert client.get(URI).json()["initialized"] is False
        assert client.get(URI+"/"+b).status_code == 404
        with sqlite3.connect(empty) as db:
            db.execute("CREATE TABLE theorem_record(id TEXT)")
        assert client.get(URI).status_code == 503
