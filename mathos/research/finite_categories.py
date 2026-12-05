"""Exact finite categories, functors and natural transformations.

Composition convention: comp[g][f] = g after f. Noncomposable entries
must be None. The finite tables are checked exhaustively; no claim of
formal refinement or arbitrary infinite category construction is made.
"""
from itertools import product
from remetheon.memory.theorem_memory import _digest


def _idx(x,n):
    if type(x) is not int or not 0<=x<n:
        raise ValueError("index outside carrier")
    return x


def category(objects,arrows,identities,comp):
    if type(objects) is not int or objects<0 or type(arrows) is not list:
        raise ValueError("invalid category carriers")
    n=len(arrows)
    endpoints=[]
    for a in arrows:
        if type(a) is not list or len(a)!=2:
            raise ValueError("expected source and target")
        endpoints.append([_idx(x,objects) for x in a])
    if type(identities) is not list or len(identities)!=objects:
        raise ValueError("identity for each object required")
    ids=[_idx(i,n) for i in identities]
    if any(endpoints[i]!=[x,x] for x,i in enumerate(ids)):
        raise ValueError("incorrect identity endpoints")
    if type(comp) is not list or len(comp)!=n or any(type(row) is not list or len(row)!=n for row in comp):
        raise ValueError("invalid composition table shape")
    rows=[]
    for g,(v,w) in enumerate(endpoints):
        row=[]
        for f,(u,t) in enumerate(endpoints):
            h=comp[g][f]
            if t!=v:
                if h is not None:
                    raise ValueError("composition of noncomposable arrows")
            elif endpoints[_idx(h,n)]!=[u,w]:
                raise ValueError("incorrect composition endpoints")
            row.append(h)
        rows.append(row)
    return {"objects":objects,"arrows":endpoints,"identities":ids,"comp":rows}


def _read(c):
    if type(c) is not dict or set(c)!={"objects","arrows","identities","comp"}:
        raise ValueError("invalid category record")
    return category(c["objects"],c["arrows"],c["identities"],c["comp"])


def certify(c):
    c=_read(c)
    a,ids,m=c["arrows"],c["identities"],c["comp"]
    out=[[] for _ in range(c["objects"])]
    for i,(s,t) in enumerate(a):
        out[s].append(i)
    def result(failure,count):
        return {"version":"finite-category/v1","category":_digest(c),
                "status":"valid" if failure is None else "invalid",
                "associativity_checked":count,"failure":failure}
    for f,(s,t) in enumerate(a):
        if m[ids[t]][f]!=f or m[f][ids[s]]!=f:
            return result({"law":"identity","arrow":f},0)
    count=0
    for f,(s,t) in enumerate(a):
        for g in out[t]:
            for h in out[a[g][1]]:
                if m[h][m[g][f]]!=m[m[h][g]][f]:
                    return result({"law":"associativity","arrows":[f,g,h]},count)
                count+=1
    return result(None,count)


def verify(c,evidence):
    try:
        return evidence==certify(c)
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def checked(c):
    c=_read(c)
    if certify(c)["status"]!="valid":
        raise ValueError("category laws failed")
    return c


def _functor(c,d,objects,arrows):
    if (type(objects) is not list or len(objects)!=c["objects"] or
            type(arrows) is not list or len(arrows)!=len(c["arrows"])):
        raise ValueError("invalid functor map shape")
    o=[_idx(x,d["objects"]) for x in objects]
    a=[_idx(x,len(d["arrows"])) for x in arrows]
    for f,(s,t) in enumerate(c["arrows"]):
        if d["arrows"][a[f]]!=[o[s],o[t]]:
            raise ValueError("functor endpoint mismatch")
    for x,i in enumerate(c["identities"]):
        if a[i]!=d["identities"][o[x]]:
            raise ValueError("functor fails identity preservation")
    for g,row in enumerate(c["comp"]):
        for f,h in enumerate(row):
            if h is not None and a[h]!=d["comp"][a[g]][a[f]]:
                raise ValueError("functor fails composition preservation")
    return {"version":"finite-functor/v1","source":_digest(c),"target":_digest(d),
            "objects":o,"arrows":a}


