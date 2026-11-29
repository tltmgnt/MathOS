"""Durable, lease-fenced projection and lifting for recursive real CAD.

Each completed projection level or fiber stack is an immutable checkpoint.
Workers reconstruct algebraic prefixes from ancestor root covers. No
Python objects or executable code are deserialized from the database.
"""
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from fractions import Fraction as Q
from math import isfinite
from mathos.research import recursive_real_cad as cad
from mathos.research import real_algebraic_qe as a
from mathos.research import bivariate_cad as b
from mathos.research import parameter_real_qe as qe
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import pack,unpack


def _json(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)


def _level(rows):
    return [{tuple(t["powers"]):unpack(t["coefficient"]) for t in f}
            for f in rows]


def _packed(fs):
    return [p.rows(f,True) for f in fs]


def _stack_key(path):
    return "s:"+_json(list(path))


class PersistentCAD:
    """One immutable problem per SQLite file; multiple local worker processes.

    Leases are operational budgets, not mathematical bounds. Expiration
    permits re-execution; only the current unexpired token can publish.
    """
    def __init__(self,path,polynomials,formula,quantifiers,bits=8,*,free=0):
        if (type(quantifiers) is not list or not quantifiers or
                any(q not in ("exists","forall") for q in quantifiers) or type(polynomials) is not list):
            raise ValueError("nonempty quantifier list and polynomial list required")
        n=len(quantifiers)
        if type(free) is not int or not 0<=free<n or any(q!="exists" for q in quantifiers[:free]):
            raise ValueError("free prefix must use existential placeholders")
        a._bits(bits)
        fs=[p.read(f,n) for f in polynomials]
        a._formula(formula,len(fs))
        self._config={"version":"persistent-real-cad/v1","polynomials":_packed(fs),
                     "formula":formula,"quantifiers":quantifiers,"bits":bits,"free":free}
        # Detach all caller-owned mutable input.
        self._config=json.loads(_json(self._config))
        self.db=sqlite3.connect(path,timeout=30,isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        try:
            with self._transaction():
                self.db.execute("CREATE TABLE IF NOT EXISTS problem (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL)")
                self.db.execute("""CREATE TABLE IF NOT EXISTS cad_tasks (
                    key TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                    state TEXT NOT NULL, token TEXT, deadline REAL, result TEXT,
                    attempts INTEGER NOT NULL DEFAULT 0, error TEXT)""")
                old=self.db.execute("SELECT config FROM problem WHERE id=1").fetchone()
                if old is None:
                    self.db.execute("INSERT INTO problem VALUES(1,?)",(_json(self._config),))
                    self._insert("p:"+str(n),"projection",n)
                    self.db.execute("UPDATE cad_tasks SET state='done',result=? WHERE key=?",
                                    (_json(_packed(fs)),"p:"+str(n)))
                    if n>1:
                        self._insert("p:"+str(n-1),"projection",n-1)
                    else:
                        self._insert(_stack_key(()),"stack",[])
                elif old[0]!=_json(self._config):
                    raise ValueError("checkpoint belongs to a different problem")
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def close(self):
        self.db.close()

    def _insert(self,key,kind,payload):
        self.db.execute("INSERT INTO cad_tasks(key,kind,payload,state) VALUES(?,?,?,'pending')",
                        (key,kind,_json(payload)))

    def _claim(self,now,lease):
        with self._transaction():
            row=self.db.execute("""SELECT key,kind,payload FROM cad_tasks
                WHERE state='pending' OR (state='leased' AND deadline<=?)
                ORDER BY attempts,key LIMIT 1""",(now,)).fetchone()
            if row is None:
                return None
            key,kind,payload=row
            token=uuid.uuid4().hex
            self.db.execute("""UPDATE cad_tasks SET state='leased',token=?,deadline=?,
                attempts=attempts+1,error=NULL WHERE key=?""",(token,now+lease,key))
            return {"key":key,"kind":kind,"payload":json.loads(payload),"token":token}

    def _done(self,key):
        row=self.db.execute("SELECT result FROM cad_tasks WHERE key=? AND state='done'",(key,)).fetchone()
        if row is None:
            raise ValueError("missing completed dependency")
        return json.loads(row[0])

    def _fiber(self,depth,prefix):
        fs=_level(self._done("p:"+str(depth+1)))
        fiber=[cad._specialize(f,prefix) for f in fs]
        u=a._union(fiber)
        return fiber,u,b._fiber_bound(u)

    def _prefix(self,path):
        prefix=[]
        for d,i in enumerate(path):
            stored=self._done(_stack_key(path[:d]))
            fiber,u,B=self._fiber(d,prefix)
            intervals=b._fiber_intervals(u,self._config["bits"],B,
                                          b._decode_intervals(stored["intervals"]))
            cells=a._cells(fiber,u,intervals)
            if (stored["path"]!=list(path[:d]) or stored["cells"]!=cells or
                    stored["fiber_degrees"]!=[max(f,default=-1) for f in fiber]):
                raise ValueError("ancestor checkpoint mismatch")
            cell=cells[i]
            if cell["kind"]=="root":
                l,r=intervals[cell["index"]]
                value=cad._Tower(u,l,r,d+1).make({1:Q(1)})
            else:
                value=unpack(cell["sample"])
            prefix.append(value)
        return prefix

    def _compute(self,task):
        if task["kind"]=="projection":
            d=task["payload"]
            fs=_level(self._done("p:"+str(d+1)))
            lower=cad._project(fs,d+1)
            if d<=self._config["free"]:
                lower=cad._derivative_closure(lower,d)
            return _packed(lower)
        path=task["payload"]
        prefix=self._prefix(path)
        fiber,u,B=self._fiber(len(path),prefix)
        intervals=b._fiber_intervals(u,self._config["bits"],B)
        return {"path":path,"fiber_degrees":[max(f,default=-1) for f in fiber],
                "intervals":[[pack(l),pack(r)] for l,r in intervals],
                "cells":a._cells(fiber,u,intervals)}

    def _publish(self,task,result,now=None):
        """Atomically publish a stack and enqueue every child, or do neither."""
        with self._transaction():
            now=time.time() if now is None else now
            cur=self.db.execute("""UPDATE cad_tasks SET state='done',result=?,token=NULL,deadline=NULL
                WHERE key=? AND state='leased' AND token=? AND deadline>?""",
                (_json(result),task["key"],task["token"],now))
            if cur.rowcount!=1:
                return False
            if task["kind"]=="projection":
                d=task["payload"]
                if d>1:
                    self._insert("p:"+str(d-1),"projection",d-1)
                else:
                    self._insert(_stack_key(()),"stack",[])
            else:
                path=task["payload"]
                if len(path)+1<len(self._config["quantifiers"]):
                    for i in range(len(result["cells"])):
                        child=path+[i]
                        self._insert(_stack_key(child),"stack",child)
            return True

    def _release(self,task,error):
        with self._transaction():
            self.db.execute("""UPDATE cad_tasks SET state='pending',token=NULL,deadline=NULL,error=?
                WHERE key=? AND state='leased' AND token=?""",
                (str(error),task["key"],task["token"]))

    def progress(self):
        rows=self.db.execute("SELECT kind,state,count(*) FROM cad_tasks GROUP BY kind,state").fetchall()
        counts={kind:{state:0 for state in ("pending","leased","done")} for kind in ("projection","stack")}
        for kind,state,n in rows:
            counts[kind][state]=n
        complete=not any(c["pending"] or c["leased"] for c in counts.values())
        return {"counts":counts,"status":"ready_for_replay" if complete else "in_progress"}

    def step(self,lease_seconds=3600):
        if type(lease_seconds) not in (int,float) or not isfinite(lease_seconds) or lease_seconds<=0:
            raise ValueError("positive finite operational lease required")
        task=self._claim(time.time(),lease_seconds)
        if task is None:
            return {"status":self.progress()["status"],"task":None}
        try:
            result=self._compute(task)
            accepted=self._publish(task,result)
        except BaseException as e:
            self._release(task,e)
            raise
        return {"status":"checkpoint_committed" if accepted else "lease_lost","task":task["key"]}

    def certificate(self):
        """Assemble ordinary CAD evidence and independently replay it.

        Completion is not a trusted truth claim until this replay succeeds.
        A corrupted database is not a source of admitted evidence.
        """
        with self._transaction():
            if self.progress()["status"]!="ready_for_replay":
                raise ValueError("incomplete frontier")
            config=json.loads(_json(self._config))
            n=len(config["quantifiers"])
            levels=[self._done("p:"+str(i)) for i in range(1,n+1)]
            stacks=[json.loads(r[0]) for r in self.db.execute(
                "SELECT result FROM cad_tasks WHERE kind='stack' AND state='done'")]
        stacks.sort(key=lambda s:tuple(s["path"]))
        by_path={tuple(s["path"]):s for s in stacks}
        if len(by_path)!=len(stacks):
            raise ValueError("duplicate stack paths")
        for s in reversed(stacks):
            path=tuple(s["path"])
            for i,cell in enumerate(s["cells"]):
                cell["truth"]=(a._truth(cell["signs"],config["formula"]) if len(path)+1==n
                               else by_path[path+(i,)]["truth"])
            s["truth"]=b._truth(s["cells"],config["quantifiers"][len(path)])
        tree={"version":"recursive-real-cad/v1","dimension":n,
              "polynomials":levels[-1],"projection":levels[:-1],
              "formula":config["formula"],"quantifiers":config["quantifiers"],
              "bits":config["bits"],"stacks":stacks,"truth":by_path[()]["truth"],
              "scope":"closed_rational_real_polynomial_sentences"}
        free=config["free"]
        if free:
            tree.update(version="recursive-real-cad/derivative-v1",derivative_levels=free)
        fs=[p.rows(f) for f in _level(config["polynomials"])]
        replay=cad._build(fs,config["formula"],config["quantifiers"],config["bits"],
                          tree,derivative_levels=free)
        if replay!=tree:
            raise ValueError("checkpoint certificate failed independent replay")
        return qe._extract(tree,free,config["quantifiers"][free:]) if free else tree


def main():
    """Local worker CLI; each invocation can recover the same durable frontier."""
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    parser.add_argument("problem",help="JSON with polynomials, formula, quantifiers, optional bits/free")
    parser.add_argument("action",choices=("step","work","status","certificate"))
    parser.add_argument("--lease-seconds",type=float,default=3600)
    args=parser.parse_args()
    with open(args.problem,encoding="utf-8") as f:
        config=json.load(f)
    job=PersistentCAD(args.database,**config)
    try:
        if args.action=="step":
            out=job.step(args.lease_seconds)
        elif args.action=="work":
            while True:
                out=job.step(args.lease_seconds)
                if out["status"]!="checkpoint_committed":
                    break
        elif args.action=="status":
            out=job.progress()
        else:
            out=job.certificate()
        print(_json(out))
    finally:
        job.close()


if __name__=="__main__":
    main()
