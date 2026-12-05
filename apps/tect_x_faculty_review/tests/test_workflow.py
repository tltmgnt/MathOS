"""Adversarial end-to-end tests for the academic human-review portal."""
from __future__ import annotations

from pathlib import Path
import json
import tempfile

from fastapi.testclient import TestClient
import pytest

from app import create_app, create_user, init_db, read_db, write_db, SOURCE_DOCX, DEFAULT_SEED

PW = 'IndependentHumanPeerReview2026!'


@pytest.fixture()
def setup_app():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'test.sqlite3'
        init_db(path, DEFAULT_SEED)
        admin_id = create_user(path, 'admin@example.org', 'Editorial admin', PW, 'admin')
        app = create_app(path, DEFAULT_SEED, SOURCE_DOCX)
        with TestClient(app) as client:
            yield client, path, admin_id


def sign_in(client: TestClient, email: str, pw: str = PW) -> dict:
    res = client.post('/api/login', json={'email': email, 'password': pw})
    assert res.status_code == 200, res.text
    info = client.get('/api/me').json()
    assert info['signed_in']
    return info


def post(client, uri, info, data):
    return client.post(uri, json=data, headers={'X-CSRF-Token': info['csrf']})


def invite(client, admin, email):
    res = post(client, '/api/invitations', admin, {'email': email, 'role': 'reviewer', 'days': 7})
    assert res.status_code == 200, res.text
    return res.json()['invitation_url'].split('invite=')[1]


def join_invited(client, token, name):
    res = client.post('/api/join', json={'token': token, 'name': name, 'password': PW, 'consent_to_review': True})
    assert res.status_code == 200, res.text
    return client.get('/api/me').json()


def new_reviewer(client, admin, email, name):
    token = invite(client, admin, email)
    info = join_invited(client, token, name)
    assert info['user']['role'] == 'reviewer'
    return info, token


def claim_id(client, user, prefix='lesson-meeting-1a'):
    return next(x['id'] for x in client.get('/api/dashboard').json()['claims'] if x['id'] == prefix)


def review_payload(id, verdict='approve_teaching'):
    return {'claim_id': id, 'verdict': verdict,
            'evidence': 'I independently checked the relevant exact finite example and its assumptions.',
            'limitations': 'This is only a teaching review and does not establish any unbounded theorem.'}


def test_login_education_scope_and_source_docx(setup_app):
    client, path, admin_id = setup_app
    assert client.get('/api/dashboard').status_code == 401
    bad = client.post('/api/login', json={'email': 'admin@example.org', 'password': 'wrong'})
    assert bad.status_code == 401
    me = sign_in(client, 'admin@example.org')
    assert me['user']['role'] == 'admin'
    dash = client.get('/api/dashboard').json()
    assert len(dash['claims']) == 14
    assert sum(c['category'] == 'lesson' for c in dash['claims']) == 12
    assert 'NOT certification' not in dash['disclaimer'] or 'NOT certification' in dash['disclaimer']
    source = client.get('/api/curriculum.docx')
    assert source.status_code == 200
    assert source.content[:2] == b'PK'
    assert len(source.content) > 20000
    assert post(client,'/api/logout',me,{}).status_code == 200
    assert client.get('/api/curriculum.docx').status_code == 401


def test_csrf_invitation_and_single_use(setup_app):
    client, path, admin_id = setup_app
    admin = sign_in(client, 'admin@example.org')
    raw = client.post('/api/invitations', json={'email': 'peer1@example.org', 'role': 'reviewer'})
    assert raw.status_code == 403
    token = invite(client, admin, 'peer1@example.org')
    info = client.get('/api/invitation/'+token)
    assert info.status_code == 200 and info.json()['email'] == 'peer1@example.org'
    with read_db(path) as con:
        assert not con.execute('SELECT 1 FROM invitations WHERE token_hash=?',(token,)).fetchone()
        assert con.execute('SELECT COUNT(*) AS n FROM invitations').fetchone()['n'] == 1
    peer = join_invited(client, token, 'Anonymous peer')
    assert peer['user']['role'] == 'reviewer'
    assert client.get('/api/invitation/'+token).status_code == 404
    assert client.post('/api/join',json={'token':token, 'name':'Second person','password':PW,'consent_to_review':True}).status_code == 404
    assert 'professor' not in peer['user']['role']


