"""Kernel proof generation for multivariate implications and polynomial witnesses.

Every counterexample conjunction is encoded by closed polynomial constraints.
Rational preordering identities refute them. Parameter elimination is certified
by a forward implication and an explicit polynomial witness per guard clause.
The fragment is sufficient, not complete for general real quantifier elimination.
"""
from fractions import Fraction as Q
from itertools import product
from remetheon.memory import kernel_algebraic as ka
from remetheon.memory import mathlib_adapter as ml
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research import semialgebraic_certificates as s
from mathos.research import real_algebraic_qe as a

NEG={"<":">=","<=":">","=":"!=","!=":"=",">=":"<",">":"<="}


def _input(n,polynomials,antecedent,consequent):
    if type(n) is not int or n<0 or type(polynomials) is not list:
        raise ValueError("nonnegative dimension and polynomial list required")
    fs=[p.read(f,n) for f in polynomials]
    a._formula(antecedent,len(fs))
    a._formula(consequent,len(fs))
    return fs


def _pad(f,n):
    return {k+(0,)*n:v for k,v in f.items()}


def _encode(n,fs,atoms):
    # Strict signs use a nonnegative inverse; disequality uses an
    # unrestricted inverse. The extension has exactly the original
    # feasible projection, even when a polynomial is identically zero.
    extra=sum(r in ("<",">","!=") for _,r in atoms)
    d=n+extra
    g,h=[],[]
    slots=[]
    next_slot=n
    for j,r in atoms:
        f=_pad(fs[j],extra)
        if r in ("<","<="):
            f=p.scale(f,-1)
        start_g,start_h=len(g),len(h)
        slot=None
        if r in ("<=",">="):
            g.append(f)
        elif r=="=":
            h.append(f)
        else:
            slot=next_slot
            next_slot+=1
            v={p._monomial(d,(slot,)):Q(1)}
            if r!="!=":
                g.extend([f,v])
            h.append(p.add(p.mul(f,v),{(0,)*d:Q(-1)}))
        slots.append((slot,start_g,len(g),start_h,len(h)))
    return d,g,h,slots


def obligations(dimension,polynomials,antecedent,consequent):
    n=dimension
    fs=_input(n,polynomials,antecedent,consequent)
    for i,clause in enumerate(antecedent):
        for selected in product(*(range(len(c)) for c in consequent)):
            bad=[(consequent[j][k][0],NEG[consequent[j][k][1]]) for j,k in enumerate(selected)]
            atoms=[tuple(t) for t in clause]+bad
            d,g,h,_=_encode(n,fs,atoms)
            yield {"clause":i,"failed_atoms":list(selected),"dimension":d,
                   "inequalities":[p.rows(f) for f in g],"equalities":[p.rows(f) for f in h],
                   "target":p.rows({(0,)*d:Q(-1)})}


def _obligation_certificate(o,c):
    if type(c) is not dict or c.get("status")!="infeasible":
        raise ValueError("infeasibility certificate required")
    n=o["dimension"]
    if not s.replay(n,o["inequalities"],o["equalities"],o["target"],c):
        raise ValueError("certificate does not refute the exact branch")
    return ka.translate(c)


def search(dimension,polynomials,antecedent,consequent):
    """Fairly interleave rational SOS search for every missing branch.

    A finite unresolved prefix has no logical implication. May not terminate.
    """
    tasks=list(obligations(dimension,polynomials,antecedent,consequent))
    active=[(i,s.hierarchy(o["dimension"],o["inequalities"],o["equalities"],o["target"]))
            for i,o in enumerate(tasks)]
    found={}
    while active:
        remaining=[]
        for i,it in active:
            attempt=next(it,None)
            if attempt is None:
                continue
            c=attempt["certificate"]
            if c.get("status")=="infeasible":
                _obligation_certificate(tasks[i],c)
                found[i]=c
            else:
                remaining.append((i,it))
            yield {"branch":i,"attempt":attempt,"completed":len(found),"total":len(tasks)}
        active=remaining
    if len(found)==len(tasks):
        yield {"status":"certificates_found","certificates":[found[i] for i in range(len(tasks))]}


