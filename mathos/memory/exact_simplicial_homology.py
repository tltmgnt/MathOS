"""Exact finite simplicial homology and persistence over F2.

Signed integral boundary cancellation is checked independently of binary
rank calculations. Certificates are data-only; this is not a Lean proof.
"""
from collections import defaultdict
from itertools import combinations
import hashlib
import json
import sqlite3


def _json(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"))


def _face(vertices):
    face = tuple(vertices)
    if not face or any(type(v) is not int or v<0 for v in face):
        raise ValueError("nonempty simplex of nonnegative integer vertices required")
    if len(set(face))!=len(face):
        raise ValueError("duplicate vertex")
    return tuple(sorted(face))


def _ordered(faces):
    return sorted(faces,key=lambda f:(len(f),f))


def complex_from_facets(facets):
    """Canonical downward closure; the empty complex is permitted."""
    faces = set()
    for vertices in facets:
        facet = _face(vertices)
        for size in range(1,len(facet)+1):
            faces.update(combinations(facet,size))
    return tuple(_ordered(faces))


def _validate(faces):
    faces = tuple(tuple(f) for f in faces)
    if faces!=tuple(_ordered(set(faces))) or any(_face(f)!=f for f in faces):
        raise ValueError("noncanonical complex")
    present = set(faces)
    for face in faces:
        if len(face)>1 and any(face[:i]+face[i+1:] not in present for i in range(len(face))):
            raise ValueError("missing codimension-one face")
    return faces


def signed_boundary(face):
    return {} if len(face)==1 else {face[:i]+face[i+1:]: (-1)**i
                                    for i in range(len(face))}


def verify_square_zero(faces):
    faces = _validate(faces)
    for face in faces:
        terms = defaultdict(int)
        for lower,a in signed_boundary(face).items():
            for bottom,b in signed_boundary(lower).items():
                terms[bottom] += a*b
        if any(terms.values()):
            raise ValueError("integral boundary square is nonzero")
    return True


def boundary_columns(faces,degree):
    faces = _validate(faces)
    if type(degree) is not int or degree<0:
        raise ValueError("invalid degree")
    rows = {f:i for i,f in enumerate(f for f in faces if len(f)==degree)}
    return tuple(sum(1<<rows[q] for q in signed_boundary(f))
                 for f in faces if len(f)==degree+1)


def _xor(columns,mask):
    if type(mask) is not int or mask<0 or mask.bit_length()>len(columns):
        raise ValueError("invalid combination mask")
    result = 0
    while mask:
        bit = mask & -mask
        result ^= columns[bit.bit_length()-1]
        mask ^= bit
    return result


def reduction(columns):
    """Column reduction with original-column combination witnesses."""
    columns = tuple(columns)
    pivots = {}
    reduced,change,steps = [],[],[]
    for j,col in enumerate(columns):
        if type(col) is not int or col<0:
            raise ValueError("invalid binary column")
        mask = 1<<j
        used = []
        while col and col.bit_length()-1 in pivots:
            i = pivots[col.bit_length()-1]
            col ^= reduced[i]
            mask ^= change[i]
            used.append(i)
        if col:
            pivots[col.bit_length()-1] = j
        reduced.append(col)
        change.append(mask)
        steps.append(used)
    return {"reduced":reduced,"change":change,"steps":steps}


def verify_reduction(columns,cert):
    """Replay elementary operations, verify distinct pivots and combinations.

    The unit upper-triangular change of basis is invertible. Nonzero reduced
    columns with distinct leading rows are independent; zero columns give
    independent kernel representatives in the original domain.
    """
    columns = tuple(columns)
    if type(cert) is not dict or set(cert)!={"reduced","change","steps"}:
        raise ValueError("malformed reduction certificate")
    if any(type(cert[k]) is not list or len(cert[k])!=len(columns) for k in cert):
        raise ValueError("wrong certificate length")
    pivots = {}
    for j,col in enumerate(columns):
        if type(col) is not int or col<0:
            raise ValueError("invalid binary column")
        mask = 1<<j
        if type(cert["steps"][j]) is not list:
            raise ValueError("invalid reduction transcript")
        for i in cert["steps"][j]:
            if type(i) is not int or not 0<=i<j or not col or pivots.get(col.bit_length()-1)!=i:
                raise ValueError("invalid pivot step")
            col ^= cert["reduced"][i]
            mask ^= cert["change"][i]
        if col:
            pivot = col.bit_length()-1
            if pivot in pivots:
                raise ValueError("unresolved pivot collision")
            pivots[pivot] = j
        if (type(cert["reduced"][j]) is not int or type(cert["change"][j]) is not int
                or cert["reduced"][j]!=col or cert["change"][j]!=mask
                or _xor(columns,mask)!=col):
            raise ValueError("invalid column witness")
    return len(pivots)


def _transpose(columns,nrows):
    return tuple(sum(1<<j for j,c in enumerate(columns) if c>>i&1)
                 for i in range(nrows))


def _homology_data(faces,certs):
    dimensions = [sum(len(f)==d+1 for f in faces)
                  for d in range(max((len(f) for f in faces),default=0))]
    if len(certs)!=len(dimensions):
        raise ValueError("wrong number of boundary certificates")
    ranks,cols = [],[]
    for d,n in enumerate(dimensions):
        matrix = boundary_columns(faces,d)
        cols.append(matrix)
        ranks.append(verify_reduction(matrix,certs[d]))
    betti,cohomology,reps = [],[],[]
    for d,n in enumerate(dimensions):
        next_rank = ranks[d+1] if d+1<len(ranks) else 0
        incoming = cols[d+1] if d+1<len(cols) else ()
        kernel = [m for r,m in zip(certs[d]["reduced"],certs[d]["change"]) if not r]
        # Extend the image basis by kernel representatives; independent
        # reduction of the combined columns detects new quotient directions.
        image = [r for r in certs[d+1]["reduced"] if r] if incoming else []
        if any(_xor(cols[d],b) for b in image):
            raise ValueError("boundary is not a cycle")
        extension = reduction(image+kernel)
        rank = verify_reduction(image+kernel,extension)
        chosen = [v for i,v in enumerate(kernel,len(image)) if extension["reduced"][i]]
        expected = n-ranks[d]-next_rank
        if expected<0 or len(chosen)!=expected or rank!=n-ranks[d]:
            raise ValueError("homology dimension mismatch")
        # Dual coboundary ranks are independently reduced from transposes.
        prev_count = dimensions[d-1] if d else 0
        dual_in = _transpose(cols[d],prev_count)
        dual_out = _transpose(incoming,n)
        cr = n-verify_reduction(dual_in,reduction(dual_in))-verify_reduction(dual_out,reduction(dual_out))
        if cr!=expected:
            raise ValueError("homology/cohomology dimension mismatch")
        betti.append(expected)
        cohomology.append(cr)
        reps.append(chosen)
    euler = sum((-1)**d*n for d,n in enumerate(dimensions))
    if euler!=sum((-1)**d*b for d,b in enumerate(betti)):
        raise ValueError("Euler characteristic mismatch")
    return {"dimensions":dimensions,"boundary_ranks":ranks,"betti":betti,
            "cohomology_dimensions":cohomology,"cycle_representatives":reps,"euler":euler}


def homology(faces):
    faces = _validate(faces)
    verify_square_zero(faces)
    certs = [reduction(boundary_columns(faces,d)) for d in range(max((len(f) for f in faces),default=0))]
    return {"boundaries":certs,"invariants":_homology_data(faces,certs)}


def verify_homology(faces,packet):
    faces = _validate(faces)
    verify_square_zero(faces)
    if type(packet) is not dict or set(packet)!={"boundaries","invariants"}:
        raise ValueError("invalid homology packet")
    expected = _homology_data(faces,packet["boundaries"])
    if _json(expected)!=_json(packet["invariants"]):
        raise ValueError("invariant mismatch")
    return expected


def filtered_complex(entries):
    """Validate a complete face filtration with integer birth levels."""
    births = {}
    for vertices,birth in entries:
        f = _face(vertices)
        if type(birth) is not int or f in births:
            raise ValueError("invalid or duplicate filtration entry")
        births[f] = birth
    _validate(_ordered(births))
    for f,t in births.items():
        if any(births[q]>t for q in signed_boundary(f)):
            raise ValueError("face born after coface")
    return tuple(sorted(births.items(),key=lambda item:(item[1],len(item[0]),item[0])))


def _filtered_columns(entries):
    order = {f:i for i,(f,t) in enumerate(entries)}
    return tuple(sum(1<<order[q] for q in signed_boundary(f)) for f,t in entries)


def _intervals(entries,cert):
    cols = _filtered_columns(entries)
    verify_reduction(cols,cert)
    deaths = {r.bit_length()-1:j for j,r in enumerate(cert["reduced"]) if r}
    result = []
    for i,(f,birth) in enumerate(entries):
        if cert["reduced"][i]:
            continue
        j = deaths.get(i)
        if j is not None and (j<=i or len(entries[j][0])!=len(f)+1):
            raise ValueError("invalid persistence pair")
        result.append({"dimension":len(f)-1,"birth":birth,
                       "death":None if j is None else entries[j][1],
                       "birth_simplex":list(f),
                       "death_simplex":None if j is None else list(entries[j][0])})
    if any(cert["reduced"][i] for i in deaths):
        raise ValueError("death paired to noncycle")
    return result


def persistence(entries):
    entries = filtered_complex(entries)
    cert = reduction(_filtered_columns(entries))
    return {"reduction":cert,"intervals":_intervals(entries,cert)}


def verify_persistence(entries,packet):
    entries = filtered_complex(entries)
    if type(packet) is not dict or set(packet)!={"reduction","intervals"}:
        raise ValueError("invalid persistence packet")
    expected = _intervals(entries,packet["reduction"])
    if _json(expected)!=_json(packet["intervals"]):
        raise ValueError("persistence interval mismatch")
    return expected


def verify_simplicial_map(source,target,vertices):
    """Check a simplicial vertex map and its F2 chain-map equations.

    Degenerate image simplices map to zero. This checks compatibility,
    not invertibility or homology equivalence.
    """
    source,target = _validate(source),_validate(target)
    targets = set(target)
    domain = {f[0] for f in source if len(f)==1}
    if type(vertices) is not dict or set(vertices)!=domain or any(
            type(k) is not int or type(v) is not int for k,v in vertices.items()):
        raise ValueError("vertex map domain mismatch")
    def image(f):
        values = tuple(sorted({vertices[v] for v in f}))
        if values not in targets:
            raise ValueError("image is not a simplex")
        return values if len(values)==len(f) else None
    for f in source:
        q = image(f)
        lhs = set(signed_boundary(q)) if q is not None else set()
        rhs = set()
        for lower in signed_boundary(f):
            r = image(lower)
            if r is not None:
                rhs.symmetric_difference_update([r])
        if lhs!=rhs:
            raise ValueError("chain map equation failed")
    return True


class TopologyLab:
    """Durable candidate queue and exact replay, one coordinator."""
    def __init__(self,path):
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS topology_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,
          kind TEXT NOT NULL,data TEXT NOT NULL,packet TEXT);
        CREATE TABLE IF NOT EXISTS topology_cursor(
          id INTEGER PRIMARY KEY CHECK(id=1),size INTEGER NOT NULL,family INTEGER NOT NULL);
        INSERT OR IGNORE INTO topology_cursor VALUES(1,1,0);
        """)

    def close(self):
        self.db.close()

    def _submit(self,kind,data):
        raw = _json(data)
        rid = hashlib.sha256((kind+"\\n"+raw).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO topology_task(id,kind,data) VALUES(?,?,?)",(rid,kind,raw))
        return rid

    def submit(self,facets):
        return self._submit("homology",complex_from_facets(facets))

    def submit_filtration(self,entries):
        return self._submit("persistence",filtered_complex(entries))

    def expand(self):
        """Enumerate full simplices and their boundaries by vertex count."""
        with self.db:
            n,family = self.db.execute("SELECT size,family FROM topology_cursor WHERE id=1").fetchone()
            vertices = tuple(range(n))
            facets = [vertices] if family==0 else [vertices[:i]+vertices[i+1:] for i in range(n) if n>1]
            rid = self.submit(facets)
            self.db.execute("UPDATE topology_cursor SET size=?,family=? WHERE id=1",
                            (n+(family==1),1-family))
        return rid

    def step(self):
        row = self.db.execute("SELECT id,kind,data FROM topology_task WHERE packet IS NULL ORDER BY seq LIMIT 1").fetchone()
        if row is None:
            return {"status":"idle"}
        rid,kind,raw = row
        data = json.loads(raw)
        packet = homology(data) if kind=="homology" else persistence(data)
        (verify_homology if kind=="homology" else verify_persistence)(data,packet)
        with self.db:
            self.db.execute("UPDATE topology_task SET packet=? WHERE id=?",(_json(packet),rid))
        return {"status":"replayed","id":rid,"kind":kind}

    def result(self,rid):
        row = self.db.execute("SELECT kind,data,packet FROM topology_task WHERE id=?",(rid,)).fetchone()
        if row is None or row[2] is None:
            return None
        kind,raw,packet = row
        if hashlib.sha256((kind+"\\n"+raw).encode()).hexdigest()!=rid:
            raise ValueError("candidate identity mismatch")
        data,packet = json.loads(raw),json.loads(packet)
        return (verify_homology if kind=="homology" else verify_persistence)(data,packet)
