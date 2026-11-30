"""Independent finite mathematical models of selected symbolic schemas.
No MathOS proof generator or Lean kernel is executed by these tests.
"""
import itertools as it
import unittest

B = (0, 1)
FUN = tuple(it.product(B, repeat=2))
OPS = tuple(it.product(B, repeat=4))


def op(t, x, y):
    return t[2*x+y]


def compose(f, g):
    return tuple(g[f[x]] for x in B)


def check_triangles():
    # Single-object hom families; allow arbitrary operations (no category
    # laws beyond the two identity hypotheses in the reviewed statement).
    count = 0
    missing = {}
    for H,K,hi,ki in it.product(OPS,OPS,B,B):
        if not all(op(H,x,hi)==x and op(K,ki,x)==x for x in B):
            continue
        for lm,rm,phi,psi in it.product(FUN, repeat=4):
            if not all(psi[phi[x]]==x and phi[psi[x]]==x for x in B):
                continue
            nx = all(psi[op(H,f,h)]==op(K,lm[f],psi[h]) for f,h in it.product(B,repeat=2))
            ny = all(phi[op(K,f,h)]==op(H,phi[f],rm[h]) for f,h in it.product(B,repeat=2))
            eta,eps = phi[ki],psi[hi]
            left = op(K,lm[eta],eps)==ki
            right = op(H,eta,rm[eps])==hi
            if nx and ny:
                count += 1
                assert left and right
            if not nx and ny and not left:
                missing.setdefault('source_naturality',(H,K,hi,ki,lm,rm,phi,psi))
            if nx and not ny and not right:
                missing.setdefault('target_naturality',(H,K,hi,ki,lm,rm,phi,psi))
    assert set(missing)=={'source_naturality','target_naturality'}
    return count,missing


def check_yoneda():
    # Single-object version: n is a function from hom elements to elements
    # of the object type. F assigns a function to each hom element.
    count = 0
    missing = {}
    for t,identity,F in it.product(OPS,B,it.product(FUN,repeat=2)):
        hid = all(op(t,identity,p)==p for p in B)
        fid = all(F[identity][x]==x for x in B)
        fc = all(F[op(t,p,q)][x]==F[q][F[p][x]] for p,q,x in it.product(B,repeat=3))
        for y in B:
            solutions=[n for n in FUN if n[identity]==y and
                       all(F[q][n[p]]==n[op(t,p,q)] for p,q in it.product(B,repeat=2))]
            guards=(hid,fid,fc)
            if all(guards):
                count += 1
                assert solutions==[tuple(F[p][y] for p in B)]
            if sum(guards)==2 and len(solutions)!=1:
                missing.setdefault(guards.index(False),(t,identity,F,y,solutions))
    assert 1 in missing and 2 in missing
    # Left identity is needed by the given uniqueness proof; a separate
    # model search is allowed to show it is redundant on this tiny domain.
    return count,missing


def check_interchange():
    # Constant families P,Q,R, one-object endomorphism category of a
    # two-element type, with all four functions as base arrows.
    count = 0
    missing = {}
    for pm,qm in it.product(it.product(FUN,repeat=4),repeat=2):
        comp = all(pm[FUN.index(compose(f,h))]==compose(pm[i],pm[j])
                   for i,f in enumerate(FUN) for j,h in enumerate(FUN))
        for beta in FUN:
            nat = all(compose(beta,qm[i])==compose(pm[i],beta) for i in range(4))
            if not comp and not nat:
                continue
            for gamma in FUN:
                ok=all(gamma[beta[pm[FUN.index(compose(f,h))][x]]]==gamma[qm[j][beta[pm[i][x]]]]
                       for i,f in enumerate(FUN) for j,h in enumerate(FUN) for x in B)
                if comp and nat:
                    count += 1
                    assert ok
                elif not ok:
                    missing.setdefault('composition' if not comp else 'naturality',(pm,qm,beta,gamma))
    assert set(missing)=={'composition','naturality'}
    return count,missing


class CategoricalModels(unittest.TestCase):
    def test_triangles_and_missing_naturality(self):
        count,missing=check_triangles()
        print('TRIANGLES',count,'WEAKENED',missing)
    def test_yoneda_element_and_weakened_guards(self):
        count,missing=check_yoneda()
        print('YONEDA',count,'WEAKENED',missing)
    def test_local_interchange_and_weakened_guards(self):
        count,missing=check_interchange()
        print('INTERCHANGE',count,'WEAKENED',missing)


if __name__=='__main__':
    unittest.main()
