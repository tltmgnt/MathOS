"""Bounded read-only projection of the existing GapAgenda scheduling graph.

Stored proof pointers are not replay results. Never call GapAgenda.status,
request, step, or accept from this projection.
"""
import json
from pathlib import Path
import sqlite3
from contextlib import closing

from mathos.memory.theorem_memory import _digest, _id, INIT_PROFILE, MATHLIB_PROFILE
from mathos.research.topological_gaps import TRACKS

MAX_JOBS=128
MAX_EDGES=512
MAX_BODY=262144
MAX_TOTAL=2097152


def snapshot(path):
    with closing(sqlite3.connect(Path(path).resolve(strict=True).as_uri()+"?mode=ro",
                                 uri=True,timeout=0.25)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='acceleration_gap'").fetchone() is None:
            return _result(False,[],[])
        sizes=db.execute("""SELECT id,length(CAST(body AS BLOB)) FROM acceleration_gap
                          ORDER BY seq LIMIT ?""",(MAX_JOBS+1,)).fetchall()
        if (len(sizes)>MAX_JOBS or any(type(n) is not int or not 0<n<=MAX_BODY for _,n in sizes)
                or sum(n for _,n in sizes)>MAX_TOTAL):
            raise ValueError("agenda snapshot exceeds inspection budget")
        jobs={}
        edges=0
        for jid,_ in sizes:
            _id(jid)
            seq,raw,proof,attempts=db.execute(
                "SELECT seq,body,proof,attempts FROM acceleration_gap WHERE id=?",(jid,)).fetchone()
            body=json.loads(raw)
            if (type(body) is not dict or set(body)!={"version","track","gap","profile","graph","dependencies"}
                    or body["version"]!="typed-gap/v1" or _digest(body)!=jid
                    or body["track"] not in TRACKS or body["gap"] not in TRACKS[body["track"]]
                    or body["profile"] not in (INIT_PROFILE,MATHLIB_PROFILE)
                    or type(body["dependencies"]) is not list
                    or type(seq) is not int or seq<1 or type(attempts) is not int or attempts<0):
                raise ValueError("invalid stored agenda metadata")
            deps=[_id(x) for x in body["dependencies"]]
            # _id is a validator; retain the original values.
            deps=body["dependencies"]
            edges+=len(deps)
            if edges>MAX_EDGES or len(set(deps))!=len(deps):
                raise ValueError("invalid agenda edge budget")
            pointer="absent"
            if proof is not None:
                _id(proof)
                row=db.execute("""SELECT r.profile,q.id IS NOT NULL FROM theorem_record r
                    LEFT JOIN theorem_quarantine q ON q.id=r.id WHERE r.id=?""",(proof,)).fetchone()
                pointer=("missing" if row is None else "directly_quarantined" if row[1]
                         else "profile_mismatch" if row[0]!=body["profile"] else "stored_unreplayed")
            jobs[jid]={"job_id":jid,"sequence":str(seq),"track":body["track"],
                       "gap":body["gap"],"profile":body["profile"],"attempts":str(attempts),
                       "dependencies":deps,"proof_record_id":proof,"pointer_state":pointer}
        # Traverse the complete bounded graph in prerequisite-first order.
        # Missing dependency or cycle blocks the entire projection rather than
        # inventing a schedulable frontier from an incomplete graph.
        remaining=set(jobs)
        complete={}
        order=[]
        while remaining:
            ready=sorted((k for k in remaining if all(d in complete for d in jobs[k]["dependencies"])),
                         key=lambda k:int(jobs[k]["sequence"]))
            if not ready:
                raise ValueError("missing or cyclic scheduling dependencies")
            for k in ready:
                item=jobs[k]
                blockers=[d for d in item["dependencies"] if not complete[d]]
                item["blocking_dependencies"]=blockers
                item["advisory_state"]=("dependency_metadata_blocked" if blockers else
                    "stored_pointer_requires_replay" if item["pointer_state"]=="stored_unreplayed"
                    else "candidate_requires_operator_review")
                complete[k]=not blockers and item["pointer_state"]=="stored_unreplayed"
                remaining.remove(k)
                order.append(item)
        candidates=sorted((x for x in order if x["advisory_state"]=="candidate_requires_operator_review"),
                          key=lambda x:(int(x["attempts"]),int(x["sequence"])))
        return _result(True,order,[x["job_id"] for x in candidates])


def _result(initialized,jobs,candidates):
    return {"version":"project-agenda/v1","initialized":initialized,"jobs":jobs,
            "candidate_order":candidates,"fresh_kernel_replay":False,
            "worker_assignment_authorized":False,"execution_started":False,
            "scope":"stored scheduling metadata only; prerequisites require exact replay"}
