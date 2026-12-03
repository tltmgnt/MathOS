"""Sequential, isolated benchmark of contextual composition strategies.

Run with python -m scripts.contextual_strategy_benchmark. Uses only the
pinned Init profile. Synthetic cases are regression fixtures, not a
held-out theorem corpus. Instrumentation is process-local and must not
run alongside other theorem-memory operations in the same process.
"""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from time import perf_counter
from unittest.mock import patch

from remetheon.memory import general_theorem
from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_minimization import minimize_records
from remetheon.memory.contextual_support import prove_guided
from remetheon.memory.proof_discovery import _arrow
from remetheon.memory.theorem_memory import INIT_PROFILE, ReplayFailure, TheoremMemory, _append, _id
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


ARMS = ("full_pool", "guided", "full_then_minimize")


def _positive(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(name + " must be a positive integer")


def fingerprint(memory):
    return hashlib.sha256("\n".join(memory.db.iterdump()).encode()).hexdigest()


class Meter:
    """A shared allowance for checker calls and instrumented Budget.tick units."""

    def __init__(self, checker, tick, check_cap, work_cap):
        self.checker, self.original_tick = checker, tick
        self.check_cap, self.work_cap = check_cap, work_cap
        self.checks, self.work = 0, 0
        self.denied_checks, self.denied_work = 0, 0
        self.outcomes = Counter()
        self.checker_seconds = 0.0

    def check(self, graph, **kwargs):
        if self.checks >= self.check_cap:
            self.denied_checks += 1
            return {**obligation(graph), "status": "deferred",
                    "diagnostic": "benchmark shared checker allowance exhausted"}
        self.checks += 1
        begin = perf_counter()
        try:
            result = self.checker(graph, **kwargs)
            self.outcomes[result.get("status", "missing_status")] += 1
            return result
        finally:
            self.checker_seconds += perf_counter() - begin

    def tick(self, budget, amount=1):
        if type(amount) is not int or amount < 0:
            raise ValueError("invalid benchmark work charge")
        if self.work + amount > self.work_cap:
            self.denied_work += 1
            raise ResourceLimitError("benchmark shared measured-work allowance exhausted")
        self.work += amount
        return self.original_tick(budget, amount)


def compare(context, records, *, check_cap=512, work_cap=5_000_000,
            limits=None, max_replays=1000, arms=ARMS):
    """Compare on identical clones; charge all checks including final replay.

    A returned success is counted only if an additional exact final replay
    fits inside the arm's allowance. A denied check is never delegated to
    the kernel. Work measures existing Budget.tick charges, not all CPU
    operations. Source database and record inventory are not modified.
    Checker invocation counts include failed checks and transitive replay;
    they are not counts of Lean internal inference steps. Per-call timeout
    is inherited from the source memory. No concurrency or global runtime cap.
    """
    if not isinstance(context, ContextualDiscovery) or context.profile != INIT_PROFILE:
        raise ValueError("benchmark requires an Init-profile contextual objective")
    if type(records) is not list or type(arms) not in (tuple, list):
        raise ValueError("invalid benchmark records or arms")
    for value, name in ((check_cap, "check_cap"), (work_cap, "work_cap"),
                        (max_replays, "max_replays")):
        _positive(value, name)
    if not arms or len(set(arms)) != len(arms) or any(a not in ARMS for a in arms):
        raise ValueError("invalid benchmark arm selection")
    for rid in records:
        _id(rid)
    records = list(dict.fromkeys(records))
    limits = Limits() if limits is None else limits
    source = context.memory
    if source.db.in_transaction:
        raise ValueError("benchmark requires an idle source memory")
    baseline = fingerprint(source)
    runs = []
    for arm in arms:
        clone = TheoremMemory(":memory:", lean=source.lean, timeout=source.timeout)
        try:
            source.db.backup(clone.db)
            initial = fingerprint(clone)
            if initial != baseline:
                raise ValueError("benchmark clone differs from baseline")
            ctx = ContextualDiscovery(clone, context._hypotheses, context._conclusion,
                                      profile=context.profile)
            meter = Meter(general_theorem.check, Budget.tick, check_cap, work_cap)
            begin = perf_counter()
            result = {"status": "deferred"}
            first_status = None
            final_status = "not_attempted"
            proof = None
            direct = None
            selection = None
            optimization = None

            def tick(budget, amount=1):
                return meter.tick(budget, amount)

            with patch.object(general_theorem, "check", meter.check), patch.object(Budget, "tick", tick):
                try:
                    if arm == "guided":
                        result = prove_guided(ctx, records, limits=limits, max_replays=max_replays)
                        selection = result.get("selection")
                    else:
                        result = prove_with_records(ctx, records, limits=limits, max_replays=max_replays)
                        first_status = result["status"]
                        if arm == "full_then_minimize" and first_status == "kernel_checked":
                            result = minimize_records(ctx, result["proof"], limits=limits,
                                                      max_replays=max_replays)
                            optimization = result.get("optimization_status")
                    if result["status"] == "kernel_checked":
                        try:
                            item = ctx._checked(result["proof"], ctx._conditional)
                            recipe = item["record"]["recipe"]
                            if recipe["kind"] == "apply":
                                direct = len(set(recipe["arguments"]))
                            elif recipe["kind"] == "term":
                                direct = 0
                            else:
                                raise ValueError("unexpected benchmark proof recipe")
                            proof = result["proof"]
                            final_status = "kernel_checked"
                        except (ValueError, ReplayFailure):
                            final_status = "replay_failed_or_deferred"
                except ResourceLimitError:
                    result = {"status": "deferred"}
            elapsed = perf_counter() - begin
            runs.append({"arm": arm, "baseline": initial, "goal": ctx.goal_id,
                         "first_status": first_status, "candidate_status": result["status"],
                         "final_replay": final_status,
                         "verified_success": final_status == "kernel_checked",
                         "proof": proof, "direct_selected_records": direct,
                         "checker_calls": meter.checks, "checker_outcomes": dict(meter.outcomes),
                         "denied_checker_calls": meter.denied_checks, "charged_work_units": meter.work,
                         "denied_work_charges": meter.denied_work,
                         "checker_seconds": meter.checker_seconds, "elapsed_seconds": elapsed,
                         "selection": selection, "optimization_status": optimization,
                         "new_theorem_records": clone.db.execute(
                             "SELECT count(*) FROM theorem_record").fetchone()[0] -
                             source.db.execute("SELECT count(*) FROM theorem_record").fetchone()[0]})
        finally:
            clone.close()
        if fingerprint(source) != baseline:
            raise ValueError("benchmark source database was modified")
    return {"schema": "mathos.contextual-strategy-benchmark/v1", "profile": INIT_PROFILE,
            "baseline": baseline, "goal": context.goal_id, "records": records,
            "check_cap": check_cap, "work_cap": work_cap, "phase_limits": asdict(limits),
            "max_replays": max_replays, "per_check_timeout": source.timeout, "runs": runs}


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


FALSE = graph({"op": "const", "name": "False"})
TRUE = graph({"op": "const", "name": "True"})


def eq(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0})


