"""Fair, resumable specialization over recursively generated closed terms.

This grammar is finite seeds plus binary application, not all Lean syntax.
It has no configured depth, candidate-count or lifetime-round ceiling.
Generated arguments are untyped proposals; only kernel replay is evidence.
"""
import json
from math import isqrt

from remetheon.memory.theorem_memory import INIT_PROFILE, ReplayFailure, _append, _contract, _digest
from remetheon.memory.theorem_schema import alpha_equal
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_REFS = ("left", "right", "arg", "fn", "domain", "body")
_BIND = {"forall", "exists", "lambda"}


def _unpair(rank):
    diagonal = (isqrt(8 * rank + 1) - 1) // 2
    b = rank - diagonal * (diagonal + 1) // 2
    return diagonal - b, b


def _tuple_ranks(rank, arity):
    result = []
    for _ in range(arity - 1):
        charge_work(1)
        a, rank = _unpair(rank)
        result.append(a)
    return result + [rank]


def expression_at(seeds, rank, *, profile=INIT_PROFILE):
    """Decode a finite rank iteratively; every finite application tree occurs."""
    if type(rank) is not int or rank < 0 or not seeds:
        raise ValueError("invalid expression rank or empty seed vocabulary")
    nodes, memo = [], {}
    pending = [(rank, False)]
    while pending:
        charge_work(1)
        r, done = pending.pop()
        if r in memo:
            continue
        if r < len(seeds):
            seed = seeds[r]
            charge_work(len(seed["nodes"]))
            _contract(profile, seed)
            memo[r] = _append(nodes, seed)
        else:
            a, b = _unpair(r - len(seeds))
            if not done:
                pending.extend(((r, True), (b, False), (a, False)))
            else:
                memo[r] = len(nodes)
                nodes.append({"op": "app", "fn": memo[a], "args": [memo[b]]})
    graph = {"nodes": nodes, "root": memo[rank]}
    _contract(profile, graph)
    return graph


def instantiate_prefix(schema, arguments, *, profile=INIT_PROFILE):
    """Substitute closed arguments into a leading forall telescope.

    Lexical shadowing is respected, including binder domains outside the
    new scope. Closed arguments cannot capture or be captured by locals.
    This is syntactic substitution, not dependent type inference.
    """
    charge_work(len(schema["nodes"]))
    _contract(profile, schema)
    source, root = schema["nodes"], schema["root"]
    nodes, bindings = [], {}
    for arg in arguments:
        charge_work(1 + len(arg["nodes"]))
        _contract(profile, arg)
        n = source[root]
        if n["op"] != "forall" or n["binder"] in bindings:
            raise ValueError("expected distinct leading forall binders")
        bindings[n["binder"]] = _append(nodes, arg)
        root = n["body"]
    if not bindings:
        raise ValueError("expected nonempty argument prefix")
    memo = {}
    start = (root, frozenset())
    pending = [(start, False)]
    while pending:
        charge_work(1)
        key, done = pending.pop()
        if key in memo:
            continue
        i, blocked = key
        n = source[i]
        if n["op"] == "var" and n["binder"] in bindings and n["binder"] not in blocked:
            memo[key] = bindings[n["binder"]]
            continue
        child_scope = blocked
        if n["op"] in _BIND and n["binder"] in bindings:
            child_scope = blocked | {n["binder"]}
        refs = {k: (n[k], child_scope if k == "body" else blocked)
                for k in _REFS if k in n}
        args = [(j, blocked) for j in n.get("args", [])]
        charge_work(len(refs) + len(args))
        if not done:
            pending.append((key, True))
            pending.extend((c, False) for c in list(refs.values()) + args)
        else:
            out = dict(n)
            for k, child in refs.items():
                out[k] = memo[child]
            if "args" in n:
                out["args"] = [memo[c] for c in args]
            memo[key] = len(nodes)
            nodes.append(out)
    result = {"nodes": nodes, "root": memo[start]}
    _contract(profile, result)
    return result


