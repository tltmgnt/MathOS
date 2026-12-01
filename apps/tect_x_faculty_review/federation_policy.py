"""Offline identity-federation policy and binding preparation.

No token processing, external authentication, provider calls, or session
issuance. These are operator records, not evidence of authenticated identity.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit

if __package__:
    from .app import write_db, log_event, now
    from .project_access import private_store, _distinct
else:
    from app import write_db, log_event, now
    from project_access import private_store, _distinct

VERSION="remetheon-federation-policy/v1"
MAX_CONFIG=16384
GENERATION=re.compile(r"[0-9a-f]{32}\Z")


def _text(value,maximum):
    if (type(value) is not str or not 1<=len(value)<=maximum
            or not value.isascii() or any(ord(c)<33 or ord(c)>126 for c in value)):
        raise ValueError("invalid policy string")
    return value


def _https(value,*,callback=False):
    value=_text(value,2048)
    parsed=urlsplit(value)
    if (parsed.scheme!="https" or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.query or parsed.fragment
            or "\\" in value or "?" in value or "#" in value
            or parsed.port not in (None,443) or not value.startswith("https://")):
        raise ValueError("explicit HTTPS identity endpoint required")
    if callback and parsed.path!="/auth/oidc/callback":
        raise ValueError("fixed future callback path required")
    return value


def _hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                         ensure_ascii=True,allow_nan=False).encode()).hexdigest()


def _load(path):
    path,_=private_store(path)
    with path.open("rb") as stream:
        raw=stream.read(MAX_CONFIG+1)
    if len(raw)>MAX_CONFIG:
        raise ValueError("private configuration exceeds budget")
    return json.loads(raw,object_pairs_hook=_distinct)


@dataclass(frozen=True)
class Policy:
    issuer: str
    client_id: str
    redirect_uri: str
    generation: str
    accepted_acr: tuple[str,...]
    max_auth_age_seconds: int

    @property
    def digest(self):
        return _hash([VERSION,self.issuer,self.client_id,self.redirect_uri,
                      self.generation,self.accepted_acr,self.max_auth_age_seconds])


def read_policy(path):
    data=_load(path)
    fields={"version","issuer","client_id","redirect_uri","generation",
            "accepted_acr","max_auth_age_seconds"}
    if type(data) is not dict or set(data)!=fields or data["version"]!=VERSION:
        raise ValueError("invalid federation policy")
    gen=data["generation"]
    acr=data["accepted_acr"]
    age=data["max_auth_age_seconds"]
    if (type(gen) is not str or not GENERATION.fullmatch(gen)
            or type(acr) is not list or not 1<=len(acr)<=8
            or type(age) is not int or not 60<=age<=900):
        raise ValueError("invalid generation or assurance policy")
    codes=tuple(sorted(_text(x,256) for x in acr))
    if len(set(codes))!=len(codes):
        raise ValueError("duplicate assurance class")
    return Policy(_https(data["issuer"]),_text(data["client_id"],256),
                  _https(data["redirect_uri"],callback=True),gen,codes,age)


def identity(policy,subject):
    # Subject is case-sensitive; never substitute email or display name.
    # This digest is a stable identifier, not a secret or a proof.
    return _hash(["oidc-issuer-subject/v1",policy.issuer,_text(subject,255)])


def _user_id(user_id):
    if type(user_id) is not int or not 1<=user_id<=2**63-1:
        raise ValueError("invalid account identity")
    return user_id


def _result(operation,**fields):
    return {"version":VERSION,"operation":operation,
            "external_authentication_enabled":False,"mfa_verified":False,
            "session_issued":False,**fields}


def inspect(review,policy_path):
    policy=read_policy(policy_path)
    path,_=private_store(review)
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=.25)) as con:
        con.execute("PRAGMA query_only=ON")
        con.execute("BEGIN")
        rows=con.execute("""SELECT
            count(*),
            coalesce(sum(CASE WHEN b.active=1 AND b.policy_digest=? AND d.user_id IS NULL
                 AND u.role IN ('reviewer','editor') THEN 1 ELSE 0 END),0),
            coalesce(sum(CASE WHEN b.active=1 AND b.policy_digest<>? THEN 1 ELSE 0 END),0),
            coalesce(sum(CASE WHEN b.active=1 AND (d.user_id IS NOT NULL OR u.role='admin') THEN 1 ELSE 0 END),0)
            FROM federation_binding b JOIN users u ON u.id=b.user_id
            LEFT JOIN account_disabled d ON d.user_id=u.id""",
            (policy.digest,policy.digest)).fetchone()
    return _result("inspect",status="policy_prepared",policy_digest=policy.digest,
                   historical_bindings=rows[0],current_eligible_bindings=rows[1],
                   stale_active_bindings=rows[2],ineligible_active_bindings=rows[3],
                   assurance_class_count=len(policy.accepted_acr))


def bind(review,policy_path,user_id,subject_path,*,approved=False):
    if approved is not True:
        raise ValueError("explicit offline approval required")
    user_id=_user_id(user_id)
    policy=read_policy(policy_path)
    subject=_load(subject_path)
    if type(subject) is not dict or set(subject)!={"subject"}:
        raise ValueError("private subject manifest required")
    ident=identity(policy,subject["subject"])
    path,_=private_store(review)
    with write_db(path) as con:
        user=con.execute("""SELECT role FROM users u WHERE id=? AND NOT EXISTS
            (SELECT 1 FROM account_disabled d WHERE d.user_id=u.id)""",(user_id,)).fetchone()
        # Administrators keep a separate local recovery identity.
        if user is None or user[0] not in ("reviewer","editor"):
            raise ValueError("enabled non-admin account required")
        row=con.execute("SELECT user_id,policy_digest,active FROM federation_binding WHERE identity_digest=?",
                        (ident,)).fetchone()
        if row is not None and row[0]!=user_id:
            raise ValueError("historical identity cannot be reassigned")
        if row is not None and row[2]:
            if row[1]!=policy.digest:
                raise ValueError("revoke stale binding before rebinding")
            return _result("bind",status="unchanged")
        if con.execute("SELECT 1 FROM federation_binding WHERE user_id=? AND active=1",(user_id,)).fetchone():
            raise ValueError("revoke existing binding first")
        stamp=now()
        con.execute("""INSERT INTO federation_binding(identity_digest,user_id,policy_digest,active,created_at,changed_at)
            VALUES(?,?,?,1,?,?) ON CONFLICT(identity_digest) DO UPDATE
            SET policy_digest=excluded.policy_digest,active=1,changed_at=excluded.changed_at""",
            (ident,user_id,policy.digest,stamp,stamp))
        sessions=con.execute("DELETE FROM sessions WHERE user_id=?",(user_id,)).rowcount
        log_event(con,None,"FEDERATION_BINDING_PREPARED",None,
                  {"subject_id":str(user_id),"policy_digest":policy.digest,"sessions_revoked":sessions})
    return _result("bind",status="prepared",sessions_revoked=sessions)


def revoke(review,user_id,*,approved=False):
    if approved is not True:
        raise ValueError("explicit offline approval required")
    user_id=_user_id(user_id)
    path,_=private_store(review)
    with write_db(path) as con:
        if con.execute("SELECT 1 FROM users WHERE id=?",(user_id,)).fetchone() is None:
            raise ValueError("account unavailable")
        changed=con.execute("UPDATE federation_binding SET active=0,changed_at=? WHERE user_id=? AND active=1",
                            (now(),user_id)).rowcount
        sessions=0
        if changed:
            sessions=con.execute("DELETE FROM sessions WHERE user_id=?",(user_id,)).rowcount
            log_event(con,None,"FEDERATION_BINDING_REVOKED",None,
                      {"subject_id":str(user_id),"sessions_revoked":sessions})
    return _result("revoke",status="revoked" if changed else "unchanged",sessions_revoked=sessions)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("inspect","bind","revoke"))
    parser.add_argument("--db",type=Path,required=True)
    parser.add_argument("--policy",type=Path)
    parser.add_argument("--subject-manifest",type=Path)
    parser.add_argument("--user-id",type=int)
    parser.add_argument("--confirm-services-stopped",action="store_true")
    parser.add_argument("--approve-local-operation",action="store_true")
    a=parser.parse_args(argv)
    if not a.approve_local_operation or (a.command!="inspect" and not a.confirm_services_stopped):
        parser.error("explicit approval and stopped-services confirmation for writes required")
    try:
        if a.command=="inspect":
            result=inspect(a.db,a.policy)
        elif a.command=="bind":
            result=bind(a.db,a.policy,a.user_id,a.subject_manifest,approved=True)
        else:
            result=revoke(a.db,a.user_id,approved=True)
    except (OSError,ValueError,TypeError,sqlite3.Error,RecursionError):
        print(json.dumps(_result(a.command,status="unavailable_or_rejected"),sort_keys=True))
        return 1
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
