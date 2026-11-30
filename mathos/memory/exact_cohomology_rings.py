"""Replayable finite simplicial cohomology rings over F2.

Alexander-Whitney cup products on ordered simplices. Computational
certificates only; no Lean theorem admission.
"""
import hashlib
import json
import sqlite3
from . import exact_simplicial_homology as h
from . import exact_induced_homology as induced


def _degree(faces,d):
    return tuple(f for f in faces if len(f)==d+1) if d>=0 else ()


def _delta(faces,d):
    return h._transpose(h.boundary_columns(faces,d+1),len(_degree(faces,d))) if d>=0 else ()


def _num_degrees(faces):
    return max((len(f) for f in faces),default=0)


def _basis(faces,d,cert):
    delta = _delta(faces,d)
    rank = h.verify_reduction(delta,cert)
    incoming = _delta(faces,d-1)
    if any(h._xor(delta,b) for b in incoming):
        raise ValueError("coboundary square is nonzero")
    inc_cert = h.reduction(incoming)
    inc_rank = h.verify_reduction(incoming,inc_cert)
    image = [v for v in inc_cert["reduced"] if v]
    cycles = [m for r,m in zip(cert["reduced"],cert["change"]) if not r]
    ext = h.reduction(image+cycles)
    ext_rank = h.verify_reduction(image+cycles,ext)
    reps = [v for i,v in enumerate(cycles,len(image)) if ext["reduced"][i]]
    if ext_rank!=len(delta)-rank or len(reps)!=len(delta)-rank-inc_rank:
        raise ValueError("invalid cohomology basis")
    return reps


def cup(faces,p,a,q,b):
    """Cochain cup product, with bit masks in canonical simplex order."""
    faces = h._validate(faces)
    if any(type(d) is not int or d<0 for d in (p,q)):
        raise ValueError("invalid degree")
    left,right = _degree(faces,p),_degree(faces,q)
    h._xor([0]*len(left),a)
    h._xor([0]*len(right),b)
    lidx,ridx = {f:i for i,f in enumerate(left)},{f:i for i,f in enumerate(right)}
    return sum(1<<i for i,f in enumerate(_degree(faces,p+q))
               if (a>>lidx[f[:p+1]]&1) and (b>>ridx[f[p:]]&1))


def _coordinates(faces,d,basis,cochain):
    incoming = _delta(faces,d-1)
    mask = induced._solve(tuple(incoming)+tuple(basis),cochain)
    return {"coordinates":mask>>len(incoming),
            "coboundary":mask&((1<<len(incoming))-1)}


def _check_coordinates(faces,d,basis,cochain,record):
    if type(record) is not dict or set(record)!={"coordinates","coboundary"}:
        raise ValueError("malformed quotient witness")
    if cochain!=h._xor(basis,record["coordinates"])^h._xor(_delta(faces,d-1),record["coboundary"]):
        raise ValueError("incorrect quotient witness")
    return record["coordinates"]


def _representatives(faces,packet):
    n = _num_degrees(faces)
    certs = packet["coboundaries"]
    if type(certs) is not list or len(certs)!=n:
        raise ValueError("invalid coboundary coverage")
    reps = [_basis(faces,d,cert) for d,cert in enumerate(certs)]
    if h._json(reps)!=h._json(packet["basis"]):
        raise ValueError("basis mismatch")
    if [len(b) for b in reps]!=h.homology(faces)["invariants"]["betti"]:
        raise ValueError("cohomology dimension mismatch")
    return reps


def ring(faces):
    faces = h._validate(faces)
    n = _num_degrees(faces)
    certs = [h.reduction(_delta(faces,d)) for d in range(n)]
    reps = [_basis(faces,d,c) for d,c in enumerate(certs)]
    table = [[[[_coordinates(faces,p+q,reps[p+q],cup(faces,p,a,q,b))
                for b in reps[q]] for a in reps[p]]
              for q in range(n-p)] for p in range(n)]
    unit = _coordinates(faces,0,reps[0] if n else [],(1<<len(_degree(faces,0)))-1)
    packet = {"faces":h._json(faces),"coboundaries":certs,"basis":reps,
              "products":table,"unit":unit}
    verify_ring(faces,packet)
    return packet


