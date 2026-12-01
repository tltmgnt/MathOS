"""Explicitly local REMETHEON staging launcher; no public deployment."""
from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from starlette.responses import JSONResponse

if __package__:
    from .app import create_app, ROOT, DEFAULT_SEED, SOURCE_DOCX
    from . import project_access
else:
    from app import create_app, ROOT, DEFAULT_SEED, SOURCE_DOCX
    import project_access

VERSION = "remetheon-staging/v1"
HOST = "127.0.0.1"
MAX_CONFIG_BYTES = 8192
PROBE_SECONDS = 1.0
PROBE_TIMEOUT = 0.25
# Only constant statements; do not count entire tables or replay proofs.
REVIEW_PROBES = (
    "SELECT id,email,role,password_hash FROM users LIMIT 0",
    "SELECT token_hash,user_id,csrf_token,expires_at FROM sessions LIMIT 0",
    "SELECT token_hash,used_at FROM invitations LIMIT 0",
    "SELECT id,category,status,round,body FROM claims LIMIT 0",
    "SELECT claim_id,reviewer_id FROM assignments LIMIT 0",
    "SELECT claim_id,round,verdict FROM reviews LIMIT 0",
    "SELECT claim_id,round,decision FROM decisions LIMIT 0",
    "SELECT actor_id,action FROM events LIMIT 0",
    "SELECT user_id,lesson_id,lesson_round,content_digest FROM scholar_completion LIMIT 0",
)
RESEARCH_PROBES = (
    "SELECT id,profile,goal_id,body FROM theorem_record LIMIT 0",
    "SELECT parent,child FROM theorem_dependency LIMIT 0",
    "SELECT id,reason FROM theorem_quarantine LIMIT 0",
)


@dataclass(frozen=True)
class Config:
    review_db: Path
    research_db: Path | None
    port: int
    project_config: Path | None = None


def _path(value):
    if type(value) is not str or not value or "\x00" in value:
        raise ValueError("invalid staging path")
    p = Path(value)
    if not p.is_absolute():
        raise ValueError("absolute staging paths required")
    return p


def read_config(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_CONFIG_BYTES+1)
    if len(raw) > MAX_CONFIG_BYTES:
        raise ValueError("configuration exceeds byte limit")
    def distinct(pairs):
        result = {}
        for k,v in pairs:
            if k in result:
                raise ValueError("duplicate configuration field")
            result[k] = v
        return result
    obj = json.loads(raw, object_pairs_hook=distinct)
    fields={"version","profile","review_db","research_db","port"}
    if (type(obj) is not dict or set(obj) not in (fields,fields|{"project_config"})
            or obj["version"] != VERSION or obj["profile"] != "local-staging"
            or type(obj["port"]) is not int or not 1024 <= obj["port"] <= 65535):
        raise ValueError("invalid local staging configuration")
    project=None if obj.get("project_config") is None else _path(obj["project_config"])
    if project is not None and obj["research_db"] is not None:
        raise ValueError("project and legacy research modes are mutually exclusive")
    return Config(_path(obj["review_db"]),
                  None if obj["research_db"] is None else _path(obj["research_db"]),
                  obj["port"],project)


def _private_file(path):
    if os.name != "posix":
        raise ValueError("local staging requires POSIX permissions")
    # No direct symlink or resolved-path ambiguity. Parent must be private.
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("canonical existing database path required")
    owner = os.geteuid()
    directory = path.parent.stat()
    if (not stat.S_ISDIR(directory.st_mode) or directory.st_uid != owner
            or directory.st_mode & 0o077):
        raise ValueError("private database directory required")
    for item in (path, *(Path(str(path)+x) for x in ("-wal","-shm","-journal")
                         if os.path.lexists(str(path)+x))):
        info = item.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != owner
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise ValueError("private regular database files required")
    return path


def _environment():
    # Prevent existing app environment options from producing external
    # invitation URLs or a misleading HTTPS configuration in local staging.
    if any(os.environ.get(k) for k in
           ("TECTX_PUBLIC_URL","TECTX_ALLOWED_HOSTS","TECTX_HTTPS_ONLY")):
        raise ValueError("external deployment environment is not valid for staging")


def _probe(path, statements, *, review=False):
    deadline = time.monotonic()+PROBE_SECONDS
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True,
                                 timeout=PROBE_TIMEOUT)) as db:
        db.execute("PRAGMA query_only=ON")
        db.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
        for sql in statements:
            db.execute(sql).fetchone()
        if review:
            has_lifecycle=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='account_disabled'").fetchone()
            sql="SELECT 1 FROM users u WHERE role='admin'"
            if has_lifecycle:
                sql+=" AND NOT EXISTS (SELECT 1 FROM account_disabled d WHERE d.user_id=u.id)"
            if db.execute(sql+" LIMIT 1").fetchone() is None:
                raise ValueError("initialized administrator required")
            if db.execute("SELECT 1 FROM claims LIMIT 1").fetchone() is None:
                raise ValueError("initialized curriculum required")


