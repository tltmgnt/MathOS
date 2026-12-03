"""Cost-aware route metacognition and diagnostic evidence, finite GF(2) only.

Scores affect route order, not proof truth. The work proxy is deliberately
explicit and is not elapsed time, CPU time, or a complexity bound.
"""
from fractions import Fraction
from itertools import permutations, islice
from collections import Counter

from remetheon.memory.recursive_optimization import RecursiveOptimizer, ROUTES, MAX_HISTORY
from remetheon.memory.registry import xor_problem
from remetheon.memory.xor_transfer import PROVED

MAX_WORK = 32768
MAX_REPORTS = 256


def work_proxy(attempt):
    """One dispatch plus the reported rule, mapping and pair check counts."""
    values = [attempt.get(k, 0) for k in ("rule_checks", "mapping_attempts", "pair_checks")]
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError("invalid work counter")
    work = 1 + sum(values)
    if work > MAX_WORK:
        raise ValueError("work counter exceeds scoped route bounds")
    return work


class MetacognitiveOptimizer(RecursiveOptimizer):
    """Optional contextual success-per-work policy with freezeable feedback."""
    def __init__(self, knowledge, *, persistent_feedback=False, learn=True):
        if type(learn) is not bool:
            raise ValueError("learn flag")
        # Keep cost history separate from the success-only baseline.
        super().__init__(knowledge, persistent_feedback=False)
        if type(persistent_feedback) is not bool:
            raise ValueError("feedback flag")
        self.cost_persistent = persistent_feedback
        self.learn = learn
        self._cost_history = {}
        if persistent_feedback:
            with knowledge.memory.db:
                knowledge.memory.db.execute(
                    "CREATE TABLE IF NOT EXISTS xor_route_cost_v1("
                    "context TEXT NOT NULL, route TEXT NOT NULL,"
                    "attempts INTEGER NOT NULL, hits INTEGER NOT NULL,"
                    "work INTEGER NOT NULL, PRIMARY KEY(context,route),"
                    "CHECK(attempts BETWEEN 1 AND 1024),"
                    "CHECK(hits BETWEEN 0 AND attempts),"
                    "CHECK(work BETWEEN attempts AND attempts*32768))")

    def cost_history(self, context):
        if self.cost_persistent:
            rows = self.knowledge.memory.db.execute(
                "SELECT route,attempts,hits,work FROM xor_route_cost_v1 WHERE context=?",
                (context,)).fetchall()
        else:
            rows = [(r, *v) for (c, r), v in self._cost_history.items() if c == context]
        counts = {r: (0, 0, 0) for r in ROUTES}
        for route, a, h, w in rows:
            if (route in counts and all(type(v) is int for v in (a, h, w))
                    and 1 <= a <= MAX_HISTORY and 0 <= h <= a and a <= w <= a*MAX_WORK):
                counts[route] = (a, h, w)
        return counts

    def _order(self, context):
        counts = self.cost_history(context)
        def score(route):
            a, h, w = counts[route]
            # Beta(1,1) success estimate / mean work with one unit-cost prior.
            return Fraction(h + 1, a + 2) / Fraction(w + 1, a + 1)
        return sorted(ROUTES, key=lambda r: (-score(r), ROUTES.index(r)))

    def _observe(self, context, route, result):
        if not self.learn:
            return
        w_new = work_proxy(result)
        a, h, w = self.cost_history(context)[route]
        if a == MAX_HISTORY:
            a, h, w = a // 2, h // 2, w // 2
        updated = (a + 1, h + int(result.get("status") == PROVED), w + w_new)
        if self.cost_persistent:
            with self.knowledge.memory.db:
                self.knowledge.memory.db.execute(
                    "INSERT INTO xor_route_cost_v1 VALUES (?,?,?,?,?) "
                    "ON CONFLICT(context,route) DO UPDATE SET attempts=excluded.attempts,"
                    "hits=excluded.hits,work=excluded.work",
                    (context, route, *updated))
        else:
            self._cost_history[context, route] = updated


def summarize_attempts(results):
    """Summarize observed route cost, failed attempts and reported bottlenecks."""
    batch = list(islice(results, MAX_REPORTS + 1))
    if len(batch) > MAX_REPORTS:
        raise ValueError("telemetry batch limit")
    routes = {r: {"attempts": 0, "hits": 0, "work": 0, "failed_work": 0,
                  "failure_reasons": Counter()} for r in ROUTES}
    totals = Counter()
    for result in batch:
        totals["problems"] += 1
        totals["cold_calls"] += result.get("search_calls", 0)
        totals["verified"] += int(result.get("status") == PROVED)
        library = result.get("library", {})
        totals["scanned_records"] += library.get("scanned", 0)
        totals["renamed_duplicates"] += len(library.get("renamed_duplicates", []))
        totals["canonicalization_unavailable"] += library.get("canonicalization_unavailable", 0)
        for attempt in result.get("route_attempts", []):
            row = routes[attempt["route"]]
            work = work_proxy(attempt)
            row["attempts"] += 1
            row["hits"] += int(attempt["hit"])
            row["work"] += work
            if not attempt["hit"]:
                row["failed_work"] += work
                row["failure_reasons"][attempt.get("reason") or "unspecified"] += 1
    for row in routes.values():
        row["failure_reasons"] = dict(sorted(row["failure_reasons"].items()))
    total_work = sum(row["work"] for row in routes.values())
    failed_work = sum(row["failed_work"] for row in routes.values())
    bottleneck = max(ROUTES, key=lambda r: routes[r]["failed_work"]) if failed_work else None
    return {"totals": dict(totals), "routes": routes, "route_work": total_work,
            "failed_route_work": failed_work, "largest_failed_work_route": bottleneck,
            "metric": "dispatch + reported rule/mapping/pair checks; not total cost"}


def problem_orbit(raw):
    """Exact whole-problem orbit under variable bijections and row permutations.

    For at most six variables, preserving RHS, row multiplicity and goal.
    This is not logical equivalence under arbitrary algebraic transformations.
    """
    p = xor_problem(raw)
    names = sorted({v for a in p["axioms"] + [p["conclusion"]] for v in a["variables"]})
    if len(names) > 6:
        raise ValueError("orbit audit limited to six variables")
    best = None
    for labels in permutations(range(len(names))):
        mapping = dict(zip(names, labels))
        def rename(eq):
            return tuple(sorted(mapping[v] for v in eq["variables"])), eq["rhs"]
        signature = (tuple(sorted(rename(a) for a in p["axioms"])), rename(p["conclusion"]))
        if best is None or signature < best:
            best = signature
    return best


def audit_split(training, calibration, evaluation):
    """Fail closed on exact orbit overlap, including duplicates within each split."""
    seen = set()
    counts = {}
    for name, split in (("training", training), ("calibration", calibration),
                        ("evaluation", evaluation)):
        batch = list(islice(split, MAX_REPORTS + 1))
        if len(batch) > MAX_REPORTS:
            raise ValueError("split size limit")
        for p in batch:
            orbit = problem_orbit(p)
            if orbit in seen:
                raise ValueError("duplicate or overlapping problem orbit: " + name)
            seen.add(orbit)
        counts[name] = len(batch)
    return counts