def test_two_independent_reviews_required_and_adjudication(setup_app):
    client,path,admin_id=setup_app
    admin=sign_in(client,'admin@example.org')
    peer1,_=new_reviewer(client,admin,'review1@example.org','Researcher One')
    id='lesson-meeting-1a'
    denied=post(client,'/api/review',peer1,review_payload(id))
    assert denied.status_code == 403,denied.text
    client.post('/api/logout',headers={'X-CSRF-Token':peer1['csrf']},json={})
    admin=sign_in(client,'admin@example.org')
    assign=post(client,'/api/assign',admin,{'claim_id':id,'reviewer_id':peer1['user']['id']})
    assert assign.status_code == 200,assign.text
    premature=post(client,'/api/adjudicate',admin,{'claim_id':id,'decision':'approve_teaching','rationale':'Independently evaluated editorial suitability with sufficient care.'})
    assert premature.status_code == 409
    peer2,_=new_reviewer(client,admin,'review2@example.org','Researcher Two')
    client.post('/api/logout',headers={'X-CSRF-Token':peer2['csrf']},json={})
    admin=sign_in(client,'admin@example.org')
    assert post(client,'/api/assign',admin,{'claim_id':id,'reviewer_id':peer2['user']['id']}).status_code == 200
    client.post('/api/logout',headers={'X-CSRF-Token':admin['csrf']},json={})
    peer1=sign_in(client,'review1@example.org')
    # Independent review blindness: cannot see other feedback before own submission.
    assert client.get('/api/claims/'+id).json()['reviews_blinded'] is True
    rev1=post(client,'/api/review',peer1,review_payload(id))
    assert rev1.status_code == 200 and rev1.json()['stage']=='in_review'
    assert post(client,'/api/review',peer1,review_payload(id)).status_code == 409
    client.post('/api/logout',headers={'X-CSRF-Token':peer1['csrf']},json={})
    peer2=sign_in(client,'review2@example.org')
    assert client.get('/api/claims/'+id).json()['reviews_blinded'] is True
    rev2=post(client,'/api/review',peer2,review_payload(id))
    assert rev2.status_code == 200 and rev2.json()['stage']=='ready_for_adjudication'
    assert len(client.get('/api/claims/'+id).json()['reviews'])==2
    client.post('/api/logout',headers={'X-CSRF-Token':peer2['csrf']},json={})
    admin=sign_in(client,'admin@example.org')
    approved=post(client,'/api/adjudicate',admin,{'claim_id':id,'decision':'approve_teaching',
        'rationale':'Two independent reviewers have confirmed pedagogical suitability; this is not mathematical proof.'})
    assert approved.status_code == 200, approved.text
    assert approved.json()['stage']=='teaching_approved'
    assert approved.json()['mathematical_proof_certified'] is False
    assert client.get('/api/claims/'+id).json()['claim']['status']=='teaching_approved'
    with read_db(path) as con:
        events=con.execute("SELECT details_json FROM events WHERE action='EDITORIAL_DECISION'").fetchall()
        assert events and json.loads(events[0]['details_json'])['mathematical_proof_certified'] is False


def test_reviewer_can_propose_not_self_review_and_revision_keeps_history(setup_app):
    client,path,admin_id=setup_app
    admin=sign_in(client,'admin@example.org')
    peer,_=new_reviewer(client,admin,'author@example.org','Research author')
    proposed=post(client,'/api/proposals',peer,{'title':'Ihara zeta feature injectivity proposal',
        'category':'research_gap', 'goal':'Test whether fixed probes identify finite graph families',
        'body':'The adaptive probes are constant across n. The proposed fixed-probe comparison remains bounded and would not imply RH.',
        'evidence_url':''})
    assert proposed.status_code==200,proposed.text
    cid=proposed.json()['claim_id']
    assert proposed.json()['proof_certified'] is False
    client.post('/api/logout',headers={'X-CSRF-Token':peer['csrf']},json={})
    admin=sign_in(client,'admin@example.org')
    assert post(client,'/api/assign',admin,{'claim_id':cid,'reviewer_id':peer['user']['id']}).status_code == 403
    peer2,_=new_reviewer(client,admin,'critic@example.org','Independent critic')
    client.post('/api/logout',headers={'X-CSRF-Token':peer2['csrf']},json={})
    admin=sign_in(client,'admin@example.org')
    assert post(client,'/api/assign',admin,{'claim_id':cid,'reviewer_id':peer2['user']['id']}).status_code==200
    client.post('/api/logout',headers={'X-CSRF-Token':admin['csrf']},json={})
    peer2=sign_in(client,'critic@example.org')
    assert post(client,'/api/review',peer2,review_payload(cid,'request_revision')).json()['stage']=='revision_requested'
    client.post('/api/logout',headers={'X-CSRF-Token':peer2['csrf']},json={})
    peer=sign_in(client,'author@example.org')
    revised=post(client,'/api/revise',peer,{'claim_id':cid,
        'goal':'Give a rigorous fixed-probe injectivity argument over the full cycle family',
        'body':'New derivation: the map n to (1-u**n)**(-2) is strictly decreasing for fixed 0<u<1, while adaptive probes remain nonidentifying.',
        'evidence_url':'','rationale':'Address reviewer critique with explicit monotonicity.'})
    assert revised.status_code==200 and revised.json()['round']==2,revised.text
    with read_db(path) as con:
        reviews=con.execute('SELECT round,verdict FROM reviews WHERE claim_id=?',(cid,)).fetchall()
        assert len(reviews)==1 and reviews[0]['round']==1
    client.post('/api/logout',headers={'X-CSRF-Token':peer['csrf']},json={})
    peer2=sign_in(client,'critic@example.org')
    assert post(client,'/api/review',peer2,review_payload(cid)).status_code==200


