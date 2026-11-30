"""Exact integral homology of finite free chain complexes.

Smith certificates consist exclusively of elementary unimodular operations.
The incoming differential is transported into the integral kernel basis.
This is exact Python replay, not a Lean kernel proof.
"""
from fractions import Fraction
import hashlib
import json
import sqlite3
from mathos.memory import exact_simplicial_homology as simplicial


def _size(n):
    if type(n) is not int or n<0:
        raise ValueError("nonnegative matrix dimension required")
    return n


def _matrix(rows,m,n):
    _size(m)
    _size(n)
    if type(rows) not in (list,tuple) or len(rows)!=m:
        raise ValueError("matrix row count mismatch")
    if any(type(row) not in (list,tuple) or len(row)!=n or
           any(type(x) is not int for x in row) for row in rows):
        raise ValueError("integer matrix shape or entry mismatch")
    return [list(row) for row in rows]


def _apply(a,m,n,op,companion=None):
    """Replay row/column operations, carrying V inverse on incoming columns."""
    if type(op) not in (list,tuple) or len(op) not in (3,4,5):
        raise ValueError("invalid elementary operation")
    axis,kind,i = op[:3]
    if axis not in ("r","c") or kind not in ("swap","neg","add"):
        raise ValueError("unknown elementary operation")
    bound = m if axis=="r" else n
    if type(i) is not int or not 0<=i<bound:
        raise ValueError("invalid operation index")
    if kind=="neg":
        if len(op)!=3:
            raise ValueError("wrong negation arity")
        if axis=="r":
            a[i] = [-x for x in a[i]]
        else:
            for row in a:
                row[i] = -row[i]
            if companion is not None:
                companion[i] = [-x for x in companion[i]]
        return
    if len(op)!=(4 if kind=="swap" else 5):
        raise ValueError("wrong elementary operation arity")
    j = op[3]
    if type(j) is not int or not 0<=j<bound or i==j:
        raise ValueError("invalid distinct operation indices")
    if kind=="swap":
        if axis=="r":
            a[i],a[j] = a[j],a[i]
        else:
            for row in a:
                row[i],row[j] = row[j],row[i]
            if companion is not None:
                companion[i],companion[j] = companion[j],companion[i]
        return
    q = op[4]
    if type(q) is not int or q==0:
        raise ValueError("nonzero integer row/column multiplier required")
    # target i += q * source j.
    if axis=="r":
        a[i] = [x+q*y for x,y in zip(a[i],a[j])]
    else:
        for row in a:
            row[i] += q*row[j]
        if companion is not None:
            # Right multiplication by E changes the domain basis;
            # E inverse acts on the incoming map's rows.
            companion[j] = [x-q*y for x,y in zip(companion[j],companion[i])]


def smith(rows,m,n):
    """Euclidean Smith reduction, retaining every elementary operation."""
    a = _matrix(rows,m,n)
    ops = []
    def do(*op):
        op = list(op)
        _apply(a,m,n,op)
        ops.append(op)
    k = 0
    while k<min(m,n):
        nonzero = [(abs(a[i][j]),i,j) for i in range(k,m)
                   for j in range(k,n) if a[i][j]]
        if not nonzero:
            break
        _,i,j = min(nonzero)
        if i!=k:
            do("r","swap",k,i)
        if j!=k:
            do("c","swap",k,j)
        while True:
            # Euclidean reduction of the pivot column and row. A nonzero
            # remainder exchanged into the pivot strictly decreases its norm.
            restart = False
            for i in range(k+1,m):
                if a[i][k]:
                    q = a[i][k]//a[k][k]
                    if q:
                        do("r","add",i,k,-q)
                    if a[i][k]:
                        do("r","swap",i,k)
                        restart = True
                        break
            if restart:
                continue
            for j in range(k+1,n):
                if a[k][j]:
                    q = a[k][j]//a[k][k]
                    if q:
                        do("c","add",j,k,-q)
                    if a[k][j]:
                        do("c","swap",j,k)
                        restart = True
                        break
            if restart:
                continue
            offender = next(((i,j) for i in range(k+1,m)
                             for j in range(k+1,n) if a[i][j]%a[k][k]),None)
            if offender is None:
                break
            # The isolated pivot must divide the entire remaining block.
            # Adding the offending row creates a nondivisible entry in
            # the pivot row, so the next Euclidean step decreases the pivot.
            do("r","add",k,offender[0],1)
        if a[k][k]<0:
            do("r","neg",k)
        k += 1
    return {"operations":ops,"diagonal":[a[i][i] for i in range(min(m,n))]}


