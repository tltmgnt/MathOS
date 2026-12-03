"""Explicit refutation replay: no search, unit discovery, or branch heuristics.

Finite rules correspond to the abstract Lean conflict/unit/split constructors.
The checker validates supplied rule premises directly, not arbitrary Python
implementation refinement or a proof of the authored mathematical routes.
"""
from copy import deepcopy
from itertools import product

from tools import tga_search_certificate as search
from tools import tga_dual_certificate as c


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(clauses, n, packet, *, max_work=search.MAX_WORK):
    search.validate(clauses, n)
    require(type(max_work) is int and 1 <= max_work <= search.MAX_WORK, "local replay budget")
    require(type(packet) is dict and set(packet) == {"schema", "cnf_sha256", "n", "steps"},
            "refutation schema")
    require(packet["schema"] == "remetheon.tga.explicit-refutation/1"
            and type(packet["n"]) is int and packet["n"] == n
            and packet["cnf_sha256"] == c.digest(clauses), "refutation binding")
    steps = packet["steps"]
    require(type(steps) is list, "refutation steps")
    if len(steps) > search.MAX_EVENTS:
        raise search.CertificateLimit("refutation event limit")
    work = 0
    def charge(amount=1):
        nonlocal work
        work += amount
        if work > max_work:
            raise search.CertificateLimit("refutation replay work limit")
    pending = [{}]
    units = splits = conflicts = 0
    for step in steps:
        charge()
        require(bool(pending), "extra refutation step")
        require(type(step) is list and len(step) >= 2 and type(step[0]) is str
                and type(step[1]) is int, "refutation step shape")
        op, index = step[:2]
        fixed = pending[-1]
        if op == "split":
            require(len(step) == 2 and 1 <= index <= n and index not in fixed,
                    "invalid refutation split")
            charge(2*len(fixed)+2)
            pending.pop()
            left,right = dict(fixed),dict(fixed)
            left[index],right[index] = True,False
            pending.extend((right,left))
            splits += 1
        elif op in ("unit","conflict"):
            require(0 <= index < len(clauses), "invalid clause index")
            clause = clauses[index]
            charge(1+len(clause))
            def false(lit):
                return abs(lit) in fixed and fixed[abs(lit)] != (lit>0)
            if op == "unit":
                require(len(step)==3 and type(step[2]) is int and step[2] in clause,
                        "invalid unit literal")
                lit = step[2]
                require(abs(lit) not in fixed and all(x == lit or false(x) for x in clause),
                        "unjustified unit")
                fixed[abs(lit)] = lit>0
                units += 1
            else:
                require(len(step)==2 and all(false(x) for x in clause),
                        "unjustified explicit conflict")
                pending.pop()
                conflicts += 1
        else:
            raise ValueError("unknown refutation operation")
    require(not pending and conflicts == splits+1, "incomplete refutation")
    return {"verdict":"UNSAT","units":units,"splits":splits,"conflicts":conflicts,"work":work}


def checked(clauses,n,certificate):
    report = search.check_certificate(clauses,n,certificate,explicit=True)
    packet = report["refutation"]
    result = replay(clauses,n,packet)
    require(result["splits"]==report["splits"] and result["conflicts"]==report["conflicts"],
            "refutation partition mismatch")
    return {"refutation":packet,"verification":result}


def full_assignment_cnf(n):
    # Each clause excludes one total assignment. All 2**n rows are present.
    return [tuple(-i if bit else i for i,bit in enumerate(bits,1))
            for bits in product((False,True),repeat=n)]


def truth_count(clauses,n):
    require(n <= 8, "small general CNF oracle bound")
    return sum(all(any(bits[abs(x)-1]==(x>0) for x in clause) for clause in clauses)
               for bits in product((False,True),repeat=n))


def omission_counts(clauses,n,first_blocker):
    """Direct bit-mask truth table for original and both one-clause omissions."""
    require(0 <= n <= 16 and 0 < first_blocker < len(clauses),"pair oracle bound")
    masks=[(sum(1<<(x-1) for x in row if x>0),
            sum(1<<(-x-1) for x in row if x<0)) for row in clauses]
    counts=[0,0,0]
    for assignment in range(1<<n):
        failures=[]
        for i,(pos,neg) in enumerate(masks):
            if assignment & pos == 0 and assignment & neg == neg:
                failures.append(i)
                if len(failures)>1:
                    break
        counts[0] += not failures
        counts[1] += not failures or failures==[0]
        counts[2] += not failures or failures==[first_blocker]
    return counts


