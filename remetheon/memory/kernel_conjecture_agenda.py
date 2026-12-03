"""Durable conjecture exploration over immutable theorem-memory snapshots.

Each step attempts one reviewed composition recipe. Stored results require
fresh kernel replay. Search exhaustion is unresolved, never a refutation.
"""
import json
import sqlite3
from remetheon.memory import kernel_composition as c
from remetheon.memory import theorem_memory as tm
from remetheon.memory import mathlib_adapter as ml


def _snapshot(memory,graph):
    ranked=[rid for rid,_ in memory.candidates(graph,profile=tm.MATHLIB_PROFILE)]
    all_ids=[rid for rid, in memory.db.execute(
        "SELECT id FROM theorem_record WHERE profile=? ORDER BY id",(tm.MATHLIB_PROFILE,))]
    return list(dict.fromkeys(ranked+all_ids))


def _initial():
    return {"indices":[],"tactic":0}


def _recipe(ids,cursor):
    indices=cursor["indices"]
    t=cursor["tactic"]
    if (type(indices) is not list or any(type(i) is not int or not 0<=i<len(ids) for i in indices)
            or indices!=sorted(set(indices)) or type(t) is not int or not 0<=t<len(c.TACTICS)):
        raise ValueError("invalid search cursor")
    return {"kind":"kernel_compose","rule":"derive","strategy":list(c.TACTICS)[t],
            "premises":[ids[i] for i in indices]}


def _advance(n,cursor):
    """Next subset in size/lexicographic order, then next reviewed tactic."""
    t=cursor["tactic"]+1
    indices=cursor["indices"][:]
    if t<len(c.TACTICS):
        return {"indices":indices,"tactic":t}
    k=len(indices)
    for i in reversed(range(k)):
        if indices[i]<n-k+i:
            indices[i]+=1
            for j in range(i+1,k):
                indices[j]=indices[j-1]+1
            return {"indices":indices,"tactic":0}
    return {"indices":list(range(k+1)),"tactic":0} if k<n else None


class ConjectureAgenda:
    """Single coordinator; theorem admission and agenda updates are idempotent."""
    def __init__(self,path,memory):
        self.memory=memory
        self.db=sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS kernel_conjecture (
            id TEXT PRIMARY KEY, body TEXT NOT NULL, cursor TEXT,
            state TEXT NOT NULL, theorem TEXT, last TEXT)""")
        self.db.commit()

    def close(self):
        self.db.close()

    def add(self,graph):
        """Refresh by adding the same goal against a newer theorem snapshot."""
        ml.contract(graph)
        body={"version":"kernel-conjecture/v1","graph":graph,
              "snapshot":_snapshot(self.memory,graph),"tactics":list(c.TACTICS)}
        rid=tm._digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO kernel_conjecture VALUES (?,?,?,'pending',NULL,NULL)",
                            (rid,tm._json(body),tm._json(_initial())))
        return rid

    def _load(self,rid):
        tm._id(rid)
        row=self.db.execute("SELECT body,cursor,state,theorem,last FROM kernel_conjecture WHERE id=?",(rid,)).fetchone()
        if row is None:
            raise ValueError("missing conjecture")
        body=json.loads(row[0])
        if (tm._digest(body)!=rid or body["version"]!="kernel-conjecture/v1" or
                body["tactics"]!=list(c.TACTICS) or
                body["snapshot"]!=list(dict.fromkeys(tm._id(x) for x in body["snapshot"]))):
            raise ValueError("corrupted conjecture or incompatible tactic catalog")
        ml.contract(body["graph"])
        return body,json.loads(row[1]) if row[1] is not None else None,row[2],row[3],row[4]

    def result(self,rid):
        body,_,state,theorem,_=self._load(rid)
        if state!="proved":
            return None
        item=self.memory.replay(theorem)
        if item["evidence"]["id"]!=ml.contract(body["graph"])["id"]:
            raise ValueError("stored theorem targets a different conjecture")
        return item

    def step(self,rid):
        body,cursor,state,theorem,last=self._load(rid)
        if state=="proved":
            return {"status":"kernel_checked","id":self.result(rid)["id"]}
        if state=="unresolved":
            return {"status":"unresolved"}
        if state!="pending" or cursor is None:
            raise ValueError("invalid agenda state")
        graph=body["graph"]
        recipe=_recipe(body["snapshot"],cursor)
        try:
            exact=self.memory.reuse_exact(graph,profile=tm.MATHLIB_PROFILE)
            proof=exact["id"] if exact is not None else c.admit(self.memory,graph,recipe)
        except tm.ReplayFailure as exc:
            status=exc.report.get("status","rejected")
            # An unavailable/deferred backend is operational, not a failed
            # mathematical search step. Leave this cursor available to retry.
            if status in ("deferred","unavailable"):
                return {"status":status,"recipe":recipe}
        except ValueError:
            status="unavailable_dependency"
        else:
            with self.db:
                self.db.execute("UPDATE kernel_conjecture SET state='proved',theorem=?,last=? WHERE id=?",
                                (proof,"kernel_checked",rid))
            return {"status":"kernel_checked","id":proof}
        nxt=_advance(len(body["snapshot"]),cursor)
        with self.db:
            self.db.execute("UPDATE kernel_conjecture SET cursor=?,state=?,last=? WHERE id=?",
                            (tm._json(nxt) if nxt is not None else None,
                             "pending" if nxt is not None else "unresolved",status,rid))
        return {"status":status,"recipe":recipe,"remaining":nxt is not None}
