"""Exact finite many-sorted algebraic structures and axiom replay.

Carriers are initial segments of Nat. Structures are explicit tables,
not new Lean types or axioms. All quantified checks range over the
entire supplied finite carrier, not a statistical sample.
"""
from itertools import product
from remetheon.memory.theorem_memory import _digest

KINDS=("group","ring","field","module")
_GROUP={"one":((),"G"),"mul":(("G","G"),"G"),"inv":(("G",),"G")}
_RING={"zero":((),"R"),"one":((),"R"),"add":(("R","R"),"R"),
       "neg":(("R",),"R"),"mul":(("R","R"),"R")}
_MODULE={**_RING,"vzero":((),"M"),"vadd":(("M","M"),"M"),
         "vneg":(("M",),"M"),"smul":(("R","M"),"M")}
SIGNATURES={"group":_GROUP,"ring":_RING,
            "field":{**_RING,"inv":(("R",),"R")},"module":_MODULE}
SORTS={"group":("G",),"ring":("R",),"field":("R",),"module":("R","M")}


def _index(x,n):
    if type(x) is not int or not 0<=x<n:
        raise ValueError("element outside carrier")
    return x


def structure(kind,sizes,tables):
    if type(kind) is not str or kind not in SIGNATURES:
        raise ValueError("unknown algebraic kind")
    if (type(sizes) is not dict or set(sizes)!=set(SORTS[kind]) or
            any(type(n) is not int or n<1 for n in sizes.values())):
        raise ValueError("invalid nonempty carriers")
    sig=SIGNATURES[kind]
    if type(tables) is not dict or set(tables)!=set(sig):
        raise ValueError("wrong operation catalog")
    clean={}
    for op,(args,out) in sig.items():
        n=1
        for s in args:
            n*=sizes[s]
        row=tables[op]
        if type(row) is not list or len(row)!=n:
            raise ValueError("wrong flat operation table length")
        clean[op]=[_index(x,sizes[out]) for x in row]
    return {"kind":kind,"sizes":dict(sizes),"tables":clean}


def _read(a):
    if type(a) is not dict or set(a)!={"kind","sizes","tables"}:
        raise ValueError("invalid structure")
    return structure(a["kind"],a["sizes"],a["tables"])


def _op(a,name,*xs):
    args,out=SIGNATURES[a["kind"]][name]
    if len(xs)!=len(args):
        raise ValueError("wrong operation arity")
    k=0
    for x,s in zip(xs,args):
        k=k*a["sizes"][s]+_index(x,a["sizes"][s])
    return a["tables"][name][k]


def _laws(kind):
    """Reviewed identities, represented as sorted variables and term trees.

    Field nonzero inverse is checked separately. Rings are unital and
    need not be commutative; modules are left modules over such rings.
    """
    def f(op,*xs): return (op,*xs)
    def group(s,op,unit,inv,comm=False):
        x,y,z=0,1,2
        laws=[
            (op+"_assoc",[s]*3,f(op,f(op,x,y),z),f(op,x,f(op,y,z))),
            (op+"_left_unit",[s],f(op,f(unit),x),x),
            (op+"_right_unit",[s],f(op,x,f(unit)),x),
            (op+"_left_inverse",[s],f(op,f(inv,x),x),f(unit)),
            (op+"_right_inverse",[s],f(op,x,f(inv,x)),f(unit)),
        ]
        if comm:
            laws.append((op+"_comm",[s]*2,f(op,x,y),f(op,y,x)))
        return laws
    if kind=="group":
        return group("G","mul","one","inv")
    laws=group("R","add","zero","neg",True)+[
        ("mul_assoc",["R"]*3,f("mul",f("mul",0,1),2),f("mul",0,f("mul",1,2))),
        ("mul_left_unit",["R"],f("mul",f("one"),0),0),
        ("mul_right_unit",["R"],f("mul",0,f("one")),0),
        ("left_distrib",["R"]*3,f("mul",0,f("add",1,2)),f("add",f("mul",0,1),f("mul",0,2))),
        ("right_distrib",["R"]*3,f("mul",f("add",0,1),2),f("add",f("mul",0,2),f("mul",1,2))),
    ]
    if kind=="field":
        laws.append(("mul_comm",["R"]*2,f("mul",0,1),f("mul",1,0)))
    if kind=="module":
        laws+=group("M","vadd","vzero","vneg",True)+[
            ("scalar_unit",["M"],f("smul",f("one"),0),0),
            ("scalar_assoc",["R","R","M"],f("smul",f("mul",0,1),2),f("smul",0,f("smul",1,2))),
            ("scalar_add",["R","R","M"],f("smul",f("add",0,1),2),f("vadd",f("smul",0,2),f("smul",1,2))),
            ("vector_add",["R","M","M"],f("smul",0,f("vadd",1,2)),f("vadd",f("smul",0,1),f("smul",0,2))),
        ]
    return laws