def _multiply(packet,p,a,q,b):
    basis = packet["basis"]
    h._xor([0]*(len(basis[p]) if p<len(basis) else 0),a)
    h._xor([0]*(len(basis[q]) if q<len(basis) else 0),b)
    if p+q>=len(basis):
        return 0
    result = 0
    for i in range(len(basis[p])):
        if a>>i&1:
            for j in range(len(basis[q])):
                if b>>j&1:
                    result ^= packet["products"][p][q][i][j]["coordinates"]
    return result


def _check_laws(packet):
    basis = packet["basis"]
    n = len(basis)
    unit = packet["unit"]["coordinates"]
    elements = [(d,1<<i) for d,b in enumerate(basis) for i in range(len(b))]
    for p,a in elements:
        if _multiply(packet,0,unit,p,a)!=a or _multiply(packet,p,a,0,unit)!=a:
            raise ValueError("unit law failed")
        for q,b in elements:
            ab = _multiply(packet,p,a,q,b)
            if ab!=_multiply(packet,q,b,p,a):
                raise ValueError("graded commutativity failed")
            for r,c in elements:
                if _multiply(packet,p+q,ab,r,c)!=_multiply(packet,p,a,q+r,_multiply(packet,q,b,r,c)):
                    raise ValueError("associativity failed")


def _check_leibniz(faces):
    # Bilinearity reduces the cochain Leibniz identity to basis pairs.
    n = _num_degrees(faces)
    for p in range(n):
        for q in range(n-p):
            for i,da in enumerate(_delta(faces,p)):
                for j,db in enumerate(_delta(faces,q)):
                    lhs = h._xor(_delta(faces,p+q),cup(faces,p,1<<i,q,1<<j))
                    rhs = cup(faces,p+1,da,q,1<<j)^cup(faces,p,1<<i,q+1,db)
                    if lhs!=rhs:
                        raise ValueError("cochain Leibniz identity failed")


def verify_ring(faces,packet):
    faces = h._validate(faces)
    if type(packet) is not dict or set(packet)!={"faces","coboundaries","basis","products","unit"}:
        raise ValueError("malformed ring packet")
    if packet["faces"]!=h._json(faces):
        raise ValueError("ring binding mismatch")
    reps = _representatives(faces,packet)
    n = len(reps)
    table = packet["products"]
    if type(table) is not list or len(table)!=n:
        raise ValueError("wrong product degree coverage")
    _check_leibniz(faces)
    for p,row in enumerate(table):
        if type(row) is not list or len(row)!=n-p:
            raise ValueError("wrong product degree row")
        for q,block in enumerate(row):
            if type(block) is not list or len(block)!=len(reps[p]):
                raise ValueError("wrong left basis coverage")
            for i,entries in enumerate(block):
                if type(entries) is not list or len(entries)!=len(reps[q]):
                    raise ValueError("wrong right basis coverage")
                for j,record in enumerate(entries):
                    value = cup(faces,p,reps[p][i],q,reps[q][j])
                    _check_coordinates(faces,p+q,reps[p+q],value,record)
    _check_coordinates(faces,0,reps[0] if n else [],(1<<len(_degree(faces,0)))-1,packet["unit"])
    _check_laws(packet)
    return packet


def _pullback_data(source,target,vertices):
    h.verify_simplicial_map(source,target,vertices)
    if any(any(vertices[a]>vertices[b] for a,b in zip(f,f[1:])) for f in source):
        raise ValueError("map must preserve vertex order on each simplex")


def pullback(source,target,vertices):
    source,target = h._validate(source),h._validate(target)
    _pullback_data(source,target,vertices)
    sp,tp = ring(source),ring(target)
    n = max(len(sp["basis"]),len(tp["basis"]))
    degrees = []
    for d in range(n):
        sb = sp["basis"][d] if d<len(sp["basis"]) else []
        tb = tp["basis"][d] if d<len(tp["basis"]) else []
        columns = induced._chain_columns(source,target,vertices,d)
        dual = h._transpose(columns,len(_degree(target,d)))
        degrees.append([_coordinates(source,d,sb,h._xor(dual,b)) for b in tb])
    packet = {"binding":induced._binding(source,target,vertices),
              "source":sp,"target":tp,"degrees":degrees}
    verify_pullback(source,target,vertices,packet)
    return packet