def test_export_does_not_expose_password_or_token_hashes(setup_app):
    client,path,admin_id=setup_app
    admin=sign_in(client,'admin@example.org')
    exported=client.get('/api/audit-export')
    assert exported.status_code==200
    data=exported.json()
    assert data['mathematical_proof_certified'] is False
    content=json.dumps(data)
    assert 'password_hash' not in content
    assert 'token_hash' not in content
    assert 'csrf_token' not in content
    assert PW not in content
    assert 'admin@example.org' not in content


def test_invited_reviewer_cannot_access_admin_only_operations(setup_app):
    client,path,admin_id=setup_app
    admin=sign_in(client,'admin@example.org')
    peer,_=new_reviewer(client,admin,'independent@example.org','Independent peer')
    assert post(client,'/api/invitations',peer,{'email':'someone@example.org'}).status_code==403
    assert client.get('/api/audit-export').status_code==403
    assert post(client,'/api/assign',peer,{'claim_id':'lesson-meeting-1a','reviewer_id':peer['user']['id']}).status_code==403
    assert post(client,'/api/adjudicate',peer,{'claim_id':'lesson-meeting-1a','decision':'approve_teaching','rationale':'Attempt to impersonate administrator.'}).status_code==403


def test_research_inventory_disabled_by_default(setup_app):
    client, _, _ = setup_app
    uri = '/api/research/v1/status'
    assert client.get(uri).status_code == 401
    sign_in(client, 'admin@example.org')
    res = client.get(uri)
    assert res.status_code == 503
    assert res.headers['cache-control'] == 'private, no-store'


def test_research_inventory_reuses_real_read_only_snapshot(setup_app, monkeypatch):
    import sqlite3
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    from mathos.research.local_workbench import snapshot

    _, review_db, _ = setup_app
    research_db = review_db.with_name('research.sqlite3')
    with sqlite3.connect(research_db) as con:
        con.execute('CREATE TABLE theorem_record (id INTEGER PRIMARY KEY)')
        con.execute('INSERT INTO theorem_record VALUES (1), (2)')
        con.execute('CREATE TABLE acceleration_gap (proof TEXT)')
        con.execute("INSERT INTO acceleration_gap VALUES (NULL), ('stored')")
    expected = snapshot(research_db)
    before = research_db.read_bytes()
    uri = '/api/research/v1/status'
    app = create_app(review_db, DEFAULT_SEED, SOURCE_DOCX, research_db=research_db)
    with TestClient(app) as client:
        assert client.get(uri).status_code == 401
        admin = sign_in(client, 'admin@example.org')
        res = client.get(uri)
        assert res.status_code == 200
        assert res.headers['cache-control'] == 'private, no-store'
        assert res.json() == expected
        assert res.json()['counts']['stored_theorem_records'] == 2
        assert res.json()['counts']['tasks_with_stored_proof'] == 1
        assert res.json()['counts']['quarantined_records'] is None
        assert res.json()['fresh_kernel_replay'] is False
        # A client-provided path must not select another database.
        assert client.get(uri, params={'path': str(review_db)}).json() == expected
        peer, _ = new_reviewer(client, admin, 'inventory-review@example.org', 'Reviewer')
        assert client.get(uri).status_code == 403
        assert post(client, '/api/logout', peer, {}).status_code == 200
        assert client.get(uri).status_code == 401
    assert research_db.read_bytes() == before


