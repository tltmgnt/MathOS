"""Public-source reconstruction corpus; not an independently held-out corpus.

Statements are manually translated or specialized from pinned Mathlib
declarations. Mutation controls are authored false propositions.
The solver receives only the graph, not the source name or expected label.
"""
from remetheon.memory.theorem_memory import INIT_PROFILE,MATHLIB_PROFILE
from remetheon.memory.mathlib_adapter import MATHLIB_REV


def build(profile,variables,expression):
    nodes=[]
    def node(op,**kw):
        nodes.append({"op":op,**kw})
        return len(nodes)-1
    types={}
    for _,typ in variables:
        if typ not in types:
            types[typ]=node("prop") if typ=="Prop" else node("const",name=typ)
    env={v:node("var",binder=i) for i,(v,_) in enumerate(variables)}
    def expr(e):
        if isinstance(e,str):
            return env[e] if e in env else node("const",name=e)
        if type(e) is int:
            return node("nat",value=e)
        op,*args=e
        if op=="app":
            return node("app",fn=expr(args[0]),args=[expr(x) for x in args[1:]])
        if op=="not":
            return node(op,arg=expr(args[0]))
        return node(op,left=expr(args[0]),right=expr(args[1]))
    root=expr(expression)
    for i,(_,typ) in reversed(list(enumerate(variables))):
        root=node("forall",binder=i,domain=types[typ],body=root)
    return {"nodes":nodes,"root":root}


def public_corpus():
    cases=[]
    def add(id,split,family,profile,variables,expr,path,symbol,mapping="specialization",expected="prove"):
        cases.append({"id":id,"split":split,"family":family,"profile":profile,
                      "graph":build(profile,variables,expr),"expected":expected,
                      "source":{"url":"https://github.com/leanprover-community/mathlib4/blob/"+MATHLIB_REV+"/"+path,
                                "revision":MATHLIB_REV,"symbol":symbol,"mapping":mapping}})
    group_defs="Mathlib/Algebra/Group/Defs.lean"
    group_basic="Mathlib/Algebra/Group/Basic.lean"
    order="Mathlib/Order/Basic.lean"
    logic="Mathlib/Logic/Basic.lean"
    def mul(x,y): return ("app","HMul.hMul",x,y)
    def le(x,y): return ("app","LE.le",x,y)
    for typ in ("Rat","Real","Complex"):
        vs=[(x,typ) for x in "abc"]
        add("mul-assoc-"+typ,"train","multiplication-associativity",MATHLIB_PROFILE,vs,
            ("eq",mul(mul("a","b"),"c"),mul("a",mul("b","c"))),group_defs,"mul_assoc")
        add("mul-left-comm-"+typ,"test","multiplication-permutation",MATHLIB_PROFILE,vs,
            ("eq",mul("a",mul("b","c")),mul("b",mul("a","c"))),group_basic,"mul_left_comm")
        add("mul-right-comm-"+typ,"test","multiplication-permutation",MATHLIB_PROFILE,vs,
            ("eq",mul(mul("a","b"),"c"),mul(mul("a","c"),"b")),group_basic,"mul_right_comm")
    for typ in ("Rat","Real","Nat"):
        vs=[(x,typ) for x in "abc"]
        add("ordered-trans-"+typ,"test","order-transitivity",MATHLIB_PROFILE,vs,
            ("arrow",le("b","c"),("arrow",le("a","b"),le("a","c"))),order,"le_trans'")
    props=[("a","Prop"),("b","Prop")]
    add("de-morgan","test","propositional-negation",MATHLIB_PROFILE,props,
        ("iff",("not",("and","a","b")),("or",("not","a"),("not","b"))),
        logic,"not_and_or","translation")
    # Negative controls deliberately change an externally sourced law.
    # These closed arithmetic instances can be refuted by decide.
    add("false-order","test","mutated-order",INIT_PROFILE,[],
        ("app","Nat.le",9,3),order,"le_trans'","adversarial_mutation","refute")
    add("false-product","test","mutated-product",INIT_PROFILE,[],
        ("eq",("app","Nat.mul",3,7),22),group_defs,"mul_comm","adversarial_mutation","refute")
    return {"version":"theorem-benchmark/v1","name":"mathlib-4.14-public-reconstruction-and-controls",
            "cases":cases}