def functor(c,d,objects,arrows):
    return _functor(checked(c),checked(d),objects,arrows)


def _verify_functor(c,d,f):
    return f==_functor(c,d,f["objects"],f["arrows"])


def verify_functor(c,d,f):
    try:
        return _verify_functor(checked(c),checked(d),f)
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def identity(c):
    c=checked(c)
    return _functor(c,c,list(range(c["objects"])),list(range(len(c["arrows"]))))


def compose(c,d,e,f,g):
    c,d,e=checked(c),checked(d),checked(e)
    if not _verify_functor(c,d,f) or not _verify_functor(d,e,g):
        raise ValueError("invalid functor dependencies")
    return _functor(c,e,[g["objects"][x] for x in f["objects"]],
                    [g["arrows"][x] for x in f["arrows"]])


def _hom(c,s,t):
    return [i for i,a in enumerate(c["arrows"]) if a==[s,t]]


def _inverse(c,f):
    s,t=c["arrows"][f]
    return next((g for g in _hom(c,t,s)
                 if c["comp"][g][f]==c["identities"][s]
                 and c["comp"][f][g]==c["identities"][t]),None)


def _natural(c,d,f,g,components):
    if not _verify_functor(c,d,f) or not _verify_functor(c,d,g):
        raise ValueError("invalid natural transformation functors")
    if type(components) is not list or len(components)!=c["objects"]:
        raise ValueError("component at every object required")
    a=[_idx(i,len(d["arrows"])) for i in components]
    if any(d["arrows"][v]!=[f["objects"][x],g["objects"][x]] for x,v in enumerate(a)):
        raise ValueError("natural component endpoint mismatch")
    for i,(s,t) in enumerate(c["arrows"]):
        if d["comp"][g["arrows"][i]][a[s]]!=d["comp"][a[t]][f["arrows"][i]]:
            raise ValueError("naturality square does not commute")
    inv=[_inverse(d,i) for i in a]
    return {"version":"finite-natural/v1","source":_digest(f),"target":_digest(g),
            "components":a,"inverse":inv if all(i is not None for i in inv) else None,
            "status":"natural_isomorphism" if all(i is not None for i in inv) else "natural_transformation"}


def natural(c,d,f,g,components):
    return _natural(checked(c),checked(d),f,g,components)


def verify_natural(c,d,f,g,n):
    try:
        return n==natural(c,d,f,g,n["components"])
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def discover_natural(c,d,f,g,*,isomorphisms=False):
    c,d=checked(c),checked(d)
    if not _verify_functor(c,d,f) or not _verify_functor(c,d,g):
        raise ValueError("invalid functors")
    if type(isomorphisms) is not bool:
        raise ValueError("invalid search mode")
    choices=[_hom(d,s,t) for s,t in zip(f["objects"],g["objects"])]
    if isomorphisms:
        choices=[[a for a in row if _inverse(d,a) is not None] for row in choices]
    for xs in product(*choices):
        try:
            yield _natural(c,d,f,g,list(xs))
        except ValueError:
            continue


def equivalence(c,d,f,g,unit,counit):
    """Witness a quasi-inverse and natural isomorphisms Id_C -> GF, FG -> Id_D."""
    gf=compose(c,d,c,f,g)
    fg=compose(d,c,d,g,f)
    u=natural(c,c,identity(c),gf,unit)
    v=natural(d,d,fg,identity(d),counit)
    if u["status"]!="natural_isomorphism" or v["status"]!="natural_isomorphism":
        raise ValueError("equivalence requires natural isomorphisms")
    return {"version":"finite-equivalence/v1","forward":f,"backward":g,
            "unit":u,"counit":v}