def _eval(a,term,xs):
    # Internal reviewed axiom trees have fixed depth.
    if type(term) is int:
        return xs[term]
    return _op(a,term[0],*(_eval(a,t,xs) for t in term[1:]))


def certify(a):
    """Report the first failed axiom with its exact assignment, or all checks."""
    a=_read(a)
    checks=[]
    def failed(name,xs,left,right):
        return {"version":"finite-algebra/v1","structure":_digest(a),
                "status":"invalid","checks":checks,
                "failure":{"law":name,"assignment":list(xs),"left":left,"right":right}}
    for name,sorts,l,r in _laws(a["kind"]):
        count=0
        for xs in product(*(range(a["sizes"][s]) for s in sorts)):
            left,right=_eval(a,l,xs),_eval(a,r,xs)
            if left!=right:
                return failed(name,xs,left,right)
            count+=1
        checks.append({"law":name,"assignments":count})
    if a["kind"]=="field":
        z,e=_op(a,"zero"),_op(a,"one")
        if z==e:
            return failed("nontrivial",[],z,e)
        checks.append({"law":"nontrivial","assignments":1})
        if _op(a,"inv",z)!=z:
            return failed("inverse_zero",[z],_op(a,"inv",z),z)
        checks.append({"law":"inverse_zero","assignments":1})
        for x in range(a["sizes"]["R"]):
            if x!=z:
                y=_op(a,"mul",x,_op(a,"inv",x))
                if y!=e:
                    return failed("nonzero_inverse",[x],y,e)
        checks.append({"law":"nonzero_inverse","assignments":a["sizes"]["R"]-1})
    return {"version":"finite-algebra/v1","structure":_digest(a),
            "status":"valid","checks":checks,"failure":None}


def verify(a,certificate):
    try:
        return certificate==certify(a)
    except (ValueError,TypeError,KeyError,IndexError):
        return False


def checked(a):
    a=_read(a)
    c=certify(a)
    if c["status"]!="valid":
        raise ValueError("structure violates "+c["failure"]["law"])
    return a


def cyclic_group(n):
    if type(n) is not int or n<1:
        raise ValueError("positive group order required")
    return structure("group",{"G":n},{"one":[0],
                     "mul":[(a+b)%n for a in range(n) for b in range(n)],
                     "inv":[(-a)%n for a in range(n)]})


def residue_ring(n):
    if type(n) is not int or n<1:
        raise ValueError("positive modulus required")
    return structure("ring",{"R":n},{"zero":[0],"one":[1%n],
                     "add":[(a+b)%n for a in range(n) for b in range(n)],
                     "neg":[(-a)%n for a in range(n)],
                     "mul":[a*b%n for a in range(n) for b in range(n)]})


def promote_field(ring):
    """Discover field structure by searching multiplicative inverses."""
    a=checked(ring)
    if a["kind"]!="ring":
        raise ValueError("ring required")
    z,e=_op(a,"zero"),_op(a,"one")
    if z==e:
        return {"status":"not_field","reason":"trivial_ring"}
    inv=[]
    for x in range(a["sizes"]["R"]):
        if x==z:
            inv.append(z)
            continue
        y=next((y for y in range(a["sizes"]["R"])
                if _op(a,"mul",x,y)==e and _op(a,"mul",y,x)==e),None)
        if y is None:
            return {"status":"not_field","reason":"missing_inverse","element":x}
        inv.append(y)
    f=structure("field",a["sizes"],{**a["tables"],"inv":inv})
    c=certify(f)
    return {"status":"field","structure":f,"certificate":c} if c["status"]=="valid" else {
        "status":"not_field","reason":"failed_field_axiom","structure":f,"certificate":c}


def regular_module(ring):
    """The ring acting on its additive group by left multiplication."""
    a=checked(ring)
    if a["kind"]!="ring":
        raise ValueError("ring required")
    t=a["tables"]
    return structure("module",{"R":a["sizes"]["R"],"M":a["sizes"]["R"]},
                     {**t,"vzero":t["zero"],"vadd":t["add"],"vneg":t["neg"],"smul":t["mul"]})


def reduct(a,target):
    """Checked forgetful projections to the ring or additive group."""
    a=checked(a)
    if target=="ring" and a["kind"] in ("field","module"):
        return structure("ring",{"R":a["sizes"]["R"]},{k:a["tables"][k] for k in _RING})
    if target in ("additive_group","module_group"):
        if a["kind"] not in ("ring","field","module") or (target=="module_group" and a["kind"]!="module"):
            raise ValueError("unsupported reduct")
        s,prefix=("M","v") if target=="module_group" else ("R","")
        t=a["tables"]
        return structure("group",{"G":a["sizes"][s]},
                         {"one":t[prefix+"zero"],"mul":t[prefix+"add"],"inv":t[prefix+"neg"]})
    raise ValueError("unsupported reduct")
