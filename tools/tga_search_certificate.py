"""Independent checking of bounded coverage-search certificates.

No calls to the producer's search or propagation in check_certificate.
An UNSAT transcript is a depth-first binary partition with a unit-propagation
conflict at each leaf. A SAT certificate is a total assignment encoded by
its true variables. No source or theorem acceptance follows from these checks.
"""
from copy import deepcopy

from tools import tga_dual_certificate as producer

MAX_N = 512
MAX_CLAUSES = 20000
MAX_LITERALS = 200000
MAX_EVENTS = 100000
MAX_WORK = 20000000


class CertificateLimit(RuntimeError):
    pass


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(clauses, n):
    require(type(n) is int and 0 <= n <= MAX_N, "variable count")
    require(isinstance(clauses, (list,tuple)) and len(clauses) <= MAX_CLAUSES, "clause count")
    total = 0
    for clause in clauses:
        require(isinstance(clause,(list,tuple)), "clause shape")
        total += len(clause)
        if total > MAX_LITERALS:
            raise CertificateLimit("literal limit")
        require(all(type(x) is int and 1 <= abs(x) <= n for x in clause), "invalid literal")
        require(len(set(clause)) == len(clause), "duplicate literal")


def check_certificate(clauses, n, packet, *, max_work=MAX_WORK, explicit=False):
    validate(clauses,n)
    require(type(max_work) is int and 1 <= max_work <= MAX_WORK, "local checker budget")
    work = 0
    def charge(amount=1):
        nonlocal work
        work += amount
        if work > max_work:
            raise CertificateLimit("checker work limit")
    require(type(packet) is dict and set(packet) == {"schema","cnf_sha256","n","verdict","evidence"},
            "certificate schema")
    require(packet["schema"] == "remetheon.tga.search-certificate/1"
            and type(packet["n"]) is int and packet["n"] == n
            and packet["cnf_sha256"] == producer.digest(clauses), "certificate binding")
    data = packet["evidence"]
    require(type(data) is list, "evidence shape")
    require(type(explicit) is bool and (not explicit or packet["verdict"] == "UNSAT"),
            "explicit refutation requires UNSAT")
    proof = []
    def emit(step):
        if explicit:
            if len(proof) >= MAX_EVENTS:
                raise CertificateLimit("explicit event limit")
            proof.append(step)
    if packet["verdict"] == "SAT":
        require(len(data) <= n and all(type(x) is int and 1 <= x <= n for x in data),
                "invalid witness")
        require(data == sorted(set(data)), "noncanonical witness")
        selected = set(data)
        for clause in clauses:
            charge(1+len(clause))
            require(any((abs(lit) in selected) == (lit > 0) for lit in clause),
                    "false SAT witness")
        return {"verdict":"SAT","work":work,"conflicts":0,"splits":0}
    require(packet["verdict"] == "UNSAT", "unknown verdict")
    if len(data) > MAX_EVENTS:
        raise CertificateLimit("event limit")
    # Propagate one unit at a time, with a direct residual-clause calculation.
    # This deliberately differs from the producer's pass-based loop.
    def propagate(fixed):
        while True:
            unit = None
            for ci, clause in enumerate(clauses):
                charge(1+len(clause))
                if any(abs(x) in fixed and fixed[abs(x)] == (x>0) for x in clause):
                    continue
                residual = [x for x in clause if abs(x) not in fixed]
                if not residual:
                    emit(["conflict", ci])
                    return False
                if len(residual)==1 and unit is None:
                    unit = (ci, residual[0])
            if unit is None:
                return True
            ci, lit = unit
            emit(["unit", ci, lit])
            fixed[abs(lit)] = lit>0
    pending = [{}]
    splits = conflicts = 0
    for event in data:
        charge()
        require(bool(pending),"extra search event")
        fixed = pending.pop()
        consistent = propagate(fixed)
        if event == ["conflict"]:
            require(not consistent,"unjustified conflict")
            conflicts += 1
        else:
            require(type(event) is list and len(event)==2 and event[0]=="split"
                    and type(event[1]) is int, "invalid event")
            var = event[1]
            require(consistent and 1 <= var <= n and var not in fixed, "invalid split")
            charge(2*len(fixed)+2)
            emit(["split", var])
            left,right = dict(fixed),dict(fixed)
            left[var],right[var] = True,False
            pending.extend((right,left))
            splits += 1
    require(not pending,"incomplete search tree")
    require(conflicts == splits+1,"partition cardinality")
    result = {"verdict":"UNSAT","work":work,"conflicts":conflicts,"splits":splits}
    if explicit:
        result["refutation"] = {"schema":"remetheon.tga.explicit-refutation/1",
                                "cnf_sha256":producer.digest(clauses),"n":n,"steps":proof}
    return result


