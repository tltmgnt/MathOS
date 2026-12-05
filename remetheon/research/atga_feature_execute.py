"""Experimental multi-file workspace validation; never apply or authorize release.

Only the repository-authored deterministic synthesis candidate is accepted.
The pinned TopoRepair run_gate primitive is reused with isolation required;
the single-literal repair plan API is deliberately not extended or bypassed.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_cycle as cycle
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import atga_synthesis as syn

DEPENDENCIES = ("mathos/__init__.py", "mathos/core.py", "mathos/agents.py",
                "mathos/ai_engine.py", "mathos/math_engine.py", syn.WEB)
GATES = {
    "regression": "atga_regression.py",
    "security": "atga_security.py",
    "independent-check": "atga_independent.py",
}
# Fixed reviewed fixture scripts; never supplied by candidate or model.
SCRIPTS = {
    GATES["regression"]: """from pathlib import Path
import sys
if not Path('mathos/workspace.py').is_file():
    sys.exit(42)
from mathos.workspace import solve_problem
assert solve_problem({'problem': '2x + 5 = 13'})['answer'] == '4'
r = solve_problem({'problem': '3x = 1'})
assert r['answer'] == '1/3' and r['verification_status'] == 'verified'
try:
    solve_problem({'problem': 'x^2=4'})
except ValueError:
    pass
else:
    raise AssertionError('unsupported equation accepted')
""",
    GATES["security"]: """from io import BytesIO
from email.message import Message
from types import SimpleNamespace
from mathos.workspace import WorkspaceHandler
# Exercise request handling without sockets in the isolated namespace.
def request(method, path, headers, data=b''):
    h = object.__new__(WorkspaceHandler)
    h.server = SimpleNamespace(server_port=8001)
    h.path = path
    h.headers = Message()
    for k, v in headers.items():
        h.headers[k] = v
    h.rfile = BytesIO(data)
    output = []
    h.json_response = lambda status, body: output.append((status, body))
    h.respond = lambda status, body, content_type: output.append((status, body))
    getattr(h, method)()
    return output[0]
host = {'Host': '127.0.0.1:8001'}
assert request('do_GET', '/', {'Host': 'evil.invalid'})[0] == 403
assert request('do_GET', '/../../etc/passwd', host)[0] == 404
assert request('do_POST', '/api/solve', host)[0] == 403
headers = dict(host, Origin='http://127.0.0.1:8001')
headers.update({'Content-Type': 'application/json', 'Content-Length': '4097'})
assert request('do_POST', '/api/solve', headers)[0] == 413
data = b'{"problem":"2x + 5 = 13"}'
headers['Content-Length'] = str(len(data))
status, result = request('do_POST', '/api/solve', headers, data)
assert status == 200 and result['answer'] == '4'
""",
    GATES["independent-check"]: """from pathlib import Path
from html.parser import HTMLParser
from mathos.workspace import solve_problem
from fractions import Fraction
for a,b,c in [(7,2,9),(-3,4,2),(2,-7,0)]:
    equation = f'{a}x {b:+d} = {c}'
    answer = solve_problem({'problem': equation})['answer']
    assert a * Fraction(answer) + b == c
