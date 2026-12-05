"""Combinatorial validation of finite closed triangulated 3-manifolds.

Local vertex links are checked as connected closed triangulated 2-spheres
using the surface classification theorem. Fundamental-group presentations
use a spanning tree and oriented triangular relations. The Poincare
theorem is an external known mathematical theorem, not reproved here.
"""
from itertools import combinations
from collections import defaultdict, deque


def tetrahedra(facets):
    if type(facets) is not list or not facets:
        raise ValueError("nonempty tetrahedral complex required")
    out=set()
    for f in facets:
        if (type(f) not in (list,tuple) or len(f)!=4 or
                any(type(v) is not int or v<0 for v in f) or len(set(f))!=4):
            raise ValueError("invalid tetrahedron")
        t=tuple(sorted(f))
        if t in out:
            raise ValueError("duplicate tetrahedron")
        out.add(t)
    return sorted(out)


def _faces(facets,k):
    return sorted({f for t in facets for f in combinations(t,k)})


def _connected(vertices,edges):
    if not vertices:
        return False
    adj={v:set() for v in vertices}
    for a,b in edges:
        adj[a].add(b)
        adj[b].add(a)
    seen={next(iter(adj))}
    queue=deque(seen)
    while queue:
        for v in adj[queue.popleft()]:
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return len(seen)==len(adj)


def _surface(triangles):
    """Closed connected combinatorial surface, with spherical Euler number."""
    vertices=[v[0] for v in _faces(triangles,1)]
    edges=_faces(triangles,2)
    incidence=defaultdict(int)
    links=defaultdict(list)
    for t in triangles:
        for e in combinations(t,2):
            incidence[e]+=1
        for v in t:
            links[v].append(tuple(x for x in t if x!=v))
    if not _connected(vertices,edges) or any(v!=2 for v in incidence.values()):
        raise ValueError("vertex link is not a connected closed surface")
    for v in vertices:
        pairs=links[v]
        points=set(x for e in pairs for x in e)
        deg=defaultdict(int)
        for a,b in pairs:
            deg[a]+=1
            deg[b]+=1
        if any(deg[x]!=2 for x in points) or not _connected(points,pairs):
            raise ValueError("surface vertex link is not a circle")
    counts=[len(vertices),len(edges),len(triangles)]
    if counts[0]-counts[1]+counts[2]!=2:
        raise ValueError("surface vertex link is not a sphere")
    return counts


def _orientation(tets):
    faces=defaultdict(list)
    for i,t in enumerate(tets):
        for j in range(4):
            faces[t[:j]+t[j+1:]].append((i,(-1)**j))
    adj=defaultdict(list)
    for f,rows in faces.items():
        if len(rows)!=2:
            raise ValueError("triangle does not have exactly two incident tetrahedra")
        (i,a),(j,b)=rows
        adj[i].append((j,-a*b))
        adj[j].append((i,-a*b))
    signs={0:1}
    queue=deque([0])
    orientable=True
    while queue:
        i=queue.popleft()
        for j,m in adj[i]:
            s=m*signs[i]
            if j in signs:
                if signs[j]!=s:
                    orientable=False
            else:
                signs[j]=s
                queue.append(j)
    if len(signs)!=len(tets):
        raise ValueError("tetrahedron adjacency is disconnected")
    return [signs[i] for i in range(len(tets))] if orientable else None


def manifold(facets):
    """Validate a closed connected combinatorial 3-manifold.

    The sphere conclusion for each link uses classification of closed
    surfaces; no general 3-sphere recognition is inferred from links.
    """
    tets=tetrahedra(facets)
    vertices=[v[0] for v in _faces(tets,1)]
    edges=_faces(tets,2)
    if not _connected(vertices,edges):
        raise ValueError("complex is disconnected")
    links=defaultdict(list)
    for t in tets:
        for v in t:
            links[v].append(tuple(x for x in t if x!=v))
    local=[{"vertex":v,"f_vector":_surface(links[v])} for v in vertices]
    counts=[len(_faces(tets,k)) for k in range(1,5)]
    euler=sum((-1)**i*x for i,x in enumerate(counts))
    if euler!=0:
        raise ArithmeticError("closed 3-manifold Euler invariant failed")
    return {"version":"closed-pl3/v1","tetrahedra":[list(t) for t in tets],
            "f_vector":counts,"vertex_links":local,"euler":euler,
            "orientation":_orientation(tets)}


