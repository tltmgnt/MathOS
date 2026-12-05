"""Data-only translation of rational preordering witnesses into Lean goals.

The kernel checks the exact universal implication, every weighted-square
sign and the polynomial identity. A Python replay alone is not admission.
"""
from fractions import Fraction as Q
from mathos.research import semialgebraic_certificates as s
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research import real_algebraic_qe as sturm
from mathos.research.analytic_intervals import unpack


class _Graph:
    def __init__(self,n):
        self.nodes=[]
        self.real=self.const("Real")
        self.x=[self.node("var",binder=i) for i in range(n)]

    def node(self,op,**kw):
        i=len(self.nodes)
        self.nodes.append({"op":op,**kw})
        return i

    def const(self,name):
        return self.node("const",name=name)

    def app(self,name,*args):
        return self.node("app",fn=self.const(name),args=list(args))

    def nat(self,n):
        return self.node("nat",value=n)

    def num(self,a):
        def cast(n):
            return self.node("ascribe",left=self.app("Nat.cast",self.nat(n)),right=self.real)
        z=cast(abs(a.numerator))
        if a.denominator!=1:
            z=self.app("HDiv.hDiv",z,cast(a.denominator))
        return self.app("Neg.neg",z) if a<0 else z

    def polynomial(self,f):
        result=self.num(Q(0))
        for k,a in sorted(f.items()):
            term=self.num(a)
            for x,e in zip(self.x,k):
                if e:
                    term=self.app("HMul.hMul",term,self.app("HPow.hPow",x,self.nat(e)))
            result=self.app("HAdd.hAdd",result,term)
        return result

    def finish(self,root):
        for i in reversed(range(len(self.x))):
            root=self.node("forall",binder=i,domain=self.real,body=root)
        return {"nodes":self.nodes,"root":root}


def _num(a):
    a=Q(a)
    def cast(n):
        return "(Nat.cast ("+str(n)+" : Nat) : ℝ)"
    z=cast(abs(a.numerator))
    if a.denominator!=1:
        z="("+z+" / "+cast(a.denominator)+")"
    return "(-"+z+")" if a<0 else z


def _poly(f):
    z=_num(0)
    for k,a in sorted(f.items()):
        term=_num(a)
        for i,e in enumerate(k):
            if e:
                term="("+term+" * (v"+str(i)+" ^ ("+str(e)+" : Nat)))"
        z="("+z+" + "+term+")"
    return z


def _read_certificate(c):
    if type(c) is not dict or c.get("status") not in ("nonnegative_on_set","infeasible"):
        raise ValueError("successful preordering certificate required")
    n=c["dimension"]
    def decode(f):
        return [{"powers":t["powers"],"coefficient":str(unpack(t["coefficient"]))} for t in f]
    g,h,f=[decode(t) for t in c["inequalities"]],[decode(t) for t in c["equalities"]],decode(c["target"])
    if not s.replay(n,g,h,f,c):
        raise ValueError("preordering replay failed")
    return n,[p.read(t,n) for t in g],[p.read(t,n) for t in h],p.read(f,n)