def preflight(config, *, expected_bindings=None):
    """Read-only basic dependency check, not integrity or proof certification."""
    _environment()
    if type(config.port) is not int or not 1024 <= config.port <= 65535:
        raise ValueError("invalid staging port")
    review = _private_file(config.review_db)
    if not os.access(review,os.R_OK|os.W_OK):
        raise ValueError("writable private review database required")
    if config.research_db is not None:
        research = _private_file(config.research_db)
        if os.path.samefile(review,research):
            raise ValueError("review and research databases must be distinct")
    else:
        research = None
    if config.project_config is not None and research is not None:
        raise ValueError("project and legacy research modes are mutually exclusive")
    if config.project_config is not None:
        catalog=project_access.read_catalog(config.project_config,review)
        if expected_bindings is not None and {k:v.binding for k,v in catalog.items()} != expected_bindings:
            raise ValueError("project configuration changed; restart and reconcile grants")
    for asset in (DEFAULT_SEED,SOURCE_DOCX,ROOT/"static/index.html",
                  ROOT/"static/app.js",ROOT/"scholar.html",ROOT/"evidence.html",
                  ROOT/"static/scholar.js",ROOT/"static/evidence.js",
                  ROOT/"projects.html",ROOT/"static/projects.js"):
        if not asset.is_file():
            raise ValueError("required staging asset unavailable")
    _probe(review, REVIEW_PROBES, review=True)
    if research is not None:
        _probe(research, RESEARCH_PROBES)
    return {"version":VERSION,"status":"ready","profile":"local-staging",
            "research_configured":research is not None,
            "project_configured":config.project_config is not None,
            "scope":"basic local dependency probe; no proof replay or hosted assurance"}


def _health(status, code=200):
    return JSONResponse({"version":VERSION,"status":status},status_code=code,
                        headers={"Cache-Control":"private, no-store"})


class LocalBoundary:
    """ASGI boundary for the dedicated launcher, not a remote-access gateway."""
    def __init__(self,app,port):
        self.app=app
        self.allowed_host=f"{HOST}:{port}".encode("ascii")

    async def __call__(self,scope,receive,send):
        if scope["type"]=="lifespan":
            await self.app(scope,receive,send)
            return
        if scope["type"]=="websocket":
            await send({"type":"websocket.close","code":1008})
            return
        if scope["type"]!="http":
            return
        headers=scope.get("headers",[])
        hosts=[v.lower() for k,v in headers if k.lower()==b"host"]
        peer=scope.get("client")
        forwarded=any(k.lower()==b"forwarded" or k.lower().startswith(b"x-forwarded-")
                      or k.lower() in (b"x-real-ip",b"x-original-host") for k,_ in headers)
        if (not peer or peer[0]!=HOST or hosts!=[self.allowed_host]
                or forwarded or scope.get("scheme")!="http"):
            await _health("forbidden",403)(scope,receive,send)
            return

        async def no_store(message):
            if message["type"]=="http.response.start":
                h=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"cache-control"]
                h.append((b"cache-control",b"private, no-store"))
                message={**message,"headers":h}
            await send(message)
        await self.app(scope,receive,no_store)


def create_staging_app(config):
    preflight(config)
    # Reuse the authoritative faculty app. Its existing initialization may
    # run idempotent schema statements; preflight disallows empty/new stores.
    app=create_app(config.review_db,research_db=config.research_db,
                   project_config=config.project_config)
    expected_bindings=app.state.project_catalog_bindings

    @app.get("/healthz/live")
    def live():
        return _health("live")

    @app.get("/healthz/ready")
    def ready():
        try:
            preflight(config,expected_bindings=expected_bindings)
        except (OSError,ValueError,sqlite3.Error,TypeError,RecursionError):
            return _health("not_ready",503)
        return _health("ready")

    return LocalBoundary(app,config.port)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("check","serve"))
    parser.add_argument("--config",required=True)
    parser.add_argument("--approve-local-staging",action="store_true")
    args=parser.parse_args(argv)
    if args.command=="serve" and not args.approve_local_staging:
        parser.error("explicit local staging approval required")
    try:
        config=read_config(args.config)
        if args.command=="check":
            print(json.dumps(preflight(config),sort_keys=True))
            return 0
        os.umask(0o077)
        app=create_staging_app(config)
        import uvicorn
        uvicorn.run(app,host=HOST,port=config.port,workers=1,reload=False,
                    proxy_headers=False,access_log=False,server_header=False,
                    ws="none",limit_concurrency=16,timeout_keep_alive=5,
                    timeout_graceful_shutdown=30)
        return 0
    except (OSError,ValueError,TypeError,sqlite3.Error,RecursionError):
        # Do not disclose paths, contents, or backend exceptions.
        print(json.dumps({"version":VERSION,"status":"not_ready"},sort_keys=True))
        return 1


if __name__=="__main__":
    raise SystemExit(main())
