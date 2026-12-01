"""Persistent complete partition certificates for finite portfolio models.

Split paths are scheduling state, not trusted bounds. Reconstruct all leaves
from the root, check the entire partition and feasible witness in Lean, and
only then commit. Caller supplies trusted Lean and compiled imports.
"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile

from mathos.memory.portfolio_bound_certificates import _binding
from mathos.memory.portfolio_branch_pruning import make_branch_certificate
from mathos.memory.portfolio_kernel_model import make_certificate
from mathos.memory.theorem_memory import _digest, _json
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def partition_report(model, k, splits, selected, *, limits=None):
    """Reconstruct a full binary tree from a prefix-closed set of split paths.

    Reject dangling paths, illegal splits and resource exhaustion. A leaf
    represents all completions of its fixed/remaining lists, not one subset.
    """
    budget = Budget(Limits() if limits is None else limits)
    initial = make_certificate(model, k, selected, limits=limits)
    routes = model["routes"]
    if (len(routes) != len(set(routes)) or len(selected) != len(set(selected))
            or type(splits) is not list
            or any(type(p) is not str or len(p) >= 64 or
                   any(c not in "01" for c in p) for p in splits)):
        raise ValueError("invalid partition state")
    if 2 * len(splits) + 1 > budget.limits.max_nodes:
        raise ResourceLimitError("partition node limit exceeded")
    requested = set(splits)
    if len(requested) != len(splits):
        raise ValueError("repeated split path")
    visited, leaves = set(), {}
    lower, witness = initial["lower"], list(selected)

    def walk(path, fixed, remaining):
        nonlocal lower, witness
        budget.tick(1 + len(fixed) + len(remaining))
        if path in requested:
            if not remaining or len(fixed) >= k:
                raise ValueError("illegal branch split")
            visited.add(path)
            r, tail = remaining[0], remaining[1:]
            return ["split", walk(path + "1", fixed + [r], tail),
                    walk(path + "0", fixed, tail)]
        cert = make_branch_certificate(model, k, fixed, remaining, limits=limits)
        score = make_certificate(model, k, fixed, limits=limits)["lower"]
        if score > lower:
            lower, witness = score, list(fixed)
        leaves[path] = cert
        return ["leaf", cert["cap"], cert["upper"]]

    tree = walk("", [], list(routes))
    if visited != requested:
        raise ValueError("dangling split path")
    upper = max(c["upper"] for c in leaves.values())
    if upper < lower:
        raise ValueError("partition interval inconsistent")
    return {"tree": tree, "lower": lower, "upper": upper,
            "selected": witness, "leaves": leaves, "work_units": budget.work}


def kernel_check_partition(model, k, splits, selected, *, lean_executable,
                           lean_path, timeout=30, limits=None):
    """Check the concrete global checker equation, not just leaf bounds."""
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("invalid timeout")
    report = partition_report(model, k, splits, selected, limits=limits)
    executable = Path(lean_executable).absolute()
    imports = Path(lean_path).resolve(strict=True)
    if not executable.is_file() or not imports.is_dir():
        raise ValueError("invalid trusted Lean installation or import path")

    def ns(values):
        return "[" + ", ".join(str(n) for n in values) + "]"

    def term(t):
        if t[0] == "leaf":
            return "(.leaf " + str(t[1]) + " " + str(t[2]) + ")"
        return "(.split " + term(t[1]) + " " + term(t[2]) + ")"

    rows = ", ".join("⟨" + str(s["weight"]) + ", " + ns(s["live"]) + "⟩"
                     for s in model["scenarios"])
    expression = ("PortfolioPartitionCertificate.checkGlobal ⟨" +
                  ns(model["routes"]) + ", [" + rows + "]⟩ " +
                  str(k) + " " + str(report["lower"]) + " " +
                  str(report["upper"]) + " " + ns(report["selected"]) +
                  " " + term(report["tree"]))
    source = "import PortfolioPartitionCertificate\nexample : " + expression + " = true := by decide\n"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "Check.lean"
        path.write_text(source, encoding="utf-8")
        subprocess.run([str(executable), str(path)], cwd=directory,
                       env=dict(os.environ, LEAN_PATH=str(imports)),
                       check=True, capture_output=True, text=True, timeout=timeout)
    return report


class PartitionCheckpoint:
    """Single-writer, replay-bound checkpoint with atomic local updates."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("""CREATE TABLE IF NOT EXISTS partition_checkpoint (
            model_id TEXT PRIMARY KEY, payload TEXT NOT NULL,
            checksum TEXT NOT NULL)""")

    def close(self):
        self.db.close()

    def step(self, context, scenarios, k, *, lean_executable, lean_path,
             expected_model_id=None, max_splits=4, timeout=30, limits=None,
             max_replays=1000, max_candidates=32):
        budget = Budget(Limits() if limits is None else limits)
        if type(max_splits) is not int or max_splits < 0:
            raise ValueError("invalid split budget")
        if max_splits > budget.limits.max_nodes:
            raise ResourceLimitError("split budget exceeds node limit")
        manifest, identity, model = _binding(context, scenarios, k, limits,
                                             max_replays, max_candidates)
        if expected_model_id is not None and expected_model_id != identity:
            raise ValueError("stale expected partition model")

        def checked(splits, selected):
            return kernel_check_partition(model, k, splits, selected,
                lean_executable=lean_executable, lean_path=lean_path,
                timeout=timeout, limits=limits)

        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT payload,checksum FROM partition_checkpoint WHERE model_id=?",
                (identity,)).fetchone()
            if row is None:
                splits, selected = [], []
            else:
                state = json.loads(row[0])
                if _digest(state) != row[1] or state.get("manifest") != manifest:
                    raise ValueError("invalid checkpoint checksum or identity")
                splits, selected = state["splits"], state["selected"]
            previous = checked(splits, selected)
            report = previous
            history = [[report["lower"], report["upper"]]]
            for _ in range(max_splits):
                if report["lower"] == report["upper"]:
                    break
                candidates = []
                for path, cert in report["leaves"].items():
                    budget.tick()
                    if (cert["upper"] > report["lower"] and cert["remaining"]
                            and len(cert["fixed"]) < k and len(path) < 64):
                        candidates.append((-cert["upper"], path))
                if not candidates:
                    break
                _, path = min(candidates)
                splits = sorted(splits + [path])
                report = partition_report(model, k, splits, report["selected"],
                                          limits=limits)
                if (report["lower"] < history[-1][0] or
                        report["upper"] > history[-1][1]):
                    raise ValueError("nonmonotone partition refinement")
                history.append([report["lower"], report["upper"]])
            report = checked(splits, report["selected"])
            fresh, fresh_id, _ = _binding(context, scenarios, k, limits,
                                          max_replays, max_candidates)
            if fresh_id != identity or fresh != manifest:
                raise ValueError("portfolio changed during partition step")
            state = {"manifest": manifest, "splits": splits,
                     "selected": report["selected"]}
            self.db.execute("INSERT INTO partition_checkpoint VALUES (?,?,?) "
                "ON CONFLICT(model_id) DO UPDATE SET payload=excluded.payload,"
                "checksum=excluded.checksum",
                (identity, _json(state), _digest(state)))
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
        return {"model_id": identity, "lower": report["lower"],
                "upper": report["upper"], "history": history,
                "selected_records": [model["root_ids"][i] for i in report["selected"]],
                "split_count": len(splits), "leaf_count": len(report["leaves"]),
                "tree": report["tree"],
                "status": "REPLAY_BOUND_PARTITION_CHECKED",
                "mathematical_certification": "NOT_CERTIFIED"}
