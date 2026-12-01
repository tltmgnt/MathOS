"""Actual library code exchange and RSA signature checks; synthetic HTTPS adapter only."""
import base64
import hashlib
import json
import secrets
import time
from urllib.parse import parse_qs,urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from requests import Response
from requests.adapters import BaseAdapter
from fastapi.testclient import TestClient

from app import create_app,read_db
from test_project_access import stores
from test_federation_policy import setup_policy,private_json
import federation_policy as fed
import oidc_core as oidc


class ProviderAdapter(BaseAdapter):
    def __init__(self,fixture):
        self.fixture=fixture

    def send(self,request,**kwargs):
        f=self.fixture
        f["calls"]+=1
        assert request.url==f["endpoint"]
        assert request.method=="POST"
        body=parse_qs(request.body.decode() if isinstance(request.body,bytes) else request.body)
        assert body["grant_type"]==["authorization_code"]
        assert body["code"]==["synthetic-code"]
        assert body["redirect_uri"]==[f["policy"].redirect_uri]
        assert request.headers["Authorization"]=="Basic "+base64.b64encode(b"synthetic-client:fixture-secret").decode()
        verifier=body["code_verifier"][0]
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        assert challenge==f["query"]["code_challenge"][0]
        stamp=int(time.time())
        claims={"iss":f["policy"].issuer,"sub":"OpaqueCaseSensitiveSubject",
                "aud":f["policy"].client_id,"iat":stamp,"exp":stamp+120,"auth_time":stamp,
                "nonce":f["query"]["nonce"][0],"acr":"operator-reviewed-mfa",
                "at_hash":oidc._half_hash("synthetic-access")}
        claims.update(f.get("claims",{}))
        for field in f.get("remove",[]):
            claims.pop(field,None)
        raw=jwt.encode(claims,f.get("signing_key",f["key"]),algorithm="RS256",
                       headers={"kid":f.get("kid","fixture-key"),**f.get("headers",{})})
        response=Response()
        response.status_code=f.get("status_code",200)
        response.url=request.url
        response.request=request
        response.headers["Content-Type"]="application/json"
        if response.status_code==302:
            response.headers["Location"]="https://attacker.example.invalid/token"
        response._content=json.dumps({"access_token":"synthetic-access","token_type":"Bearer",
                                      "id_token":raw,**f.get("extra_response",{})}).encode()
        return response

    def close(self):
        pass


