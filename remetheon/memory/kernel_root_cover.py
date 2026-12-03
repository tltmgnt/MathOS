"""Proof-producing real-root covers using Sturm proposals and Bernstein proofs.

Sturm discovers the intervals; Lean proves coverage, existence and uniqueness
without trusting a Sturm count. All generated source comes from exact data.
"""
from fractions import Fraction as Q
from itertools import product
from math import comb, prod

from mathos.research import real_algebraic_qe as a
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import pack,unpack
from remetheon.memory.kernel_algebraic import _Graph,_num,_poly


def _lift(f):
    return {(k,):z for k,z in f.items()}


def _shift(f,lower):
    n=len(lower)
    out={}
    for k,z in f.items():
        for j in product(*(range(e+1) for e in k)):
            c=z*prod(comb(e,i)*l**(e-i) for e,i,l in zip(k,j,lower))
            if c:
                out[j]=out.get(j,Q(0))+c
    return {k:z for k,z in out.items() if z}


def _bernstein(f,box):
    """Exact tensor Bernstein coefficients on a nondegenerate rational box."""
    n=len(box)
    if any(l>=r for l,r in box):
        raise ValueError("nondegenerate box required")
    degrees=tuple(max((k[i] for k in f),default=0) for i in range(n))
    widths=[r-l for l,r in box]
    shifted=_shift(f,[l for l,r in box])
    coefficients={}
    for i in product(*(range(d+1) for d in degrees)):
        coefficients[i]=sum((z*prod(w**k_j*Q(comb(i_j,k_j),comb(d,k_j))
                              for w,k_j,i_j,d in zip(widths,k,i,degrees))
                              for k,z in shifted.items()
                              if all(k_j<=i_j for k_j,i_j in zip(k,i))),Q(0))
    return degrees,coefficients


def _positive_box(f,box,sign):
    d,B=_bernstein(p.scale(f,sign),box)
    m=min(B.values())/2
    if m<=0:
        return None
    widths=[r-l for l,r in box]
    terms=[]
    for k,z in sorted(B.items()):
        w=(z-m)*prod(Q(comb(e,i))/r**e for e,i,r in zip(d,k,widths))
        if w:
            terms.append({"powers":list(k),"weight":pack(w)})
    return {"box":[[pack(l),pack(r)] for l,r in box],"sign":sign,
            "degrees":list(d),"margin":pack(m),"terms":terms}


def _divided_difference(u):
    # (u(y)-u(x))/(y-x), including its polynomial extension to x=y.
    return {(k-1-i,i):z for k,z in u.items() if k for i in range(k)}


def _ray(u,B,direction):
    # Substitute x=direction*(B+t), t>=0.
    shifted=_shift(_lift({k:z*direction**k for k,z in u.items()}),[B])
    sign=a._sign(a._eval(u,direction*B))
    if not sign or any(sign*z<0 for z in shifted.values()):
        return None
    constant=sign*shifted.get((0,),Q(0))
    if constant<=0:
        return None
    margin=constant/2
    terms={k:sign*z for k,z in shifted.items()}
    terms[(0,)]=constant-margin
    return {"direction":direction,"bound":pack(B),"sign":sign,
            "margin":pack(margin),"terms":p.rows(terms,True)}


def _gaps(u,B,intervals):
    # Finite partition of each compact root-free gap. Zero-length
    # gaps need only an exact nonzero endpoint evaluation.
    previous=-B
    out=[]
    for l,r in intervals+[(B,B)]:
        todo=[(previous,l)]
        pieces=[]
        while todo:
            x,y=todo.pop()
            sign=a._sign(a._eval(u,x))
            if not sign:
                raise ArithmeticError("gap endpoint is a root")
            if x==y:
                pieces.append({"point":pack(x),"sign":sign})
                continue
            cert=_positive_box(_lift(u),[(x,y)],sign)
            if cert is None:
                m=(x+y)/2
                todo.extend([(m,y),(x,m)])
            else:
                pieces.append(cert)
        out.append(pieces)
        previous=r
    return out


