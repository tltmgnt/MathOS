"""Persistent prove/refute research, separate from bounded CI.

One central writer; remote workers use the existing authenticated GapAgenda
exchange with independent replay. Search history is scheduling data only.
"""
import argparse
import json
import math
import time

from remetheon.memory.adaptive_research import AdaptiveResearch
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, MATHLIB_PROFILE, ReplayFailure, TheoremMemory, _digest, _json,
)
from remetheon.memory.theory_discovery import TheoryDiscovery
from mathos.research import external_prover
from mathos.research.research_acceleration import GapAgenda, worker_packet
from mathos.research.research_acceleration_cli import read
from mathos.research.theorem_benchmark import negation


class ContinuousResearch:
    """Fair persistent coordinator, with no fixed campaign action ceiling.

    Local and optional provider attempts are separately counted. Each turn
    works on one polarity of one exact conjecture. A kernel-checked result
    stops work on both polarities. Only one coordinator may write the DB;
    run workers against separate stores and exchange signed files.
    """

    def __init__(self, memory, *, proposer=None, theory=False):
        self.memory, self.db = memory, memory.db
        self.agenda = GapAgenda(memory)
        self.proposer = proposer
        self.theory = theory
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS continuous_claim (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT UNIQUE NOT NULL, body TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS continuous_event (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            claim TEXT NOT NULL, direction TEXT NOT NULL,
            method TEXT NOT NULL, status TEXT NOT NULL,
            root TEXT, elapsed REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS continuous_event_claim
            ON continuous_event(claim, method, direction);
        """)

    def submit(self, track, gap, graph, *, profile=MATHLIB_PROFILE, dependencies=()):
        deps = list(dependencies)
        pos = self.agenda.submit(track, gap, graph, profile=profile, dependencies=deps)
        neg = self.agenda.submit(track, gap, negation(graph), profile=profile, dependencies=deps)
        body = {"version": "continuous-claim/v1", "prove": pos, "refute": neg}
        cid = _digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO continuous_claim(id,body) VALUES (?,?)",
                            (cid, _json(body)))
        self._load(cid)
        return cid

    def _load(self, cid):
        row = self.db.execute("SELECT body FROM continuous_claim WHERE id=?", (cid,)).fetchone()
        if row is None:
            raise ValueError("unknown conjecture")
        body = json.loads(row[0])
        if (set(body) != {"version", "prove", "refute"}
                or body["version"] != "continuous-claim/v1" or _digest(body) != cid):
            raise ValueError("corrupt conjecture identity")
        p, _ = self.agenda._load(body["prove"])
        n, _ = self.agenda._load(body["refute"])
        if n != {**p, "graph": negation(p["graph"])}:
            raise ValueError("mismatched conjecture polarities")
        return body

    def status(self, cid):
        body = self._load(cid)
        states = {d: self.agenda.status(body[d]) for d in ("prove", "refute")}
        checked = [d for d, state in states.items() if state == "subgoal_checked"]
        if len(checked) == 2:
            raise RuntimeError("both polarities replayed; halt and audit the kernel")
        root = None
        if checked:
            direction = checked[0]
            _, root = self.agenda._load(body[direction])
            status = "proved" if direction == "prove" else "refuted"
        else:
            direction = None
            status = "open" if any(s in ("open", "stale") for s in states.values()) else "blocked"
        return {"claim": cid, "status": status, "direction": direction, "root": root,
                "jobs": {d: body[d] for d in states}, "states": states}

    def _theory(self, profile):
        return TheoryDiscovery(self.memory, "continuous-research/v1", profile=profile)

    def add_domain(self, graph, *, profile=MATHLIB_PROFILE):
        return self._theory(profile).add_domain(graph)

    def _record(self, cid, direction, method, status, root, start):
        with self.db:
            self.db.execute("""INSERT INTO continuous_event
                (claim,direction,method,status,root,elapsed) VALUES (?,?,?,?,?,?)""",
                (cid, direction, method, status, root, time.monotonic()-start))
        return {"claim": cid, "direction": direction, "method": method,
                "status": status, "root": root}

    def history(self, cid):
        self._load(cid)
        for seq,direction,method,status,root,elapsed in self.db.execute(
                """SELECT seq,direction,method,status,root,elapsed FROM continuous_event
                WHERE claim=? ORDER BY seq""", (cid,)):
            yield dict(seq=seq, direction=direction, method=method,
                       status=status, root=root, elapsed=elapsed)

    def _local(self, job, body):
        session = AdaptiveResearch(self.memory, body["graph"], profile=body["profile"])
        event = session.step()
        if event["status"] == "proved":
            return "proved", event["proof"]
        if event["status"] in ("unresolved", "deferred"):
            # Another round can use newly admitted facts and learned priorities.
            session.retry()
            return "retry", None
        return event.get("outcome", event["status"]), None

    def _external(self, body, attempt):
        request = external_prover.request_for(body["graph"], body["profile"], attempt)
        try:
            recipe = external_prover.recipe_for(request, self.proposer(request))
            if recipe is None:
                return "unresolved", None
            root = self.memory.admit(body["graph"], recipe, profile=body["profile"])
            return "proved", root
        except ReplayFailure as exc:
            return exc.report.get("status", "rejected"), None
        except external_prover.ProposalError:
            return "unavailable", None
        except (ValueError, TypeError, RecursionError, ArithmeticError):
            return "rejected", None

    def step(self):
        # Least-served conjectures first, stable insertion-order tie break.
        rows = list(self.db.execute("""SELECT c.id,COUNT(e.seq) AS turns
            FROM continuous_claim c LEFT JOIN continuous_event e ON c.id=e.claim
            GROUP BY c.id ORDER BY turns,c.seq"""))
        open_claims = []
        for cid,turns in rows:
            state = self.status(cid)
            if state["status"] == "open":
                open_claims.append((cid, state))
            elif self.theory and state["root"] is not None:
                body = self.agenda.request(state["jobs"][state["direction"]])["body"]
                self._theory(body["profile"]).add(state["root"])
        total = self.db.execute("SELECT COUNT(*) FROM continuous_event").fetchone()[0]
        # Interleave checked structural generalization with the proof frontier.
        # If no candidate exists, fall through rather than starving search.
        if self.theory and (not open_claims or total % 3 == 2):
            profiles = (INIT_PROFILE, MATHLIB_PROFILE)
            for profile in profiles[total % 2:]+profiles[:total % 2]:
                lab = self._theory(profile)
                event = lab.step()
                if "left" in event:
                    # TheoryDiscovery persists its own candidate and exact edges.
                    # Count this as a scheduling turn only, never a claim proof.
                    start = time.monotonic()
                    with self.db:
                        self.db.execute("""INSERT INTO continuous_event
                            (claim,direction,method,status,root,elapsed)
                            VALUES ('', 'theory', ?, ?, ?, ?)""",
                            (profile, event["status"], event.get("schema"), time.monotonic()-start))
                    return {"method": "theory", "profile": profile, **event}
        if not open_claims:
            return {"status": "idle_or_blocked"}
        cid,state = open_claims[0]
        body = self._load(cid)
        counts = {(m,d): n for m,d,n in self.db.execute("""
            SELECT method,direction,COUNT(*) FROM continuous_event WHERE claim=?
            GROUP BY method,direction""", (cid,))}
        methods = ["local"] + (["external"] if self.proposer is not None else [])
        slots = [(m,d) for m in methods for d in ("prove", "refute")
                 if state["states"][d] in ("open", "stale")]
        method,direction = min(slots, key=lambda slot: counts.get(slot,0))
        job = body[direction]
        request = self.agenda.request(job)
        start = time.monotonic()
        root = None
        try:
            if method == "local":
                outcome,root = self._local(job, request["body"])
            else:
                outcome,root = self._external(request["body"], counts.get((method,direction),0))
            if root is not None:
                # Re-export and independently import the exact result, just as
                # for a remote worker. No model or scheduling flag is evidence.
                self.agenda.accept(job, worker_packet(self.memory, request, root))
                outcome = "proved" if direction == "prove" else "refuted"
        except (ReplayFailure, ValueError):
            root,outcome = None,"deferred"
        return self._record(cid,direction,method,outcome,root,start)

    def run(self, *, actions=None):
        """Optional caller-selected stop, not an application search ceiling."""
        if actions is not None and (type(actions) is not int or actions < 0):
            raise ValueError("actions must be nonnegative")
        count = 0
        while actions is None or count < actions:
            event = self.step()
            yield event
            if event["status"] == "idle_or_blocked":
                return
            count += 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--lean")
    parser.add_argument("--mathlib-root")
    parser.add_argument("--timeout", type=float, default=60)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("submit")
    add.add_argument("track")
    add.add_argument("gap")
    add.add_argument("graph")
    add.add_argument("--profile", choices=[INIT_PROFILE,MATHLIB_PROFILE], default=MATHLIB_PROFILE)
    add.add_argument("--depends", action="append", default=[])
    domain = sub.add_parser("domain")
    domain.add_argument("graph")
    domain.add_argument("--profile", choices=[INIT_PROFILE,MATHLIB_PROFILE], default=MATHLIB_PROFILE)
    for name in ("status","history"):
        cmd = sub.add_parser(name)
        cmd.add_argument("claim")
    run = sub.add_parser("run")
    run.add_argument("--actions", type=int)
    run.add_argument("--live", action="store_true", help="opt in to paid external proposals")
    run.add_argument("--theory", action="store_true", help="generalize checked results")
    run.add_argument("--delay", type=float, default=1.0, help="seconds between actions")
    args = parser.parse_args(argv)
    if args.command == "run" and (not math.isfinite(args.delay) or args.delay < 0):
        parser.error("delay must be finite and nonnegative")
    proposer = external_prover.from_environment() if getattr(args,"live",False) else None
    memory = TheoremMemory(args.db, lean=args.lean, mathlib_root=args.mathlib_root, timeout=args.timeout)
    def emit(event):
        print(json.dumps(event, sort_keys=True, allow_nan=False), flush=True)
    try:
        research = ContinuousResearch(memory, proposer=proposer, theory=getattr(args,"theory",False))
        if args.command == "submit":
            emit({"claim": research.submit(args.track,args.gap,read(args.graph),
                                           profile=args.profile,dependencies=args.depends)})
        elif args.command == "domain":
            emit({"domain": research.add_domain(read(args.graph),profile=args.profile)})
        elif args.command == "status":
            emit(research.status(args.claim))
        elif args.command == "history":
            for event in research.history(args.claim):
                emit(event)
        else:
            for event in research.run(actions=args.actions):
                emit(event)
                if event["status"] != "idle_or_blocked":
                    time.sleep(args.delay)
    except KeyboardInterrupt:
        # A restart resumes committed scheduling and proof-search state.
        emit({"status":"interrupted"})
    finally:
        memory.close()


if __name__ == "__main__":
    main()
