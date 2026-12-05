"""Unwired OIDC relying-party core; no HTTP routes or session issuance.

Only a trusted caller may supply the transport, client secret and browser
binding. No default network transport. Use the synthetic regression before
considering a separately reviewed production adapter.
"""
from __future__ import annotations

import base64
from contextlib import closing
from dataclasses import dataclass
import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time
from urllib.parse import urlsplit

import jwt
from authlib.integrations.requests_client import OAuth2Session
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from requests.adapters import BaseAdapter

if __package__:
    from . import federation_policy as fed
else:
    import federation_policy as fed

VERSION="remetheon-oidc-core/v1"
MAX_PENDING=32
TRANSACTION_SECONDS=180
TOKEN_BYTES=16384
RESPONSE_BYTES=65536
TOKEN_LIFETIME=600
OPAQUE=re.compile(r"[A-Za-z0-9_-]{43}\Z")


class Rejected(ValueError):
    pass


def _opaque(value):
    if type(value) is not str or not OPAQUE.fullmatch(value):
        raise Rejected("invalid transaction identity")
    return value


def _hash(value):
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def _half_hash(value):
    return base64.urlsafe_b64encode(hashlib.sha256(value.encode("ascii")).digest()[:16]).rstrip(b"=").decode("ascii")


@dataclass(frozen=True)
class Provider:
    authorization_endpoint: str
    token_endpoint: str
    kid: str
    public_key: RSAPublicKey
    digest: str


def read_provider(path,policy):
    data=fed._load(path)
    if (type(data) is not dict or set(data)!={"version","policy_digest","authorization_endpoint",
            "token_endpoint","kid","public_key_pem"} or data["version"]!=VERSION
            or data["policy_digest"]!=policy.digest):
        raise Rejected("invalid provider manifest")
    auth=fed._https(data["authorization_endpoint"])
    token=fed._https(data["token_endpoint"])
    # Conservative supported profile: explicit same-origin endpoints.
    if any(urlsplit(url).netloc!=urlsplit(policy.issuer).netloc for url in (auth,token)):
        raise Rejected("provider endpoint origin mismatch")
    kid=fed._text(data["kid"],128)
    pem=data["public_key_pem"]
    if type(pem) is not str or not 1<=len(pem)<=4096:
        raise Rejected("invalid pinned public key")
    key=load_pem_public_key(pem.encode("ascii"))
    if not isinstance(key,RSAPublicKey) or not 2048<=key.key_size<=4096:
        raise Rejected("unsupported public key")
    return Provider(auth,token,kid,key,fed._hash(data))


@dataclass(frozen=True)
class _Transaction:
    nonce: str
    verifier: str
    browser_hash: str
    expires: float


def _check_response(response, *args, **kwargs):
    # Post-transport limit: the approved adapter must enforce streaming caps.
    if (response.status_code!=200
            or response.headers.get("Content-Type","").split(";",1)[0].strip().lower()!="application/json"
            or len(response.content)>RESPONSE_BYTES):
        raise Rejected("token endpoint response rejected")
    return response


class _DenyAdapter(BaseAdapter):
    def send(self,*args,**kwargs):
        raise Rejected("non-HTTPS transport disabled")

    def close(self):
        pass


