"""Independent exact integer lattice oracle for #509; not a kernel proof."""
import copy
import itertools as it
import math
import random
import unittest
from mathos.memory import exact_integral_homology as ih
from mathos.memory import smith_basis_refinement as sb


def det(a):
    n = len(a)
    return sum((-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n)) *
               math.prod(a[i][p[i]] for i in range(n)) for p in it.permutations(range(n)))


def divisors(a,m,n):
    out = [1]
    for k in range(1,min(m,n)+1):
        g = 0
        for rows,cols in it.product(it.combinations(range(m),k),it.combinations(range(n),k)):
            g = math.gcd(g,det([[a[i][j] for j in cols] for i in rows]))
        if g == 0:
            break
        out.append(g)
    return out


def diagonal(a,m,n):
    d = divisors(a,m,n)
    return [d[i]//d[i-1] for i in range(1,len(d))] + [0]*(min(m,n)-len(d)+1)


def mv(a,x):
    return tuple(sum(t*s for t,s in zip(row,x)) for row in a)


def member(d,n,p,x):
    # A lattice and its augmentation by x are equal iff their rational
    # spans agree and their index in the common primitive saturation agrees.
    before = divisors(d,n,p)
    after = divisors([row+[t] for row,t in zip(d,x)],n,p+1)
    return before == after


def direct_mod_betti(dims,ds,q):
    ranksizes = [len({mv_mod(a,x,q) for x in it.product(range(q),repeat=n)})
                 for n,a in zip(dims,ds)]
    result = []
    for i,n in enumerate(dims):
        size = q**n // ranksizes[i] // (ranksizes[i+1] if i+1<len(dims) else 1)
        exponent = 0
        while size > 1:
            assert size % q == 0
            size //= q
            exponent += 1
        result.append(exponent)
    return result


def mv_mod(a,x,q):
    return tuple(t%q for t in mv(a,x))


class SmithAssurance(unittest.TestCase):
    def test_determinantal_divisors(self):
        rng = random.Random(509)
        cases = [(2,2,[list(v[:2]),list(v[2:])]) for v in it.product(range(-2,3),repeat=4)]
        cases += [(m,n,[[rng.randrange(-9,10) for _ in range(n)] for _ in range(m)])
                  for m,n in it.product(range(4),repeat=2) for _ in range(20)]
        for m,n,a in cases:
            expected = diagonal(a,m,n)
            tr = ih.smith(a,m,n)
            self.assertEqual(ih.verify_smith(a,m,n,tr)[0],expected)
            b = sb.basis_certificate(a,m,n,tr)
            self.assertEqual(b['diagonal'],expected)
            self.assertEqual(sb.verify_basis(a,m,n,b),sum(bool(t) for t in expected))
        print('MATRICES',len(cases))

    def test_quotient_lattice_equivalence(self):
        rng = random.Random(499)
        cases = [(0,2,2,[],[list(v[:2]),list(v[2:])]) for v in it.product(range(-1,2),repeat=4)]
        for _ in range(80):
            a,b = rng.randrange(-5,6),rng.randrange(-5,6)
            g = math.gcd(a,b) or 1
            k = [b//g,-a//g]
            p = rng.randrange(3)
            scales = [rng.randrange(-6,7) for _ in range(p)]
            cases.append((1,2,p,[[a,b]],[[t*s for s in scales] for t in k]))
        cases += [(0,0,0,[],[]),(0,3,0,[],[[],[],[]]),(1,1,1,[[0]],[[8]])]
        comparisons = cycles = 0
        for m,n,p,A,D in cases:
            packet = sb.quotient_certificate(A,m,n,D,p)
            result = sb.verify_quotient(A,m,n,D,p,packet)
            da,dd = divisors(A,m,n),divisors(D,n,p)
            inv = [dd[i]//dd[i-1] for i in range(1,len(dd))]
            self.assertEqual(result['torsion'],[d for d in inv if d>1])
            self.assertEqual(result['free_rank'],n-(len(da)-1)-(len(dd)-1))
            coords = {}
            for x in it.product(range(-2,3),repeat=n):
                if any(mv(A,x)):
                    with self.assertRaises(ValueError): sb.cycle_coordinates(A,m,n,D,p,packet,list(x))
                    continue
                w = sb.cycle_coordinates(A,m,n,D,p,packet,list(x))
                self.assertTrue(all(0<=v<d for v,d in zip(w['torsion'],result['torsion'])))
                self.assertEqual(len(w['torsion']),len(result['torsion']))
                self.assertEqual(len(w['free']),result['free_rank'])
                self.assertEqual(tuple(a+b for a,b in zip(w['representative'],mv(D,w['boundary_lift']))),x)
                self.assertFalse(any(mv(A,w['representative'])))
                coords[x] = (tuple(w['torsion']),tuple(w['free']))
                cycles += 1
            # All pairs for n <= 2, plus selected pairs for the free rank-3 case.
            pairs = it.product(coords,repeat=2) if n<=2 else zip(coords,reversed(list(coords)))
            for x,y in pairs:
                self.assertEqual(coords[x]==coords[y],member(D,n,p,tuple(a-b for a,b in zip(x,y))))
                comparisons += 1
        print('QUOTIENTS',len(cases),'CYCLES',cycles,'PAIR_COMPARISONS',comparisons)

    def test_coefficient_and_torsion_exponent(self):
        # Prime-field Betti numbers cannot distinguish Z/2 from Z/4.
        reports=[]
        for d in (2,4,8,12):
            dims,ds=[0,1,1],[[],[],[[d]]]
            packet=ih.integral_homology(dims,ds)
            self.assertEqual(ih.verify_integral_homology(dims,ds,packet)['groups'][1]['torsion'],[d])
            values=[]
            for q in (2,3,5):
                actual=direct_mod_betti(dims,ds,q)
                self.assertEqual(ih.coefficient_check(dims,ds,packet,q)['betti'],actual)
                values.append(actual)
            reports.append(values)
        self.assertEqual(reports[0],reports[1]); self.assertEqual(reports[1],reports[2])
        # Counting classes modulo 8 distinguishes powers, independent of Smith.
        self.assertEqual([8//len({(d*x)%8 for x in range(8)}) for d in (2,4,8)],[2,4,8])
        print('COEFFICIENT_CHECKS',12,'PRIME_POWER_DISTINCTIONS',3)

    def test_adversarial_packets_and_basis_dependence(self):
        I=[[1,0],[0,1]]
        for diag in ([2,3],[0,2],[-2,4],[True,2]):
            p={'diagonal':list(diag),'U':I,'Ui':I,'V':I,'Vi':I}
            with self.assertRaises(ValueError): sb.verify_basis([[diag[0],0],[0,diag[1]]],2,2,p)
        A=[[2,0],[0,4]]
        p=sb.basis_certificate(A,2,2)
        for field in ('U','Ui','V','Vi'):
            q=copy.deepcopy(p); q[field][0][0]+=1
            with self.assertRaises(ValueError): sb.verify_basis(A,2,2,q)
        with self.assertRaises(ValueError): sb.verify_basis([[2,0],[0,8]],2,2,p)
        with self.assertRaises(ValueError): sb.quotient_certificate([[1,0]],1,2,[[1],[0]],1)
        for op in (['r','add',0,0,1],['c','add',0,1,0],['r','neg',True]):
            with self.assertRaises(ValueError): ih.verify_smith(A,2,2,{'operations':[op],'diagonal':[2,4]})
        # Nonunique coordinate systems: -1 is an equally valid free basis.
        p=sb.quotient_certificate([],0,1,[[]],0)
        q=copy.deepcopy(p); q['kernel_image']['U']=q['kernel_image']['Ui']=[[-1]]
        self.assertEqual(sb.verify_quotient([],0,1,[[]],0,p),sb.verify_quotient([],0,1,[[]],0,q))
        self.assertEqual(sb.cycle_coordinates([],0,1,[[]],0,p,[3])['free'],[3])
        self.assertEqual(sb.cycle_coordinates([],0,1,[[]],0,q,[3])['free'],[-3])
        print('NEGATIVE_CONTROLS',13,'ALTERNATIVE_BASIS','accepted')


if __name__ == '__main__': unittest.main()
