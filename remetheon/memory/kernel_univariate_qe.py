"""Generate exact Lean proofs of closed univariate polynomial sign sentences.

Sturm/CAD proposes the sign table. The kernel checks a root cover, factor
identities, signs at roots, and constancy of signs on root-free intervals.
"""
from fractions import Fraction as Q
from mathos.research import real_algebraic_qe as a
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import unpack,pack
from remetheon.memory import kernel_root_cover as k
from remetheon.memory.kernel_algebraic import _Graph,_num


def _factor(f,u):
    m=1
    power=u
    q,r=a._divrem(power,f)
    while r:
        power=a._mul(power,u)
        m+=1
        q,r=a._divrem(power,f)
    return {"power":m,"quotient":a.rows(q)}


def _root_data(fs,u,intervals):
    records=[]
    for l,r in intervals:
        row=[]
        for f in fs:
            if not f:
                row.append({"sign":0,"kind":"zero"})
                continue
            sign=a._root_sign(f,u,l,r)
            if sign:
                cert=k._positive_box(k._lift(f),[(l,r)],sign)
                if cert is None:
                    return None
                row.append({"sign":sign,"kind":"strict","box":cert})
            else:
                g=a._gcd(f,u)
                q=a._exact_div(u,g)
                cert=k._positive_box(k._lift(q),[(l,r)],a._sign(a._eval(q,l)))
                if cert is None:
                    return None
                row.append({"sign":0,"kind":"factor","common":a.rows(g),
                            "union_quotient":a.rows(q),"quotient":a.rows(a._exact_div(f,g)),
                            "box":cert})
        records.append(row)
    return records


def discover(polynomials,formula,quantifier="exists",bits=8):
    if type(polynomials) is not list:
        raise ValueError("polynomial list required")
    a._bits(bits)
    fs=[a.read(f) for f in polynomials]
    a._formula(formula,len(fs))
    if quantifier not in ("exists","forall"):
        raise ValueError("invalid quantifier")
    u=a._union(fs)
    precision=bits
    while True:
        cover=k.discover(a.rows(u),precision)
        intervals=[tuple(map(unpack,t)) for t in cover["intervals"]]
        root_data=_root_data(fs,u,intervals)
        if root_data is not None:
            break
        precision*=2
    table=a._build(fs,formula,quantifier,bits,intervals)
    return {"version":"kernel-univariate-qe/v1","polynomials":[a.rows(f) for f in fs],
            "formula":table["formula"],"quantifier":quantifier,"bits":bits,
            "cover":cover,"root_data":root_data,
            "factors":[_factor(f,u) if f else None for f in fs],"table":table}


def _expr(f,x="v0"):
    return k._at(f,0).replace("v0",x)


def _atom(f,r):
    if r in (">",">="):
        return "(0 "+("<" if r==">" else "≤")+" "+f+")"
    if r=="!=":
        return "("+f+" ≠ 0)"
    return "("+f+" "+("≤" if r=="<=" else r)+" 0)"


def _and(parts):
    out="True"
    for part in reversed(parts):
        out="("+part+" ∧ "+out+")"
    return out


def _formula(fs,phi,x="v0"):
    return k._or([_and([_atom(_expr(fs[j],x),r) for j,r in clause]) for clause in phi])


def _graph(fs,phi,q,truth):
    G=_Graph(1)
    zero=G.num(Q(0))
    values=[G.polynomial(k._lift(f)) for f in fs]
    def atom(j,r):
        v=values[j]
        if r in ("=","!="):
            z=G.node("eq",left=v,right=zero)
            return z if r=="=" else G.node("not",arg=z)
        op="LT.lt" if r in ("<",">") else "LE.le"
        return G.app(op,zero,v) if r in (">",">=") else G.app(op,v,zero)
    root=G.const("False")
    for clause in reversed(phi):
        term=G.const("True")
        for j,r in reversed(clause):
            term=G.node("and",left=atom(j,r),right=term)
        root=G.node("or",left=term,right=root)
    root=G.node(q,binder=0,domain=G.real,body=root)
    if not truth:
        root=G.node("not",arg=root)
    return {"nodes":G.nodes,"root":root}


def _signed(f,s):
    return _atom(f,"=" if not s else ">" if s>0 else "<")


def _or_intro(i,proof):
    out="Or.inl ("+proof+")"
    for _ in range(i):
        out="Or.inr ("+out+")"
    return out