def _apply(packet,d,value):
    degrees = packet["degrees"]
    return h._xor([r["coordinates"] for r in degrees[d]] if d<len(degrees) else [],value)


def verify_pullback(source,target,vertices,packet):
    source,target = h._validate(source),h._validate(target)
    _pullback_data(source,target,vertices)
    if type(packet) is not dict or set(packet)!={"binding","source","target","degrees"} or packet["binding"]!=induced._binding(source,target,vertices):
        raise ValueError("pullback binding mismatch")
    sp,tp = packet["source"],packet["target"]
    verify_ring(source,sp)
    verify_ring(target,tp)
    n = max(len(sp["basis"]),len(tp["basis"]))
    if type(packet["degrees"]) is not list or len(packet["degrees"])!=n:
        raise ValueError("wrong pullback coverage")
    for d,records in enumerate(packet["degrees"]):
        sb = sp["basis"][d] if d<len(sp["basis"]) else []
        tb = tp["basis"][d] if d<len(tp["basis"]) else []
        dual = h._transpose(induced._chain_columns(source,target,vertices,d),len(_degree(target,d)))
        if type(records) is not list or len(records)!=len(tb):
            raise ValueError("wrong pullback basis coverage")
        for b,record in zip(tb,records):
            _check_coordinates(source,d,sb,h._xor(dual,b),record)
    if _apply(packet,0,tp["unit"]["coordinates"])!=sp["unit"]["coordinates"]:
        raise ValueError("pullback does not preserve unit")
    for p,bp in enumerate(tp["basis"]):
        for q,bq in enumerate(tp["basis"]):
            for i in range(len(bp)):
                for j in range(len(bq)):
                    a,b = 1<<i,1<<j
                    if _apply(packet,p+q,_multiply(tp,p,a,q,b))!=_multiply(sp,p,_apply(packet,p,a),q,_apply(packet,q,b)):
                        raise ValueError("pullback does not preserve products")
    return packet


def persistent_ring_map(entries,start,end):
    if type(start) is not int or type(end) is not int or start>end:
        raise ValueError("invalid filtration endpoints")
    entries = h.filtered_complex(entries)
    source = h._validate(h._ordered(f for f,t in entries if t<=start))
    target = h._validate(h._ordered(f for f,t in entries if t<=end))
    packet = pullback(source,target,{f[0]:f[0] for f in _degree(source,0)})
    for d,records in enumerate(packet["degrees"]):
        columns = [r["coordinates"] for r in records]
        rank = h.verify_reduction(columns,h.reduction(columns))
        if rank!=induced.persistence_rank(entries,start,end,d):
            raise ValueError("dual persistent rank mismatch")
    return packet


class RingLab:
    """Restartable content-bound queue for finite complex ring candidates."""
    def __init__(self,path):
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS ring_task(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,
            faces TEXT NOT NULL,packet TEXT)""")

    def close(self):
        self.db.close()

    def submit(self,facets):
        raw = h._json(h.complex_from_facets(facets))
        rid = hashlib.sha256(raw.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO ring_task(id,faces) VALUES(?,?)",(rid,raw))
        return rid

    def step(self):
        row = self.db.execute("SELECT id,faces FROM ring_task WHERE packet IS NULL ORDER BY seq LIMIT 1").fetchone()
        if row is None:
            return None
        rid,raw = row
        if hashlib.sha256(raw.encode()).hexdigest()!=rid:
            raise ValueError("task binding mismatch")
        packet = ring(json.loads(raw))
        with self.db:
            self.db.execute("UPDATE ring_task SET packet=? WHERE id=?",(h._json(packet),rid))
        return rid

    def result(self,rid):
        row = self.db.execute("SELECT faces,packet FROM ring_task WHERE id=?",(rid,)).fetchone()
        if row is None or row[1] is None:
            return None
        if hashlib.sha256(row[0].encode()).hexdigest()!=rid:
            raise ValueError("task binding mismatch")
        return verify_ring(json.loads(row[0]),json.loads(row[1]))
