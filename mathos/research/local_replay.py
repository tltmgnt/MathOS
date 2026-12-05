"""Local operator-gated, read-only replay of one exact stored theorem.

A request is a content-bound plan, not an authorization token. The HTTP
application cannot execute it. The local operator trusts the checkout,
SQLite store, Lean binary, Mathlib artifacts and execution environment.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile

from remetheon.memory.theorem_memory import (
    TheoremMemory, ReplayFailure, INIT_PROFILE, MATHLIB_PROFILE, _digest, _id,
)

BUDGET = {"wall_seconds": 120, "backend_timeout_seconds": 20,
          "max_records": 32, "max_edges": 256, "max_record_bytes": 262144,
          "max_total_bytes": 2097152}
MAX_REQUEST_BYTES = 8192
MAX_REPORT_BYTES = 131072


class BudgetExceeded(ValueError):
    pass


def _connect(path):
    db = sqlite3.connect(Path(path).resolve(strict=True).as_uri() + "?mode=ro",
                         uri=True, timeout=2)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        return db
    except BaseException:
        db.close()
        raise


def make_request(path, rid):
    _id(rid)
    db = _connect(path)
    try:
        row = db.execute("SELECT profile,goal_id FROM theorem_record WHERE id=?",
                         (rid,)).fetchone()
        if row is None:
            return None
        profile, goal = row
        _id(goal)
        if profile not in (INIT_PROFILE, MATHLIB_PROFILE):
            raise ValueError("unknown stored profile")
        body = {"version": "local-replay-request/v1", "record_id": rid,
                "goal_id": goal, "profile": profile, "budget": dict(BUDGET)}
        return {"body": body, "request_id": _digest(body)}
    finally:
        db.close()


def validate_request(request):
    if type(request) is not dict or set(request) != {"body", "request_id"}:
        raise ValueError("invalid request envelope")
    body = request["body"]
    if (type(body) is not dict or set(body) !=
            {"version", "record_id", "goal_id", "profile", "budget"}
            or body["version"] != "local-replay-request/v1"
            or body["profile"] not in (INIT_PROFILE, MATHLIB_PROFILE)
            or type(body["budget"]) is not dict
            or set(body["budget"]) != set(BUDGET)
            or any(type(body["budget"][k]) is not int or body["budget"][k] != v
                   for k,v in BUDGET.items())
            or _digest(body) != request["request_id"]):
        raise ValueError("invalid request identity or budget")
    _id(body["record_id"])
    _id(body["goal_id"])
    return body


class _ReadOnlyMemory(TheoremMemory):
    """Reuse the authoritative load/resolve/verify path; never create schema."""
    def __init__(self, path, lean, mathlib_root):
        self.db = _connect(path)
        self.lean, self.mathlib_root = lean, mathlib_root
        self.timeout = BUDGET["backend_timeout_seconds"]
        self.records = set()
        self.edges = self.bytes = 0
        self.checked = []

    def _load(self, rid):
        _id(rid)
        if rid not in self.records:
            if len(self.records) >= BUDGET["max_records"]:
                raise BudgetExceeded("record budget")
            row = self.db.execute(
                "SELECT length(CAST(body AS BLOB)) FROM theorem_record WHERE id=?",
                (rid,)).fetchone()
            if row is None or type(row[0]) is not int:
                raise ValueError("missing or malformed record")
            if (row[0] > BUDGET["max_record_bytes"]
                    or self.bytes + row[0] > BUDGET["max_total_bytes"]):
                raise BudgetExceeded("record byte budget")
            self.records.add(rid)
            self.bytes += row[0]
        body = super()._load(rid)
        self.edges += len(body["dependencies"])
        if self.edges > BUDGET["max_edges"]:
            raise BudgetExceeded("edge budget")
        return body

    def _verify(self, body, resolved):
        item = super()._verify(body, resolved)
        report = item["evidence"]
        # Only bounded, non-diagnostic provenance; no paths or proof bodies.
        fields = ("id", "profile", "source_sha256", "lean_version",
                  "mathlib_revision", "manifest_sha256", "transitive_axioms")
        evidence = {k: report[k] for k in fields if k in report}
        self.checked.append({"record_id": _digest(body), "evidence": evidence})
        return item


def _receipt(request, status, checked=()):
    body = {"version": "local-replay-receipt/v1", "request_id": request["request_id"],
            "record_id": request["body"]["record_id"], "status": status,
            "fresh_kernel_replay": status == "kernel_checked",
            "checked_records": list(checked) if status == "kernel_checked" else [],
            "independent_review": False, "semantic_review": "not_performed",
            "scope": "exact stored formal goal at read snapshot; not novelty or external attestation"}
    return {"body": body, "receipt_id": _digest(body)}


def replay_local(request, path, *, lean=None, mathlib_root=None):
    """Worker function; production CLI wraps it in an overall process deadline."""
    body = validate_request(request)
    if body["profile"] == INIT_PROFILE and lean is None:
        return _receipt(request, "unavailable")
    if body["profile"] == MATHLIB_PROFILE and mathlib_root is None:
        return _receipt(request, "unavailable")
    memory = None
    try:
        memory = _ReadOnlyMemory(path, lean, mathlib_root)
        root = memory.db.execute("SELECT profile,goal_id FROM theorem_record WHERE id=?",
                                 (body["record_id"],)).fetchone()
        if root is not None and root != (body["profile"],body["goal_id"]):
            return _receipt(request, "request_mismatch")
        item = memory.replay(body["record_id"])
        evidence = item["evidence"]
        if evidence["id"] != body["goal_id"] or evidence["profile"] != body["profile"]:
            return _receipt(request, "request_mismatch")
        return _receipt(request, "kernel_checked", memory.checked)
    except BudgetExceeded:
        return _receipt(request, "budget_exhausted")
    except ReplayFailure as exc:
        status = exc.report.get("status")
        return _receipt(request, status if status in ("deferred","rejected","unavailable") else "unresolved")
    except (OSError, sqlite3.Error):
        return _receipt(request, "unavailable")
    except (ValueError, TypeError, KeyError, RecursionError, ArithmeticError):
        return _receipt(request, "invalid_or_quarantined_record")
    finally:
        if memory is not None:
            memory.close()


def _read_request(path):
    with open(path, "rb") as f:
        raw = f.read(MAX_REQUEST_BYTES + 1)
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("request exceeds byte budget")
    request = json.loads(raw)
    validate_request(request)
    return request


def run_bounded(request_path, db, *, lean=None, mathlib_root=None):
    """POSIX-only local supervisor, one request, no network service."""
    request = _read_request(request_path)
    if os.name != "posix":
        return _receipt(request, "unsupported_supervisor")
    # Pass a private copy so the request cannot change between parent and worker.
    with tempfile.TemporaryDirectory(prefix="mathos-replay-") as tmp:
        fixed = Path(tmp)/"request.json"
        fixed.write_text(json.dumps(request, allow_nan=False), encoding="utf-8")
        cmd = [sys.executable, "-m", "mathos.research.local_replay", "_worker",
               "--request", str(fixed), "--db", str(Path(db).resolve())]
        if lean is not None:
            cmd += ["--lean", os.path.abspath(lean)]
        if mathlib_root is not None:
            cmd += ["--mathlib-root", str(Path(mathlib_root).resolve())]
        with tempfile.TemporaryFile() as out:
            try:
                proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.DEVNULL,
                                        start_new_session=True)
            except OSError:
                return _receipt(request, "unavailable")
            try:
                proc.wait(timeout=BUDGET["wall_seconds"])
            except subprocess.TimeoutExpired:
                return _receipt(request, "budget_exhausted")
            finally:
                # Clean up remaining descendants in this process group as well.
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
            if proc.returncode:
                return _receipt(request, "worker_failed")
            out.seek(0)
            raw = out.read(MAX_REPORT_BYTES + 1)
        try:
            if len(raw) > MAX_REPORT_BYTES:
                raise ValueError()
            receipt = json.loads(raw)
            b = receipt["body"]
            if (type(receipt) is not dict or set(receipt) != {"body", "receipt_id"}
                    or type(b) is not dict or receipt["receipt_id"] != _digest(b)
                    or b["request_id"] != request["request_id"]
                    or b["record_id"] != request["body"]["record_id"]
                    or b["version"] != "local-replay-receipt/v1"
                    or b["status"] not in ("kernel_checked", "budget_exhausted",
                        "request_mismatch", "unavailable", "deferred", "rejected",
                        "unresolved", "invalid_or_quarantined_record")
                    or b["fresh_kernel_replay"] is not (b["status"] == "kernel_checked")
                    or b["independent_review"] is not False
                    or type(b["checked_records"]) is not list
                    or (b["status"] != "kernel_checked" and b["checked_records"])
                    or (b["status"] == "kernel_checked" and not any(
                        x["record_id"] == b["record_id"] and
                        x["evidence"]["id"] == request["body"]["goal_id"] and
                        x["evidence"]["profile"] == request["body"]["profile"]
                        for x in b["checked_records"]))):
                raise ValueError()
            return receipt
        except (ValueError, TypeError, KeyError):
            return _receipt(request, "worker_failed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "_worker"])
    parser.add_argument("--request", required=True)
    parser.add_argument("--db", required=True)
    parser.add_argument("--lean", help="trusted installed Lean executable (absolute path)")
    parser.add_argument("--mathlib-root", help="trusted prebuilt pinned checkout")
    parser.add_argument("--approve-local-replay", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "run" and not args.approve_local_replay:
        parser.error("explicit local operator approval required")
    if args.lean and not Path(args.lean).is_absolute():
        parser.error("Lean executable must be an absolute path")
    try:
        if args.command == "run":
            result = run_bounded(args.request, args.db, lean=args.lean,
                                 mathlib_root=args.mathlib_root)
        else:
            result = replay_local(_read_request(args.request), args.db,
                                  lean=args.lean, mathlib_root=args.mathlib_root)
    except (ValueError, OSError, RecursionError):
        parser.error("invalid or unavailable replay request")
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
