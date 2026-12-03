"""Opt-in reuse of checked Hall templates and finite XOR entailments.

The legacy MathMemory API is unchanged. This layer replays records and their
provenance closure on every read, and never treats an audit as durable revocation.
No general theorem discovery or production performance claim.
"""
import json
from itertools import combinations, islice
from remetheon.memory.store import MathMemory, _h
from remetheon.memory.registry import CheckerRegistry, HALL, XOR, encode, xor_problem, hall_claim
from remetheon.research.pnp_bounded_matching import Limit
from remetheon.research.pnp_hall_witness_memory import admit
from remetheon.research.pnp_hall_library_router import solve as route_hall
from remetheonx import autonomy

MAX_DEPENDENCIES = 256
MAX_CERTIFICATE = 4_000_000


class Knowledge:
    def __init__(self, path):
        self.memory = MathMemory(path)
        self.registry = CheckerRegistry()
        from remetheon.memory.lifecycle import initialize
        initialize(self.memory.db)

    def close(self):
        self.memory.close()

    def lookup(self, lemma_id):
        """Return a replayed record or None; fail closed on stale/cyclic provenance."""
        if type(lemma_id) is not str or len(lemma_id) != 64:
            return None
        active, done = set(), {}
        def visit(lid):
            if lid in active or len(active) + len(done) >= MAX_DEPENDENCIES:
                raise ValueError("cyclic or oversized provenance")
            if lid in done:
                return done[lid]
            active.add(lid)
            if self.memory.db.execute("SELECT 1 FROM quarantine WHERE id=?", (lid,)).fetchone():
                raise ValueError("quarantined record")
            row = self.memory.db.execute(
                "SELECT statement,certificate,cert_hash,checker,family FROM lemma "
                "WHERE id=? AND status='verified'", (lid,)).fetchone()
            if row is None:
                raise ValueError("missing verified record")
            st, payload, digest, checker, family = row
            if (type(payload) is not str or len(payload) > MAX_CERTIFICATE or
                    _h(st) != lid or _h(payload) != digest or
                    checker != self.registry.kind(st) or family != checker):
                raise ValueError("record identity or version")
            cert = json.loads(payload)
            if not self.registry.verify(st, cert):
                raise ValueError("certificate replay failed")
            deps = self.memory.db.execute(
                "SELECT depends_on FROM dep WHERE lemma_id=? ORDER BY depends_on LIMIT ?",
                (lid, MAX_DEPENDENCIES + 1)).fetchall()
            if len(deps) > MAX_DEPENDENCIES:
                raise ValueError("too many dependencies")
            for (dep,) in deps:
                visit(dep)
            result = {"id": lid, "statement": st, "certificate": cert,
                      "checker": checker, "dependencies": [d[0] for d in deps]}
            active.remove(lid)
            done[lid] = result
            return result
        try:
            # A read transaction gives one consistent snapshot for the closure.
            db = self.memory.db
            if db.in_transaction:
                raise ValueError("lookup requires no active write transaction")
            db.execute("BEGIN")
            try:
                return visit(lemma_id)
            finally:
                db.rollback()
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
            return None

    def admit(self, statement, certificate, *, dependencies=()):
        kind = self.registry.kind(statement)
        if self.memory.db.execute("SELECT 1 FROM quarantine WHERE id=?", (_h(statement),)).fetchone():
            raise ValueError("quarantined statement; explicit recovery required")
        if (type(certificate) is not dict or
                len(json.dumps(certificate, allow_nan=False)) > MAX_CERTIFICATE):
            raise ValueError("certificate size or type")
        deps = tuple(sorted(set(dependencies)))
        if len(deps) >= MAX_DEPENDENCIES or any(self.lookup(d) is None for d in deps):
            raise ValueError("invalid provenance")
        if not self.registry.verify(statement, certificate):
            raise ValueError("certificate replay failed")
        lid = self.memory.add(statement, certificate, self.registry.verify,
                              checker_name=kind, family=kind, depends_on=deps)
        stored = self.lookup(lid)
        if stored is None:
            raise ValueError("existing record requires rebuild; not overwritten")
        return lid

    def unavailable(self):
        """Diagnostic quarantine view; legacy status and exports are unchanged."""
        return [lid for lid, _ in self.memory.get_verified() if self.lookup(lid) is None]

    def remember_hall(self, n, clauses, certificate):
        record = admit(n, clauses, certificate)
        claim = hall_claim(record["n"], record["guards"])
        return self.admit(encode(HALL, claim), record["certificate"])

    def solve_hall(self, n, clauses, lemma_ids, *, steps=25000, seconds=1.25):
        """Use at most 32 explicit template IDs; router rechecks the target."""
        ids = list(islice(lemma_ids, 33))
        if len(ids) > 32:
            raise ValueError("at most 32 template IDs")
        records, used_ids = [], []
        for lid in ids:
            item = self.lookup(lid)
            if item is None or item["checker"] != HALL:
                continue
            claim = json.loads(item["statement"])["claim"]
            records.append({"schema": "mathos-hall-memory/1", "n": claim["n"],
                            "guards": claim["guards"], "certificate": item["certificate"],
                            "source_embedding": list(range(1, claim["n"] + 1))})
            used_ids.append(lid)
        result = route_hall(n, clauses, records, steps=steps, seconds=seconds)
        result["template_ids"] = used_ids
        return result

    def prove_xor(self, raw, *, reuse=True):
        """Exact normalized-statement reuse; never bypass certificate replay."""
        problem = xor_problem(raw)
        statement = encode(XOR, problem)
        if reuse:
            hit = self.lookup(_h(statement))
            if hit is not None:
                return {"id": raw["id"], "status": "PROVED_FINITE_XOR_ENTAILMENT",
                        "certificate_indices": hit["certificate"]["indices"],
                        "proof_checked": True, "novelty_established": False,
                        "lemma_id": hit["id"], "memory_hit": True, "search_calls": 0}
        result = {**autonomy.prove(problem), "id": raw["id"],
                  "memory_hit": False, "search_calls": 1, "lemma_id": None}
        if reuse and result["status"] == "PROVED_FINITE_XOR_ENTAILMENT":
            rows, names = autonomy._rows(problem)
            witness = next(a for a in range(1 << len(names))
                           if all(autonomy._holds(row, a) for row in rows))
            cert = {"indices": result["certificate_indices"], "axiom_model": witness}
            try:
                result["lemma_id"] = self.admit(statement, cert)
            except ValueError:
                # Cold proof is still independently checked; storage is unavailable.
                result["storage_unavailable"] = True
        return result

    def discover_xor(self, raw, *, limit=48, reuse=True):
        """Enumerate candidate consequences of a supplied finite XOR system."""
        if type(limit) is not int or not 1 <= limit <= 48:
            raise ValueError("candidate limit")
        problem = xor_problem(raw)
        names = sorted({v for eq in problem["axioms"] for v in eq["variables"]})
        if len(names) > 6:
            raise ValueError("discovery supports at most six variables")
        axioms = {(tuple(eq["variables"]), eq["rhs"]) for eq in problem["axioms"]}
        candidates = ({"id": "memory-candidate", "axioms": problem["axioms"],
                       "conclusion": {"variables": list(vs), "rhs": rhs}}
                      for width in range(1, min(3, len(names)) + 1)
                      for vs in combinations(names, width) for rhs in (0, 1)
                      if (vs, rhs) not in axioms)
        return [{"problem": p, "result": self.prove_xor(p, reuse=reuse)}
                for p in islice(candidates, limit)]


def benchmark_xor(knowledge, problems):
    """Compare search invocations on identical workload, not wall-clock speed."""
    batch = list(islice(problems, 257))
    if len(batch) > 256:
        raise ValueError("benchmark workload limit")
    cold = [knowledge.prove_xor(p, reuse=False) for p in batch]
    warm = [knowledge.prove_xor(p, reuse=True) for p in batch]
    return {"cases": len(batch), "baseline_search_calls": sum(r["search_calls"] for r in cold),
            "memory_search_calls": sum(r["search_calls"] for r in warm),
            "memory_hits": sum(r["memory_hit"] for r in warm),
            "statuses_match": [r["status"] for r in cold] == [r["status"] for r in warm],
            "metric": "search invocations only; includes no timing claim"}