def verify_smith(rows,m,n,packet,incoming=None,incoming_cols=0):
    """Verify diagonal, divisibility and all unimodular transformations."""
    a = _matrix(rows,m,n)
    b = None if incoming is None else _matrix(incoming,n,incoming_cols)
    if type(packet) is not dict or set(packet)!={"operations","diagonal"}:
        raise ValueError("invalid Smith certificate")
    if type(packet["operations"]) is not list or type(packet["diagonal"]) is not list:
        raise ValueError("invalid Smith certificate fields")
    for op in packet["operations"]:
        _apply(a,m,n,op,b)
    diagonal = [a[i][i] for i in range(min(m,n))]
    if any(a[i][j] for i in range(m) for j in range(n) if i!=j):
        raise ValueError("non-diagonal Smith result")
    if (any(type(x) is not int for x in packet["diagonal"])
            or diagonal!=packet["diagonal"]):
        raise ValueError("Smith diagonal mismatch")
    previous = 1
    zero_seen = False
    for x in diagonal:
        if x==0:
            zero_seen = True
        elif x<0 or zero_seen or x%previous:
            raise ValueError("invalid Smith divisibility chain")
        else:
            previous = x
    return diagonal,b


def rational_rank(rows,m,n):
    """Independent exact Fraction elimination, without Smith operations."""
    a = [[Fraction(x) for x in row] for row in _matrix(rows,m,n)]
    r = 0
    for j in range(n):
        pivot = next((i for i in range(r,m) if a[i][j]),None)
        if pivot is None:
            continue
        a[r],a[pivot] = a[pivot],a[r]
        v = a[r][j]
        a[r] = [x/v for x in a[r]]
        for i in range(r+1,m):
            q = a[i][j]
            if q:
                a[i] = [x-q*y for x,y in zip(a[i],a[r])]
        r += 1
    return r


def validate_chain(dimensions,boundaries):
    """Degree d matrix is C_d -> C_(d-1), with C_(-1)=0."""
    if type(dimensions) not in (list,tuple) or type(boundaries) not in (list,tuple):
        raise ValueError("chain lists required")
    dims = [_size(n) for n in dimensions]
    if len(boundaries)!=len(dims):
        raise ValueError("one differential per degree required")
    matrices = [_matrix(b,dims[d-1] if d else 0,dims[d])
                for d,b in enumerate(boundaries)]
    for d in range(1,len(dims)):
        a,b = matrices[d-1],matrices[d]
        if any(sum(x*y for x,y in zip(row,col))
               for row in a for col in zip(*b)):
            raise ValueError("consecutive differentials do not compose to zero")
    return dims,matrices


def _degree(dims,matrices,d,packet=None):
    n = dims[d]
    m = dims[d-1] if d else 0
    p = dims[d+1] if d+1<len(dims) else 0
    a = matrices[d]
    b = matrices[d+1] if d+1<len(dims) else [[] for _ in range(n)]
    first = smith(a,m,n) if packet is None else packet["outgoing"]
    diagonal,transported = verify_smith(a,m,n,first,b,p)
    rank = sum(x!=0 for x in diagonal)
    if any(x for row in transported[:rank] for x in row):
        raise ValueError("incoming image is outside integral kernel")
    kernel_image = transported[rank:]
    second = smith(kernel_image,n-rank,p) if packet is None else packet["kernel_image"]
    invariants,_ = verify_smith(kernel_image,n-rank,p,second)
    incoming_rank = sum(x!=0 for x in invariants)
    free = n-rank-incoming_rank
    if rational_rank(a,m,n)!=rank or rational_rank(b,n,p)!=incoming_rank:
        raise ValueError("rational rank cross-check failed")
    return {"outgoing":first,"kernel_image":second},{"free_rank":free,
        "torsion":[x for x in invariants if x>1],"outgoing_rank":rank,
        "incoming_rank":incoming_rank,"kernel_rank":n-rank}


