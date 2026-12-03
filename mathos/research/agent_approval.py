"""Opt-in local approval gate over AgentOrchestrator.

Identity labels must be supplied by a trusted operator boundary. This is
not authentication, a sandbox, or protection against direct DB access.
A hash chain detects edits relative to an independently retained anchor.
"""
import json
import re
import uuid

from remetheon.memory.theorem_memory import _digest, _json
from remetheon.memory.parallel_research import _positive
from mathos.research.agent_orchestration import AgentOrchestrator

GENESIS="0"*64


def require(ok,message):
    if not ok:
        raise ValueError(message)


class ApprovalGate:
    def __init__(self,dispatcher,principals):
        require(isinstance(dispatcher,AgentOrchestrator),"expected agent dispatcher")
        require(type(principals) is dict and bool(principals)
                and all(type(k) is str and k.strip() and v in ("operator","reviewer","auditor")
                        for k,v in principals.items()),"invalid role map")
        require({"operator","reviewer"}<=set(principals.values()),"separate roles required")
        self.dispatcher=dispatcher
        self.queue=dispatcher.queue
        self.principals=json.loads(_json(principals))
        self.project=_digest({"version":"agent-approval/v1","dispatcher":dispatcher.project,
                              "principals":self.principals})
        self.queue.db.execute("""CREATE TABLE IF NOT EXISTS agent_approval_audit
            (project TEXT NOT NULL, seq INTEGER NOT NULL, body TEXT NOT NULL,
             digest TEXT NOT NULL, PRIMARY KEY(project,seq))""")

    def _scan(self):
        events=[]
        previous=GENESIS
        for seq,raw,digest in self.queue.db.execute(
                "SELECT seq,body,digest FROM agent_approval_audit WHERE project=? ORDER BY seq",
                (self.project,)):
            body=json.loads(raw)
            require(seq==len(events)+1 and body["seq"]==seq and
                    body["project"]==self.project and body["previous"]==previous and
                    _digest(body)==digest,"audit chain mismatch")
            events.append({**body,"digest":digest})
            previous=digest
        return events

    def _append(self,events,actor,action,request,details):
        body={"version":"agent-audit/v1","project":self.project,"seq":len(events)+1,
              "previous":events[-1]["digest"] if events else GENESIS,"actor":actor,
              "action":action,"request":request,"details":details}
        digest=_digest(body)
        self.queue.db.execute("INSERT INTO agent_approval_audit VALUES (?,?,?,?)",
                              (self.project,body["seq"],_json(body),digest))
        return {**body,"digest":digest}

    def _role(self,actor,role):
        return type(actor) is str and self.principals.get(actor)==role

    def _deny(self,events,actor,request,reason):
        # Never persist raw candidate data, credentials, or exception strings.
        return self._append(events,actor if type(actor) is str and actor in self.principals else "<unknown>",
                            "denied",request if type(request) is str and re.fullmatch(r"[0-9a-f]{64}",request) else None,
                            {"reason":reason})

    def _find(self,events,rid):
        history=[e for e in events if e["request"]==rid]
        created=next((e for e in history if e["action"]=="requested"),None)
        decisions=[e for e in history if e["action"] in ("approved","rejected","consumed")]
        return created,decisions

    def request(self,actor,*,work_cap,check_cap,lease=300):
        require(all(type(x) is int and x>=0 for x in (work_cap,check_cap)),
                "invalid allowances")
        _positive(lease)
        with self.queue._write():
            events=self._scan()
            if not self._role(actor,"operator"):
                self._deny(events,actor,None,"operator_required")
                return {"status":"denied"}
            snapshot=self.dispatcher.snapshot()
            body={"dispatcher":self.dispatcher.project,"cursor":snapshot["dispatches"],
                  "agent":snapshot["next_agent"],"work_cap":work_cap,"check_cap":check_cap,
                  "lease":lease,"nonce":uuid.uuid4().hex}
            rid=_digest(body)
            self._append(events,actor,"requested",rid,body)
            return {"status":"awaiting_approval","request":rid,"dispatch":body}

    def decide(self,actor,rid,*,approve):
        require(type(approve) is bool,"explicit decision required")
        with self.queue._write():
            events=self._scan()
            created,decisions=self._find(events,rid)
            if not self._role(actor,"reviewer") or created is None or decisions:
                self._deny(events,actor,rid,"reviewer_or_pending_request_required")
                return {"status":"denied"}
            action="approved" if approve else "rejected"
            self._append(events,actor,action,rid,{"dispatch_digest":_digest(created["details"])})
            return {"status":action,"request":rid}

    def execute(self,actor,rid):
        # Consumption is durable before calling the existing dispatcher.
        # A crash leaves an uncertain consumed attempt; never auto-repeat it.
        with self.queue._write():
            events=self._scan()
            created,decisions=self._find(events,rid)
            if (not self._role(actor,"operator") or created is None
                    or created["actor"]!=actor or len(decisions)!=1
                    or decisions[0]["action"]!="approved"):
                self._deny(events,actor,rid,"approved_request_and_original_operator_required")
                return {"status":"denied"}
            body=created["details"]
            snapshot=self.dispatcher.snapshot()
            if (snapshot["dispatches"]!=body["cursor"] or
                    snapshot["next_agent"]!=body["agent"] or _digest(body)!=rid
                    or decisions[0]["details"]["dispatch_digest"]!=rid):
                self._deny(events,actor,rid,"stale_or_changed_dispatch")
                return {"status":"denied"}
            self._append(events,actor,"consumed",rid,{"dispatch_digest":rid})
        try:
            event=self.dispatcher.step(work_cap=body["work_cap"],check_cap=body["check_cap"],
                                       lease=body["lease"])
        except Exception:
            with self.queue._write():
                self._append(self._scan(),actor,"execution_uncertain",rid,{})
            raise
        with self.queue._write():
            self._append(self._scan(),actor,"completed",rid,
                         {"event_digest":_digest(event),"status":event["status"]})
        return {"status":"executed","request":rid,"event":event}

    def audit(self,actor,*,anchor=None):
        require(self._role(actor,"auditor"),"auditor required")
        events=self._scan()
        if anchor is not None:
            require(type(anchor) is dict and set(anchor)=={"project","seq","digest"}
                    and anchor["project"]==self.project and type(anchor["seq"]) is int
                    and 0<=anchor["seq"]<=len(events),"invalid audit anchor")
            expected=events[anchor["seq"]-1]["digest"] if anchor["seq"] else GENESIS
            require(anchor["digest"]==expected,"audit anchor mismatch")
        return {"version":"agent-audit-report/v1","events":events,
                "anchor":{"project":self.project,"seq":len(events),
                          "digest":events[-1]["digest"] if events else GENESIS},
                "identity_authenticated":False,"external_anchor_checked":anchor is not None}
