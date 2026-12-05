"""Actual agenda storage, membership and advisory dependency projection."""
import sqlite3
from unittest.mock import patch
from fastapi.testclient import TestClient
import pytest
from app import create_app
from test_project_access import stores,login,membership,API

def test_project_agenda_projection_and_quarantine(stores):
    from remetheon.memory.theorem_memory import TheoremMemory
    from mathos.research.research_acceleration import GapAgenda
    review,config,_,paths,ids,users=stores
    _,alice,bob=users
    truth={"nodes":[{"op":"const","name":"True"}],"root":0}
    m=TheoremMemory(paths[0])
    agenda=GapAgenda(m)
    first=agenda.submit("Navier-Stokes","weak_compactness",truth)
    second=agenda.submit("Yang-Mills","weak_compactness",truth,dependencies=[first])
    m.close()
    before=paths[0].read_bytes()
    with TestClient(create_app(review,project_config=config)) as c:
        url=API+"/alpha/agenda"
        assert c.get(url).status_code==401
        h=login(c,"admin@example.org")
        assert c.get(url).status_code==404
        c.post(membership("alpha",alice,"grant"),headers=h).raise_for_status()
        c.post(membership("beta",bob,"grant"),headers=h).raise_for_status()
        login(c,"alice@example.org")
        with patch.object(GapAgenda,"status",side_effect=AssertionError("must not replay")),patch.object(GapAgenda,"request",side_effect=AssertionError("must not authorize")):
            response=c.get(url,params={"path":str(paths[1])})
            assert response.status_code==200 and response.headers["cache-control"]=="private, no-store"
            data=response.json()
            assert data["candidate_order"]==[first]
            assert data["jobs"][1]["blocking_dependencies"]==[first]
            assert data["fresh_kernel_replay"] is False and data["worker_assignment_authorized"] is False
            assert paths[0].read_bytes()==before
            assert c.get(API+"/beta/agenda").status_code==404
            # A stored pointer is not verification.
            with sqlite3.connect(paths[0]) as db:
                db.execute("UPDATE acceleration_gap SET proof=? WHERE id=?",(ids[0],first))
            data=c.get(url).json()
            assert data["jobs"][0]["pointer_state"]=="stored_unreplayed"
            assert data["candidate_order"]==[second]
            m=TheoremMemory(paths[0])
            m.quarantine(ids[0],"withdrawn fixture")
            m.close()
            data=c.get(url).json()
            assert data["jobs"][0]["pointer_state"]=="directly_quarantined"
            assert data["jobs"][1]["blocking_dependencies"]==[first]
            assert data["candidate_order"]==[first]
        login(c,"bob@example.org")
        assert c.get(url).status_code==404
        assert c.get(API+"/beta/agenda").json()["initialized"] is False

def test_agenda_fails_closed_on_corruption_and_budget(stores,monkeypatch):
    from remetheon.memory.theorem_memory import TheoremMemory
    from mathos.research.research_acceleration import GapAgenda
    from mathos.research import agenda_inventory as inv
    review,config,_,paths,ids,users=stores
    m=TheoremMemory(paths[0])
    a=GapAgenda(m)
    job=a.submit("Navier-Stokes","weak_compactness",{"nodes":[{"op":"const","name":"True"}],"root":0})
    m.close()
    with TestClient(create_app(review,project_config=config)) as c:
        h=login(c,"admin@example.org")
        c.post(membership("alpha",users[1],"grant"),headers=h).raise_for_status()
        login(c,"alice@example.org")
        url=API+"/alpha/agenda"
        with monkeypatch.context() as patcher:
            patcher.setattr(inv,"MAX_JOBS",0)
            assert c.get(url).status_code==503
        with sqlite3.connect(paths[0]) as db:
            db.execute("UPDATE acceleration_gap SET body='{}' WHERE id=?",(job,))
        result=c.get(url)
        assert result.status_code==503 and str(paths[0]) not in result.text
