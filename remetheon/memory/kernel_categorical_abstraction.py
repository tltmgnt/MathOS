"""Explicit dependent-hom universal-property theorems.

The generated statements quantify objects, a hom family, identities and
typed composition at explicit universe levels. They are conditional on
the relevant laws; no arbitrary category instance is assumed or created.
"""
from remetheon.memory import kernel_invariant_theory as k
from remetheon.memory import kernel_composition as c

KINDS = ("terminal","initial","product","coproduct")


def goal(kind,object_level=0,hom_level=0):
    if kind not in KINDS or any(type(n) is not int or n<0 for n in (object_level,hom_level)):
        raise ValueError("unknown universal-property kind or invalid levels")
    dual = kind in ("initial","coproduct")
    binary = kind in ("product","coproduct")
    g = k.Graph()
    U,V = g.node("type",level=object_level),g.node("type",level=hom_level)
    O,H,I,C = [g.var() for _ in range(4)]
    arrow = lambda x,y:g.binary("arrow",x,y)
    eq = lambda x,y:g.binary("eq",x,y)
    And = lambda x,y:g.binary("and",x,y)
    hom = lambda x,y:g.app(H,x,y)
    oriented_hom = (lambda x,y:hom(y,x)) if dual else hom
    comp = (lambda x,y,z,f,h:g.app(C,z,y,x,h,f)) if dual else (lambda x,y,z,f,h:g.app(C,x,y,z,f,h))
    ident = lambda x:g.app(I,x)
    def bind(op,vs,body):
        for v,domain in reversed(vs):
            body = g.bind(op,v,domain,body)
        return body
    def all(vs,body):
        return bind("forall",vs,body)
    def exists(vs,body):
        return bind("exists",vs,body)
    x,y,z = [g.var() for _ in range(3)]
    htype = arrow(O,arrow(O,V))
    itype = all([(x,O)],hom(x,x))
    ctype = all([(x,O),(y,O),(z,O)],arrow(hom(x,y),arrow(hom(y,z),hom(x,z))))
    params = [(O,U),(H,htype),(I,itype),(C,ctype)]

    if binary:
        A,B,P,Q = [g.var() for _ in range(4)]
        p1,p2,q1,q2 = [g.var() for _ in range(4)]
        params += [(v,O) for v in (A,B,P,Q)]
        params += [(p1,oriented_hom(P,A)),(p2,oriented_hom(P,B)),
                   (q1,oriented_hom(Q,A)),(q2,oriented_hom(Q,B))]
        X,Y,Z,W = [g.var() for _ in range(4)]
        f,h,j = [g.var() for _ in range(3)]
        assoc = all([(v,O) for v in (X,Y,Z,W)] +
                    [(f,oriented_hom(X,Y)),(h,oriented_hom(Y,Z)),(j,oriented_hom(Z,W))],
                    eq(comp(X,Z,W,comp(X,Y,Z,f,h),j),
                       comp(X,Y,W,f,comp(Y,Z,W,h,j))))
        X,Y,f = [g.var() for _ in range(3)]
        unit = all([(X,O),(Y,O),(f,oriented_hom(X,Y))],
                   eq(comp(X,X,Y,ident(X),f),f))

        def universal(T,l,r):
            X,u,v,m,n = [g.var() for _ in range(5)]
            def mediates(w):
                return And(eq(comp(X,T,A,w,l),u),eq(comp(X,T,B,w,r),v))
            uniq = all([(n,oriented_hom(X,T))],arrow(mediates(n),eq(n,m)))
            return all([(X,O),(u,oriented_hom(X,A)),(v,oriented_hom(X,B))],
                       exists([(m,oriented_hom(X,T))],And(mediates(m),uniq)))
        guards = [assoc,unit,universal(P,p1,p2),universal(Q,q1,q2)]
    else:
        P,Q = g.var(),g.var()
        params += [(P,O),(Q,O)]
        def universal(T):
            X,m,n = [g.var() for _ in range(3)]
            return all([(X,O)],exists([(m,oriented_hom(X,T))],
                       all([(n,oriented_hom(X,T))],eq(n,m))))
        guards = [universal(P),universal(Q)]
    f,h = g.var(),g.var()
    result = exists([(f,oriented_hom(P,Q)),(h,oriented_hom(Q,P))],
                    And(eq(comp(P,Q,P,f,h),ident(P)),eq(comp(Q,P,Q,h,f),ident(Q))))
    for guard in reversed(guards):
        result = arrow(guard,result)
    return g.finish(all(params,result))


def proof(graph,kind,object_level,hom_level):
    if graph!=goal(kind,object_level,hom_level):
        raise ValueError("abstract categorical recipe targets a different graph")
    dual = kind in ("initial","coproduct")
    binary = kind in ("product","coproduct")
    # All source strings below are fixed templates, not caller input.
    def comp(x,y,z,f,h):
        return "(C "+(" ".join([z,y,x,h,f]) if dual else " ".join([x,y,z,f,h]))+")"
    if not binary:
        return ("exact (fun O H I C P Q hp hq => "
                "Exists.elim (hq P) (fun f hf => Exists.elim (hp Q) (fun g hg => "
                "Exists.intro f (Exists.intro g (And.intro "
                "(Exists.elim (hp P) (fun w hw => Eq.trans (hw "+comp("P","Q","P","f","g")+
                ") (Eq.symm (hw (I P))))) "
                "(Exists.elim (hq Q) (fun w hw => Eq.trans (hw "+comp("Q","P","Q","g","f")+
                ") (Eq.symm (hw (I Q))))))))))")
    def mediation(X,Y,f,h,hf,hg,l,r):
        parts = []
        for obj,leg,j in [("A",l,"1"),("B",r,"2")]:
            context = comp(X,Y,obj,f,"w")
            parts.append("(Eq.trans (ha "+X+" "+Y+" "+X+" "+obj+" "+f+" "+h+" "+leg+") "
                         "(Eq.trans (congrArg (fun w => "+context+") "+hg+".1."+j+") "+hf+".1."+j+"))")
        return "(And.intro "+" ".join(parts)+")"
    def uniqueness(X,Y,f,h,hf,hg,l,r,hyp):
        return ("(Exists.elim ("+hyp+" "+X+" "+l+" "+r+") (fun w hw => "
                "Eq.trans (hw.2 "+comp(X,Y,X,f,h)+" "+mediation(X,Y,f,h,hf,hg,l,r)+") "
                "(Eq.symm (hw.2 (I "+X+") (And.intro (hu "+X+" A "+l+") (hu "+X+" B "+r+"))))))")
    left = uniqueness("P","Q","f","g","hf","hg","p1","p2","hp")
    right = uniqueness("Q","P","g","f","hg","hf","q1","q2","hq")
    return ("exact (fun O H I C A B P Q p1 p2 q1 q2 ha hu hp hq => "
            "Exists.elim (hq P p1 p2) (fun f hf => Exists.elim (hp Q q1 q2) (fun g hg => "
            "Exists.intro f (Exists.intro g (And.intro "+left+" "+right+")))))")


def recipe(kind,object_level=0,hom_level=0):
    return {"kind":"kernel_compose","rule":"categorical_abstract",
            "property":kind,"levels":[object_level,hom_level]}


def admit(memory,kind,object_level=0,hom_level=0):
    return c.admit(memory,goal(kind,object_level,hom_level),recipe(kind,object_level,hom_level))
