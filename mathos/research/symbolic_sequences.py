"""Symbolic polynomial sequences and scaled summation by induction.

Given natural polynomials p(n), q(n) and positive k, check q(0)=0
and q(n+1)=q(n)+k*p(n) by exact coefficient comparison. The
resulting conjecture is k * sum_{i<n} p(i) = q(n) for all n.
No claim about convergence of infinite series is inferred.
"""
from remetheon.memory.theorem_memory import MATHLIB_PROFILE,_contract,_digest
from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import certify,verify


def _problem(u,p,q,scale):
    u=nat._read(u)
    if u["variables"]!=1:
        raise ValueError("one index variable required")
    if any(type(i) is not int or not 0<=i<len(u["nodes"]) for i in (p,q)):
        raise ValueError("invalid sequence roots")
    if type(scale) is not int or scale<1:
        raise ValueError("positive natural scale required")
    return u


def _recurrence(u,p,q,scale):
    nodes=[dict(x) for x in u["nodes"]]
    def emit(op,**kw):
        nodes.append({"op":op,**kw})
        return len(nodes)-1
    x=emit("var",index=0)
    one=emit("nat",value=1)
    succ=emit("add",left=x,right=one)
    refs=[]
    for node in u["nodes"]:
        op=node["op"]
        if op=="var":
            i=succ
        elif op=="nat":
            i=emit("nat",value=node["value"])
        else:
            i=emit(op,left=refs[node["left"]],right=refs[node["right"]])
        refs.append(i)
    k=emit("nat",value=scale)
    kp=emit("mul",left=k,right=p)
    rhs=emit("add",left=q,right=kp)
    return nat.universe(1,nodes),refs[q],rhs


def summation_certificate(u,p,q,scale=1):
    u=_problem(u,p,q,scale)
    r,l,h=_recurrence(u,p,q,scale)
    cert=certify(r,l,h)
    base=nat.values(u,[0])[q]
    return {"version":"nat-telescoping/v1","universe":_digest(u),"summand":p,
            "closed_form":q,"scale":scale,"base":format(base,"x"),
            "recurrence":cert,"status":"telescoping" if base==0 and cert["status"]=="identity"
            else "conditions_failed"}


def verify_summation(u,p,q,scale,c):
    try:
        u=_problem(u,p,q,scale)
        r,l,h=_recurrence(u,p,q,scale)
        if (type(c) is not dict or set(c)!={"version","universe","summand","closed_form",
                                          "scale","base","recurrence","status"}
                or c["version"]!="nat-telescoping/v1" or c["universe"]!=_digest(u)
                or c["summand"]!=p or c["closed_form"]!=q or c["scale"]!=scale
                or not verify(r,l,h,c["recurrence"])):
            return False
        base=nat.values(u,[0])[q]
        return c["base"]==format(base,"x") and c["status"]==(
            "telescoping" if base==0 and c["recurrence"]["status"]=="identity"
            else "conditions_failed")
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def summation_graph(u,p,q,scale=1):
    """Exact universal Lean goal, with a bound summation index."""
    u=_problem(u,p,q,scale)
    nodes=[]
    def emit(op,**kw):
        nodes.append({"op":op,**kw})
        return len(nodes)-1
    typ=emit("const",name="Nat")
    n=emit("var",binder=0)
    i=emit("var",binder=1)
    add=emit("const",name="HAdd.hAdd")
    mul=emit("const",name="HMul.hMul")
    def terms(variable):
        refs=[]
        for b in u["nodes"]:
            op=b["op"]
            if op=="var":
                x=variable
            elif op=="nat":
                x=emit("nat",value=b["value"])
            else:
                x=emit("app",fn=add if op=="add" else mul,
                       args=[refs[b["left"]],refs[b["right"]]])
            refs.append(x)
        return refs
    pn=terms(i)[p]
    qn=terms(n)[q]
    f=emit("lambda",binder=1,domain=typ,body=pn)
    range_=emit("const",name="Finset.range")
    bound=emit("app",fn=range_,args=[n])
    sum_=emit("const",name="Finset.sum")
    total=emit("app",fn=sum_,args=[bound,f])
    k=emit("nat",value=scale)
    lhs=emit("app",fn=mul,args=[k,total])
    eq=emit("eq",left=lhs,right=qn)
    root=emit("forall",binder=0,domain=typ,body=eq)
    g={"nodes":nodes,"root":root}
    _contract(MATHLIB_PROFILE,g)
    return g


def prove_summation(memory,u,p,q,scale,certificate):
    """Submit the universal finite-partial-sum formula to pinned Lean."""
    if not verify_summation(u,p,q,scale,certificate) or certificate["status"]!="telescoping":
        raise ValueError("checked telescoping conditions required")
    goal=summation_graph(u,p,q,scale)
    rid=memory.admit(goal,{"kind":"strategy","strategy":"nat_sum_induction"},
                     profile=MATHLIB_PROFILE)
    return {"status":"kernel_checked","proof":rid,"goal":_contract(MATHLIB_PROFILE,goal)["id"]}