def _render(f,variables):
    z=ka._num(0)
    for k,c in sorted(f.items()):
        term=ka._num(c)
        for v,e in zip(variables,k):
            if e:
                term="("+term+" * ("+v+") ^ ("+str(e)+" : Nat))"
        z="("+z+" + "+term+")"
    return z


def _atom(f,r):
    if r in (">",">="):
        return "(0 "+("<" if r==">" else "≤")+" "+f+")"
    return "("+f+" "+{"<":"<","<=":"≤","=":"=","!=":"≠"}[r]+" 0)"


def _and(parts):
    z="True"
    for x in reversed(parts):
        z="("+x+" ∧ "+z+")"
    return z


def _or(parts):
    z="False"
    for x in reversed(parts):
        z="("+x+" ∨ "+z+")"
    return z


def _text(fs,phi,variables):
    return _or([_and([_atom(_render(fs[j],variables),r) for j,r in c]) for c in phi])


def _formula(G,fs,phi):
    vals=[G.polynomial(f) for f in fs]
    zero=G.num(Q(0))
    root=G.const("False")
    for clause in reversed(phi):
        v=G.const("True")
        for j,r in reversed(clause):
            x=vals[j]
            if r in ("=","!="):
                z=G.node("eq",left=x,right=zero)
                if r=="!=":
                    z=G.node("not",arg=z)
            else:
                z=G.app("LT.lt" if r in ("<",">") else "LE.le",
                        *([zero,x] if r in (">",">=") else [x,zero]))
            v=G.node("and",left=z,right=v)
        root=G.node("or",left=v,right=root)
    return root


def _indent(lines,n=2):
    return [" "*n+x for x in lines]


def _binders(n):
    return "".join("∀ (v"+str(i)+" : ℝ), " for i in range(n))


def _branch(n,fs,A,B,o,c,index):
    selected=o["failed_atoms"]
    pos=[tuple(t) for t in A[o["clause"]]]
    neg=[tuple(B[j][k]) for j,k in enumerate(selected)]
    atoms=pos+[(j,NEG[r]) for j,r in neg]
    d,g,h,slots=_encode(n,fs,atoms)
    graph,proof=_obligation_certificate(o,c)
    variables=["v"+str(i) for i in range(n)]
    literals=[_atom(_render(fs[j],variables),r) for j,r in pos]+[
              "(¬ "+_atom(_render(fs[j],variables),r)+")" for j,r in neg]
    # All certificates are local theorem declarations with exact kernel
    # types; no raw user-supplied proof text enters the source.
    lines=["have refute"+str(index)+" : ¬ "+_and(literals)+" := by",
           "  intro hc"]
    for i,(j,r) in enumerate(atoms):
        source="hc"+".2"*i+".1"
        target=_atom(_render(fs[j],variables),r)
        if i<len(pos):
            lines+=["  have h"+str(i)+" : "+target+" := "+source]
        elif r=="=":
            lines+=["  have h"+str(i)+" : "+target+" := by",
                    "    by_contra hn","    exact "+source+" hn"]
        elif r=="!=":
            lines+=["  have h"+str(i)+" : "+target+" := "+source]
        else:
            lines+=["  have h"+str(i)+" : "+target+" := "+("lt_of_not_ge" if r in ("<",">") else "le_of_not_gt")+" "+source]
    # Instantiate inverse variables with 1/f, and prove every encoded
    # constraint independently. Explicit ring equality bridges the
    # normalized polynomial syntax and its factored inverse expression.
    args=variables[:]
    gp=[]
    hp=[]
    for i,((j,r),(slot,gs,ge,hs,he)) in enumerate(zip(atoms,slots)):
        original=_render(fs[j],variables)
        F="(-"+original+")" if r in ("<","<=") else original
        hi="h"+str(i)
        if r=="<=":
            gp.append("(by linarith only ["+hi+"])")
        elif r==">=":
            gp.append(hi)
        elif r=="=":
            hp.append(hi)
        else:
            inv="(1 / "+F+")"
            args.append(inv)
            if r=="!=":
                nz=hi
            else:
                positive="pos"+str(i)
                lines+=["  have "+positive+" : 0 < "+F+" := by linarith only ["+hi+"]"]
                nz="(ne_of_gt "+positive+")"
                gp.extend(["(le_of_lt "+positive+")","(div_nonneg (by norm_num) (le_of_lt "+positive+"))"])
            name="inv"+str(i)
            lines+=["  have "+name+" : "+F+" * "+inv+" = 1 := by", "    first | rw [mul_one_div, div_self "+nz+"] | simpa only [one_div] using (mul_inv_cancel₀ "+nz+") | field_simp ["+nz+"]"]
            hp.append(name)
        # Each polynomial encoding is proved via a ring normalization.
        # The normalized expressions may differ definitionally from the
        # original sign hypotheses (notably negation and zero padding).
        for k in range(gs,ge):
            name="gproof"+str(k)
            expr=_render(g[k],args)
            if slot is not None and k==gs+1:
                raw="(1 / "+F+")"
            else:
                raw=F
            lines+=["  have "+name+" : 0 ≤ "+expr+" := by",
                    "    have he : "+expr+" = "+raw+" := by ring",
                    "    rw [he]","    exact "+gp[k]]
            gp[k]=name
        for k in range(hs,he):
            name="hproof"+str(k)
            expr=_render(h[k],args)
            if slot is None:
                lines+=["  have "+name+" : "+expr+" = 0 := "+hp[k]]
            else:
                lines+=["  have "+name+" : "+expr+" = 0 := by",
                        "    have he : "+expr+" = "+F+" * (1 / "+F+") - 1 := by ring",
                        "    rw [he,"+hp[k]+",sub_self]"]
            hp[k]=name
    # The encoder pads every polynomial to d coordinates. Rendering
    # ignores trailing zero powers, so arguments not yet created were
    # irrelevant to the preceding hypotheses.
    lines+=["  have cert : "+ml.contract(graph)["goal"]+" := "+proof.splitlines()[0]]
    lines+=_indent(proof.splitlines()[1:])
    call="cert"+"".join(" ("+v+")" for v in args+gp+hp)
    lines+=["  have impossible := "+call,
            "  norm_num at impossible"]
    return lines