def _formula_proof(fs,phi,signs,x):
    """Proof from exact sign hypotheses named sg0, sg1, ... ."""
    truth=a._truth(signs,phi)
    def valid(j,r):
        return a._truth(signs,[[[j,r]]])
    def positive(j,r):
        h="sg"+str(j)
        s=signs[j]
        if r=="!=":
            return "(ne_of_gt "+h+")" if s>0 else "(ne_of_lt "+h+")"
        if r in ("<=",">="):
            return "(le_of_lt "+h+")" if s else "(le_of_eq "+(h if r=="<=" else h+".symm")+")"
        return h
    if truth:
        i=next(i for i,c in enumerate(phi) if all(valid(j,r) for j,r in c))
        proof="True.intro"
        for j,r in reversed(phi[i]):
            proof="And.intro "+positive(j,r)+" ("+proof+")"
        return ["exact "+_or_intro(i,proof)]
    out=["intro hphi"]
    for clause in phi:
        i=next(i for i,(j,r) in enumerate(clause) if not valid(j,r))
        j,r=clause[i]
        h="sg"+str(j)
        v="hc"+".2"*i+".1"
        out+=["rcases hphi with hc | hphi",
              "· have ha : "+_atom(_expr(fs[j],x),r)+" := "+v]
        if r=="!=":
            out+=["  exact ha "+h]
        else:
            out+=["  norm_num at ha "+h+" ⊢ <;> nlinarith only [ha, "+h+"]"]
    out+=["exact hphi"]
    return out


def _bounds(i,n,x):
    # i is sector index, roots are r0 ... r(n-1).
    return (["r"+str(i-1)+" < "+x] if i else [])+(
            [x+" < r"+str(i)] if i<n else [])


def _intro(prefix,body):
    return ["  "+line for line in body]


def _validate(c):
    if type(c) is not dict or c.get("version")!="kernel-univariate-qe/v1":
        raise ValueError("invalid univariate proof recipe")
    fs=[a.read(f) for f in c["polynomials"]]
    u=a._union(fs)
    cover=c["cover"]
    if a.read(cover["polynomial"])!=u:
        raise ValueError("cover targets a different root union")
    _,proof=k.translate(cover)
    intervals=[tuple(map(unpack,t)) for t in cover["intervals"]]
    table=a._build(fs,c["formula"],c["quantifier"],c["bits"],intervals)
    if table!=c["table"]:
        raise ValueError("sign table mismatch")
    data=_root_data(fs,u,intervals)
    if data is None or data!=c["root_data"] or len(c["factors"])!=len(fs):
        raise ValueError("root sign evidence mismatch")
    for f,record in zip(fs,c["factors"]):
        if not f:
            if record is not None:
                raise ValueError("zero polynomial must not have a factor witness")
        else:
            if type(record) is not dict or set(record)!={"power","quotient"}:
                raise ValueError("invalid factor witness")
            m=record["power"]
            if type(m) is not int or m<1 or p.power(k._lift(u),m,1)!=k._lift(a._mul(f,a.read(record["quotient"]))):
                raise ValueError("invalid union power identity")
    return fs,u,intervals,table,proof


# The intermediate value theorem implies sign constancy along a segment
# with no zero. The proof is generated locally and audited with the goal.
_SIGN_LEMMA = """have segment_sign : ∀ (F : ℝ → ℝ) (s x : ℝ), Continuous F → 0 < F s →
    (∀ z : ℝ, ((s ≤ z ∧ z ≤ x) ∨ (x ≤ z ∧ z ≤ s)) → F z ≠ 0) → 0 < F x := by
  intro F s x hc hs hn
  by_contra! hx
  by_cases h : s ≤ x
  · have hm : (0 : ℝ) ∈ F '' Set.Icc s x :=
      intermediate_value_Icc' h hc.continuousOn ⟨hx,le_of_lt hs⟩
    obtain ⟨z,hz,h0⟩ := hm
    exact hn z (Or.inl hz) h0
  · have h' : x ≤ s := le_of_lt (lt_of_not_ge h)
    have hm : (0 : ℝ) ∈ F '' Set.Icc x s :=
      intermediate_value_Icc h' hc.continuousOn ⟨hx,le_of_lt hs⟩
    obtain ⟨z,hz,h0⟩ := hm
    exact hn z (Or.inr hz) h0"""


