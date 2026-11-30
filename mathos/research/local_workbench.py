"""Loopback-only read-only REMETHEON research status dashboard.

The database is never opened for writing. Counts describe stored records, not
freshly verified theorems, scientific validity, or solved research gaps.
"""
import argparse
import json
import math
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def snapshot(path):
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True, timeout=2)
    try:
        db.execute("BEGIN")
        tables = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        counts = {}
        for name, table, where in (
                ("stored_theorem_records", "theorem_record", ""),
                ("quarantined_records", "theorem_quarantine", ""),
                ("typed_gap_tasks", "acceleration_gap", ""),
                ("tasks_with_stored_proof", "acceleration_gap", " WHERE proof IS NOT NULL"),
                ("signed_worker_requests", "authenticated_worker_nonce", ""),
                ("consumed_worker_requests", "authenticated_worker_nonce", " WHERE consumed=1")):
            counts[name] = (db.execute("SELECT count(*) FROM " + table + where).fetchone()[0]
                            if table in tables else None)
        return {"version": "research-status/v1", "counts": counts,
                "fresh_kernel_replay": False, "scope": "local database inventory only"}
    finally:
        db.close()


def history_snapshot(path, *, after=0, limit=50):
    """Page the existing coordinator journal, without writing or replaying it.

    Sequences are database-local insertion order, not timestamps or global
    identities. Stored outcomes, including proof-looking labels, are historical
    scheduler reports and are not current mathematical verdicts.
    """
    if type(after) is not int or not 0 <= after <= 2**63 - 1:
        raise ValueError("invalid history cursor")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("invalid history page size")
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True, timeout=2)
    try:
        db.execute("BEGIN")
        initialized = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='continuous_event'"
        ).fetchone() is not None
        rows = db.execute(
            "SELECT seq,claim,direction,method,status,root,elapsed "
            "FROM continuous_event WHERE seq>? ORDER BY seq LIMIT ?",
            (after, limit + 1),
        ).fetchall() if initialized else []
        events = []
        for seq, claim, direction, method, status, root, elapsed in rows[:limit]:
            # Do not turn malformed storage into apparently valid history.
            if (type(seq) is not int or seq <= after
                    or any(type(x) is not str or len(x) > 1024
                           for x in (claim, direction, method, status))
                    or (root is not None and (type(root) is not str or len(root) > 1024))
                    or type(elapsed) not in (int, float)
                    or not math.isfinite(elapsed) or elapsed < 0):
                raise ValueError("invalid stored history record")
            events.append({
                "sequence": str(seq), "claim": claim or None,
                "direction": direction, "method": method,
                "stored_outcome": status, "root_reference": root,
                "elapsed_seconds": elapsed,
            })
        return {
            "version": "research-history/v1",
            "source": "continuous_event",
            "ordering": "database-local insertion sequence; no event timestamp recorded",
            "history_initialized": initialized,
            "events": events,
            "next_after": events[-1]["sequence"] if len(rows) > limit else None,
            "fresh_kernel_replay": False,
            "scope": "historical scheduler outcomes only; not current proof status",
        }
    finally:
        db.close()


HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>REMETHEON research status</title>
<style>body{font:16px system-ui;max-width:760px;margin:48px auto;padding:0 24px;
color:#18212d;background:#f7f8fa}h1{letter-spacing:-.03em}p{line-height:1.5}
dl{display:grid;grid-template-columns:1fr auto;gap:16px;background:white;
padding:24px;border:1px solid #d9e0e7;border-radius:12px}dd{margin:0;font-weight:600}
button{padding:10px 16px;font:inherit}small{color:#475467}</style>
<h1>REMETHEON / MathOS</h1><p>Live local research inventory</p>
<button id="refresh" type="button">Refresh</button><dl id="counts"></dl>
<p id="status" role="status"></p><h2>Competitive gap analysis</h2><p id="gap-status"></p><ol id="frontier"></ol><small>Stored evidence counts are not freshly replayed
proofs or solved mathematical research gaps.</small>
<script>async function refresh(){let status=document.getElementById('status');
try{let r=await fetch('/api/status',{cache:'no-store'});if(!r.ok)throw Error();
let d=await r.json(),list=document.getElementById('counts');list.replaceChildren();
for(let [k,v] of Object.entries(d.counts)){let a=document.createElement('dt'),
b=document.createElement('dd');a.textContent=k.replaceAll('_',' ');
b.textContent=v===null?'Not initialized':String(v);list.append(a,b)}
status.textContent='Inventory loaded; no fresh kernel replay.'}
catch{status.textContent='Unable to read local database.'}}
async function gaps(){let status=document.getElementById('gap-status');
try{let r=await fetch('/api/gaps',{cache:'no-store'});if(!r.ok)throw Error();
let d=(await r.json()).body, list=document.getElementById('frontier');
list.replaceChildren();status.textContent=d.open_gates.length+' acceptance gates open in baseline; not a product rating.';
for(let x of d.frontier){let li=document.createElement('li');
li.textContent=x.gate.replaceAll('_',' ')+' — '+x.unblocks_downstream+' downstream gates';
list.append(li)}}
catch{status.textContent='Unable to compute gap report.'}}
document.getElementById('refresh').addEventListener('click',()=>{refresh();gaps()});refresh();gaps();</script>
"""


def serve(path, port=8765):
    path = Path(path).resolve(strict=True)
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid local port")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                self.send_error(403)
                return
            if self.path == "/":
                raw, mime = HTML.encode(), "text/html; charset=utf-8"
            elif self.path == "/api/status":
                try:
                    raw = json.dumps(snapshot(path)).encode()
                except (OSError, sqlite3.Error):
                    self.send_error(503, "Local database unavailable")
                    return
                mime = "application/json"
            elif self.path == "/api/gaps":
                from mathos.research.competitive_gaps import analyze
                raw = json.dumps(analyze()).encode()
                mime = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Local research dashboard: http://127.0.0.1:{port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    serve(args.db, args.port)