class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
html = Path('mathos/workspace_assets/index.html').read_text()
parser = Markup()
parser.feed(html)
assert ('label', {'for': 'problem'}) in parser.tags
assert any(tag == 'textarea' and attrs.get('id') == 'problem' for tag, attrs in parser.tags)
assert any(tag == 'script' and attrs.get('src') == '/workspace.js' for tag, attrs in parser.tags)
js = Path('mathos/workspace_assets/workspace.js').read_text()
assert 'history.length=0' in js and 'textContent' in js
assert not any(x in js for x in ('innerHTML','localStorage','sessionStorage','document.cookie'))
""",
}
# This fixed host wrapper only calls the pinned, reviewed run_gate primitive.
# No candidate code executes on the host.
RUNNER = """import json,sys
from pathlib import Path
from repair import run_gate
root=Path(sys.argv[1])
snapshot={p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
result=run_gate(snapshot,sys.argv[2],int(sys.argv[3]),require_isolation=True)
print(json.dumps(result,sort_keys=True))
"""
PROBE = {"backend": "bubblewrap-required", "probe_passed": True,
         "probe_status": "passed", "execution_authorized": False}


def prepare(checkout, source):
    """Return a reviewable campaign binding source, feature, dependencies and gates."""
    candidate = syn.synthesize(checkout, source)
    body = candidate["body"]
    root = Path(source).resolve(strict=True)
    manifest = {p: ex.sha(ex.read_source(root, p)) for p in DEPENDENCIES}
    cycle.clean_snapshot(root, manifest, body["subject"])
    if ac.subject(root) != body["subject"]:
        raise ValueError("Subject changed while preparing campaign")
    campaign = {"schema": "mathos.atga-feature-campaign/1",
                "subject": body["subject"], "candidate_digest": candidate["digest"],
                "planning_digest": body["planning_digest"], "gate": "workspace",
                "files": manifest, "gate_scripts": {k: ex.sha(v.encode()) for k, v in SCRIPTS.items()},
                "runner_sha256": ex.sha(RUNNER.encode()), "tru_commit": planner.TRU_COMMIT,
                "module_pins": ex.PINS}
    return {"campaign": campaign, "sha256": ex.fingerprint(campaign)}, candidate


def snapshots(source, campaign, candidate):
    before = cycle.clean_snapshot(source, campaign["files"], campaign["subject"])
    after = dict(before)
    changes = candidate["body"]["files"]
    if len(changes) != 4 or {r["path"] for r in changes} != {syn.WEB, *syn.FILES}:
        raise ValueError("Unexpected feature paths")
    for row in changes:
        path = row["path"]
        data = row["content"].encode()
        if ex.sha(data) != row["after_sha256"] or len(data) > ex.MAX_FILE:
            raise ValueError("Candidate file mismatch")
        if row["operation"] == "modify":
            if path not in before or ex.sha(before[path]) != row["before_sha256"]:
                raise ValueError("Wrong baseline bytes")
        elif row["operation"] != "add" or path in before or row["before_sha256"] is not None:
            raise ValueError("Invalid addition")
        after[path] = data
    for name, script in SCRIPTS.items():
        if name in before or name in after or campaign["gate_scripts"][name] != ex.sha(script.encode()):
            raise ValueError("Gate script mismatch")
        before[name] = after[name] = script.encode()
    if any(sum(map(len, snap.values())) > ex.MAX_TOTAL for snap in (before, after)):
        raise ValueError("Snapshot exceeds limit")
    return before, after


def checked_gate(modules, snapshot, script, expected):
    with tempfile.TemporaryDirectory(prefix="atga-multi-") as tmp:
        staged = Path(tmp) / "source"
        ex.stage(staged, snapshot)
        code, row = ex.invoke(modules, "feature_runner.py", [staged, script, expected], 35)
        if code != 0 or type(row) is not dict:
            raise ValueError("Gate runner failed")
        actual = {p.relative_to(staged).as_posix(): p.read_bytes() for p in staged.rglob("*")
                  if p.is_file() and not p.is_symlink()}
        if actual != snapshot or any(p.is_symlink() for p in staged.rglob("*")):
            raise ValueError("Staged manifest changed")
    if row.get("status") == "passed":
        if (row != {"status": "passed", "exit_code": expected, "expected_exit_code": expected}
                or type(row["exit_code"]) is not int or type(row["expected_exit_code"]) is not int):
            raise ValueError("Invalid passing gate evidence")
    elif row.get("status") == "failed":
        reason = row.get("reason")
        if reason is not None:
            if set(row) != {"status", "reason"} or reason not in ("runner-error-or-timeout", "workspace-mutated"):
                raise ValueError("Invalid failure evidence")
        elif (set(row) != {"status", "exit_code", "expected_exit_code"}
              or type(row["exit_code"]) is not int or row["exit_code"] == expected
              or type(row["expected_exit_code"]) is not int or row["expected_exit_code"] != expected):
            raise ValueError("Invalid failed exit evidence")
    else:
        raise ValueError("Unknown gate outcome")
    return row


def execute(checkout, source, request, approved, *, allow_run=False):
    if allow_run is not True:
        raise ValueError("Explicit experimental execution opt-in required")
    fresh, candidate = prepare(checkout, source)
    if (not ex.valid_sha(approved) or fresh["sha256"] != approved
            or planner.canonical(request) != planner.canonical(fresh)):
        raise ValueError("Exact fresh campaign approval required")
    campaign = fresh["campaign"]
    before, after = snapshots(source, campaign, candidate)
    modules = ex.pinned_modules(checkout)
    modules["feature_runner.py"] = RUNNER.encode()
    code, probe = ex.invoke(modules, "isolation.py", ["--probe"], 30)
    if (code != 0 or probe != PROBE or probe["probe_passed"] is not True
            or probe["execution_authorized"] is not False):
        raise ValueError("Required isolation probe failed")
    results = {}
    steps = [("baseline-regression", before, GATES["regression"], 42)]
    steps += [(k, after, v, 0) for k, v in GATES.items()]
    for name, snap, script, expected in steps:
        results[name] = (checked_gate(modules, snap, script, expected)
                         if all(r["status"] == "passed" for r in results.values())
                         else {"status": "blocked"})
    # Reproduce entire approved campaign, not just an output digest.
    again, again_candidate = prepare(checkout, source)
    if planner.canonical((again, again_candidate)) != planner.canonical((fresh, candidate)):
        raise ValueError("Source or candidate changed during validation")
    passed = all(row["status"] == "passed" for row in results.values())
    body = {"schema": "mathos.atga-feature-execution/1", "subject": campaign["subject"],
            "campaign_sha256": approved, "candidate_digest": candidate["digest"],
            "gate": "workspace", "tru_commit": planner.TRU_COMMIT,
            "module_pins": ex.PINS, "runner_sha256": campaign["runner_sha256"],
            "gate_scripts": campaign["gate_scripts"], "probe": probe, "results": results,
            "status": "candidate-review-required" if passed else "failed",
            "verified_gate_count": 0, "release_disposition": "HOLD",
            "execution_authorized": False, "source_mutation_authorized": False,
            "scope": "Scoped isolated native workspace fixtures; no independent browser or privacy acceptance"}
    if passed:
        body["candidate"] = candidate
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("--campaign", type=Path)
    p.add_argument("--approve-sha256")
    p.add_argument("--allow-experimental-run", action="store_true")
    args = p.parse_args()
    try:
        if args.campaign:
            packet = execute(args.checkout, args.source, ex.read_json(args.campaign),
                             args.approve_sha256, allow_run=args.allow_experimental_run)
            print(json.dumps(packet, indent=2, sort_keys=True))
            return 0 if packet["body"]["status"] == "candidate-review-required" else 1
        if args.approve_sha256 or args.allow_experimental_run:
            raise ValueError("Campaign required for execution")
        packet, _ = prepare(args.checkout, args.source)
        print(json.dumps(packet, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        p.exit(1, "Feature validation rejected; no patch published\n")


if __name__ == "__main__":
    raise SystemExit(main())
