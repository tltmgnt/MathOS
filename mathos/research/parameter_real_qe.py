"""Quantifier-free parameter formulas and cell-index strategies from exact CAD.

Free coordinates are the initial variable segment. Derivative-closed
projection levels make each parameter cell describable by polynomial
signs, not merely by the coordinates of a representative sample.
"""
from fractions import Fraction as Q
from mathos.research import recursive_real_cad as cad
from mathos.research import real_algebraic_qe as a
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import rational,pack,unpack

REL={-1:"<",0:"=",1:">"}


def _validate(free,quantifiers):
    if type(free) is not int or free<1 or type(quantifiers) is not list or not quantifiers:
        raise ValueError("positive free dimension and nonempty quantified suffix required")
    if any(q not in ("exists","forall") for q in quantifiers):
        raise ValueError("invalid quantifier")


def _choices(stacks,quantifiers,offset):
    """Winning cell selectors for the quantified game at each stack.

    For true existential or false universal nodes, choose one child.
    The other nodes require every child to have the same truth value.
    """
    out=[]
    for s in stacks:
        depth=len(s["path"])-offset
        if depth<0:
            continue
        q=quantifiers[depth]
        truth=s["truth"]
        select=(q=="exists" and truth) or (q=="forall" and not truth)
        choices=[i for i,c in enumerate(s["cells"]) if c["truth"]==truth]
        if not choices or (not select and len(choices)!=len(s["cells"])):
            raise ArithmeticError("inconsistent quantified stack")
        out.append({"path":s["path"][:],"quantifier":q,"truth":truth,
                    "rule":"select_one" if select else "all_children",
                    "children":choices[:1] if select else choices})
    return out


def _extract(tree,free,quantifiers):
    stacks={tuple(s["path"]):s for s in tree["stacks"]}
    # Each projection level contains the whole derivative chain of
    # every polynomial in its last variable. Pad the earlier levels
    # with zero exponents to express all signs in the free coordinates.
    polys=[]
    maps=[]
    indices={}
    for d,level in enumerate(tree["projection"][:free],1):
        mapping=[]
        for f in level:
            g={tuple(t["powers"])+(0,)*(free-d):unpack(t["coefficient"]) for t in f}
            key=tuple(sorted(g.items()))
            if key not in indices:
                indices[key]=len(polys)
                polys.append(p.rows(g))
            mapping.append(indices[key])
        maps.append(mapping)
    clauses=[]
    regions=[]
    seen=set()
    for path,s in stacks.items():
        if len(path)!=free-1:
            continue
        for i,cell in enumerate(s["cells"]):
            address=path+(i,)
            signs={}
            for d,j in enumerate(address):
                prior=stacks[address[:d]]["cells"][j]
                for k,sign in zip(maps[d],prior["signs"]):
                    if k in signs and signs[k]!=sign:
                        raise ArithmeticError("inconsistent parameter signs")
                    signs[k]=sign
            signature=tuple(sorted(signs.items()))
            if signature in seen:
                raise ArithmeticError("parameter cells not distinguished by derivative signs")
            seen.add(signature)
            clause=[[k,REL[v]] for k,v in signature]
            if cell["truth"]:
                clauses.append(clause)
            regions.append({"path":list(address),"condition":clause,"truth":cell["truth"]})
    return {"version":"parameter-real-qe/v1","free_dimension":free,
            "quantifiers":quantifiers[:],"cad":tree,"output_polynomials":polys,
            "output_formula":clauses,"regions":regions,
            "strategies":_choices(tree["stacks"],quantifiers,free),
            "scope":"quantifier_free_DNF_and_cell_index_strategies"}


def eliminate(polynomials,formula,free,quantifiers,bits=8):
    """Return an equivalent rational polynomial DNF in the free variables."""
    _validate(free,quantifiers)
    # Existential placeholders in the free prefix are used only to
    # construct the full tree. Its root truth means some parameter
    # satisfies the suffix, not that every parameter does.
    tree=cad._build(polynomials,formula,["exists"]*free+quantifiers,bits,
                    derivative_levels=free)
    return _extract(tree,free,quantifiers)


def verify(polynomials,formula,free,quantifiers,bits,c):
    try:
        _validate(free,quantifiers)
        tree=cad._build(polynomials,formula,["exists"]*free+quantifiers,bits,
                        c["cad"],derivative_levels=free)
        return c==_extract(tree,free,quantifiers)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False


def evaluate(c,coordinates):
    """Evaluate the extracted DNF at exact rational coordinates.

    The caller must independently replay untrusted certificates.
    """
    if type(coordinates) is not list or len(coordinates)!=c["free_dimension"]:
        raise ValueError("invalid parameter dimension")
    x=list(map(rational,coordinates))
    signs=[a._sign(p.evaluate(p.read(f,len(x)),x)) for f in c["output_polynomials"]]
    regions=[r for r in c["regions"] if a._truth(signs,[r["condition"]])]
    truth=a._truth(signs,c["output_formula"])
    if len(regions)!=1 or truth!=regions[0]["truth"]:
        raise ValueError("inconsistent parameter partition")
    return {"coordinates":[pack(t) for t in x],"signs":signs,
            "region":regions[0]["path"][:],"truth":truth}


def _specialize(polynomials,x,m):
    out=[]
    for rows in polynomials:
        f=p.read(rows,len(x)+m)
        g={}
        for k,z in f.items():
            for t,d in zip(x,k):
                z*=t**d
            key=k[len(x):]
            g=p.add(g,{key:z} if z else {})
        out.append(p.rows(g))
    return out


def instantiate(polynomials,formula,free,quantifiers,bits,c,coordinates):
    """Replay the parameter partition, specialize, and extract a strategy.

    Fiber samples in the specialized CAD give exact rational/algebraic
    choices, not the stale samples of the generic parameter cell.
    """
    if not verify(polynomials,formula,free,quantifiers,bits,c):
        raise ValueError("invalid parameter certificate")
    point=evaluate(c,coordinates)
    fs=_specialize(polynomials,list(map(rational,coordinates)),len(quantifiers))
    tree=cad.decide(fs,formula,quantifiers,bits)
    if tree["truth"]!=point["truth"]:
        raise ArithmeticError("parameter formula disagrees with specialization")
    return {"version":"parameter-strategy-instance/v1","point":point,
            "specialized_polynomials":fs,"cad":tree,
            "strategies":_choices(tree["stacks"],quantifiers,0),
            "truth":tree["truth"]}


def verify_instance(polynomials,formula,free,quantifiers,bits,c,coordinates,w):
    try:
        if not verify(polynomials,formula,free,quantifiers,bits,c):
            return False
        point=evaluate(c,coordinates)
        fs=_specialize(polynomials,list(map(rational,coordinates)),len(quantifiers))
        tree=w["cad"]
        return (cad.verify(fs,formula,quantifiers,bits,tree) and
                tree["truth"]==point["truth"] and
                w=={"version":"parameter-strategy-instance/v1","point":point,
                    "specialized_polynomials":fs,"cad":tree,
                    "strategies":_choices(tree["stacks"],quantifiers,0),
                    "truth":tree["truth"]})
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False
