"""Independent finite oracle and negative controls. Run from repo root with
python -m unittest discover -s tests -p test_assurance_rank.py -v.
Standalone replay may use the separately hash-verified snapshot instead.
"""
import copy
import itertools
import unittest
try:
    from mathos.memory import rank_factorization as target
except ModuleNotFoundError as exc:
    if exc.name != 'mathos':
        raise
    import rank_factorization_snapshot as target


def dense_product(rows, middle, left, right):
    return [sum((sum(((left[k] >> i) & 1) * ((col >> k) & 1)
                     for k in range(middle)) % 2) << i
                for i in range(rows)) for col in right]


def oracle_rank(rows, cols):
    # Enumerate the image of every input vector via dense scalar arithmetic.
    image = {tuple(sum(((c >> i) & 1) * x for c, x in zip(cols, xs)) % 2
                   for i in range(rows))
             for xs in itertools.product((0, 1), repeat=len(cols))}
    assert len(image) & (len(image) - 1) == 0
    return len(image).bit_length() - 1


class AssuranceRank(unittest.TestCase):
    def test_all_shapes_through_3(self):
        count = 0
        for m, n in itertools.product(range(4), repeat=2):
            for a in itertools.product(range(1 << m), repeat=n):
                a = list(a)
                p = target.factorize(m, a)
                r = oracle_rank(m, a)
                self.assertEqual(target.verify(m, a, p), r)
                self.assertEqual(dense_product(m,r,p['B'],p['C']),a)
                self.assertEqual(dense_product(r,m,p['L'],p['B']),[1<<i for i in range(r)])
                self.assertEqual(dense_product(r,n,p['C'],p['R']),[1<<i for i in range(r)])
                count += 1
        self.assertEqual(count,689)

    def test_single_bit_mutations_against_oracle(self):
        for a in itertools.product(range(4), repeat=2):
            a = list(a); p = target.factorize(2,a); r=p['rank']
            for key, rows in [('B',2),('C',r),('L',r),('R',2)]:
                for j,i in itertools.product(range(len(p[key])),range(rows)):
                    q=copy.deepcopy(p); q[key][j] ^= 1<<i
                    valid = (dense_product(2,r,q['B'],q['C'])==a and
                             dense_product(r,2,q['L'],q['B'])==[1<<i for i in range(r)] and
                             dense_product(r,2,q['C'],q['R'])==[1<<i for i in range(r)])
                    if valid:
                        self.assertEqual(target.verify(2,a,q),r)
                    else:
                        with self.assertRaises(ValueError): target.verify(2,a,q)

    def test_substitution_and_malformed(self):
        p=target.factorize(2,[1,2]);
        for a in ([2,1],[1,1],[0,0]):
            with self.assertRaises(ValueError): target.verify(2,a,p)
        for key, value in [('rank',True),('rank',1),('B',[True,2]),('C',[1,4]),('L',[1,-2]),('R',(1,2)),('B',[1])]:
            q=copy.deepcopy(p);q[key]=value
            with self.assertRaises(ValueError): target.verify(2,[1,2],q)
        for q in [{**p,'claimed_verified':True},{k:v for k,v in p.items() if k!='L'}]:
            with self.assertRaises(ValueError): target.verify(2,[1,2],q)

    def test_incorrect_generalizations(self):
        # A=BC alone proves rank <= r, not equality. Either split is necessary.
        zero=[0]; identity=[1]
        self.assertEqual(dense_product(1,1,zero,identity),zero)
        self.assertEqual(oracle_rank(1,zero),0)
        for b,c,l,rr in [(zero,identity,identity,identity),(identity,zero,identity,identity)]:
            with self.assertRaises(ValueError):
                target.verify(1,zero,dict(rank=1,B=b,C=c,L=l,R=rr))

if __name__=='__main__': unittest.main()