def rule(memory, premise, n):
    # Valid but deliberately elementary closed propositions.
    nodes = []
    domain = _append(nodes, premise)
    fn = len(nodes)
    nodes.append({"op": "const", "name": "Eq.refl"})
    arg = len(nodes)
    nodes.append({"op": "nat", "value": n})
    nodes.append({"op": "app", "fn": fn, "args": [arg]})
    nodes.append({"op": "lambda", "binder": 0, "domain": domain, "body": len(nodes)-1})
    return memory.admit(_arrow(premise, eq(n)), {"kind": "term", "term": {
        "nodes": nodes, "root": len(nodes)-1}})


def fixture(memory, name):
    if name == "local_only":
        return ContextualDiscovery(memory, [FALSE], FALSE), []
    if name == "unresolved":
        return ContextualDiscovery(memory, [], FALSE), [rule(memory, TRUE, 99)]
    if name not in ("redundant_chain", "alternative_chains"):
        raise ValueError("unknown synthetic fixture")
    noise = rule(memory, TRUE, 99)
    a, b = rule(memory, FALSE, 0), rule(memory, eq(0), 1)
    records = [noise, a, b]
    if name == "alternative_chains":
        records.extend([rule(memory, FALSE, 2), rule(memory, eq(2), 1)])
    return ContextualDiscovery(memory, [FALSE], eq(1)), records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-cap", type=int, default=512)
    parser.add_argument("--work-cap", type=int, default=5_000_000)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--case", action="append", choices=(
        "local_only", "redundant_chain", "alternative_chains", "unresolved"))
    args = parser.parse_args()
    for name in args.case or ("local_only", "redundant_chain", "alternative_chains", "unresolved"):
        memory = TheoremMemory(":memory:", timeout=args.timeout)
        try:
            context, records = fixture(memory, name)
            result = compare(context, records, check_cap=args.check_cap, work_cap=args.work_cap)
            print(json.dumps({"fixture": name, "corpus": "synthetic_regression",
                              **result}, sort_keys=True), flush=True)
        finally:
            memory.close()


if __name__ == "__main__":
    main()
