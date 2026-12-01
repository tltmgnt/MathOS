"""Single-writer persistent search over one replay-bound portfolio model.

Checkpoint data is local scheduling state, never proof evidence. Both
endpoint certificates are freshly checked on every successful return.
"""
import json
import sqlite3

from mathos.memory.portfolio_bound_certificates import _binding
from mathos.memory.portfolio_topk import make_topk_certificate, kernel_check_topk
from mathos.memory.theorem_memory import _digest, _json
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _next_subset(current, n, k):
    """Successor in size-then-lexical order; None marks exhausted search."""
    size = len(current)
    if size:
        for i in range(size - 1, -1, -1):
            if current[i] < n - size + i:
                start = current[i] + 1
                return current[:i] + list(range(start, start + size - i))
    if size < min(k, n):
        return list(range(size + 1))
    return None


class PortfolioCheckpoint:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("""CREATE TABLE IF NOT EXISTS portfolio_checkpoint (
            model_id TEXT PRIMARY KEY, payload TEXT NOT NULL,
            checksum TEXT NOT NULL)""")

    def close(self):
        self.db.close()

    def step(self, context, scenarios, k, *, lean_executable, lean_path,
             expected_model_id=None, max_trials=8, timeout=30, limits=None,
             max_replays=1000, max_candidates=32):
        """Resume a bounded finite search and atomically commit checked endpoints.

        Supply expected_model_id when resuming a particular research project;
        a changed live portfolio then raises instead of starting another model.
        Without that argument a changed model opens a distinct checkpoint.
        A failed replay, kernel check, or resource limit rolls back the step.
        Single writer only across both databases; no cross-DB transaction claim.
        Separate work limits per replay, compilation and kernel invocation.
        """
        if type(max_trials) is not int or max_trials < 0:
            raise ValueError("invalid trial cap")
        budget = Budget(Limits() if limits is None else limits)
        if max_trials > budget.limits.max_nodes:
            raise ResourceLimitError("trial cap exceeds node limit")
        manifest, identity, model = _binding(context, scenarios, k, limits,
                                            max_replays, max_candidates)
        if expected_model_id is not None and expected_model_id != identity:
            raise ValueError("stale expected portfolio model")
        n = len(model["routes"])

        def verify(cert):
            if not kernel_check_topk(model, k, cert,
                    lean_executable=lean_executable, lean_path=lean_path,
                    timeout=timeout, limits=limits):
                raise ValueError("kernel certificate rejected")

        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT payload,checksum FROM portfolio_checkpoint WHERE model_id=?",
                (identity,)).fetchone()
            if row is None:
                initial = make_topk_certificate(model, k, [], limits=limits)
                state = {"manifest": manifest, "low": initial, "high": initial,
                         "cursor": _next_subset([], n, k), "trials": 1}
            else:
                state = json.loads(row[0])
                if (_digest(state) != row[1] or
                        state.get("manifest") != manifest):
                    raise ValueError("invalid checkpoint identity or checksum")
                cursor = state.get("cursor")
                if cursor is not None and (
                        type(cursor) is not list or
                        any(type(i) is not int or not 0 <= i < n for i in cursor)
                        or cursor != sorted(set(cursor)) or len(cursor) > k):
                    raise ValueError("invalid checkpoint cursor")
                if type(state.get("trials")) is not int or state["trials"] < 1:
                    raise ValueError("invalid checkpoint trial counter")
            # Stored endpoints must not become trusted after restart.
            verify(state["low"])
            if state["high"] != state["low"]:
                verify(state["high"])
            if state["low"]["lower"] > state["high"]["upper"]:
                raise ValueError("inconsistent checkpoint interval")
            before = [state["low"]["lower"], state["high"]["upper"]]
            history, tried = [before], 0
            while (tried < max_trials and state["cursor"] is not None
                   and state["low"]["lower"] < state["high"]["upper"]):
                cursor = state["cursor"]
                budget.tick(1 + n + len(cursor))
                candidate = make_topk_certificate(model, k, cursor, limits=limits)
                if (candidate["lower"] > state["low"]["lower"] or
                        candidate["upper"] < state["high"]["upper"]):
                    verify(candidate)
                    if candidate["lower"] > state["low"]["lower"]:
                        state["low"] = candidate
                    if candidate["upper"] < state["high"]["upper"]:
                        state["high"] = candidate
                state["cursor"] = _next_subset(cursor, n, k)
                state["trials"] += 1
                tried += 1
                lo, hi = state["low"]["lower"], state["high"]["upper"]
                if lo > hi:
                    raise ValueError("inconsistent certificate interval")
                history.append([lo, hi])
            # Check live model again before committing. Assumes no concurrent
            # mutation after this replay; not an atomic cross-database snapshot.
            fresh, fresh_id, _ = _binding(context, scenarios, k, limits,
                                          max_replays, max_candidates)
            if fresh_id != identity or fresh != manifest:
                raise ValueError("portfolio changed during checkpoint step")
            self.db.execute(
                "INSERT INTO portfolio_checkpoint VALUES (?,?,?) "
                "ON CONFLICT(model_id) DO UPDATE SET "
                "payload=excluded.payload,checksum=excluded.checksum",
                (identity, _json(state), _digest(state)))
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
        lo, hi = state["low"]["lower"], state["high"]["upper"]
        return {"model_id": identity, "lower": lo, "upper": hi,
                "selected_records": [model["root_ids"][i]
                                     for i in state["low"]["selected"]],
                "certificates": [state["low"], state["high"]],
                "history": history, "trials": tried,
                "total_candidates_considered": state["trials"],
                "reason": ("interval_closed" if lo == hi else
                           "search_exhausted" if state["cursor"] is None else
                           "trial_limit"),
                "status": "REPLAY_BOUND_KERNEL_CHECKED_INTERVAL",
                "mathematical_certification": "NOT_CERTIFIED"}
