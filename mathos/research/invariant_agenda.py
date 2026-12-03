"""Persistent research agenda for polynomial discovery and exact transfer.

Caller supplies systems and bridges; scheduling is autonomous within
that roster, not a general mathematical research agent. Every lane
has renewable resource grants and independent native proof replay.
"""
import json

from remetheon.memory.theorem_memory import (
    MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _id, _json,
)
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import polynomial_conservation as c
from mathos.research import invariant_transport as t


def require(ok,message):
    if not ok:
        raise ValueError(message)


class InvariantAgenda:
    """One trusted local writer. No automatic background execution."""
    def __init__(self,memory,systems,bridges):
        require(type(systems) is list and bool(systems) and type(bridges) is list,
                "expected systems and bridge roster")
        self.memory,self.db=memory,memory.db
        require(not self.db.in_transaction,"idle theorem memory required")
        self.systems={}
        for system in systems:
            c._read(system)
            sid=_digest(system)
            require(sid not in self.systems,"duplicate system")
            self.systems[sid]=json.loads(_json(system))
        self.bridges={}
        for edge in bridges:
            require(type(edge) is dict and set(edge)=={"source","target","bridge"}
                    and edge["source"] in self.systems and edge["target"] in self.systems,
                    "unknown bridge endpoints")
            source,target=self.systems[edge["source"]],self.systems[edge["target"]]
            require(_json(t.bridge(target["dimension"],source["dimension"],
                                   edge["bridge"]["components"]))==_json(edge["bridge"]),
                    "invalid bridge contract")
            eid=_digest(edge)
            require(eid not in self.bridges,"duplicate bridge")
            self.bridges[eid]=json.loads(_json(edge))
        self.project=_digest({"version":"invariant-agenda/v1","systems":systems,"bridges":bridges})
        self.search={sid:c.ConservationResearch(memory,s) for sid,s in self.systems.items()}
        self.lanes=[(kind,sid) for sid in self.systems for kind in ("discover","harvest")]
        self.lanes.extend(("transfer",eid) for eid in self.bridges)
        self.lanes.extend(("prove",sid) for sid in self.systems)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS invariant_agenda_project (
            id TEXT PRIMARY KEY, cursor INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS invariant_agenda_cursor (
            project TEXT NOT NULL, lane TEXT NOT NULL, seq INTEGER NOT NULL,
            PRIMARY KEY(project,lane));
        CREATE TABLE IF NOT EXISTS invariant_agenda_item (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            system TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL,
            origin TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
            proof TEXT, last_turn INTEGER NOT NULL, UNIQUE(project,system,id));
        CREATE INDEX IF NOT EXISTS invariant_agenda_transfer
            ON invariant_agenda_item(project,system,seq);
        CREATE INDEX IF NOT EXISTS invariant_agenda_proof
            ON invariant_agenda_item(project,system,state,last_turn,seq);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO invariant_agenda_project VALUES (?,0)",(self.project,))
            for kind,lane in self.lanes:
                if kind in ("harvest","transfer"):
                    self.db.execute("INSERT OR IGNORE INTO invariant_agenda_cursor VALUES (?,?,0)",
                                    (self.project,kind+":"+lane))

    def _cursor(self,kind,lane):
        row=self.db.execute("SELECT seq FROM invariant_agenda_cursor WHERE project=? AND lane=?",
                            (self.project,kind+":"+lane)).fetchone()
        require(row is not None and type(row[0]) is int and row[0]>=0,"invalid lane cursor")
        return row[0]

    def _advance(self,kind,lane,previous,seq):
        require(seq>previous,"nonmonotone lane cursor")
        cur=self.db.execute("UPDATE invariant_agenda_cursor SET seq=? WHERE project=? AND lane=? AND seq=?",
                            (seq,self.project,kind+":"+lane,previous))
        require(cur.rowcount==1,"lane cursor changed")

    def _insert(self,sid,item,origin):
        rid=_digest(item)
        cur=self.db.execute("""INSERT OR IGNORE INTO invariant_agenda_item
            (project,system,id,body,origin,state,last_turn) VALUES (?,?,?,?,?,'pending',?)""",
            (self.project,sid,rid,_json(item),_json(origin),self._dispatch_count()))
        stored=self.db.execute("SELECT body FROM invariant_agenda_item WHERE project=? AND system=? AND id=?",
                               (self.project,sid,rid)).fetchone()
        require(stored==(_json(item),),"candidate identity mismatch")
        return rid,bool(cur.rowcount)

    def _harvest(self,sid):
        previous=self._cursor("harvest",sid)
        row=self.db.execute("""SELECT seq,body FROM conservation_candidate
            WHERE project=? AND seq>? ORDER BY seq LIMIT 1""",
            (self.search[sid].project,previous)).fetchone()
        if row is None:
            return {"status":"idle"}
        seq,raw=row
        item=json.loads(raw)
        c._check(self.systems[sid],item)
        with self.db:
            rid,new=self._insert(sid,item,{"kind":"discovery","seq":seq})
            self._advance("harvest",sid,previous,seq)
        return {"status":"harvested" if new else "duplicate","candidate":rid}

    def _transfer(self,eid):
        edge=self.bridges[eid]
        source,target=edge["source"],edge["target"]
        previous=self._cursor("transfer",eid)
        row=self.db.execute("""SELECT seq,id,body FROM invariant_agenda_item
            WHERE project=? AND system=? AND seq>? ORDER BY seq LIMIT 1""",
            (self.project,source,previous)).fetchone()
        if row is None:
            return {"status":"idle"}
        seq,rid,raw=row
        item=json.loads(raw)
        require(_digest(item)==rid,"source candidate digest mismatch")
        # A transfer can use a symbolically validated candidate, never
        # a historical kernel flag. The target gets an independent proof.
        c._check(self.systems[source],item)
        try:
            result=t.transport(self.systems[target],self.systems[source],edge["bridge"],item)
        except ValueError as exc:
            with self.db:
                self._advance("transfer",eid,previous,seq)
            return {"status":"transfer_skipped","source":rid,"reason":str(exc)}
        with self.db:
            out,new=self._insert(target,result["target_integral"],
                                 {"kind":"transfer","edge":eid,"source":rid,
                                  "transport":_digest(result)})
            self._advance("transfer",eid,previous,seq)
        return {"status":"transferred" if new else "duplicate","source":rid,"candidate":out}

    def _prove(self,sid,work_cap,check_cap):
        if check_cap==0:
            return {"status":"deferred","reason":"no_checker_grant"}
        row=self.db.execute("""SELECT seq,id,body FROM invariant_agenda_item
            WHERE project=? AND system=? AND state='pending'
            ORDER BY last_turn,seq LIMIT 1""",(self.project,sid)).fetchone()
        if row is None:
            return {"status":"idle"}
        seq,rid,raw=row
        item=json.loads(raw)
        require(_digest(item)==rid,"candidate digest mismatch")
        result=c.prove(self.memory,self.systems[sid],item,work_cap=work_cap,check_cap=check_cap)
        state={"kernel_checked":"proved","rejected":"rejected"}.get(result["status"],"pending")
        with self.db:
            self.db.execute("""UPDATE invariant_agenda_item SET state=?,proof=?,attempts=attempts+1,last_turn=?
                WHERE project=? AND seq=?""",(state,result.get("proof"),self._dispatch_count(),self.project,seq))
        return {"status":result["status"],"candidate":rid,"result":result}

    def _dispatch_count(self):
        row=self.db.execute("SELECT cursor FROM invariant_agenda_project WHERE id=?",
                            (self.project,)).fetchone()
        require(row is not None and type(row[0]) is int and row[0]>=0,"invalid agenda cursor")
        return row[0]

    def snapshot(self):
        n=self._dispatch_count()
        counts=dict(self.db.execute("SELECT state,COUNT(*) FROM invariant_agenda_item WHERE project=? GROUP BY state",
                                    (self.project,)))
        return {"project":self.project,"dispatches":n,"next_lane":list(self.lanes[n%len(self.lanes)]),
                "historical_counts":counts}

    def step(self,*,work_cap,check_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            lane=None
            try:
                charge_work(1)
                n=self._dispatch_count()
                kind,identity=self.lanes[n%len(self.lanes)]
                lane=[kind,identity]
                # Commit before invoking an independent durable sub-engine.
                # Harvest cursors recover discovery even after interruption.
                with self.db:
                    cur=self.db.execute("UPDATE invariant_agenda_project SET cursor=? WHERE id=? AND cursor=?",
                                        (n+1,self.project,n))
                    require(cur.rowcount==1,"agenda cursor changed")
                if kind=="discover":
                    result=self.search[identity].step(work_cap=work_cap)
                elif kind=="harvest":
                    result=self._harvest(identity)
                elif kind=="transfer":
                    result=self._transfer(identity)
                else:
                    result=self._prove(identity,work_cap,check_cap)
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=allowance.snapshot()
        return {"version":"invariant-agenda-event/v1","project":self.project,"lane":lane,
                **result,"usage":usage}

    def run(self,*,rounds,work_cap,check_cap):
        require(type(rounds) is int and rounds>=0,"nonnegative rounds required")
        for _ in range(rounds):
            yield self.step(work_cap=work_cap,check_cap=check_cap)

    def candidates(self,sid):
        require(sid in self.systems,"unknown system")
        for rid,raw,origin,state,attempts,proof in self.db.execute(
                """SELECT id,body,origin,state,attempts,proof FROM invariant_agenda_item
                   WHERE project=? AND system=? ORDER BY seq""",(self.project,sid)):
            yield {"id":rid,"candidate":json.loads(raw),"origin":json.loads(origin),
                   "historical_state":state,"attempts":attempts,"proof":proof}

    def replay(self,sid,rid,*,work_cap,check_cap):
        """Regenerate exact goal and freshly replay; no cached proof authority."""
        require(sid in self.systems,"unknown system")
        _id(rid)
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                row=self.db.execute("""SELECT body,proof FROM invariant_agenda_item
                    WHERE project=? AND system=? AND id=? AND state='proved'""",
                    (self.project,sid,rid)).fetchone()
                require(row is not None,"no historical proof")
                item=json.loads(row[0])
                require(_digest(item)==rid,"candidate digest mismatch")
                graph=c._graph(self.systems[sid],item)
                claim=_contract(MATHLIB_PROFILE,graph)
                checked=self.memory.replay(row[1])
                require(checked["record"]["graph"]==graph and
                        checked["record"]["profile"]==MATHLIB_PROFILE and
                        checked["evidence"].get("status")=="kernel_checked" and
                        all(checked["evidence"].get(k)==v for k,v in claim.items()),
                        "exact proof replay mismatch")
                result={"status":"kernel_checked","proof":row[1],"goal":claim["id"]}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except ReplayFailure as exc:
                result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown"))}
            except (ValueError,TypeError,KeyError,IndexError) as exc:
                result={"status":"rejected","reason":str(exc)}
            usage=allowance.snapshot()
        return {**result,"usage":usage}
