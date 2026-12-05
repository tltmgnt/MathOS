"""Finite algebra morphisms, isomorphism search and product witnesses."""
from itertools import product
from remetheon.memory.theorem_memory import _digest
from mathos.research.finite_algebra import (
    SIGNATURES,SORTS,_index,_op,checked,structure,
)


def _compatible(a,b):
    a,b=checked(a),checked(b)
    if a["kind"]!=b["kind"]:
        raise ValueError("morphisms require the same algebraic kind")
    return a,b


def _map(a,b,m):
    if type(m) is not dict or set(m)!=set(a["sizes"]):
        raise ValueError("map requires every carrier component")
    result={}
    for s,n in a["sizes"].items():
        if type(m[s]) is not list or len(m[s])!=n:
            raise ValueError("wrong map length")
        result[s]=[_index(x,b["sizes"][s]) for x in m[s]]
    return result


def _preserves(a,b,m):
    for op,(args,out) in SIGNATURES[a["kind"]].items():
        for xs in product(*(range(a["sizes"][s]) for s in args)):
            if m[out][_op(a,op,*xs)]!=_op(b,op,*(m[s][x] for s,x in zip(args,xs))):
                return False
    return True


def morphism(a,b,m):
    """All operations, including constants, must commute with the map."""
    a,b=_compatible(a,b)
    m=_map(a,b,m)
    if not _preserves(a,b,m):
        raise ValueError("map is not a homomorphism")
    bijective=all(len(set(m[s]))==a["sizes"][s]==b["sizes"][s] for s in m)
    inverse=None
    if bijective:
        inverse={}
        for s,row in m.items():
            inv=[0]*len(row)
            for i,j in enumerate(row):
                inv[j]=i
            inverse[s]=inv
        if not _preserves(b,a,inverse):
            raise ArithmeticError("inverse preservation failed")
    return {"version":"finite-morphism/v1","source":_digest(a),"target":_digest(b),
            "map":m,"inverse":inverse,"status":"isomorphism" if bijective else "homomorphism"}


def verify_morphism(a,b,c):
    try:
        return c==morphism(a,b,c["map"])
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def compose(a,b,c,f,g):
    if not verify_morphism(a,b,f) or not verify_morphism(b,c,g):
        raise ValueError("invalid morphism dependencies")
    return morphism(a,c,{s:[g["map"][s][i] for i in row] for s,row in f["map"].items()})


def discover(a,b,*,isomorphisms=False):
    """Enumerate maps lazily without a fixed candidate-count ceiling.

    Constants constrain the map immediately. Remaining assignments are
    enumerated using an iterative depth-first stack. The worst case is
    exponential (factorial for isomorphisms), and not all candidates
    are efficiently pruned.
    """
    a,b=_compatible(a,b)
    if type(isomorphisms) is not bool:
        raise ValueError("invalid search mode")
    if isomorphisms and a["sizes"]!=b["sizes"]:
        return
    partial={s:[None]*n for s,n in a["sizes"].items()}
    for op,(args,s) in SIGNATURES[a["kind"]].items():
        if args:
            continue
        i,j=_op(a,op),_op(b,op)
        if partial[s][i] not in (None,j):
            return
        partial[s][i]=j
    def consistent():
        if isomorphisms:
            for row in partial.values():
                assigned=[x for x in row if x is not None]
                if len(set(assigned))!=len(assigned):
                    return False
        for op,(args,out) in SIGNATURES[a["kind"]].items():
            for xs in product(*(range(a["sizes"][s]) for s in args)):
                y=partial[out][_op(a,op,*xs)]
                ys=[partial[s][x] for s,x in zip(args,xs)]
                if y is not None and all(z is not None for z in ys) and y!=_op(b,op,*ys):
                    return False
        return True
    if not consistent():
        return
    slots=[(s,i) for s in SORTS[a["kind"]] for i,x in enumerate(partial[s]) if x is None]
    if not slots:
        yield morphism(a,b,partial)
        return
    next_value=[0]*len(slots)
    level=0
    while level>=0:
        s,i=slots[level]
        if next_value[level]>=b["sizes"][s]:
            partial[s][i]=None
            next_value[level]=0
            level-=1
            continue
        partial[s][i]=next_value[level]
        next_value[level]+=1
        if not consistent():
            continue
        if level==len(slots)-1:
            yield morphism(a,b,partial)
        else:
            level+=1


def _product(a,b):
    a,b=_compatible(a,b)
    if a["kind"]=="field":
        raise ValueError("direct product of fields is not a field")
    sizes={s:a["sizes"][s]*b["sizes"][s] for s in a["sizes"]}
    tables={}
    for op,(args,out) in SIGNATURES[a["kind"]].items():
        row=[]
        for xs in product(*(range(sizes[s]) for s in args)):
            pairs=[divmod(x,b["sizes"][s]) for x,s in zip(xs,args)]
            x=_op(a,op,*(p[0] for p in pairs))
            y=_op(b,op,*(p[1] for p in pairs))
            row.append(x*b["sizes"][out]+y)
        tables[op]=row
    return structure(a["kind"],sizes,tables)


def direct_product(a,b):
    """Binary product with checked component projections.

    For modules, the category here has variable scalar rings, with
    morphisms consisting of a ring map and a compatible additive map.
    """
    a,b=_compatible(a,b)
    p=_product(a,b)
    left={s:[i//b["sizes"][s] for i in range(n)] for s,n in p["sizes"].items()}
    right={s:[i%b["sizes"][s] for i in range(n)] for s,n in p["sizes"].items()}
    return {"version":"finite-product/v1","structure":p,
            "left":morphism(p,a,left),"right":morphism(p,b,right)}


def verify_product(a,b,c):
    try:
        return c==direct_product(a,b)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def factor(a,b,p,source,f,g):
    """Construct the unique product mediator for a supplied cone.

    Existence follows from checked preservation; uniqueness is
    coordinatewise, with the exact product encoding fixed.
    """
    if not verify_product(a,b,p) or not verify_morphism(source,a,f) or not verify_morphism(source,b,g):
        raise ValueError("invalid product or cone")
    mediator=morphism(source,p["structure"],
                      {s:[x*b["sizes"][s]+y for x,y in zip(row,g["map"][s])]
                       for s,row in f["map"].items()})
    if (compose(source,p["structure"],a,mediator,p["left"])!=f or
            compose(source,p["structure"],b,mediator,p["right"])!=g):
        raise ArithmeticError("product factorization failed")
    return mediator


def verify_factor(a,b,p,source,f,g,h):
    """Verify the concrete factor and uniqueness from both projections."""
    try:
        return h==factor(a,b,p,source,f,g)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