def discover(polynomial,bits=8):
    """Generate sufficient root-cover evidence with no fixed refinement cap."""
    a._bits(bits)
    f=a.read(polynomial)
    if not f:
        raise ValueError("zero polynomial has infinitely many roots")
    u=a._squarefree(f)
    B=a._bound(u)
    while _ray(u,B,-1) is None or _ray(u,B,1) is None:
        B*=2
    dd=_divided_difference(u)
    precision=bits
    while True:
        intervals=a._isolate(u,precision)
        local=[]
        for l,r in intervals:
            sign=a._sign(a._eval(u,r))
            if not sign or a._sign(a._eval(u,l))!=-sign:
                break
            cert=_positive_box(dd,[(l,r),(l,r)],sign)
            if cert is None:
                break
            local.append(cert)
        if len(local)==len(intervals):
            break
        precision*=2
    m=1
    power=u
    q,rem=a._divrem(power,f)
    while rem:
        power=a._mul(power,u)
        m+=1
        q,rem=a._divrem(power,f)
    return {"version":"bernstein-root-cover/v1","polynomial":a.rows(f),
            "squarefree":a.rows(u),"factor":a.rows(a._exact_div(f,u)),
            "power":m,"reverse_factor":a.rows(q),"bits":bits,
            "bound":pack(B),"rays":[_ray(u,B,-1),_ray(u,B,1)],
            "intervals":[[pack(l),pack(r)] for l,r in intervals],
            "differences":local,"gaps":_gaps(u,B,intervals)}


def _proof_sum(terms):
    total="(0 : ℝ)"
    proof="(le_refl (0 : ℝ))"
    for term,h in terms:
        total="("+total+" + "+term+")"
        proof="(add_nonneg "+proof+" "+h+")"
    return total,proof


def _positive_proof(name,expression,sign,margin,terms,binders,premises):
    if margin<=0 or sign not in (-1,1):
        raise ValueError("strict positive margin required")
    total,proof=_proof_sum(terms)
    lhs="("+_num(sign)+" * "+expression+")"
    head="have "+name+" : "+binders+premises+"0 < "+lhs+" := by"
    names=" ".join("v"+str(i) for i in range(binders.count(": ℝ")))
    # Premise names are fixed by the caller, not supplied text.
    return [head,"  intro "+names+(" "+" ".join(
                "h"+str(i) for i in range(premises.count("→"))) if premises else ""),
            "  have hid : "+lhs+" = "+_num(margin)+" + "+total+" := by ring",
            "  have hn : 0 ≤ "+total+" := "+proof,
            "  have hm : 0 < "+_num(margin)+" := by norm_num",
            "  rw [hid]", "  exact add_pos_of_pos_of_nonneg hm hn"]


def _box_proof(name,expression,cert):
    box=[tuple(map(unpack,t)) for t in cert["box"]]
    n=len(box)
    d=cert["degrees"]
    terms=[]
    for t in cert["terms"]:
        k=t["powers"]
        w=unpack(t["weight"])
        term=_num(w)
        proof="(by norm_num : 0 ≤ "+term+")"
        for j,(i,e,(l,r)) in enumerate(zip(k,d,box)):
            for exponent,base,ineq in ((i,"(v"+str(j)+" - "+_num(l)+")","h"+str(2*j)),
                                       (e-i,"("+_num(r)+" - v"+str(j)+")","h"+str(2*j+1))):
                if exponent:
                    term="("+term+" * "+base+"^("+str(exponent)+" : Nat))"
                    proof="(mul_nonneg "+proof+" (pow_nonneg (sub_nonneg.mpr "+ineq+") _))"
        terms.append((term,proof))
    binders="".join("∀ (v"+str(j)+" : ℝ), " for j in range(n))
    premises="".join(_num(l)+" ≤ v"+str(j)+" → v"+str(j)+" ≤ "+_num(r)+" → "
                     for j,(l,r) in enumerate(box))
    return _positive_proof(name,expression,cert["sign"],unpack(cert["margin"]),terms,binders,premises)