def _summary(dims,groups):
    euler = sum((-1)**d*n for d,n in enumerate(dims))
    if euler!=sum((-1)**d*g["free_rank"] for d,g in enumerate(groups)):
        raise ValueError("Euler characteristic mismatch")
    return {"groups":groups,"rational_betti":[g["free_rank"] for g in groups],
            "euler":euler}


def integral_homology(dimensions,boundaries):
    dims,matrices = validate_chain(dimensions,boundaries)
    degrees,groups = [],[]
    for d in range(len(dims)):
        cert,group = _degree(dims,matrices,d)
        degrees.append(cert)
        groups.append(group)
    return {"degrees":degrees,"invariants":_summary(dims,groups)}


def verify_integral_homology(dimensions,boundaries,packet):
    dims,matrices = validate_chain(dimensions,boundaries)
    if (type(packet) is not dict or set(packet)!={"degrees","invariants"}
            or type(packet["degrees"]) is not list or len(packet["degrees"])!=len(dims)):
        raise ValueError("invalid integral homology packet")
    groups = []
    for d,cert in enumerate(packet["degrees"]):
        if type(cert) is not dict or set(cert)!={"outgoing","kernel_image"}:
            raise ValueError("invalid degree certificate")
        _,group = _degree(dims,matrices,d,cert)
        groups.append(group)
    result = _summary(dims,groups)
    if simplicial._json(result)!=simplicial._json(packet["invariants"]):
        raise ValueError("integral invariant mismatch")
    return result


def simplicial_chain(faces):
    faces = simplicial._validate(faces)
    simplicial.verify_square_zero(faces)
    bases = [tuple(f for f in faces if len(f)==d+1)
             for d in range(max((len(f) for f in faces),default=0))]
    dims = [len(b) for b in bases]
    matrices = []
    for d,basis in enumerate(bases):
        rows = {f:i for i,f in enumerate(bases[d-1])} if d else {}
        matrix = [[0]*len(basis) for _ in rows]
        for j,f in enumerate(basis):
            for q,sign in simplicial.signed_boundary(f).items():
                matrix[rows[q]][j] = sign
        matrices.append(matrix)
    return dims,matrices


def _prime(p):
    if type(p) is not int or p<2:
        raise ValueError("prime coefficient required")
    d = 2
    while d*d<=p:
        if p%d==0:
            raise ValueError("prime coefficient required")
        d += 1
    return p


def field_rank(rows,m,n,p):
    p = _prime(p)
    a = [[x%p for x in row] for row in _matrix(rows,m,n)]
    r = 0
    for j in range(n):
        pivot = next((i for i in range(r,m) if a[i][j]),None)
        if pivot is None:
            continue
        a[r],a[pivot] = a[pivot],a[r]
        inv = pow(a[r][j],-1,p)
        a[r] = [x*inv%p for x in a[r]]
        for i in range(r+1,m):
            q = a[i][j]
            if q:
                a[i] = [(x-q*y)%p for x,y in zip(a[i],a[r])]
        r += 1
    return r


def coefficient_check(dimensions,boundaries,packet,p):
    """Compare universal coefficient prediction with direct F_p elimination."""
    p = _prime(p)
    dims,matrices = validate_chain(dimensions,boundaries)
    groups = verify_integral_homology(dims,matrices,packet)["groups"]
    ranks = [field_rank(b,dims[d-1] if d else 0,dims[d],p)
             for d,b in enumerate(matrices)]
    actual = [n-ranks[d]-(ranks[d+1] if d+1<len(dims) else 0)
              for d,n in enumerate(dims)]
    predicted = [g["free_rank"]+sum(x%p==0 for x in g["torsion"])
                 +(sum(x%p==0 for x in groups[d-1]["torsion"]) if d else 0)
                 for d,g in enumerate(groups)]
    if actual!=predicted:
        raise ValueError("universal coefficient cross-check failed")
    return {"prime":p,"betti":actual}