def produce(clauses,n):
    validate(clauses,n)
    trace = []
    budget = producer.Budget(producer.Limits())
    witness = producer.uncovered_assignment(clauses,n,budget,transcript=trace)
    packet = {"schema":"remetheon.tga.search-certificate/1","cnf_sha256":producer.digest(clauses),
              "n":n,"verdict":"UNSAT" if witness is None else "SAT",
              "evidence":trace if witness is None else witness}
    checked = check_certificate(clauses,n,packet)
    return packet, checked


def negative_controls():
    clauses = [(1,2),(1,-2),(-1,2),(-1,-2)]
    packet,_ = produce(clauses,2)
    require(packet["verdict"]=="UNSAT" and len(packet["evidence"])==3,"branch fixture")
    mutations=[]
    def mutate(name, evidence):
        changed=deepcopy(packet)
        changed["evidence"]=evidence
        mutations.append((name,clauses,2,changed))
    mutate("omit_branch",packet["evidence"][:-1])
    mutate("fake_conflict",[["conflict"]])
    mutate("bad_split",[["split",3],*packet["evidence"][1:]])
    mutate("extra_event",packet["evidence"]+[["conflict"]])
    changed=deepcopy(packet);changed["cnf_sha256"]="0"*64
    mutations.append(("wrong_formula",clauses,2,changed))
    sat=[(1,)]
    changed,_=produce(sat,1);changed["evidence"]=[]
    mutations.append(("false_witness",sat,1,changed))
    rows=[]
    for name,cnf,n,mutant in mutations:
        try:
            check_certificate(cnf,n,mutant)
        except ValueError as exc:
            rows.append({"mutation":name,"rejected":True,"reason":str(exc)})
        else:
            raise ValueError("invalid search certificate accepted")
    try:
        check_certificate(clauses,2,packet,max_work=1)
    except CertificateLimit:
        rows.append({"mutation":"local_budget","rejected":True,"reason":"checker work limit"})
    else:
        raise ValueError("checker budget not enforced")
    return rows


def run(encoding):
    records=[]
    for row in encoding["cases"]:
        clauses,n=row["clauses"],len(row["leaves"])
        packet,verified=produce(clauses,n)
        require((packet["verdict"]=="SAT")==bool(row["uncovered_count"]),
                "certificate differs from finite oracle")
        records.append({"case":row["case"],"variant":row["variant"],"certificate":packet,
                        "verification":verified})
    # Additional larger exact dual families, using actual coverage encoding.
    for n in (128,256,512):
        for kind in ("and","or"):
            leaves=[f"x{i:03d}" for i in range(n)]
            cs,bs=([leaves],[[x] for x in leaves]) if kind=="and" else ([[x] for x in leaves],[leaves])
            cnf=producer.coverage_clauses(leaves,cs,bs)
            packet,verified=produce(cnf,n)
            require(packet["verdict"]=="UNSAT","large dual family uncovered")
            records.append({"case":f"{kind}-{n}","variant":"large","clauses":cnf,
                            "certificate":packet,"verification":verified})
    negatives=negative_controls()
    return {"cases":records,"case_count":len(records),
            "sat_cases":sum(r["certificate"]["verdict"]=="SAT" for r in records),
            "unsat_cases":sum(r["certificate"]["verdict"]=="UNSAT" for r in records),
            "conflicts_checked":sum(r["verification"]["conflicts"] for r in records),
            "splits_checked":sum(r["verification"]["splits"] for r in records),
            "negative_controls":negatives,
            "scope":"independent finite SAT witnesses and unit-propagation partition certificates; not arbitrary Python correctness"}
