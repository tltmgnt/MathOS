"""Recovery drills with actual faculty and theorem-memory SQLite stores."""
import json
import os
from pathlib import Path
import sqlite3
import stat
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from app import create_app, create_user, DEFAULT_SEED, SOURCE_DOCX, init_db, read_db

PW="LocalRecoveryTest2026!"
pytestmark=pytest.mark.skipif(os.name!="posix",reason="private POSIX recovery")


@pytest.fixture
def recovery(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    from mathos.research import operational_recovery
    return operational_recovery


def test_review_restore_revokes_old_credentials_and_preserves_rows(tmp_path,recovery):
    src=tmp_path/"review.sqlite"
    init_db(src,DEFAULT_SEED)
    create_user(src,"admin@example.org","Admin",PW,"admin")
    with TestClient(create_app(src,DEFAULT_SEED,SOURCE_DOCX)) as client:
        login=client.post("/api/login",json={"email":"admin@example.org","password":PW})
        assert login.status_code==200
        token=client.cookies.get("tectx_session")
        invite=client.post("/api/invitations",json={"email":"reviewer@example.org","role":"reviewer","days":7},
                           headers={"X-CSRF-Token":login.json()["csrf"]})
        assert invite.status_code==200
        invitation=invite.json()["invitation_url"].split("invite=")[1]
    before=src.read_bytes()
    bundle=tmp_path/"backup"
    manifest=recovery.backup(src,bundle,"review")
    assert stat.S_IMODE(bundle.stat().st_mode)==0o700
    for name in ("database.sqlite","manifest.json"):
        assert stat.S_IMODE((bundle/name).stat().st_mode)==0o600
    dest=tmp_path/"recovered.sqlite"
    receipt=recovery.restore(bundle,dest,"review")
    assert receipt["source_sha256"]==manifest["sha256"]
    assert receipt["sessions_revoked"]==1 and receipt["unused_invitations_revoked"]==1
    assert receipt["resume_authorized"] is False
    assert receipt["post_snapshot_revocation_reconciliation_required"] is True
    assert src.read_bytes()==before
    assert recovery._digest(bundle/"database.sqlite")[0]==manifest["sha256"]
    assert stat.S_IMODE(dest.stat().st_mode)==0o600
    with read_db(dest) as db:
        assert db.execute("SELECT count(*) FROM claims").fetchone()[0]==14
        assert db.execute("SELECT count(*) FROM users").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM sessions").fetchone()[0]==0
        assert db.execute("SELECT used_at FROM invitations").fetchone()[0] is not None
    with TestClient(create_app(dest,DEFAULT_SEED,SOURCE_DOCX)) as client:
        client.cookies.set("tectx_session",token)
        assert client.get("/api/dashboard").status_code==401
        assert client.post("/api/join",json={"token":invitation,"name":"Reviewer",
            "password":PW,"consent_to_review":True}).status_code!=200
        assert client.post("/api/login",json={"email":"admin@example.org","password":PW}).status_code==200
    with pytest.raises(FileExistsError):
        recovery.restore(bundle,dest,"review")
    with pytest.raises(FileExistsError):
        recovery.backup(src,bundle,"review")


def test_research_wal_snapshot_and_tamper_rejection(tmp_path,recovery):
    from remetheon.memory.theorem_memory import TheoremMemory
    from remetheon.memory.universal_ir import obligation
    src=tmp_path/"research.sqlite"
    mem=TheoremMemory(src)
    assert mem.db.execute("PRAGMA journal_mode=WAL").fetchone()[0]=="wal"
    mem.db.execute("PRAGMA wal_autocheckpoint=0")
    goal={"nodes":[{"op":"const","name":"True"}],"root":0}
    term={"nodes":[{"op":"const","name":"True.intro"}],"root":0}
    with patch("remetheon.memory.general_theorem.check",side_effect=lambda graph,**kw:
               {**obligation(graph),"status":"kernel_checked"}):
        rid=mem.admit(goal,{"kind":"term","term":term})
    mem.quarantine(rid,"test withdrawal")
    bundle=tmp_path/"research-backup"
    body=recovery.backup(src,bundle,"research")
    mem.close()
    dest=tmp_path/"restored.sqlite"
    receipt=recovery.restore(bundle,dest,"research")
    assert receipt["restored_sha256"]==body["sha256"]
    assert receipt["fresh_kernel_replay"] is False
    assert receipt["worker_key_rotation_required"] is True
    assert receipt["resume_authorized"] is False
    with sqlite3.connect(dest) as db:
        assert db.execute("SELECT id FROM theorem_record").fetchone()[0]==rid
        assert db.execute("SELECT id FROM theorem_quarantine").fetchone()[0]==rid
    wrong=tmp_path/"wrong.sqlite"
    with pytest.raises(ValueError):
        recovery.restore(bundle,wrong,"review")
    assert not wrong.exists()
    bad=tmp_path/"bad.sqlite"
    with (bundle/"database.sqlite").open("ab") as f:
        f.write(b"tampered")
    with pytest.raises(ValueError):
        recovery.restore(bundle,bad,"research")
    assert not bad.exists()


def test_recovery_refuses_wrong_schema_existing_sidecars_and_no_approval(tmp_path,recovery):
    src=tmp_path/"wrong.sqlite"
    with sqlite3.connect(src) as db:
        db.execute("CREATE TABLE wrong(id INTEGER)")
    bundle=tmp_path/"wrong-bundle"
    with pytest.raises(ValueError):
        recovery.backup(src,bundle,"research")
    assert not bundle.exists()
    with pytest.raises(SystemExit):
        recovery.main(["backup","--source",str(src),"--bundle",str(bundle),"--kind","research"])
    assert not bundle.exists()
    review=tmp_path/"review.sqlite"
    init_db(review,DEFAULT_SEED)
    recovery.backup(review,bundle,"review")
    dest=tmp_path/"restore.sqlite"
    sidecar=Path(str(dest)+"-wal")
    sidecar.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        recovery.restore(bundle,dest,"review")
    assert not dest.exists() and sidecar.read_bytes()==b"existing"