@pytest.fixture
def flow(stores):
    review,config,_,paths,ids,users=stores
    policy_path,subject,_=setup_policy(review)
    create_app(review,project_config=config)
    fed.bind(review,policy_path,users[1],subject,approved=True)
    policy=fed.read_policy(policy_path)
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    public=key.public_key().public_bytes(serialization.Encoding.PEM,
                                         serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    endpoint=policy.issuer+"/token"
    provider=private_json(review.parent/"provider.json",{
        "version":oidc.VERSION,"policy_digest":policy.digest,
        "authorization_endpoint":policy.issuer+"/authorize","token_endpoint":endpoint,
        "kid":"fixture-key","public_key_pem":public})
    f={"policy":policy,"key":key,"endpoint":endpoint,"calls":0,"review":review,
       "config":config,"users":users,"provider_path":provider,"policy_path":policy_path}
    core=oidc.Core(review,policy_path,provider,client_secret="fixture-secret",
                  transport_factory=lambda:ProviderAdapter(f))
    browser=secrets.token_urlsafe(32)
    begin=core.begin(browser)
    query=parse_qs(urlsplit(begin["authorization_url"]).query)
    assert query["response_type"]==["code"] and query["scope"]==["openid"]
    assert query["code_challenge_method"]==["S256"]
    assert "code_verifier" not in query and "fixture-secret" not in begin["authorization_url"]
    f.update(core=core,browser=browser,query=query,state=begin["state"])
    return f


def finish(f,**changes):
    args={"state":f["state"],"browser_binding":f["browser"],
          "code":"synthetic-code","issuer":f["policy"].issuer}
    return f["core"].finish(**{**args,**changes})


def test_real_crypto_code_exchange_no_session(flow):
    f=flow
    with pytest.raises(oidc.Rejected):
        finish(f,browser_binding=secrets.token_urlsafe(32))
    assert f["calls"]==0
    result=finish(f)
    assert result["user_id"]==str(f["users"][1])
    assert result["signature_verified"] and result["configured_assurance_matched"]
    assert not result["provider_mfa_independently_verified"] and not result["session_issued"]
    with pytest.raises(oidc.Rejected):
        finish(f)
    assert f["calls"]==1
    with read_db(f["review"]) as db:
        assert db.execute("SELECT count(*) FROM sessions").fetchone()[0]==0
    with TestClient(create_app(f["review"],project_config=f["config"])) as c:
        assert c.get("/api/me").json()["signed_in"] is False
        assert c.get("/auth/oidc/callback").status_code==404


@pytest.mark.parametrize("claims,remove",[
    ({"iss":"https://wrong.example.invalid"},[]),({"aud":"wrong"},[]),
    ({"aud":["synthetic-client","other"]},[]),({"azp":"wrong"},[]),
    ({"nonce":"wrong"},[]),({"acr":"unapproved"},[]),
    ({"auth_time":1},[]),({"auth_time":True},[]),({"iat":1,"exp":2},[]),
    ({"sub":"UnknownSubject"},[]),({"at_hash":"wrong"},[]),({},["nonce"]),({},["auth_time"])])
def test_invalid_claims_consume_transaction(flow,claims,remove):
    flow.update(claims=claims,remove=remove)
    with pytest.raises(oidc.Rejected,match="authentication transaction rejected"):
        finish(flow)
    with pytest.raises(oidc.Rejected):
        finish(flow)
    assert flow["calls"]==1


@pytest.mark.parametrize("mode",["wrong-key","wrong-kid","header-url","issuer-response","revoked","config-change","expired"])
def test_adversarial_boundaries(flow,mode,monkeypatch):
    f=flow
    changes={}
    if mode=="wrong-key":
        f["signing_key"]=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    elif mode=="wrong-kid":
        f["kid"]="wrong"
    elif mode=="header-url":
        f["headers"]={"jku":"https://attacker.example.invalid/jwks"}
    elif mode=="issuer-response":
        changes["issuer"]="https://wrong.example.invalid"
    elif mode=="revoked":
        fed.revoke(f["review"],f["users"][1],approved=True)
    elif mode=="config-change":
        data=json.loads(f["provider_path"].read_text())
        data["kid"]="new-key"
        private_json(f["provider_path"],data)
    else:
        stamp=time.monotonic()
        monkeypatch.setattr(oidc.time,"monotonic",lambda:stamp+oidc.TRANSACTION_SECONDS+1)
    with pytest.raises(oidc.Rejected):
        finish(f,**changes)
    assert f["calls"]==(0 if mode in ("issuer-response","config-change","expired") else 1)


def test_no_default_transport_and_transaction_ceiling(flow,monkeypatch):
    f=flow
    with pytest.raises(oidc.Rejected):
        oidc.Core(f["review"],f["policy_path"],f["provider_path"],client_secret="fixture-secret",
                  transport_factory=None)
    monkeypatch.setattr(oidc,"MAX_PENDING",1)
    with pytest.raises(oidc.Rejected):
        f["core"].begin(secrets.token_urlsafe(32))
    assert f["calls"]==0


@pytest.mark.parametrize("response",[
    {"status_code":302},
    {"extra_response":{"padding":"x"*oidc.RESPONSE_BYTES}}
])
def test_endpoint_response_denied_without_retry(flow,response):
    flow.update(response)
    with pytest.raises(oidc.Rejected):
        finish(flow)
    with pytest.raises(oidc.Rejected):
        finish(flow)
    assert flow["calls"]==1