def _implication(n,fs,A,B,certificates):
    rows=[p.rows(f) for f in fs]
    obs=list(obligations(n,rows,A,B))
    if type(certificates) is not list or len(certificates)!=len(obs):
        raise ValueError("one certificate per counterexample branch required")
    lines=["classical"]
    variables=["v"+str(i) for i in range(n)]
    lines+=["intro "+" ".join(variables+["ha"])]
    for i,(o,c) in enumerate(zip(obs,certificates)):
        lines+=_branch(n,fs,A,B,o,c,i)
    # Pure propositional assembly only. Every impossible conjunction
    # above has an independent arithmetic proof.
    lines+=["tauto"]
    return lines


def implication(dimension,polynomials,antecedent,consequent,certificates):
    n=dimension
    fs=_input(n,polynomials,antecedent,consequent)
    G=ka._Graph(n)
    graph=G.finish(G.node("arrow",left=_formula(G,fs,antecedent),
                          right=_formula(G,fs,consequent)))
    return graph,"by\n  "+"\n  ".join(_implication(n,fs,antecedent,consequent,certificates))


def _substitute(f,terms,n):
    out={}
    for k,c in f.items():
        term={(0,)*n:c}
        for x,e in zip(terms,k):
            if e:
                term=p.mul(term,p.power(x,e,n))
        out=p.add(out,term)
    return out


def witness_obligations(free,bound,polynomials,formula,guards,guard_formula,witnesses):
    if type(free) is not int or free<0 or type(bound) is not int or bound<1:
        raise ValueError("nonnegative free dimension and positive bound dimension required")
    fs=_input(free+bound,polynomials,formula,[])
    gs=_input(free,guards,guard_formula,[])
    if type(witnesses) is not list or len(witnesses)!=len(guard_formula):
        raise ValueError("one witness tuple per guard clause required")
    forward_fs=fs+[_pad(g,bound) for g in gs]
    forward_B=[[[j+len(fs),r] for j,r in c] for c in guard_formula]
    backwards=[]
    variables=[{p._monomial(free,(i,)):Q(1)} for i in range(free)]
    for clause,w in zip(guard_formula,witnesses):
        if type(w) is not list or len(w)!=bound:
            raise ValueError("invalid polynomial witness tuple")
        terms=variables+[p.read(f,free) for f in w]
        substituted=[_substitute(f,terms,free) for f in fs]
        backwards.append({"dimension":free,"polynomials":[p.rows(f) for f in gs+substituted],
                          "antecedent":[clause],
                          "consequent":[[[j+len(gs),r] for j,r in c] for c in formula]})
    return {"forward":{"dimension":free+bound,"polynomials":[p.rows(f) for f in forward_fs],
                       "antecedent":formula,"consequent":forward_B},"backward":backwards}