def verify_equivalence(c,d,certificate):
    try:
        return certificate==equivalence(c,d,certificate["forward"],certificate["backward"],
                                        certificate["unit"]["components"],certificate["counit"]["components"])
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def poset(n,order):
    """Build the thin category of a supplied finite partial order."""
    if type(n) is not int or n<0 or type(order) is not list:
        raise ValueError("invalid finite order")
    pairs=set()
    for p in order:
        if type(p) is not list or len(p)!=2:
            raise ValueError("invalid order pair")
        pairs.add(tuple(_idx(x,n) for x in p))
    if any((i,i) not in pairs for i in range(n)):
        raise ValueError("order is not reflexive")
    if any(i!=j and (j,i) in pairs for i,j in pairs):
        raise ValueError("order is not antisymmetric")
    if any((i,k) not in pairs for i,j in pairs for l,k in pairs if j==l):
        raise ValueError("order is not transitive")
    a=sorted(pairs)
    index={p:i for i,p in enumerate(a)}
    return category(n,[list(p) for p in a],[index[i,i] for i in range(n)],
                    [[index[s,w] if t==v else None for s,t in a] for v,w in a])


def group_category(group):
    """The one-object category whose arrows are the supplied finite group."""
    from mathos.research.finite_algebra import checked as algebra_checked
    g=algebra_checked(group)
    if g["kind"]!="group":
        raise ValueError("group required")
    n=g["sizes"]["G"]
    t=g["tables"]
    return checked(category(1,[[0,0] for _ in range(n)],t["one"],
                            [t["mul"][i*n:(i+1)*n] for i in range(n)]))


def discover_functors(c,d):
    """Enumerate every functor between two given finite categories."""
    c,d=checked(c),checked(d)
    for o in product(range(d["objects"]),repeat=c["objects"]):
        pools=[_hom(d,o[s],o[t]) for s,t in c["arrows"]]
        for x,i in enumerate(c["identities"]):
            pools[i]=[d["identities"][o[x]]]
        for a in product(*pools):
            try:
                yield _functor(c,d,list(o),list(a))
            except ValueError:
                continue


def discover_equivalences(c,d):
    """Search quasi-inverse functors with both natural isomorphisms."""
    c,d=checked(c),checked(d)
    for f in discover_functors(c,d):
        for g in discover_functors(d,c):
            gf=compose(c,d,c,f,g)
            fg=compose(d,c,d,g,f)
            for u in discover_natural(c,c,identity(c),gf,isomorphisms=True):
                for v in discover_natural(d,d,fg,identity(d),isomorphisms=True):
                    yield equivalence(c,d,f,g,u["components"],v["components"])


def algebra_category(objects):
    """Full finite subcategory on an explicit list of same-kind finite algebras.

    Enumerates every reviewed homomorphism between each pair, including
    endomorphisms. Objects are list positions, so isomorphic objects
    need not be identified. This category need not contain all products
    or limits of the ambient algebraic category.
    """
    from mathos.research.finite_algebra import checked as algebra_checked
    from mathos.research.algebra_morphisms import discover
    from remetheon.memory.theorem_memory import _json
    if type(objects) is not list:
        raise ValueError("expected algebra objects")
    objects=[algebra_checked(a) for a in objects]
    if len({a["kind"] for a in objects})>1:
        raise ValueError("same-kind algebra objects required")
    arrows,maps,index=[],[],{}
    for i,a in enumerate(objects):
        for j,b in enumerate(objects):
            for f in discover(a,b):
                m=f["map"]
                index[i,j,_json(m)]=len(arrows)
                arrows.append([i,j])
                maps.append(m)
    ids=[index[i,i,_json({s:list(range(n)) for s,n in a["sizes"].items()})]
         for i,a in enumerate(objects)]
    comp=[]
    for g,(v,w) in enumerate(arrows):
        row=[]
        for f,(u,t) in enumerate(arrows):
            if t!=v:
                row.append(None)
                continue
            m={s:[maps[g][s][x] for x in values] for s,values in maps[f].items()}
            row.append(index[u,w,_json(m)])
        comp.append(row)
    return {"version":"finite-algebra-category/v1","objects":objects,
            "category":checked(category(len(objects),arrows,ids,comp)),"maps":maps}


def verify_algebra_category(objects,certificate):
    try:
        return certificate==algebra_category(objects)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
