"""Persistent, resumable discovery of intermediate implication types.

The closure ranges over the current goal's structural endpoint vocabulary.
There is no configured lifetime round or composition-length ceiling. This
is not arbitrary formula enumeration or a complete theorem prover.
Stored pairs are search hints, never mathematical evidence.
"""
import json

from remetheon.memory.quantified_discovery import prove_quantified
from remetheon.memory.theorem_memory import INIT_PROFILE, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def _seeds(graph):
    """Canonical structural representatives, without expanding shared DAGs."""
    nodes = graph["nodes"]
    intern, keys = {}, []
    for i, node in enumerate(nodes):
        fields = []
        for k, v in sorted(node.items()):
            if k in ("left", "right", "arg", "fn", "domain", "body"):
                v = keys[v]
            elif k == "args":
                v = tuple(keys[j] for j in v)
            fields.append((k, v))
        keys.append(intern.setdefault(tuple(fields), i))
    root = graph["root"]
    pending = []
    while nodes[root]["op"] == "forall":
        pending.append(nodes[root]["domain"])
        root = nodes[root]["body"]
    # Match the synthesizer: the leading arrows are discharged as local
    # assumptions; the conditional spine itself is not an available fact.
    while nodes[root]["op"] == "arrow":
        pending.append(nodes[root]["left"])
        root = nodes[root]["right"]
    pending.append(root)
    seen, pairs = set(), set()
    while pending:
        i = pending.pop()
        if i in seen:
            continue
        seen.add(i)
        n = nodes[i]
        if n["op"] in ("and", "or", "arrow"):
            a, b = n["left"], n["right"]
            if n["op"] == "arrow":
                pairs.add((keys[a], keys[b]))
            pending.extend((a, b))
    return sorted(pairs)


class QuantifiedResearch:
    """Trusted single-writer checkpoint stored alongside theorem memory.

    Each advance grants new finite work/check allowances. The append-only
    pair frontier resumes after reopening the database. Checkpoint hashes
    detect accidental changes, not a malicious database writer. A crash
    can redo the last uncommitted batch; it cannot turn a hint into proof.
    """

    def __init__(self, memory, graph, *, profile=INIT_PROFILE):
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.graph = json.loads(json.dumps(graph))
        self.goal = _contract(profile, self.graph)["id"]
        self.project = _digest({"schema": "mathos.quantified-research/v1",
                                "goal": self.goal, "profile": profile})
        self.seeds = _seeds(self.graph)
        self.endpoints = {i for p in self.seeds for i in p}
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS quantified_research(
            project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL)""")
        state = {"pairs": [list(p) for p in self.seeds], "stage": 0,
                 "offset": 0, "rounds": 0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO quantified_research VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("quantified research requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM quantified_research WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing quantified checkpoint")
        state = json.loads(row[0])
        if _digest(state) != row[1]:
            raise ValueError("changed quantified checkpoint")
        pairs = state["pairs"]
        stage, offset, rounds = (state[k] for k in ("stage", "offset", "rounds"))
        if (pairs[:len(self.seeds)] != [list(p) for p in self.seeds]
                or any(type(p) is not list or len(p) != 2
                       or any(type(i) is not int or i not in self.endpoints for i in p)
                       for p in pairs)
                or len({tuple(p) for p in pairs}) != len(pairs)
                or any(type(v) is not int or v < 0 for v in (stage, offset, rounds))
                or stage > len(pairs) or offset > 2 * stage
                or (stage == len(pairs) and offset != 0)):
            raise ValueError("invalid quantified checkpoint")
        return state, row[1]

    def snapshot(self):
        state, _ = self._load()
        return {"project": self.project, "goal": self.goal,
                "rounds": state["rounds"], "stage": state["stage"],
                "offset": state["offset"], "candidate_arrows": len(state["pairs"]),
                "new_arrows": len(state["pairs"]) - len(self.seeds),
                "closure_exhausted": state["stage"] == len(state["pairs"])}

    def advance(self, *, work_cap, check_cap, expansion_steps=None, limits=None):
        """Advance a fair pair cursor, commit it, then attempt exact proof.

        Default allocation adapts to frontier state and checker availability:
        expansion-only rounds use the full allowance; completed frontiers
        use none; other rounds prioritize expansion until a new candidate
        appears and then reserve more work for proof search. Callers may
        override allocations every round. If the local or shared allowance is too
        small, the saved frontier is retained for a larger future allowance.
        Rendering, checkpoint I/O and kernel runtime are not fully metered.
        """
        if any(type(v) is not int or v < 0 for v in (work_cap, check_cap)):
            raise ValueError("invalid round allowance")
        state, previous = self._load()
        pairs = state["pairs"]
        if expansion_steps is None:
            if state["stage"] == len(pairs):
                expansion_steps = 0
            elif check_cap == 0:
                expansion_steps = work_cap
            else:
                divisor = 2 if len(pairs) == len(self.seeds) else 4
                expansion_steps = min(work_cap, max(1, work_cap // divisor))
        if type(expansion_steps) is not int or not 0 <= expansion_steps <= work_cap:
            raise ValueError("invalid expansion allowance")
        known = {tuple(p) for p in pairs}
        expanded = 0
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                while state["stage"] < len(pairs) and expanded < expansion_steps:
                    charge_work(1)
                    s, o = state["stage"], state["offset"]
                    i, j = (s, o) if o <= s else (o - s - 1, s)
                    a, b = pairs[i]
                    c, d = pairs[j]
                    if b == c and (a, d) not in known:
                        pairs.append([a, d])
                        known.add((a, d))
                    if o == 2 * s:
                        state["stage"], state["offset"] = s + 1, 0
                    else:
                        state["offset"] = o + 1
                    expanded += 1
            except ResourceLimitError:
                pass
            state["rounds"] += 1
            self._idle()
            with self.db:
                changed = self.db.execute(
                    "UPDATE quantified_research SET state=?,checksum=? "
                    "WHERE project=? AND checksum=?",
                    (json.dumps(state), _digest(state), self.project, previous)).rowcount
                if changed != 1:
                    raise ValueError("quantified checkpoint changed")
            if check_cap == 0:
                result = {"status": "deferred", "reason": "no_checker_allowance"}
            else:
                # Size limits scale with the current problem and caller's
                # newly granted work, not a lifetime mathematical ceiling.
                if limits is None:
                    size = len(self.graph["nodes"]) + len(pairs)
                    limits = Limits(max_nodes=max(1, size + work_cap),
                                    max_edges=max(1, size + work_cap),
                                    max_work=max(1, work_cap))
                result = prove_quantified(
                    self.memory, self.graph, profile=self.profile, extended=True,
                    extra_arrows=pairs[len(self.seeds):], limits=limits)
            usage = allowance.snapshot()
        return {**self.snapshot(), "expanded_pairs": expanded,
                "result": result, "usage": usage}
