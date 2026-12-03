"""Replay-gated CAD evidence alongside kernel theorem memory.

Context links are research dependencies, not Lean proof premises.
CAD certificates never enter theorem_record as kernel-checked theorems.
"""
import json
from mathos.research import distributed_cad as exchange
from mathos.research import persistent_real_cad as d
from mathos.research import recursive_real_cad as cad
from mathos.research import parameter_real_qe as qe
from mathos.research import navier_stokes_polynomial_lyapunov as p
from remetheon.memory import portable_theorems as portable
from remetheon.memory.theorem_memory import _id


class CADResearchMemory:
    def __init__(self,memory):
        self.memory=memory
        self.db=memory.db
        with self.db:
            self.db.execute("""CREATE TABLE IF NOT EXISTS cad_research_evidence (
                id TEXT PRIMARY KEY, problem_id TEXT NOT NULL, body TEXT NOT NULL)""")
            self.db.execute("""CREATE INDEX IF NOT EXISTS cad_research_problem
                ON cad_research_evidence(problem_id,id)""")

    def _verify(self,body):
        if (type(body) is not dict or set(body)!={"version","config","certificate","context_theorems"}
                or body["version"]!="cad-research-memory/v1"):
            raise ValueError("invalid CAD evidence")
        config=body["config"]
        exchange._config(config)
        fs=[p.rows(f) for f in d._level(config["polynomials"])]
        phi,q,bits,k=config["formula"],config["quantifiers"],config["bits"],config["free"]
        cert=body["certificate"]
        valid=(qe.verify(fs,phi,k,q[k:],bits,cert) if k else
               cad.verify(fs,phi,q,bits,cert))
        if not valid:
            raise ValueError("CAD evidence replay failed")
        links=body["context_theorems"]
        if type(links) is not list or links!=sorted(set(_id(x) for x in links)):
            raise ValueError("canonical context theorem identities required")
        for rid in links:
            self.memory.replay(rid)
        return exchange.digest(config)

    def admit(self,config,certificate,context_theorems=()):
        body=json.loads(d._json({"version":"cad-research-memory/v1","config":config,
                                 "certificate":certificate,
                                 "context_theorems":sorted(set(context_theorems))}))
        problem=self._verify(body)
        rid=exchange.digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO cad_research_evidence VALUES(?,?,?)",
                            (rid,problem,d._json(body)))
            if self._load(rid)!=body:
                raise ValueError("existing evidence identity mismatch")
        return rid

    def admit_completed(self,job,context_theorems=()):
        return self.admit(job._config,job.certificate(),context_theorems)

    def _load(self,rid):
        _id(rid)
        row=self.db.execute("SELECT problem_id,body FROM cad_research_evidence WHERE id=?",(rid,)).fetchone()
        if row is None:
            raise ValueError("missing CAD evidence")
        body=json.loads(row[1])
        if exchange.digest(body)!=rid or exchange.digest(body["config"])!=row[0]:
            raise ValueError("corrupted CAD evidence")
        return body

    def replay(self,rid):
        body=self._load(rid)
        self._verify(body)
        return {"id":rid,"body":body,"assurance":"domain_replayed_not_kernel",
                "context_assurance":"independently_kernel_checked_not_logical_implication"}

    def candidates(self,config):
        exchange._config(config)
        return [r[0] for r in self.db.execute(
            "SELECT id FROM cad_research_evidence WHERE problem_id=? ORDER BY id",
            (exchange.digest(config),))]

    def export(self,rid):
        body=self.replay(rid)["body"]
        bundles=[]
        for root in body["context_theorems"]:
            record=self.memory.replay(root)["record"]
            bundles.append({"root":root,"graph":record["graph"],"profile":record["profile"],
                            "records":list(portable.export_records(self.memory,root))})
        packet={"version":"portable-cad-research/v1","evidence_id":rid,
                "evidence":body,"context_bundles":bundles}
        return {"id":exchange.digest(packet),"body":packet}

    def import_packet(self,packet):
        if type(packet) is not dict or set(packet)!={"id","body"} or exchange.digest(packet["body"])!=packet["id"]:
            raise ValueError("research packet identity mismatch")
        body=packet["body"]
        if (type(body) is not dict or set(body)!={"version","evidence_id","evidence","context_bundles"}
                or body["version"]!="portable-cad-research/v1"
                or exchange.digest(body["evidence"])!=body["evidence_id"]):
            raise ValueError("invalid research packet")
        evidence=body["evidence"]
        bundles=body["context_bundles"]
        if (type(bundles) is not list or any(type(b) is not dict or set(b)!={"root","graph","profile","records"} for b in bundles)
                or [b["root"] for b in bundles]!=evidence["context_theorems"]):
            raise ValueError("missing or extra context bundles")
        for bundle in bundles:
            portable.import_records(self.memory,bundle["records"],bundle["root"],bundle["graph"],bundle["profile"])
        rid=self.admit(evidence["config"],evidence["certificate"],evidence["context_theorems"])
        if rid!=body["evidence_id"]:
            raise ValueError("import changed evidence identity")
        return rid