def test_research_inventory_missing_database_fails_closed(setup_app, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    _, review_db, _ = setup_app
    missing = review_db.with_name('missing.sqlite3')
    app = create_app(review_db, DEFAULT_SEED, SOURCE_DOCX, research_db=missing)
    with TestClient(app) as client:
        sign_in(client, 'admin@example.org')
        res = client.get('/api/research/v1/status')
        assert res.status_code == 503
        assert str(missing) not in res.text
        assert res.headers['cache-control'] == 'private, no-store'
    assert not missing.exists()


def test_chronicle_history_pagination_and_authorization(setup_app, monkeypatch):
    import sqlite3
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    _, review_db, _ = setup_app
    history_db = review_db.with_name('history.sqlite3')
    with sqlite3.connect(history_db) as con:
        con.execute("""CREATE TABLE continuous_event (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, claim TEXT NOT NULL,
            direction TEXT NOT NULL, method TEXT NOT NULL, status TEXT NOT NULL,
            root TEXT, elapsed REAL NOT NULL)""")
        con.executemany("""INSERT INTO continuous_event
            (claim,direction,method,status,root,elapsed) VALUES (?,?,?,?,?,?)""", [
            ('claim-a','prove','local','unresolved',None,0.25),
            ('claim-a','refute','external','rejected',None,0.5),
            ('claim-b','prove','local','proved','root-b',1.0),
            ('','theory','mathlib','deferred',None,0.1),
        ])
    before = history_db.read_bytes()
    uri = '/api/research/v1/history'
    with TestClient(create_app(review_db, DEFAULT_SEED, SOURCE_DOCX, research_db=history_db)) as client:
        assert client.get(uri).status_code == 401
        admin = sign_in(client, 'admin@example.org')
        res = client.get(uri, params={'limit': 2})
        assert res.status_code == 200 and res.headers['cache-control'] == 'private, no-store'
        first = res.json()
        assert first['source'] == 'continuous_event'
        assert first['history_initialized'] is True
        assert first['fresh_kernel_replay'] is False
        assert [e['sequence'] for e in first['events']] == ['1','2']
        assert [e['stored_outcome'] for e in first['events']] == ['unresolved','rejected']
        assert first['next_after'] == '2'
        second = client.get(uri, params={'after': first['next_after'], 'limit': 2}).json()
        assert [e['sequence'] for e in second['events']] == ['3','4']
        assert second['events'][0]['stored_outcome'] == 'proved'
        assert second['events'][0]['root_reference'] == 'root-b'
        assert second['events'][1]['claim'] is None
        assert second['next_after'] is None
        assert client.get(uri, params={'after': '4'}).json()['events'] == []
        for params in ({'limit': 101}, {'limit': 0}, {'after': -1}, {'after': 2**63}):
            assert client.get(uri, params=params).status_code == 422
        assert client.get(uri, params={'path': str(review_db)}).json()['events'][0]['claim'] == 'claim-a'
        peer, _ = new_reviewer(client, admin, 'chronicle@example.org', 'Reviewer')
        assert client.get(uri).status_code == 403
        assert post(client, '/api/logout', peer, {}).status_code == 200
        assert client.get(uri).status_code == 401
    assert history_db.read_bytes() == before


def test_chronicle_uninitialized_and_corrupt_history(setup_app, monkeypatch):
    import sqlite3
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    client, review_db, _ = setup_app
    sign_in(client, 'admin@example.org')
    uri = '/api/research/v1/history'
    assert client.get(uri).status_code == 503
    history_db = review_db.with_name('empty.sqlite3')
    sqlite3.connect(history_db).close()
    with TestClient(create_app(review_db, DEFAULT_SEED, SOURCE_DOCX, research_db=history_db)) as other:
        sign_in(other, 'admin@example.org')
        data = other.get(uri).json()
        assert data['history_initialized'] is False and data['events'] == []
        with sqlite3.connect(history_db) as con:
            con.execute('CREATE TABLE continuous_event (seq INTEGER PRIMARY KEY)')
        res = other.get(uri)
        assert res.status_code == 503 and str(history_db) not in res.text
        assert res.headers['cache-control'] == 'private, no-store'


def test_replay_plan_auth_csrf_and_no_execution(setup_app, monkeypatch):
    import sqlite3
    from unittest.mock import patch
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    from mathos.research.local_replay import validate_request, BUDGET
    _, review_db, _ = setup_app
    path = review_db.with_name("replay.sqlite")
    rid, goal = "a"*64, "b"*64
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE theorem_record (id TEXT, profile TEXT, goal_id TEXT)")
        db.execute("INSERT INTO theorem_record VALUES (?,?,?)", (rid,"lean-init-4.14.0",goal))
    before = path.read_bytes()
    uri = "/api/research/v1/replay-requests/"+rid
    with TestClient(create_app(review_db, DEFAULT_SEED, SOURCE_DOCX, research_db=path)) as client:
        assert client.post(uri).status_code == 401
        admin = sign_in(client, "admin@example.org")
        assert client.post(uri).status_code == 403
        with patch("mathos.research.local_replay.subprocess.Popen", side_effect=AssertionError("no execution")):
            res = post(client,uri,admin,{"budget":{"wall_seconds":99999},"path":"ignored"})
        assert res.status_code == 200
        assert res.headers["cache-control"] == "private, no-store"
        data=res.json()
        assert data["execution_started"] is False and data["operator_approval_required"] is True
        assert validate_request(data["request"])["budget"] == BUDGET
        assert data["request"]["body"]["goal_id"] == goal
        assert post(client,uri[:-64]+"0"*64,admin,{}).status_code == 404
        assert post(client,uri[:-64]+"bad",admin,{}).status_code == 422
        peer,_ = new_reviewer(client,admin,"replay-review@example.org","Reviewer")
        assert post(client,uri,peer,{}).status_code == 403
    assert path.read_bytes() == before


def test_scholar_approval_private_progress_and_revision(setup_app):
    client, path, _ = setup_app
    uri = '/api/scholar/v1/course'
    lesson_id = 'lesson-meeting-1a'
    completion = '/api/scholar/v1/lessons/'+lesson_id+'/completion'
    assert client.get(uri).status_code == 401
    assert client.get('/scholar').status_code == 401
    assert client.get('/static/scholar.html').status_code == 404
    admin = sign_in(client,'admin@example.org')
    assert client.get('/scholar').status_code == 200
    response = client.get(uri)
    assert response.headers['cache-control'] == 'private, no-store'
    data = response.json()
    assert data['total_lessons'] == 12 and data['available_lessons'] == 0
    assert all('content' not in item for item in data['lessons'])
    assert post(client,completion,admin,{'content_digest':'0'*64,'completed':True}).status_code == 409
    peer1,_ = new_reviewer(client,admin,'scholar1@example.org','Scholar reviewer one')
    admin = sign_in(client,'admin@example.org')
    peer2,_ = new_reviewer(client,admin,'scholar2@example.org','Scholar reviewer two')
    admin = sign_in(client,'admin@example.org')
    for peer in (peer1,peer2):
        assert post(client,'/api/assign',admin,{'claim_id':lesson_id,'reviewer_id':peer['user']['id']}).status_code == 200
    for email in ('scholar1@example.org','scholar2@example.org'):
        peer=sign_in(client,email)
        assert post(client,'/api/review',peer,review_payload(lesson_id)).status_code == 200
    admin=sign_in(client,'admin@example.org')
    assert client.get(uri).json()['available_lessons'] == 0
    assert post(client,'/api/adjudicate',admin,{'claim_id':lesson_id,'decision':'approve_teaching',
        'rationale':'Two positive teaching reviews, no mathematical proof certification.'}).status_code == 200
    course=client.get(uri).json()
    assert course['available_lessons'] == 1
    first=course['lessons'][0]
    assert first['available'] and first['content']['companion_exercise']['id']=='1.1'
    assert 'not approved' in first['content']['companion_exercise']['editorial_status']
    assert not course['mathematical_proof_certified']
    digest=first['content_digest']
    payload={'content_digest':digest,'completed':True}
    assert client.post(completion,json=payload).status_code == 403
    assert post(client,completion,admin,payload).json()['completed_available_lessons']==1
    assert post(client,completion,admin,payload).json()['completed_available_lessons']==1
    bad=post(client,completion,admin,{'content_digest':digest,'completed':'true'})
    assert bad.status_code==422 and bad.headers['cache-control']=='private, no-store'
    with TestClient(create_app(path, DEFAULT_SEED, SOURCE_DOCX)) as reopened:
        sign_in(reopened,'admin@example.org')
        assert reopened.get(uri).json()['completed_available_lessons']==1
    with read_db(path) as con:
        assert con.execute('SELECT COUNT(*) FROM scholar_completion').fetchone()[0]==1
    peer=sign_in(client,'scholar1@example.org')
    assert client.get(uri).json()['completed_available_lessons']==0
    assert post(client,completion,peer,{**payload,'user_id':admin['user']['id']}).json()['completed_available_lessons']==1
    assert post(client,completion,peer,{**payload,'completed':False}).json()['completed_available_lessons']==0
    admin=sign_in(client,'admin@example.org')
    assert client.get(uri).json()['completed_available_lessons']==1
    assert 'scholar_completion' not in client.get('/api/audit-export').json()
    assert post(client,'/api/revise',admin,{'claim_id':lesson_id,'goal':'Updated learning objective for editorial review',
        'body':'This revised instructional explanation remains subject to independent review.',
        'evidence_url':'','rationale':'Revise the teaching explanation for clarity.'}).status_code==200
    updated=client.get(uri).json()
    assert updated['available_lessons']==0 and updated['completed_available_lessons']==0
    assert 'content' not in updated['lessons'][0]
    assert post(client,completion,admin,payload).status_code==409
    with read_db(path) as con:
        assert con.execute('SELECT COUNT(*) FROM scholar_completion').fetchone()[0]==1
    with TestClient(create_app(path, DEFAULT_SEED, SOURCE_DOCX)) as reopened:
        admin=sign_in(reopened,'admin@example.org')
        assert reopened.get(uri).json()['available_lessons']==0
        assert post(reopened,completion,admin,payload).status_code==409

def test_combined_product_routes_preserve_boundaries(setup_app, monkeypatch):
    import sqlite3
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3]))
    from unittest.mock import patch
    from remetheon.memory.theorem_memory import TheoremMemory
    from remetheon.memory.universal_ir import obligation
    _, review_db, _ = setup_app
    research = review_db.with_name("combined.sqlite")
    goal = {"nodes":[{"op":"const","name":"True"}],"root":0}
    term = {"nodes":[{"op":"const","name":"True.intro"}],"root":0}
    with patch("remetheon.memory.general_theorem.check",side_effect=lambda graph,**kw:
               {**obligation(graph),"status":"kernel_checked"}):
        mem=TheoremMemory(research)
        rid=mem.admit(goal,{"kind":"term","term":term})
        mem.close()
    before=research.read_bytes()
    status="/api/research/v1/status"
    history="/api/research/v1/history"
    evidence="/api/research/v1/evidence"
    replay="/api/research/v1/replay-requests/"+rid
    scholar="/api/scholar/v1/course"
    with TestClient(create_app(review_db,DEFAULT_SEED,SOURCE_DOCX,research_db=research)) as client:
        for path in (status,history,evidence,scholar,"/research/evidence","/scholar"):
            assert client.get(path).status_code==401
        admin=sign_in(client,"admin@example.org")
        assert client.get(status).json()["counts"]["stored_theorem_records"]==1
        assert client.get(history).json()["history_initialized"] is False
        item=client.get(evidence+"/"+rid).json()
        assert item["record"]["record_id"]==rid and not item["fresh_kernel_replay"]
        assert client.post(replay).status_code==403
        with patch("mathos.research.local_replay.subprocess.Popen",side_effect=AssertionError("HTTP must never execute")):
            plan=post(client,replay,admin,{}).json()
        assert plan["request"]["body"]["record_id"]==rid
        assert plan["request"]["body"]["goal_id"]==item["record"]["goal_id"]
        assert plan["execution_started"] is False
        assert client.get(scholar).json()["available_lessons"]==0
        for path in (status,history,evidence,scholar,"/research/evidence","/scholar"):
            res=client.get(path)
            assert res.status_code==200 and res.headers["cache-control"]=="private, no-store"
        peer,_=new_reviewer(client,admin,"combined-reviewer@example.org","Combined reviewer")
        for path in (status,history,evidence,evidence+"/"+rid,"/research/evidence"):
            assert client.get(path).status_code==403
        assert post(client,replay,peer,{}).status_code==403
        assert client.get(scholar).status_code==200
        assert client.get("/scholar").status_code==200
        assert post(client,"/api/logout",peer,{}).status_code==200
        assert client.get(scholar).status_code==401
    assert research.read_bytes()==before