def _ray_proof(name,expression,cert):
    B=unpack(cert["bound"])
    direction=cert["direction"]
    base="(v0 - "+_num(B)+")" if direction==1 else "("+_num(-B)+" - v0)"
    premise=_num(B)+" ≤ v0 → " if direction==1 else "v0 ≤ "+_num(-B)+" → "
    terms=[]
    for t in cert["terms"]:
        w=unpack(t["coefficient"])
        e=t["powers"][0]
        term=_num(w)
        proof="(by norm_num : 0 ≤ "+term+")"
        if e:
            term="("+term+" * "+base+"^("+str(e)+" : Nat))"
            proof="(mul_nonneg "+proof+" (pow_nonneg (sub_nonneg.mpr h0) _))"
        terms.append((term,proof))
    return _positive_proof(name,expression,cert["sign"],unpack(cert["margin"]),terms,
                           "∀ (v0 : ℝ), ",premise)


def _inside(l,r,x):
    return "("+_num(l)+" < "+x+" ∧ "+x+" < "+_num(r)+")"


def _or(parts):
    result="False"
    for t in reversed(parts):
        result="("+t+" ∨ "+result+")"
    return result


def _at(f,i):
    return _poly({(0,)*i+(k,):z for k,z in f.items()})


def _graph(f,intervals,decision):
    G=_Graph(2)
    zero=G.num(Q(0))
    def root(i):
        return G.node("eq",left=G.polynomial({(k,0) if i==0 else (0,k):z for k,z in f.items()}),right=zero)
    def inside(i,l,r):
        return G.node("and",left=G.app("LT.lt",G.num(l),G.x[i]),
                      right=G.app("LT.lt",G.x[i],G.num(r)))
    def binder(op,i,body):
        return G.node(op,binder=i,domain=G.real,body=body)
    if decision:
        prop=binder("exists",0,root(0))
        if not intervals:
            prop=G.node("not",arg=prop)
        return {"nodes":G.nodes,"root":prop}
    region=G.const("False")
    for l,r in reversed(intervals):
        region=G.node("or",left=inside(0,l,r),right=region)
    coverage=binder("forall",0,G.node("arrow",left=root(0),right=region))
    exists=[]
    for l,r in intervals:
        uniqueness=G.node("eq",left=G.x[1],right=G.x[0])
        uniqueness=G.node("arrow",left=root(1),right=uniqueness)
        uniqueness=G.node("arrow",left=inside(1,l,r),right=uniqueness)
        body=G.node("and",left=root(0),right=binder("forall",1,uniqueness))
        exists.append(binder("exists",0,G.node("and",left=inside(0,l,r),right=body)))
    goal=G.const("True")
    for t in reversed([coverage]+exists):
        goal=G.node("and",left=t,right=goal)
    return {"nodes":G.nodes,"root":goal}


