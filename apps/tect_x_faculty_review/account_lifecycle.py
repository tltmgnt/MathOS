"""Explicit local account lifecycle operations. Stop all writers before use."""
from __future__ import annotations

import argparse
import getpass
import json
from pathlib import Path
import sqlite3

if __package__:
    from .app import write_db, hash_password, verify_password, log_event, now
    from .project_access import private_store
else:
    from app import write_db, hash_password, verify_password, log_event, now
    from project_access import private_store

VERSION="remetheon-account-lifecycle/v1"
ACTIONS=("disable","reactivate","reset-password","revoke-sessions")


def _table(con,name):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                       (name,)).fetchone() is not None


def apply(path,user_id,action,*,approved=False,password=None):
    """Offline operator authority; no credential or session token in receipts."""
    if approved is not True or action not in ACTIONS:
        raise ValueError("explicit offline operator approval required")
    if type(user_id) is not int or not 1<=user_id<=2**63-1:
        raise ValueError("invalid account identity")
    path,_=private_store(path)
    if action in ("reactivate","reset-password"):
        if type(password) is not str or not 12<=len(password)<=512:
            raise ValueError("new password length must be 12–512 characters")
        hashed=hash_password(password)
    elif password is not None:
        raise ValueError("unexpected password")
    else:
        hashed=None
    with write_db(path) as con:
        user=con.execute("SELECT id,email,role,password_hash FROM users WHERE id=?",(user_id,)).fetchone()
        if user is None:
            raise ValueError("account unavailable")
        disabled=con.execute("SELECT 1 FROM account_disabled WHERE user_id=?",(user_id,)).fetchone() is not None
        if action=="reactivate" and not disabled:
            raise ValueError("account is not disabled")
        if action=="reset-password" and disabled:
            raise ValueError("reactivation requires explicit action")
        if hashed is not None and verify_password(password,user["password_hash"]):
            raise ValueError("new password must differ")
        if action=="disable" and user["role"]=="admin" and not disabled:
            others=con.execute("""SELECT 1 FROM users u WHERE role='admin' AND id<>?
                AND NOT EXISTS (SELECT 1 FROM account_disabled d WHERE d.user_id=u.id) LIMIT 1""",
                (user_id,)).fetchone()
            if others is None:
                raise ValueError("cannot disable last enabled administrator")
        stamp=now()
        if action=="disable":
            con.execute("INSERT OR IGNORE INTO account_disabled(user_id,disabled_at) VALUES(?,?)",
                        (user_id,stamp))
        elif hashed is not None:
            con.execute("UPDATE users SET password_hash=? WHERE id=?",(hashed,user_id))
            if action=="reactivate":
                con.execute("DELETE FROM account_disabled WHERE user_id=?",(user_id,))
        sessions=con.execute("DELETE FROM sessions WHERE user_id=?",(user_id,)).rowcount
        invitations=0
        memberships=0
        invalidated=0
        federation_revoked=0
        if action!="revoke-sessions":
            if _table(con,"federation_binding"):
                federation_revoked=con.execute("UPDATE federation_binding SET active=0,changed_at=? WHERE user_id=? AND active=1",(stamp,user_id)).rowcount
            invitations=con.execute("""UPDATE invitations SET used_at=? WHERE used_at IS NULL
                AND (issued_by=? OR email=?)""",(stamp,user_id,user["email"])).rowcount
            if _table(con,"research_project_member"):
                memberships=con.execute("DELETE FROM research_project_member WHERE user_id=?",(user_id,)).rowcount
            if _table(con,"research_project_replay"):
                invalidated=con.execute("""UPDATE research_project_replay SET state='invalidated',finished_at=?
                    WHERE user_id=? AND state='pending'""",(stamp,user_id)).rowcount
        details={"subject_id":str(user_id),"operation":action,"sessions_revoked":sessions,
                 "invitations_revoked":invitations,"memberships_removed":memberships,
                 "pending_replays_invalidated":invalidated,"federation_bindings_revoked":federation_revoked,
                 "operator":"local_offline"}
        log_event(con,None,"ACCOUNT_LIFECYCLE",None,details)
    return {"version":VERSION,"status":"applied",**details,
            "disabled":action=="disable" or (disabled and action=="revoke-sessions"),
            "worker_keys_rotated":False,"scientific_records_changed":False}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=ACTIONS)
    parser.add_argument("--db",type=Path,required=True)
    parser.add_argument("--user-id",type=int,required=True)
    parser.add_argument("--confirm-services-stopped",action="store_true")
    parser.add_argument("--approve-local-operation",action="store_true")
    args=parser.parse_args(argv)
    if not args.confirm_services_stopped or not args.approve_local_operation:
        parser.error("stop all application and replay writers and explicitly approve operation")
    try:
        password=None
        if args.action in ("reset-password","reactivate"):
            password=getpass.getpass("New password: ")
            if password!=getpass.getpass("Repeat new password: "):
                raise ValueError("passwords do not match")
        result=apply(args.db,args.user_id,args.action,approved=True,password=password)
    except (OSError,ValueError,TypeError,sqlite3.Error,EOFError,KeyboardInterrupt):
        print(json.dumps({"version":VERSION,"status":"not_applied"},sort_keys=True))
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