def analyze_simplicial(faces):
    dims,boundaries = simplicial_chain(faces)
    packet = integral_homology(dims,boundaries)
    binary = coefficient_check(dims,boundaries,packet,2)
    if binary["betti"]!=simplicial.homology(faces)["invariants"]["betti"]:
        raise ValueError("binary simplicial cross-check failed")
    return packet


def verify_simplicial(faces,packet):
    dims,boundaries = simplicial_chain(faces)
    result = verify_integral_homology(dims,boundaries,packet)
    if coefficient_check(dims,boundaries,packet,2)["betti"]!=simplicial.homology(faces)["invariants"]["betti"]:
        raise ValueError("binary simplicial cross-check failed")
    return result


class IntegralLab:
    """Durable exact chain candidates and replayed integral invariants."""
    def __init__(self,path):
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS integral_task(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,
            data TEXT NOT NULL,packet TEXT);
        CREATE TABLE IF NOT EXISTS integral_cursor(
            id INTEGER PRIMARY KEY CHECK(id=1),factor INTEGER NOT NULL);
        INSERT OR IGNORE INTO integral_cursor VALUES(1,2);
        """)

    def close(self):
        self.db.close()

    @staticmethod
    def _id(raw):
        return hashlib.sha256(("integral-chain-v1:"+raw).encode()).hexdigest()

    def _insert(self,dims,matrices):
        raw = simplicial._json({"dimensions":dims,"boundaries":matrices})
        rid = self._id(raw)
        self.db.execute("INSERT OR IGNORE INTO integral_task(id,data) VALUES(?,?)",(rid,raw))
        return rid

    def submit(self,dimensions,boundaries):
        dims,matrices = validate_chain(dimensions,boundaries)
        with self.db:
            return self._insert(dims,matrices)

    def submit_facets(self,facets):
        return self.submit(*simplicial_chain(simplicial.complex_from_facets(facets)))

    def expand(self):
        """Enumerate a reviewed torsion family in positive homological degree.

        C_2 -> C_1 is multiplication by m, C_0=0.
        """
        with self.db:
            m = self.db.execute("SELECT factor FROM integral_cursor WHERE id=1").fetchone()[0]
            rid = self._insert([0,1,1],[[],[],[[m]]])
            self.db.execute("UPDATE integral_cursor SET factor=? WHERE id=1",(m+1,))
        return rid

    def _decode(self,rid,raw):
        if self._id(raw)!=rid:
            raise ValueError("integral candidate identity mismatch")
        item = json.loads(raw)
        if type(item) is not dict or set(item)!={"dimensions","boundaries"}:
            raise ValueError("invalid integral candidate")
        return validate_chain(item["dimensions"],item["boundaries"])

    def step(self):
        row = self.db.execute("SELECT id,data FROM integral_task WHERE packet IS NULL ORDER BY seq LIMIT 1").fetchone()
        if row is None:
            return {"status":"idle"}
        rid,raw = row
        dims,matrices = self._decode(rid,raw)
        packet = integral_homology(dims,matrices)
        verify_integral_homology(dims,matrices,packet)
        with self.db:
            self.db.execute("UPDATE integral_task SET packet=? WHERE id=?",(simplicial._json(packet),rid))
        return {"status":"replayed","id":rid}

    def result(self,rid):
        row = self.db.execute("SELECT data,packet FROM integral_task WHERE id=?",(rid,)).fetchone()
        if row is None:
            return None
        dims,matrices = self._decode(rid,row[0])
        if row[1] is None:
            return None
        return verify_integral_homology(dims,matrices,json.loads(row[1]))
