"""Role-specific local agent orchestration over UnifiedResearch (R25).

The existing queue remains the authority for leases, admission and replay.
Agent identities are scheduling labels, not authenticated principals.
One trusted dispatcher drives a roster; no network service or background
execution is supplied. Each call has a renewable instrumented allowance.
"""
import json

from remetheon.memory.theorem_memory import INIT_PROFILE, MATHLIB_PROFILE, _digest, _json
from remetheon.memory.parallel_research import _positive
from remetheon.proof_analysis.research_cost import (
    limit_discovery_cost, charge_work, charge_check,
)
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.unified_research import UnifiedResearch
from mathos.research.domain_router import catalog

ROLES=("domain_worker","theorem_worker","domain_verifier","theorem_verifier")
DOMAINS=frozenset(("pnp","riemann","navier_stokes","bsd","hodge","yang_mills","poincare"))
PROFILES=frozenset((INIT_PROFILE,MATHLIB_PROFILE))


def require(ok,message):
    if not ok:
        raise ValueError(message)


def roster(agents):
    """Validate data-only role and selector contracts; no callable dispatch."""
    require(type(agents) is list and bool(agents),"empty agent roster")
    seen=set()
    for a in agents:
        require(type(a) is dict and set(a)=={"id","role","selectors"} and
                type(a["id"]) is str and a["id"].strip() and
                a["role"] in ROLES and type(a["selectors"]) is list and
                all(type(x) is str for x in a["selectors"]),"invalid agent")
        require(a["id"] not in seen,"duplicate agent identity")
        seen.add(a["id"])
        s=a["selectors"]
        require(s==sorted(set(s)),"selectors must be sorted and unique")
        allowed=DOMAINS if a["role"]=="domain_worker" else PROFILES if a["role"]=="theorem_worker" else frozenset()
        require(set(s)<=allowed,"invalid role selector")
    return json.loads(_json(agents))


def _db_path(memory):
    return memory.db.execute("PRAGMA database_list").fetchone()[2]


class AgentOrchestrator:
    """Persistent round-robin cursor, not a proof or security authority.

    Advance the cursor before dispatch so an interrupted turn does not
    starve other lanes. Existing lease expiry recovers interrupted work.
    No automatic retry of rejected mathematical candidates.
    """
    def __init__(self,queue,agents,*,scratch=None,verifier=None):
        require(isinstance(queue,UnifiedResearch),"expected unified research queue")
        self.queue=queue
        self.agents=roster(agents)
        roles={a["role"] for a in self.agents}
        require("theorem_worker" not in roles or scratch is not None,"scratch memory required")
        require("theorem_verifier" not in roles or verifier is not None,"verifier memory required")
        if scratch is not None and verifier is not None:
            require(scratch is not verifier,"separate theorem memories required")
            a,b=_db_path(scratch),_db_path(verifier)
            require(not a or not b or a!=b,"separate theorem database files required")
        self.scratch,self.verifier=scratch,verifier
        self.project=_digest({"version":"mathos-agent-roster/v1","agents":self.agents})
        queue.db.execute("""CREATE TABLE IF NOT EXISTS agent_dispatch_cursor
            (project TEXT PRIMARY KEY, roster TEXT NOT NULL, cursor INTEGER NOT NULL)""")
        with queue._write():
            queue.db.execute("INSERT OR IGNORE INTO agent_dispatch_cursor VALUES (?,?,0)",
                             (self.project,_json(self.agents)))

    def _cursor(self):
        row=self.queue.db.execute("SELECT roster,cursor FROM agent_dispatch_cursor WHERE project=?",
                                  (self.project,)).fetchone()
        require(row is not None and row[0]==_json(self.agents) and
                type(row[1]) is int and row[1]>=0,"invalid dispatcher state")
        return row[1]

    def snapshot(self):
        n=self._cursor()
        return {"version":"mathos-agent-snapshot/v1","project":self.project,
                "dispatches":n,"next_agent":self.agents[n%len(self.agents)]["id"],
                "roster":json.loads(_json(self.agents))}

    def _dispatch(self,agent,lease):
        q=self.queue
        role=agent["role"]
        if role=="domain_worker":
            return q.work_domain(agent["id"],lease=lease,domains=agent["selectors"] or None)
        if role=="theorem_worker":
            return q.work_theorem(agent["id"],self.scratch,lease=lease,
                                  profiles=agent["selectors"] or None)
        if role=="domain_verifier":
            # Count the actual central domain-check dispatch, not idle polls.
            if q.db.execute("SELECT 1 FROM domain_task WHERE state='staged' LIMIT 1").fetchone() is None:
                return None
            charge_check()
            return q.accept_domain()
        if role=="theorem_verifier":
            return q.accept_next(self.verifier)
        raise ValueError("unknown role")

    def step(self,*,work_cap,check_cap,lease=300):
        _positive(lease)
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            agent=None
            try:
                charge_work(1)
                with self.queue._write():
                    n=self._cursor()
                    agent=self.agents[n%len(self.agents)]
                    self.queue.db.execute("UPDATE agent_dispatch_cursor SET cursor=? WHERE project=?",
                                          (n+1,self.project))
                event=self._dispatch(agent,lease)
                result={"status":"idle" if event is None else "dispatched","event":event}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except (ValueError,ArithmeticError,TypeError) as exc:
                # A failed dispatch is operational, never a negative theorem.
                result={"status":"dispatch_error","diagnostic":str(exc)}
            usage=allowance.snapshot()
        return {"version":"mathos-agent-event/v1","project":self.project,
                "agent":None if agent is None else agent["id"],
                "role":None if agent is None else agent["role"],
                **result,"usage":usage}

    def run(self,*,rounds,work_cap,check_cap,lease=300):
        """Explicit renewable dispatch grant; no permanent round ceiling."""
        require(type(rounds) is int and rounds>=0,"nonnegative rounds required")
        for _ in range(rounds):
            yield self.step(work_cap=work_cap,check_cap=check_cap,lease=lease)