def translate(c):
    """Return exact UMIR goal and reviewed generated proof, not a proof claim."""
    n,g,h,f=_read_certificate(c)
    G=_Graph(n)
    root=G.app("LE.le",G.num(Q(0)),G.polynomial(f))
    premises=[G.app("LE.le",G.num(Q(0)),G.polynomial(t)) for t in g]
    premises += [G.node("eq",left=G.polynomial(t),right=G.num(Q(0))) for t in h]
    for premise in reversed(premises):
        root=G.node("arrow",left=premise,right=root)
    graph=G.finish(root)
    names=["v"+str(i) for i in range(n)]+["hg"+str(i) for i in range(len(g))]+["hh"+str(i) for i in range(len(h))]
    steps=["intro "+" ".join(names)] if names else []
    # Use typed rational expressions and fixed proof combinators only.
    for i,t in enumerate(g):
        steps.append("change 0 ≤ "+_poly(t)+" at hg"+str(i))
    for i,t in enumerate(h):
        steps.append("change "+_poly(t)+" = 0 at hh"+str(i))
    steps.append("change 0 ≤ "+_poly(f))
    terms=[]
    proofs=[]
    for block in c["blocks"]:
        keys=[tuple(k) for k in block["monomials"]]
        ldl=block["ldl"]
        L=[[unpack(t) for t in row] for row in ldl["L"]["entries"]]
        for j,w in enumerate(map(unpack,ldl["D"])):
            if not w:
                continue
            square={k:L[i][j] for i,k in enumerate(keys) if L[i][j]}
            term="("+_num(w)+" * ("+_poly(square)+")^2)"
            proof="(mul_nonneg (by norm_num : 0 ≤ "+_num(w)+") (sq_nonneg "+_poly(square)+"))"
            for i in block["constraints"]:
                term="("+term+" * "+_poly(g[i])+")"
                proof="(mul_nonneg "+proof+" hg"+str(i)+")"
            terms.append(term)
            proofs.append(proof)
    total="(0 : ℝ)"
    proof="(le_refl (0 : ℝ))"
    for term,pr in zip(terms,proofs):
        total="("+total+" + "+term+")"
        proof="(add_nonneg "+proof+" "+pr+")"
    rhs=total
    for i,t in enumerate(c["multipliers"]):
        rhs="("+rhs+" + "+_poly(p.read(t,n))+" * "+_poly(h[i])+")"
    steps.append("have identity : "+_poly(f)+" = "+rhs+" := by ring")
    steps.append("have nonnegative : 0 ≤ "+total+" := "+proof)
    if h:
        steps.append("have reduced : "+_poly(f)+" = "+total+" := by")
        steps.append("  calc")
        steps.append("    "+_poly(f)+" = "+rhs+" := identity")
        steps.append("    _ = "+total+" := by simp only ["+", ".join("hh"+str(i) for i in range(len(h)))+", mul_zero, add_zero]")
        steps.append("exact le_trans nonnegative (le_of_eq reduced.symm)")
    else:
        steps.append("exact le_trans nonnegative (le_of_eq identity.symm)")
    return graph,"by\n  "+"\n  ".join(steps)


def sturm_identities(polynomial):
    """Exact universal recurrence equalities for the normalized Sturm chain.

    These are ring obligations, not a proof of the Sturm root-count theorem.
    """
    f=sturm.read(polynomial)
    if not f:
        raise ValueError("nonzero polynomial required")
    u=sturm._squarefree(f)
    chain=sturm._sturm(u)
    graphs=[]
    for first,middle,last in zip(chain,chain[1:],chain[2:]):
        quotient,remainder=sturm._divrem(first,middle)
        if not remainder:
            raise ArithmeticError("invalid nonterminal Sturm remainder")
        scale=-remainder[max(remainder)]/last[max(last)]
        if scale<=0 or remainder!=sturm._scale(last,-scale):
            raise ArithmeticError("invalid Sturm normalization")
        G=_Graph(1)
        lift=lambda t:{(k,):v for k,v in t.items()}
        left=G.polynomial(lift(first))
        right=G.app("HSub.hSub",G.app("HMul.hMul",G.polynomial(lift(quotient)),G.polynomial(lift(middle))),
                    G.app("HMul.hMul",G.num(scale),G.polynomial(lift(last))))
        graphs.append(G.finish(G.node("eq",left=left,right=right)))
    return graphs


def admit(memory,c):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(c)
    return memory.admit(graph,{"kind":"preordering","certificate":c},profile=MATHLIB_PROFILE)


def admit_sturm(memory,polynomial):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    return [memory.admit(g,{"kind":"strategy","strategy":"ring"},profile=MATHLIB_PROFILE)
            for g in sturm_identities(polynomial)]


def sturm_endpoint_goals(polynomial,points):
    """Closed exact sign propositions for every chain term at each rational point.

    The signs are computed by the domain engine but proved independently
    by norm_num on real expressions, not asserted as hypotheses.
    """
    from mathos.research.analytic_intervals import rational
    f=sturm.read(polynomial)
    if not f or type(points) is not list:
        raise ValueError("nonzero polynomial and rational point list required")
    chain=sturm._sturm(sturm._squarefree(f))
    goals=[]
    for raw in points:
        x=rational(raw)
        for term in chain:
            G=_Graph(0)
            value=G.num(Q(0))
            for k,z in sorted(term.items()):
                v=G.app("HMul.hMul",G.num(z),G.app("HPow.hPow",G.num(x),G.nat(k)))
                value=G.app("HAdd.hAdd",value,v)
            zero=G.num(Q(0))
            sign=sturm._sign(sturm._eval(term,x))
            root=(G.app("LT.lt",zero,value) if sign>0 else
                  G.app("LT.lt",value,zero) if sign<0 else
                  G.node("eq",left=value,right=zero))
            goals.append(G.finish(root))
    return goals


def admit_sturm_endpoints(memory,polynomial,points):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    return [memory.admit(g,{"kind":"strategy","strategy":"normalize_numbers"},profile=MATHLIB_PROFILE)
            for g in sturm_endpoint_goals(polynomial,points)]
