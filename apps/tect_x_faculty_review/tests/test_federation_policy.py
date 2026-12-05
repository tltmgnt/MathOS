"""Offline preparation only: real local accounts, no synthetic authentication."""
import json
from fastapi.testclient import TestClient
import pytest
from app import create_app,read_db
from test_project_access import stores,login
import federation_policy as fed
import account_lifecycle as lifecycle


def private_json(path,body):
    path.write_text(json.dumps(body))
    path.chmod(0o600)
    return path


def setup_policy(review):
    data={"version":fed.VERSION,"issuer":"https://issuer.example.invalid/tenant",
          "client_id":"synthetic-client","redirect_uri":"https://app.example.invalid/auth/oidc/callback",
          "generation":"1"*32,"accepted_acr":["operator-reviewed-mfa"],"max_auth_age_seconds":300}
    policy=private_json(review.parent/"federation.json",data)
    subject=private_json(review.parent/"subject.json",{"subject":"OpaqueCaseSensitiveSubject"})
    return policy,subject,data


def test_binding_lifecycle_and_no_external_login(stores):
    review,config,_,paths,ids,users=stores
    admin,alice,bob=users
    policy,subject,data=setup_policy(review)
    app=create_app(review,project_config=config)
    with TestClient(app) as c:
        login(c,"alice@example.org")
        with pytest.raises(ValueError):
            fed.bind(review,policy,alice,subject)
        with pytest.raises(ValueError):
            fed.bind(review,policy,admin,subject,approved=True)
        result=fed.bind(review,policy,alice,subject,approved=True)
        assert result["sessions_revoked"]==1
        assert not result["external_authentication_enabled"] and not result["mfa_verified"]
        assert not result["session_issued"]
        assert c.get("/api/me").json()["signed_in"] is False
        assert fed.inspect(review,policy)["current_eligible_bindings"]==1
        assert fed.bind(review,policy,alice,subject,approved=True)["status"]=="unchanged"
        with pytest.raises(ValueError):
            fed.bind(review,policy,bob,subject,approved=True)
        assert c.get("/auth/oidc/callback?code=synthetic&state=synthetic").status_code==404
        assert c.post("/api/auth/oidc",json={"sub":"OpaqueCaseSensitiveSubject"}).status_code==404
        login(c,"alice@example.org")
        lifecycle.apply(review,alice,"disable",approved=True)
        assert fed.inspect(review,policy)["current_eligible_bindings"]==0
        assert c.get("/api/me").json()["signed_in"] is False
        with pytest.raises(ValueError):
            fed.bind(review,policy,alice,subject,approved=True)
        lifecycle.apply(review,alice,"reactivate",approved=True,password="NewSyntheticPassword2026!")
        assert fed.inspect(review,policy)["current_eligible_bindings"]==0
        with pytest.raises(ValueError):
            fed.bind(review,policy,bob,subject,approved=True)
        assert fed.bind(review,policy,alice,subject,approved=True)["status"]=="prepared"
        assert fed.revoke(review,alice,approved=True)["status"]=="revoked"
        assert fed.inspect(review,policy)["historical_bindings"]==1
    with read_db(review) as db:
        row=db.execute("SELECT identity_digest,active FROM federation_binding").fetchone()
        assert len(row[0])==64 and row[1]==0
        assert "OpaqueCaseSensitiveSubject" not in str(tuple(row))


def test_policy_change_requires_explicit_rebind(stores):
    review,_,_,paths,ids,users=stores
    policy,subject,data=setup_policy(review)
    fed.bind(review,policy,users[1],subject,approved=True)
    old=fed.read_policy(policy)
    data["generation"]="2"*32
    private_json(policy,data)
    assert fed.read_policy(policy).digest!=old.digest
    report=fed.inspect(review,policy)
    assert report["current_eligible_bindings"]==0 and report["stale_active_bindings"]==1
    with pytest.raises(ValueError):
        fed.bind(review,policy,users[1],subject,approved=True)
    fed.revoke(review,users[1],approved=True)
    fed.bind(review,policy,users[1],subject,approved=True)
    assert fed.inspect(review,policy)["current_eligible_bindings"]==1


def test_policy_rejection_and_read_only_report(stores,capsys):
    review,_,_,paths,ids,users=stores
    policy,subject,data=setup_policy(review)
    before=review.read_bytes()
    args=["inspect","--db",str(review),"--policy",str(policy),"--approve-local-operation"]
    assert fed.main(args)==0
    report=json.loads(capsys.readouterr().out)
    assert not report["session_issued"] and str(review) not in str(report)
    assert review.read_bytes()==before
    for field,value in (("issuer","http://issuer.example.invalid"),("issuer","https://user@issuer.example.invalid"),
                        ("redirect_uri","https://app.example.invalid/elsewhere"),
                        ("accepted_acr",[]),("accepted_acr",["x","x"]),("max_auth_age_seconds",True),
                        ("max_auth_age_seconds",901),("generation","bad")):
        private_json(policy,{**data,field:value})
        assert fed.main(args)==1
        assert json.loads(capsys.readouterr().out)["status"]=="unavailable_or_rejected"
    private_json(policy,data)
    policy.chmod(0o644)
    assert fed.main(args)==1
    with pytest.raises(SystemExit):
        fed.main(["revoke","--db",str(review),"--user-id",str(users[1]),"--approve-local-operation"])