class SpecializationResearch:
    """Single-writer durable candidate cursor and admission checkpoint.

    Every round receives fresh caller-authorized allowances. A crash may
    repeat a candidate; a saved proof identity is always freshly replayed.
    Structural filtering is optional and may miss definitional matches.
    """

    def __init__(self, memory, target, function, seeds, *, arity=1,
                 profile=INIT_PROFILE, structural_only=False):
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.target = json.loads(json.dumps(target))
        self.seeds = json.loads(json.dumps(list(seeds)))
        self.function, self.arity = function, arity
        self.structural_only = structural_only
        if type(arity) is not int or arity < 1 or not self.seeds:
            raise ValueError("expected positive prefix length and closed seeds")
        if type(structural_only) is not bool:
            raise ValueError("invalid matching policy")
        record = memory._load(function)
        if record["profile"] != profile:
            raise ValueError("cross-profile specialization")
        self.schema = record["graph"]
        root = self.schema["root"]
        for _ in range(arity):
            n = self.schema["nodes"][root]
            if n["op"] != "forall":
                raise ValueError("prefix exceeds theorem telescope")
            root = n["body"]
        self.claim = _contract(profile, self.target)
        for seed in self.seeds:
            _contract(profile, seed)
        self.project = _digest({"schema": "mathos.specialization-research/v1",
            "goal": self.claim["id"], "function": function, "profile": profile,
            "seeds": self.seeds, "arity": arity, "structural_only": structural_only})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS specialization_research(
            project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL)""")
        state = {"rank": "0", "rounds": 0, "proof": None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO specialization_research VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("specialization requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM specialization_research WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing specialization checkpoint")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) != {"rank", "rounds", "proof"}
                or type(state["rank"]) is not str or int(state["rank"], 16) < 0
                or format(int(state["rank"], 16), "x") != state["rank"]
                or type(state["rounds"]) is not int or state["rounds"] < 0
                or (state["proof"] is not None and type(state["proof"]) is not str)):
            raise ValueError("invalid specialization checkpoint")
        return state, row[1]

    def _save(self, state, previous):
        self._idle()
        checksum = _digest(state)
        with self.db:
            changed = self.db.execute(
                "UPDATE specialization_research SET state=?,checksum=? "
                "WHERE project=? AND checksum=?",
                (json.dumps(state), checksum, self.project, previous)).rowcount
            if changed != 1:
                raise ValueError("specialization checkpoint changed")
        return checksum

    def snapshot(self):
        state, _ = self._load()
        return {"project": self.project, "goal": self.claim["id"],
                "candidate_rank_hex": state["rank"], "rounds": state["rounds"],
                "pending_proof": state["proof"]}

    def advance(self, *, work_cap, check_cap):
        if any(type(x) is not int or x < 0 for x in (work_cap, check_cap)):
            raise ValueError("invalid specialization allowance")
        state, previous = self._load()
        state["rounds"] += 1
        attempted = 0
        result = {"status": "deferred", "reason": "no_checker_allowance"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                while check_cap:
                    charge_work(1)
                    if state["proof"] is not None:
                        item = self.memory.replay(state["proof"])
                        record = item["record"]
                        if (record["profile"] != self.profile or
                                record["graph"] != self.target or
                                record["recipe"]["kind"] != "specialize" or
                                record["recipe"]["function"] != self.function or
                                item["term"] is None or
                                item["evidence"].get("status") != "kernel_checked" or
                                any(item["evidence"].get(k) != v for k, v in self.claim.items())):
                            raise ValueError("specialization replay mismatch")
                        result = {"status": "kernel_checked", "proof": state["proof"]}
                        break
                    rank = int(state["rank"], 16)
                    args = [expression_at(self.seeds, r, profile=self.profile)
                            for r in _tuple_ranks(rank, self.arity)]
                    if self.structural_only:
                        proposed = instantiate_prefix(self.schema, args, profile=self.profile)
                        charge_work(len(proposed["nodes"]) + len(self.target["nodes"]))
                        matches = alpha_equal(proposed, self.target, profile=self.profile)
                    else:
                        matches = True
                    attempted += 1
                    if matches:
                        try:
                            state["proof"] = self.memory.specialize(
                                self.target, self.function, args, profile=self.profile)
                        except ReplayFailure as exc:
                            if exc.report.get("status") != "rejected":
                                raise
                        if state["proof"] is not None:
                            previous = self._save(state, previous)
                            continue
                    state["rank"] = format(rank + 1, "x")
                    previous = self._save(state, previous)
            except ResourceLimitError:
                result = {"status": "deferred", "reason": "resource_limit"}
            except ReplayFailure as exc:
                result = {"status": "deferred", "reason": "checker_" +
                          exc.report.get("status", "unknown")}
            except ValueError:
                result = {"status": "deferred", "reason": "invalid_input_or_replay"}
            self._save(state, previous)
            usage = allowance.snapshot()
        return {**self.snapshot(), "attempted": attempted, "result": result, "usage": usage}