def stress():
    rows=[]
    def exercise(name,clauses,n,expected_count,expected_splits=None,scope="general CNF"):
        cert,report=search.produce(clauses,n)
        require((cert["verdict"]=="SAT")==bool(expected_count),"stress verdict")
        row={"case":name,"clauses":clauses,"n":n,"expected_model_count":expected_count,
             "scope":scope,"certificate":cert,"search_verification":report}
        if not expected_count:
            row.update(checked(clauses,n,cert))
            require(row["verification"]["splits"]==expected_splits,"stress branch coverage")
        rows.append(row)
    for n in range(2,8):
        clauses=full_assignment_cnf(n)
        require(truth_count(clauses,n)==0 and truth_count(clauses[1:],n)==1,"full CNF oracle")
        exercise(f"full-{n}",clauses,n,0,2**(n-1)-1)
        exercise(f"full-{n}-omit",clauses[1:],n,1)
    # Homogeneous CNFs from exact completion/blocker families of AND-of-OR pairs.
    # Every assignment either hits every pair (contains a completion) or misses
    # some pair (withholds a blocker). Omitting one completion permits exactly
    # that selection; omitting one blocker permits 3**(m-1) selections.
    for m in range(2,9):
        leaves=[f"x{i:02d}" for i in range(2*m)]
        pairs=[tuple(leaves[i:i+2]) for i in range(0,2*m,2)]
        cs=[list(v) for v in product(*pairs)]
        bs=[list(v) for v in pairs]
        original=c.coverage_clauses(leaves,cs,bs)
        omit_c=c.coverage_clauses(leaves,cs[1:],bs)
        omit_b=c.coverage_clauses(leaves,cs,bs[1:])
        require(omit_c==original[1:] and omit_b==original[:len(cs)]+original[len(cs)+1:],
                "omission encoding differs")
        counts=omission_counts(original,2*m,len(cs))
        require(counts==[0,1,3**(m-1)],"pair oracle counts")
        scope="exact TGA pair-product coverage"
        exercise(f"pairs-{m}",original,2*m,counts[0],2**(m-1)-1,scope)
        exercise(f"pairs-{m}-omit-c",omit_c,2*m,counts[1],scope=scope)
        exercise(f"pairs-{m}-omit-b",omit_b,2*m,counts[2],scope=scope)
    require(len(rows)==33,"stress case count")
    return rows


def negative_controls():
    clauses=[(1,2),(1,-2),(-1,2),(-1,-2)]
    cert,_=search.produce(clauses,2)
    original=checked(clauses,2,cert)["refutation"]
    mutations=[]
    def add(name,change):
        packet=deepcopy(original)
        change(packet)
        mutations.append((name,packet))
    add("omit_leaf",lambda p:p["steps"].pop())
    add("bad_unit",lambda p:p["steps"].insert(0,["unit",0,1]))
    add("bad_conflict",lambda p:p["steps"].insert(0,["conflict",0]))
    add("bad_clause",lambda p:p["steps"].insert(0,["conflict",4]))
    add("bad_split",lambda p:p["steps"].insert(0,["split",3]))
    add("extra_step",lambda p:p["steps"].append(["conflict",0]))
    add("wrong_cnf",lambda p:p.update(cnf_sha256="0"*64))
    rows=[]
    for name,packet in mutations:
        try:
            replay(clauses,2,packet)
        except ValueError as exc:
            rows.append({"mutation":name,"rejected":True,"reason":str(exc)})
        else:
            raise ValueError("invalid explicit refutation accepted")
    try:
        replay(clauses,2,original,max_work=1)
    except search.CertificateLimit:
        rows.append({"mutation":"local_budget","rejected":True,"reason":"replay work limit"})
    else:
        raise ValueError("refutation budget not enforced")
    return rows


def run(search_result,encoding):
    formulas={(r["case"],r["variant"]):(r["clauses"],len(r["leaves"])) for r in encoding["cases"]}
    historical=[]
    for row in search_result["cases"]:
        cert=row["certificate"]
        if cert["verdict"]!="UNSAT":
            continue
        if row["variant"]=="large":
            clauses,n=row["clauses"],cert["n"]
        else:
            clauses,n=formulas[(row["case"],row["variant"])]
        historical.append({"case":row["case"],"variant":row["variant"],**checked(clauses,n,cert)})
    require(len(historical)==search_result["unsat_cases"],"historical refutation coverage")
    harder=stress()
    proofs=historical+[r for r in harder if "refutation" in r]
    return {"prior_refutations":historical,"stress_cases":harder,
            "prior_count":len(historical),"stress_count":len(harder),
            "refutation_count":len(proofs),
            "stress_sat":sum(r["certificate"]["verdict"]=="SAT" for r in harder),
            "stress_unsat":sum(r["certificate"]["verdict"]=="UNSAT" for r in harder),
            "units_checked":sum(r["verification"]["units"] for r in proofs),
            "splits_checked":sum(r["verification"]["splits"] for r in proofs),
            "conflicts_checked":sum(r["verification"]["conflicts"] for r in proofs),
            "negative_controls":negative_controls(),
            "scope":"finite explicit rule replay, not a verified Python implementation"}
