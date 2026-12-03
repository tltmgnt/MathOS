"""Durable open-ended parity agenda. A transaction commits one checked objective."""
import json
import sqlite3

from remetheon.memory.open_research import cnf, prove_parity, verify_parity, solve_sat


def _next(n, variables, rhs):
    if rhs == 0:
        return [variables, 1]
    k = len(variables)
    for i in range(k - 1, -1, -1):
        if variables[i] < n - k + i + 1:
            start = variables[i] + 1
            return [variables[:i] + list(range(start, start + k - i)), 0]
    return [list(range(1, k + 2)), 0] if k < n else None


class ResearchAgenda:
    """One seed per database; candidate count and width are not capped.

    Use step repeatedly or iterate run(). Restart resumes the next committed
    objective. Single writer recommended; no claim of distributed scheduling.
    """
    def __init__(self, path, n, clauses, *, solver=solve_sat):
        self.n, self.formula, self.solver = n, cnf(n, clauses), solver
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS agenda (id INTEGER PRIMARY KEY CHECK(id=1), seed TEXT NOT NULL, cursor TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS results (goal TEXT PRIMARY KEY, evidence TEXT NOT NULL)")
        seed = json.dumps([n, self.formula], separators=(",", ":"))
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO agenda VALUES (1, ?, ?)",
                            (seed, json.dumps([[1], 0] if n else None)))
            if self.db.execute("SELECT seed FROM agenda WHERE id=1").fetchone()[0] != seed:
                self.db.close()
                raise ValueError("agenda seed mismatch")

    def close(self):
        self.db.close()

    def step(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            cursor = json.loads(self.db.execute("SELECT cursor FROM agenda WHERE id=1").fetchone()[0])
            if cursor is None:
                self.db.commit()
                return None
            variables, rhs = cursor
            evidence = prove_parity(self.n, self.formula, variables, rhs, solver=self.solver)
            if not verify_parity(self.n, self.formula, variables, rhs, evidence):
                raise RuntimeError("agenda replay failed")
            self.db.execute("INSERT INTO results VALUES (?, ?)",
                            (json.dumps(cursor), json.dumps(evidence)))
            self.db.execute("UPDATE agenda SET cursor=? WHERE id=1",
                            (json.dumps(None if evidence["status"] == "inconsistent"
                                        else _next(self.n, variables, rhs)),))
            self.db.commit()
            return {"variables": variables, "rhs": rhs, "evidence": evidence}
        except BaseException:
            self.db.rollback()
            raise

    def run(self):
        while True:
            record = self.step()
            if record is None:
                return
            yield record

    def replay(self):
        """Stream records, independently checking each stored mathematical claim."""
        for goal, raw in self.db.execute("SELECT goal, evidence FROM results ORDER BY rowid"):
            vs, rhs = json.loads(goal)
            evidence = json.loads(raw)
            if not verify_parity(self.n, self.formula, vs, rhs, evidence):
                raise ValueError("invalid stored certificate")
            yield {"variables": vs, "rhs": rhs, "evidence": evidence}