def translate(c):
    fs,u,intervals,table,cover_proof=_validate(c)
    n=len(intervals)
    phi=c["formula"]
    q=c["quantifier"]
    U=_expr(u)
    # Reuse the reviewed local declarations from the root-cover generator.
    # Its final exact expression is replaced with the sign-cell derivation.
    lines=cover_proof.splitlines()
    if lines[0]!="by" or not lines[-1].startswith("  exact "):
        raise ArithmeticError("unexpected root cover proof template")
    steps=[line[2:] for line in lines[1:-1]]
    for i in range(n):
        steps+=["obtain ⟨r"+str(i)+", hr"+str(i)+", hz"+str(i)+", hu"+str(i)+"⟩ := root"+str(i)]
    # Root order and sample membership follow from rational interval bounds.
    for i in range(n):
        for j in range(i+1,n):
            steps+=["have ord"+str(i)+"_"+str(j)+" : r"+str(i)+" < r"+str(j)+
                    " := by linarith only [hr"+str(i)+".2, hr"+str(j)+".1]"]
    for j,(f,record) in enumerate(zip(fs,c["factors"])):
        if not f:
            continue
        F=_expr(f)
        m=record["power"]
        power="("+U+")^("+str(m)+" : Nat)"
        steps+=["have union_zero"+str(j)+" : ∀ (v0 : ℝ), "+F+" = 0 → "+U+" = 0 := by",
                "  intro v0 hf",
                "  have hid : "+power+" = "+F+" * "+_expr(a.read(record["quotient"]))+" := by ring",
                "  have hp : "+power+" = 0 := by rw [hid,hf,zero_mul]",
                "  by_contra hn","  exact (pow_ne_zero _ hn) hp"]
    steps+=_SIGN_LEMMA.splitlines()
    for i,cell in enumerate(table["cells"]):
        signs=cell["signs"]
        truth=cell["truth"]
        if i%2:
            rindex=i//2
            x="r"+str(rindex)
            for j,record in enumerate(c["root_data"][rindex]):
                if record["kind"]!="zero":
                    f=fs[j] if record["kind"]=="strict" else a.read(record["union_quotient"])
                    steps+=k._box_proof("rs"+str(i)+"_"+str(j),_expr(f),record["box"])
            target=_formula(fs,phi,x)
            steps+=["have cell"+str(i)+" : "+(target if truth else "¬ "+target)+" := by"]
            for j,record in enumerate(c["root_data"][rindex]):
                F=_expr(fs[j],x)
                head="  have sg"+str(j)+" : "+_signed(F,signs[j])+" := by"
                steps.append(head)
                if record["kind"]=="zero":
                    steps+=["    norm_num"]
                    continue
                steps+=["    have hs := rs"+str(i)+"_"+str(j)+" "+x+" (le_of_lt hr"+str(rindex)+".1) (le_of_lt hr"+str(rindex)+".2)"]
                if record["kind"]=="strict":
                    steps+=["    norm_num at hs ⊢ <;> nlinarith only [hs]"]
                else:
                    g=_expr(a.read(record["common"]),x)
                    v=_expr(a.read(record["union_quotient"]),x)
                    w=_expr(a.read(record["quotient"]),x)
                    steps+=["    have h1 : "+_expr(u,x)+" = "+g+" * "+v+" := by ring",
                            "    have hp : "+g+" * "+v+" = 0 := h1.symm.trans hz"+str(rindex),
                            "    have hq : "+v+" ≠ 0 := by intro he; rw [he,mul_zero] at hs; exact (lt_irrefl _ hs)",
                            "    have hg := (mul_eq_zero.mp hp).resolve_right hq",
                            "    have h2 : "+F+" = "+g+" * "+w+" := by ring",
                            "    rw [h2,hg,zero_mul]"]
            steps+=_intro(None,_formula_proof(fs,phi,signs,x))
        else:
            jsector=i//2
            bs=_bounds(jsector,n,"v0")
            premises="".join(t+" → " for t in bs)
            names=(["hlo"] if jsector else [])+(["hhi"] if jsector<n else [])
            intro="  intro v0"+(" "+" ".join(names) if names else "")
            steps+=["have nz"+str(i)+" : ∀ (v0 : ℝ), "+premises+U+" ≠ 0 := by",
                    intro,"  intro hzv","  have hc := coverage v0 hzv"]
            for j in range(n):
                steps+=["  rcases hc with hj | hc",
                        "  · have he := hu"+str(j)+" v0 hj hzv"]
                if j<jsector:
                    relations=["hlo","he"]+([] if j==jsector-1 else ["ord"+str(j)+"_"+str(jsector-1)])
                else:
                    relations=["hhi","he"]+([] if j==jsector else ["ord"+str(jsector)+"_"+str(j)])
                steps+=["    linarith only ["+", ".join(relations)+"]"]
            steps+=["  exact hc"]
            sample=_num(unpack(cell["sample"]))
            for j,condition in enumerate(_bounds(jsector,n,sample)):
                bound=("hr"+str(jsector-1)+".2" if jsector and j==0 else "hr"+str(jsector)+".1")
                steps+=["have sm"+str(i)+"_"+str(j)+" : "+condition+" := by have hb := "+bound+"; norm_num at hb ⊢ <;> linarith only [hb]"]
            target=_formula(fs,phi)
            steps+=["have cell"+str(i)+" : ∀ (v0 : ℝ), "+premises+(target if truth else "¬ "+target)+" := by",intro]
            for j,f in enumerate(fs):
                F=_expr(f)
                s=signs[j]
                steps+=["  have sg"+str(j)+" : "+_signed(F,s)+" := by"]
                if not f:
                    steps+=["    norm_num"]
                    continue
                if not s:
                    raise ArithmeticError("nonzero polynomial vanishes on open cell")
                fun="(fun v0 : ℝ => "+_num(s)+" * "+F+")"
                steps+=["    have hc : Continuous "+fun+" := by fun_prop",
                        "    have hs : 0 < "+_num(s)+" * "+_expr(f,sample)+" := by norm_num",
                        "    have hp := segment_sign "+fun+" "+sample+" v0 hc hs (by",
                        "      intro z hz he",
                        "      have hf : "+_expr(f,"z")+" = 0 := (mul_eq_zero.mp he).resolve_left (by norm_num)",
                        "      apply nz"+str(i)+" z"]
                for index,name in enumerate(names):
                    steps+=["      · rcases hz with hz | hz <;> linarith only [hz.1,hz.2,"+name+",sm"+str(i)+"_"+str(index)+"]"]
                if names:
                    steps+=["      · exact union_zero"+str(j)+" z hf)"]
                else:
                    steps[-1]="      exact nz"+str(i)+" z (union_zero"+str(j)+" z hf))"
                steps+=["    change 0 < "+_num(s)+" * "+F+" at hp","    norm_num at hp ⊢ <;> nlinarith only [hp]"]
            steps+=_intro(None,_formula_proof(fs,phi,signs,"v0"))
    # The final quantified proposition follows by a finite ordered split,
    # or one exact witness/counterwitness.
    truth=table["truth"]
    if (q=="exists" and truth) or (q=="forall" and not truth):
        i=table["witness_cell"]
        if i%2:
            x="r"+str(i//2)
            proof="cell"+str(i)
        else:
            x=_num(unpack(table["cells"][i]["sample"]))
            proof="cell"+str(i)+" "+x+"".join(" sm"+str(i)+"_"+str(j) for j in range(len(_bounds(i//2,n,x))))
        steps+=(["exact ⟨"+x+", "+proof+"⟩"] if truth else
                ["intro hall","exact ("+proof+") (hall "+x+")"])
    else:
        steps+=(["intro v0"] if truth else ["rintro ⟨v0,hphi⟩"])
        for j in range(n):
            args=(" (by linarith only [prev"+str(j-1)+"])" if j else "")+" hlt"+str(j)
            proof="cell"+str(2*j)+" v0"+args
            steps+=["by_cases hlt"+str(j)+" : v0 < r"+str(j),
                    "· exact "+(proof if truth else "("+proof+") hphi"),
                    "by_cases heq"+str(j)+" : v0 = r"+str(j),
                    "· subst v0","  exact "+("cell"+str(2*j+1) if truth else "cell"+str(2*j+1)+" hphi"),
                    "have prev"+str(j)+" : r"+str(j)+" < v0 := by exact lt_of_le_of_ne (le_of_not_gt hlt"+str(j)+") (Ne.symm heq"+str(j)+")"]
        proof="cell"+str(2*n)+" v0"+(" prev"+str(n-1) if n else "")
        steps+=["exact "+(proof if truth else "("+proof+") hphi")]
    return _graph(fs,phi,q,truth),"by\n  "+"\n  ".join(steps)


def admit(memory,certificate):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(certificate)
    return memory.admit(graph,{"kind":"univariate_qe","certificate":certificate},profile=MATHLIB_PROFILE)