def translate(c,decision=False):
    """Render a complete root-cover theorem (or closed root-existence decision).

    Recompute deterministic witness data; the kernel independently proves
    every identity, sign, existence, uniqueness and coverage statement.
    """
    if type(decision) is not bool or type(c) is not dict or c.get("version")!="bernstein-root-cover/v1":
        raise ValueError("invalid root certificate")
    # Validate using the original finite data, not an unbounded discovery retry.
    f=a.read(c["polynomial"])
    u=a.read(c["squarefree"])
    factor=a.read(c["factor"])
    reverse=a.read(c["reverse_factor"])
    m=c["power"]
    bits=c["bits"]
    a._bits(bits)
    if not f or not u or type(m) is not int or m<1 or a._mul(u,factor)!=f:
        raise ValueError("invalid squarefree factor identity")
    # Reject invalid reverse identities before invoking Lean. The kernel
    # independently checks this identity in the generated proof.
    if p.power(_lift(u),m,1)!=_lift(a._mul(f,reverse)):
        raise ValueError("invalid reverse power identity")
    B=unpack(c["bound"])
    if B<=0 or c["rays"]!=[_ray(u,B,-1),_ray(u,B,1)] or any(t is None for t in c["rays"]):
        raise ValueError("invalid ray certificate")
    intervals=[tuple(map(unpack,t)) for t in c["intervals"]]
    dd=_divided_difference(u)
    if len(c["differences"])!=len(intervals) or len(c["gaps"])!=len(intervals)+1:
        raise ValueError("invalid partition")
    previous=-B
    for i,(l,r) in enumerate(intervals+[(B,B)]):
        if not previous<=l<=r<=B:
            raise ValueError("unordered intervals")
        end=previous
        if not c["gaps"][i]:
            raise ValueError("missing gap evidence")
        for gap in c["gaps"][i]:
            if "point" in gap:
                x=unpack(gap["point"])
                sign=a._sign(a._eval(u,x))
                if x!=end or not sign or gap!={"point":pack(x),"sign":sign}:
                    raise ValueError("invalid singleton gap")
            else:
                x,y=map(unpack,gap["box"][0])
                if x!=end or not x<y<=l or gap!=_positive_box(_lift(u),[(x,y)],a._sign(a._eval(u,x))):
                    raise ValueError("invalid gap box")
                end=y
        if end!=l:
            raise ValueError("gap not covered")
        if i<len(intervals):
            sign=a._sign(a._eval(u,r))
            if (not l<r or r-l>Q(1,1<<bits) or not sign or a._sign(a._eval(u,l))!=-sign
                    or c["differences"][i]!=_positive_box(dd,[(l,r),(l,r)],sign)
                    or c["differences"][i] is None):
                raise ValueError("invalid root interval evidence")
        previous=r
    F,U=_at(f,0),_at(u,0)
    steps=["have root_equiv : ∀ (v0 : ℝ), "+F+" = 0 ↔ "+U+" = 0 := by",
           "  intro v0",
           "  have h1 : "+F+" = "+U+" * "+_at(factor,0)+" := by ring",
           "  have h2 : ("+U+")^("+str(m)+" : Nat) = "+F+" * "+_at(reverse,0)+" := by ring",
           "  constructor",
           "  · intro hf",
           "    have hp : ("+U+")^("+str(m)+" : Nat) = 0 := by rw [h2, hf, zero_mul]",
           "    by_contra hn",
           "    exact (pow_ne_zero _ hn) hp",
           "  · intro hu",
           "    rw [h1, hu, zero_mul]"]
    steps+=_ray_proof("left_ray",U,c["rays"][0])
    steps+=_ray_proof("right_ray",U,c["rays"][1])
    for i,group in enumerate(c["gaps"]):
        for j,gap in enumerate(group):
            if "point" not in gap:
                steps+=_box_proof("gap"+str(i)+"_"+str(j),U,gap)
    regions=[_inside(l,r,"v0") for l,r in intervals]
    steps+=["have coverage : ∀ (v0 : ℝ), "+F+" = 0 → "+_or(regions)+" := by",
            "  intro v0 hf","  have hu := (root_equiv v0).mp hf",
            "  by_cases hl : v0 ≤ "+_num(-B),
            "  · have hs := left_ray v0 hl","    rw [hu, mul_zero] at hs",
            "    exact (lt_irrefl _ hs).elim"]
    for i,group in enumerate(c["gaps"]):
        for j,gap in enumerate(group):
            name="g"+str(i)+"_"+str(j)
            if "point" in gap:
                x=unpack(gap["point"])
                steps+=["  by_cases "+name+" : v0 ≤ "+_num(x),
                        "  · have he : v0 = "+_num(x)+" := by linarith",
                        "    rw [he] at hu","    norm_num at hu"]
            else:
                x,y=map(unpack,gap["box"][0])
                steps+=["  by_cases "+name+" : v0 ≤ "+_num(y),
                        "  · have hs := gap"+str(i)+"_"+str(j)+" v0 (by linarith) "+name,
                        "    rw [hu, mul_zero] at hs","    exact (lt_irrefl _ hs).elim"]
        if i<len(intervals):
            l,r=intervals[i]
            witness="Or.inl ⟨by linarith, hr"+str(i)+"⟩"
            for _ in range(i):
                witness="Or.inr ("+witness+")"
            steps+=["  by_cases hr"+str(i)+" : v0 < "+_num(r),"  · exact "+witness]
    steps+=["  have hs := right_ray v0 (by linarith)","  rw [hu, mul_zero] at hs",
            "  exact (lt_irrefl _ hs).elim"]
    for i,(l,r) in enumerate(intervals):
        name="diff"+str(i)
        steps+=_box_proof(name,_poly(dd),c["differences"][i])
        F1,U1=_at(f,1),_at(u,1)
        target="∃ (v0 : ℝ), "+_inside(l,r,"v0")+" ∧ "+F+" = 0 ∧ ∀ (v1 : ℝ), "+_inside(l,r,"v1")+" → "+F1+" = 0 → v1 = v0"
        lnum,rnum=_num(l),_num(r)
        sg=c["differences"][i]["sign"]
        steps+=["have root"+str(i)+" : "+target+" := by",
                "  let F : ℝ → ℝ := fun v0 => "+U,
                "  have hc : Continuous F := by dsimp [F]; fun_prop",
                "  have hab : "+lnum+" ≤ "+rnum+" := by norm_num",
                "  have hL : "+("F "+lnum+" < 0" if sg==1 else "0 < F "+lnum)+" := by norm_num [F]",
                "  have hR : "+("0 < F "+rnum if sg==1 else "F "+rnum+" < 0")+" := by norm_num [F]",
                "  have hmem : (0 : ℝ) ∈ F '' Set.Icc "+lnum+" "+rnum+" := by",
                "    apply "+("intermediate_value_Icc" if sg==1 else "intermediate_value_Icc'")+" hab hc.continuousOn",
                "    exact ⟨le_of_lt "+("hL" if sg==1 else "hR")+", le_of_lt "+("hR" if sg==1 else "hL")+"⟩",
                "  obtain ⟨v0, hv, hz⟩ := hmem",
                "  have hlo : "+lnum+" < v0 := by",
                "    by_contra! hn",
                "    have he : v0 = "+lnum+" := le_antisymm hn hv.1",
                "    have hf : F "+lnum+" = 0 := by simpa only [he] using hz",
                "    linarith only [hf, hL]",
                "  have hhi : v0 < "+rnum+" := by",
                "    by_contra! hn",
                "    have he : v0 = "+rnum+" := le_antisymm hv.2 hn",
                "    have hf : F "+rnum+" = 0 := by simpa only [he] using hz",
                "    linarith only [hf, hR]",
                "  have hu : "+U+" = 0 := hz",
                "  refine ⟨v0, ⟨hlo,hhi⟩, (root_equiv v0).mpr hu, ?_⟩",
                "  intro v1 hv1 hf1",
                "  have hu1 := (root_equiv v1).mp hf1",
                "  have hd := "+name+" v0 v1 (le_of_lt hlo) (le_of_lt hhi) (le_of_lt hv1.1) (le_of_lt hv1.2)",
                "  have hid : "+U1+" - "+U+" = (v1-v0) * "+_poly(dd)+" := by ring",
                "  rw [hu1, hu, sub_self] at hid",
                "  rcases mul_eq_zero.mp hid.symm with he | he",
                "  · exact sub_eq_zero.mp he",
                "  · rw [he, mul_zero] at hd",
                "    exact (lt_irrefl _ hd).elim"]
    if decision:
        if intervals:
            steps+=["obtain ⟨x, _, hx, _⟩ := root0","exact ⟨x,hx⟩"]
        else:
            steps+=["rintro ⟨x,hx⟩","exact coverage x hx"]
    else:
        proof="True.intro"
        for name in reversed(["coverage"]+["root"+str(i) for i in range(len(intervals))]):
            proof="And.intro "+name+" ("+proof+")"
        steps.append("exact "+proof)
    return _graph(f,intervals,decision),"by\n  "+"\n  ".join(steps)


def admit(memory,certificate,*,decision=False):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(certificate,decision)
    return memory.admit(graph,{"kind":"root_cover","certificate":certificate,"decision":decision},
                        profile=MATHLIB_PROFILE)
