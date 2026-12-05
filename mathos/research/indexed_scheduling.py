"""Opt-in indexed dispatch over existing UnifiedResearch tables.

No change to task identity, admission, proof records or wire format.
SQLite JSON expression indexes select compatible queued/expired tasks
without decoding every incompatible task. Expired candidates may
require sorting; no asymptotic latency or multi-host claim is made.
"""
import json
import uuid

from remetheon.memory.parallel_research import _positive
from mathos.research.unified_research import UnifiedResearch
from mathos.research import domain_router as router

_CONFIG={
    "domain":("domain_task","domain","candidate=NULL,evidence=NULL"),
    "theorem":("parallel_task","profile","result=NULL,proof=NULL"),
}


class IndexedResearch(UnifiedResearch):
    def __init__(self,path,**kwargs):
        super().__init__(path,**kwargs)
        # Fixed internal table/field names, never interpolated user input.
        with self._write():
            for kind,(table,field,_) in _CONFIG.items():
                expr=f"json_extract(body, '$.{field}')"
                self.db.execute(f"""CREATE INDEX IF NOT EXISTS idx_{kind}_compatible_ready
                    ON {table}(state,{expr},seq)""")
                self.db.execute(f"""CREATE INDEX IF NOT EXISTS idx_{kind}_compatible_expired
                    ON {table}(state,{expr},expires,seq)""")
                self.db.execute(f"""CREATE INDEX IF NOT EXISTS idx_{kind}_expired
                    ON {table}(state,expires,seq)""")

    def _earliest(self,kind,selectors,now):
        table,field,_=_CONFIG[kind]
        expr=f"json_extract(body, '$.{field}')"
        if selectors is not None:
            if isinstance(selectors,str):
                raise ValueError("expected selector collection")
            selectors=set(selectors)
            if any(type(x) is not str for x in selectors):
                raise ValueError("invalid selector")
            choices=sorted(selectors)
        else:
            choices=[None]
        candidates=[]
        for selector in choices:
            extra="" if selector is None else f" AND {expr}=?"
            args=() if selector is None else (selector,)
            # Preserve global insertion-order FIFO across both eligible states
            # and all selectors, rather than prioritizing queued over expired.
            queued_index=("domain_ready" if kind=="domain" else "parallel_ready") if selector is None else f"idx_{kind}_compatible_ready"
            expired_index=f"idx_{kind}_expired" if selector is None else f"idx_{kind}_compatible_expired"
            for query,params in (
                (f"""SELECT seq,id,body FROM {table} INDEXED BY {queued_index}
                    WHERE state='queued'{extra} ORDER BY seq LIMIT 1""",args),
                (f"""SELECT seq,id,body FROM {table} INDEXED BY {expired_index}
                    WHERE state='leased'{extra} AND expires<=? ORDER BY seq LIMIT 1""",(*args,now)),
            ):
                row=self.db.execute(query,params).fetchone()
                if row is not None:
                    candidates.append(row)
        return min(candidates,key=lambda row:row[0]) if candidates else None

    def _indexed_claim(self,kind,worker,lease,selectors):
        _positive(lease)
        if type(worker) is not str or not worker:
            raise ValueError("worker name required")
        table,field,clear=_CONFIG[kind]
        with self._write():
            now=self.clock()
            row=self._earliest(kind,selectors,now)
            if row is None:
                return None
            _,rid,raw=row
            body=json.loads(raw)
            if kind=="domain":
                if router.obligation_id(body)!=rid:
                    raise ValueError("corrupt domain task")
            else:
                self._validate(rid,body)
            token=uuid.uuid4().hex
            updated=self.db.execute(f"""UPDATE {table} SET state='leased',token=?,
                worker=?,expires=?,attempts=attempts+1,{clear}
                WHERE id=? AND (state='queued' OR (state='leased' AND expires<=?))""",
                (token,worker,now+lease,rid,now)).rowcount
            if updated!=1:
                raise ValueError("task changed during indexed claim")
            if kind=="theorem":
                self.db.execute("DELETE FROM parallel_result_record WHERE task=?",(rid,))
            return {"id":rid,"token":token,"body":body}

    def claim(self,worker,*,lease=300,profiles=None):
        return self._indexed_claim("theorem",worker,lease,profiles)

    def claim_domain(self,worker,*,lease=300,domains=None):
        return self._indexed_claim("domain",worker,lease,domains)