def verify_manifold(facets,certificate):
    try:
        return certificate==manifold(facets)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def free_reduce(word):
    out=[]
    for x in word:
        if out and out[-1]==-x:
            out.pop()
        else:
            out.append(x)
    return out


def _inverse(word):
    return [-x for x in reversed(word)]


def presentation(facets):
    """Compute a fundamental group presentation of the connected complex."""
    tets=tetrahedra(facets)
    vertices=[v[0] for v in _faces(tets,1)]
    edges=_faces(tets,2)
    if not _connected(vertices,edges):
        raise ValueError("complex is disconnected")
    adj=defaultdict(list)
    for a,b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen={vertices[0]}
    tree=set()
    queue=deque(seen)
    while queue:
        v=queue.popleft()
        for u in sorted(adj[v]):
            if u not in seen:
                seen.add(u)
                tree.add(tuple(sorted((v,u))))
                queue.append(u)
    generators=[e for e in edges if e not in tree]
    index={e:i+1 for i,e in enumerate(generators)}
    def edge(a,b):
        x=index.get(tuple(sorted((a,b))),0)
        return x if a<b else -x
    relators=[]
    for a,b,c in _faces(tets,3):
        word=free_reduce(x for x in (edge(a,b),edge(b,c),edge(c,a)) if x)
        if word:
            relators.append(word)
    return {"tree":[list(e) for e in sorted(tree)],
            "generators":[list(e) for e in generators],"relators":relators}


def _words(p):
    if (type(p) is not dict or set(p)!={"tree","generators","relators"}
            or type(p["generators"]) is not list or type(p["relators"]) is not list):
        raise ValueError("invalid group presentation")
    active=set(range(1,len(p["generators"])+1))
    rel=[]
    for w in p["relators"]:
        if type(w) is not list or any(type(x) is not int or abs(x) not in active for x in w):
            raise ValueError("invalid relator")
        w=free_reduce(w)
        if w:
            rel.append(w)
    return active,rel


def _eliminate(active,rel,g,i):
    """Tietze substitution using a relator with one occurrence of g or -g."""
    if type(g) is not int or g not in active or type(i) is not int or not 0<=i<len(rel):
        raise ValueError("invalid elimination indices")
    w=rel[i]
    positions=[j for j,x in enumerate(w) if abs(x)==g]
    if len(positions)!=1:
        raise ValueError("elimination requires exactly one occurrence")
    j=positions[0]
    # Rotate a*g^eps*b=1 into g^eps*b*a=1.
    rest=w[j+1:]+w[:j]
    replacement=_inverse(rest) if w[j]>0 else rest
    changed=[]
    for k,v in enumerate(rel):
        if k==i:
            continue
        out=free_reduce(y for x in v for y in
                        (replacement if x==g else _inverse(replacement) if x==-g else [x]))
        if out:
            changed.append(out)
    return active-{g},changed


def simplify_group(p):
    """Greedy sound Tietze elimination; failure is not nontriviality."""
    active,rel=_words(p)
    steps=[]
    while active:
        candidate=None
        for i,w in enumerate(rel):
            counts=defaultdict(int)
            for x in w:
                counts[abs(x)]+=1
            candidates=[g for g in counts if counts[g]==1]
            if candidates:
                candidate=(min(candidates),i)
                break
        if candidate is None:
            break
        g,i=candidate
        active,rel=_eliminate(active,rel,g,i)
        steps.append({"generator":g,"relator":i})
    return {"version":"tietze-elimination/v1","steps":steps,
            "remaining":sorted(active),"relators":rel,
            "status":"trivial" if not active else "unresolved"}


