"""Dependent-hom Yoneda propositions, independently kernel checked.

The presheaf action is explicitly contravariant. Object, hom and value
universe levels are independent numerals. Theorems are conditional on
the displayed laws, not on a Python assertion that a category exists.
"""
from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import kernel_composition as c

KINDS = ("representable","reconstruction","naturality","evaluation")


def goal(kind,object_level=0,hom_level=0,value_level=0):
    if kind not in KINDS or any(type(n) is not int or n<0 for n in (object_level,hom_level,value_level)):
        raise ValueError("invalid Yoneda theorem or explicit universe levels")
    if kind=="representable" and value_level!=hom_level:
        raise ValueError("representable values have the hom universe")
    g = k.Graph()
    U,V,W = [g.node("type",level=n) for n in (object_level,hom_level,value_level)]
    O,H,I,C = [g.var() for _ in range(4)]
    eq = lambda x,y:g.binary("eq",x,y)
    arrow = lambda x,y:g.binary("arrow",x,y)
    hom = lambda x,y:g.app(H,x,y)
    ident = lambda x:g.app(I,x)
    comp = lambda x,y,z,f,h:g.app(C,x,y,z,f,h)
    def bind(op,vs,body):
        for v,domain in reversed(vs):
            body = g.bind(op,v,domain,body)
        return body
    def all(vs,body):
        return bind("forall",vs,body)
    def exists(vs,body):
        return bind("exists",vs,body)
    x,y,z = [g.var() for _ in range(3)]
    params = [(O,U),(H,arrow(O,arrow(O,V))),
              (I,all([(x,O)],hom(x,x))),
              (C,all([(x,O),(y,O),(z,O)],arrow(hom(x,y),arrow(hom(y,z),hom(x,z)))))]
    f = g.var()
    right = all([(x,O),(y,O),(f,hom(x,y))],eq(comp(x,y,y,f,ident(y)),f))
    left = all([(x,O),(y,O),(f,hom(x,y))],eq(comp(x,x,y,ident(x),f),f))
    A = g.var()
    if kind=="representable":
        B,tau = g.var(),g.var()
        params += [(A,O),(B,O),(tau,all([(x,O)],arrow(hom(x,A),hom(x,B))))]
        apply = lambda x,f:g.app(tau,x,f)
        x,y,f,h = [g.var() for _ in range(4)]
        natural = all([(x,O),(y,O),(f,hom(x,y)),(h,hom(y,A))],
                      eq(apply(x,comp(x,y,A,f,h)),comp(x,y,B,f,apply(y,h))))
        u,v = g.var(),g.var()
        def represents(w):
            X,p = g.var(),g.var()
            return all([(X,O),(p,hom(X,A))],eq(apply(X,p),comp(X,A,B,p,w)))
        body = exists([(u,hom(A,B))],g.binary("and",represents(u),
                     all([(v,hom(A,B))],arrow(represents(v),eq(v,u)))))
        guards = [right,left,natural]
    else:
        P,R = g.var(),g.var()
        value = lambda x:g.app(P,x)
        act = lambda x,y,f,p:g.app(R,x,y,f,p)
        params += [(P,arrow(O,W)),(R,all([(x,O),(y,O)],arrow(hom(x,y),arrow(value(y),value(x))))),(A,O)]
        if kind=="reconstruction":
            tau = g.var()
            params.append((tau,all([(x,O)],arrow(hom(x,A),value(x)))))
            apply = lambda x,f:g.app(tau,x,f)
            x,y,f,h = [g.var() for _ in range(4)]
            natural = all([(x,O),(y,O),(f,hom(x,y)),(h,hom(y,A))],
                          eq(apply(x,comp(x,y,A,f,h)),act(x,y,f,apply(y,h))))
            X,p = g.var(),g.var()
            body = all([(X,O),(p,hom(X,A))],eq(apply(X,p),act(X,A,p,apply(A,ident(A)))))
            guards = [right,natural]
        elif kind=="naturality":
            p = g.var()
            params.append((p,value(A)))
            x,y,z,f,h,v = [g.var() for _ in range(6)]
            law = all([(x,O),(y,O),(z,O),(f,hom(x,y)),(h,hom(y,z)),(v,value(z))],
                      eq(act(x,z,comp(x,y,z,f,h),v),act(x,y,f,act(y,z,h,v))))
            x,y,f,h = [g.var() for _ in range(4)]
            body = all([(x,O),(y,O),(f,hom(x,y)),(h,hom(y,A))],
                       eq(act(x,A,comp(x,y,A,f,h),p),act(x,y,f,act(y,A,h,p))))
            guards = [law]
        else:
            p = g.var()
            params.append((p,value(A)))
            x,v = g.var(),g.var()
            law = all([(x,O),(v,value(x))],eq(act(x,x,ident(x),v),v))
            body = eq(act(A,A,ident(A),p),p)
            guards = [law]
    for guard in reversed(guards):
        body = arrow(guard,body)
    return g.finish(all(params,body))


def proof(graph,kind,object_level,hom_level,value_level):
    if graph!=goal(kind,object_level,hom_level,value_level):
        raise ValueError("Yoneda recipe targets a different goal")
    if kind=="representable":
        return ("exact (fun O H I C A B tau hr hl hn => "
                "Exists.intro (tau A (I A)) (And.intro "
                "(fun X f => Eq.trans (congrArg (tau X) (Eq.symm (hr X A f))) "
                "(hn X A f (I A))) "
                "(fun v hv => Eq.trans (Eq.symm (hl A B v)) (Eq.symm (hv A (I A))))))")
    if kind=="reconstruction":
        return ("exact (fun O H I C P R A tau hr hn X f => "
                "Eq.trans (congrArg (tau X) (Eq.symm (hr X A f))) (hn X A f (I A)))")
    if kind=="naturality":
        return "exact (fun O H I C P R A p hc X Y f h => hc X Y A f h p)"
    return "exact (fun O H I C P R A p hi => hi A p)"


def recipe(kind,object_level=0,hom_level=0,value_level=0):
    return {"kind":"kernel_compose","rule":"yoneda_abstract","property":kind,
            "levels":[object_level,hom_level,value_level]}


def admit(memory,kind,object_level=0,hom_level=0,value_level=0):
    return c.admit(memory,goal(kind,object_level,hom_level,value_level),
                   recipe(kind,object_level,hom_level,value_level))