def equivalence(free,bound,polynomials,formula,guards,guard_formula,witnesses,forward,backward):
    tasks=witness_obligations(free,bound,polynomials,formula,guards,guard_formula,witnesses)
    fs=[p.read(f,free+bound) for f in polynomials]
    gs=[p.read(f,free) for f in guards]
    if type(backward) is not list or len(backward)!=len(guard_formula):
        raise ValueError("one reverse proof package per guard clause required")
    G=ka._Graph(free+bound)
    left=_formula(G,fs,formula)
    for i in reversed(range(free,free+bound)):
        left=G.node("exists",binder=i,domain=G.real,body=left)
    right=_formula(G,gs,guard_formula)
    root=G.node("iff",left=left,right=right)
    for i in reversed(range(free)):
        root=G.node("forall",binder=i,domain=G.real,body=root)
    graph={"nodes":G.nodes,"root":root}
    lines=["classical"]
    variables=["v"+str(i) for i in range(free+bound)]
    def lemma(name,task,cert):
        g,proof=implication(task["dimension"],task["polynomials"],task["antecedent"],task["consequent"],cert)
        return ["have "+name+" : "+ml.contract(g)["goal"]+" := "+proof.splitlines()[0]]+proof.splitlines()[1:]
    lines+=lemma("forward",tasks["forward"],forward)
    for i,(task,cert) in enumerate(zip(tasks["backward"],backward)):
        lines+=lemma("reverse"+str(i),task,cert)
    if free:
        lines+=["intro "+" ".join(variables[:free])]
    lines+=["constructor","· intro hex","  obtain ⟨"+", ".join(variables[free:]+["hphi"])+"⟩ := hex",
            "  exact forward"+"".join(" "+v for v in variables)+" hphi","· intro hg"]
    for i,(clause,w) in enumerate(zip(guard_formula,witnesses)):
        terms=[_render(p.read(f,free),variables[:free]) for f in w]
        lines+=["  rcases hg with hc | hg","  · have hs := reverse"+str(i)+
                "".join(" "+v for v in variables[:free])+" (Or.inl hc)"]
        lines+=["    refine ⟨"+", ".join(terms+["?_"])+"⟩"]
        task=tasks["backward"][i]
        normalized=[p.read(f,free) for f in task["polynomials"][len(gs):]]
        names=[]
        for j,(f,g) in enumerate(zip(fs,normalized)):
            name="eqw"+str(j)
            names.append(name)
            lines+=["    have "+name+" : "+_render(f,variables[:free]+terms)+" = "+_render(g,variables[:free])+" := by ring"]
        if names:
            lines+=["    simpa only ["+", ".join(names)+"] using hs"]
        else:
            lines+=["    exact hs"]
    lines+=["  exact hg.elim"]
    return graph,"by\n  "+"\n  ".join(lines)


def translate(recipe):
    if type(recipe) is not dict:
        raise ValueError("invalid multivariate recipe")
    mode=recipe.get("mode")
    if mode=="implication" and set(recipe)=={"mode","dimension","polynomials","antecedent","consequent","certificates"}:
        return implication(recipe["dimension"],recipe["polynomials"],recipe["antecedent"],recipe["consequent"],recipe["certificates"])
    if mode=="witness_equivalence" and set(recipe)=={"mode","free","bound","polynomials","formula","guards","guard_formula","witnesses","forward","backward"}:
        return equivalence(**{k:v for k,v in recipe.items() if k!="mode"})
    raise ValueError("unknown multivariate proof recipe")


def admit(memory,certificate):
    from remetheon.memory.theorem_memory import MATHLIB_PROFILE
    graph,_=translate(certificate)
    return memory.admit(graph,{"kind":"polynomial_witness","certificate":certificate},profile=MATHLIB_PROFILE)