def verify_group(p,cert):
    try:
        if (type(cert) is not dict or set(cert)!={"version","steps","remaining","relators","status"}
                or cert["version"]!="tietze-elimination/v1" or type(cert["steps"]) is not list):
            return False
        active,rel=_words(p)
        for step in cert["steps"]:
            if type(step) is not dict or set(step)!={"generator","relator"}:
                return False
            active,rel=_eliminate(active,rel,step["generator"],step["relator"])
        return (cert["remaining"]==sorted(active) and cert["relators"]==rel
                and cert["status"]==("trivial" if not active else "unresolved"))
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def verify_cyclic_quotient(p,modulus,images):
    """A nonzero homomorphism into Z/m proves the presentation nontrivial."""
    try:
        active,rel=_words(p)
        if (type(modulus) is not int or modulus<2 or type(images) is not list
                or len(images)!=len(active) or any(type(x) is not int or not 0<=x<modulus for x in images)
                or not any(images)):
            return False
        return all(sum(images[abs(x)-1]*(1 if x>0 else -1) for x in w)%modulus==0 for w in rel)
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def sphere_certificate(facets):
    """Recognize some 3-spheres via the known Poincare theorem."""
    m=manifold(facets)
    p=presentation(facets)
    g=simplify_group(p)
    return {"version":"poincare-validation/v1","manifold":m,"presentation":p,
            "group":g,"status":"sphere_via_known_poincare" if g["status"]=="trivial" else "unresolved"}


def verify_sphere(facets,cert):
    try:
        if (type(cert) is not dict or set(cert)!={"version","manifold","presentation","group","status"}
                or cert["version"]!="poincare-validation/v1"):
            return False
        p=presentation(facets)
        return (verify_manifold(facets,cert["manifold"]) and cert["presentation"]==p
                and verify_group(p,cert["group"])
                and cert["status"]==("sphere_via_known_poincare" if cert["group"]["status"]=="trivial"
                                    else "unresolved"))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _move(tets,move):
    """Local bistellar 1-4/4-1 and 2-3/3-2 moves with exact preconditions."""
    if type(move) is not dict or set(move)!={"kind","simplex","opposite"}:
        raise ValueError("invalid bistellar move")
    kind=move["kind"]
    sizes={"1-4":(4,1),"4-1":(1,4),"2-3":(3,2),"3-2":(2,3)}
    if kind not in sizes:
        raise ValueError("unknown move")
    a,b=move["simplex"],move["opposite"]
    if (type(a) is not list or type(b) is not list or (len(a),len(b))!=sizes[kind]
            or any(type(v) is not int or v<0 for v in a+b) or len(set(a+b))!=5):
        raise ValueError("invalid disjoint move simplices")
    a,b=tuple(sorted(a)),tuple(sorted(b))
    s=set(tets)
    star={t for t in s if set(a)<=set(t)}
    old={tuple(sorted(a+f)) for f in combinations(b,len(b)-1)}
    new={tuple(sorted(b+f)) for f in combinations(a,len(a)-1)}
    if star!=old or not old<=s or any(set(b)<=set(t) for t in s):
        raise ValueError("move requires exact link and absent opposite simplex")
    return sorted((s-old)|new)


def transform(facets,moves):
    """Replay a finite sequence of PL-homeomorphism-preserving moves.

    Each move replaces A*boundary(B) by boundary(A)*B where B is
    absent and link(A)=boundary(B). The input is a checked closed
    combinatorial 3-manifold. Every resulting state is revalidated.
    """
    start=manifold(facets)
    tets=tetrahedra(facets)
    steps=[]
    for move in moves:
        tets=_move(tets,move)
        checked=manifold([list(t) for t in tets])
        steps.append({"move":{"kind":move["kind"],"simplex":move["simplex"][:],
                              "opposite":move["opposite"][:]},"f_vector":checked["f_vector"]})
    return {"version":"pl-bistellar/v1","start":start["tetrahedra"],"steps":steps,
            "end":[list(t) for t in tets]}


def verify_transform(facets,target,certificate):
    try:
        if (type(certificate) is not dict or set(certificate)!={"version","start","steps","end"}
                or certificate["version"]!="pl-bistellar/v1"
                or type(certificate["steps"]) is not list):
            return False
        replay=transform(facets,(s["move"] for s in certificate["steps"]))
        return replay==certificate and replay["end"]==[list(t) for t in tetrahedra(target)]
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