class Core:
    """Process-local single-use transactions for one fixed trust configuration."""
    def __init__(self,review,policy_path,provider_path,*,client_secret,transport_factory):
        if not callable(transport_factory):
            raise Rejected("explicit trusted transport factory required")
        self.review,self.review_identity=fed.private_store(review)
        self.policy_path=policy_path
        self.provider_path=provider_path
        self.policy=fed.read_policy(policy_path)
        self.provider=read_provider(provider_path,self.policy)
        self._secret=fed._text(client_secret,1024)
        self._transport_factory=transport_factory
        self._pending={}
        self._lock=threading.Lock()

    def _current(self):
        _,identity=fed.private_store(self.review)
        policy=fed.read_policy(self.policy_path)
        provider=read_provider(self.provider_path,policy)
        if (identity!=self.review_identity or policy.digest!=self.policy.digest
                or provider.digest!=self.provider.digest):
            raise Rejected("trust configuration changed; restart required")

    def _client(self,state,*,exchange=False):
        client=OAuth2Session(self.policy.client_id,self._secret,scope="openid",
                   redirect_uri=self.policy.redirect_uri,state=state,
                   token_endpoint_auth_method="client_secret_basic",
                   code_challenge_method="S256")
        client.trust_env=False
        client.hooks["response"].append(_check_response)
        client.mount("http://",_DenyAdapter())
        try:
            adapter=self._transport_factory() if exchange else _DenyAdapter()
            if not isinstance(adapter,BaseAdapter):
                raise Rejected("invalid transport adapter")
            client.mount("https://",adapter)
            return client
        except Exception:
            client.close()
            raise

    def begin(self,browser_binding):
        """Trusted caller supplies a fresh server-held browser correlation value."""
        browser=_hash(_opaque(browser_binding))
        self._current()
        state,nonce,verifier=(secrets.token_urlsafe(32) for _ in range(3))
        with self._client(state) as client:
            uri,returned=client.create_authorization_url(
                self.provider.authorization_endpoint,state=state,nonce=nonce,
                code_verifier=verifier,max_age=self.policy.max_auth_age_seconds,
                acr_values=" ".join(self.policy.accepted_acr))
        if returned!=state:
            raise Rejected("authorization state mismatch")
        stamp=time.monotonic()
        with self._lock:
            self._pending={k:v for k,v in self._pending.items() if v.expires>stamp}
            # One outstanding transaction per browser binding.
            self._pending={k:v for k,v in self._pending.items() if v.browser_hash!=browser}
            if len(self._pending)>=MAX_PENDING:
                raise Rejected("transaction ceiling reached")
            self._pending[_hash(state)]=_Transaction(nonce,verifier,browser,stamp+TRANSACTION_SECONDS)
        return {"authorization_url":uri,"state":state,"expires_in":TRANSACTION_SECONDS,
                "session_issued":False}

    def _consume(self,state,browser_binding):
        key=_hash(_opaque(state))
        browser=_hash(_opaque(browser_binding))
        with self._lock:
            item=self._pending.get(key)
            if item is None or not hmac.compare_digest(item.browser_hash,browser):
                raise Rejected("transaction unavailable")
            del self._pending[key]
        if item.expires<=time.monotonic():
            raise Rejected("transaction expired")
        return item

    def finish(self,*,state,browser_binding,code,issuer):
        """Single attempt; returned account match is not a login session."""
        try:
            item=self._consume(state,browser_binding)
            self._current()
            if issuer!=self.policy.issuer:
                raise Rejected("authorization response issuer mismatch")
            code=fed._text(code,2048)
            with self._client(state,exchange=True) as client:
                token=client.fetch_token(self.provider.token_endpoint,
                    grant_type="authorization_code",code=code,code_verifier=item.verifier,
                    timeout=5,allow_redirects=False)
            sub=self._validate(token,item.nonce,code)
            self._current()
            # Query the current binding and account, not a role from the token.
            ident=fed.identity(self.policy,sub)
            with closing(sqlite3.connect(self.review.as_uri()+"?mode=ro",uri=True,timeout=.25)) as db:
                db.execute("PRAGMA query_only=ON")
                row=db.execute("""SELECT u.id FROM federation_binding b JOIN users u ON u.id=b.user_id
                    WHERE b.identity_digest=? AND b.policy_digest=? AND b.active=1
                    AND u.role IN ('reviewer','editor') AND NOT EXISTS
                    (SELECT 1 FROM account_disabled d WHERE d.user_id=u.id)""",
                    (ident,self.policy.digest)).fetchone()
            if row is None:
                raise Rejected("account binding unavailable")
            return {"version":VERSION,"status":"verified_account_match",
                    "user_id":str(row[0]),"policy_digest":self.policy.digest,
                    "signature_verified":True,"configured_assurance_matched":True,
                    "provider_mfa_independently_verified":False,"session_issued":False}
        except Exception:
            # Never expose library exception text, code, token or secret.
            raise Rejected("authentication transaction rejected") from None

    def _validate(self,token,nonce,code):
        if not isinstance(token,dict):
            raise Rejected("invalid token response")
        raw=token.get("id_token")
        access=fed._text(token.get("access_token"),TOKEN_BYTES)
        if (type(raw) is not str or not 1<=len(raw)<=TOKEN_BYTES
                or not raw.isascii() or str(token.get("token_type","")).lower()!="bearer"):
            raise Rejected("invalid token response")
        # Unverified headers select no network key and authorize nothing.
        header=jwt.get_unverified_header(raw)
        if (not set(header)<={"alg","kid","typ"} or header.get("alg")!="RS256"
                or header.get("kid")!=self.provider.kid or header.get("typ","JWT")!="JWT"):
            raise Rejected("unsupported signed token header")
        claims=jwt.decode(raw,self.provider.public_key,algorithms=["RS256"],
                    audience=self.policy.client_id,issuer=self.policy.issuer,
                    options={"require":["iss","sub","aud","exp","iat","nonce","auth_time","acr"],
                             "strict_aud":True,"enforce_minimum_key_length":True})
        stamp=int(time.time())
        iat,exp,auth=(claims[k] for k in ("iat","exp","auth_time"))
        if (any(type(x) is not int for x in (iat,exp,auth))
                or not 0<=auth<=iat<=stamp<exp or exp-iat>TOKEN_LIFETIME
                or stamp-auth>self.policy.max_auth_age_seconds
                or claims["nonce"]!=nonce or claims["acr"] not in self.policy.accepted_acr
                or ("azp" in claims and claims["azp"]!=self.policy.client_id)):
            raise Rejected("token assurance or transaction mismatch")
        for name,value in (("at_hash",access),("c_hash",code)):
            if name in claims and claims[name]!=_half_hash(value):
                raise Rejected("token hash binding mismatch")
        return fed._text(claims["sub"],255)
