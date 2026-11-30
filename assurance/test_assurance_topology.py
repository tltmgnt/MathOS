"""Independent finite simplex/quotient oracle for exact #502 stack.
No production reduction or rank routine is used by the oracle itself.
"""
import copy
import itertools as it
import unittest
from mathos.memory import exact_simplicial_homology as h
from mathos.memory import exact_induced_homology as m
from mathos.memory import exact_cohomology_rings as r
from mathos.memory import exact_cohomology_operations as o


def subsets(items):
    items = tuple(items)
    return [frozenset(x) for k in range(len(items)+1) for x in it.combinations(items,k)]


def sxor(items):
    out = set()
    for s in items:
        out.symmetric_difference_update(s)
    return frozenset(out)


def degree(faces,d):
    return tuple(f for f in faces if len(f)==d+1 and d>=0)


def decode(faces,d,mask):
    return frozenset(f for j,f in enumerate(degree(faces,d)) if (mask>>j)&1)


def encode(faces,d,values):
    return sum(1<<j for j,f in enumerate(degree(faces,d)) if f in values)


def boundary(values):
    return sxor(frozenset(f[:i]+f[i+1:] for i in range(len(f)))
                for f in values if len(f)>1)


def delta(faces,d,values):
    return frozenset(f for f in degree(faces,d+1) if
                     sum(f[:i]+f[i+1:] in values for i in range(len(f)))%2) if d>=0 else frozenset()


def quotient(faces,d,reps,cohomology):
    D = delta if cohomology else None
    if cohomology:
        B = {D(faces,d-1,s) for s in subsets(degree(faces,d-1))}
        Z = {s for s in subsets(degree(faces,d)) if not D(faces,d,s)}
    else:
        B = {boundary(s) for s in subsets(degree(faces,d+1))}
        Z = {s for s in subsets(degree(faces,d)) if not boundary(s)}
    table = {}
    for mask in range(1<<len(reps)):
        rep = sxor(decode(faces,d,v) for i,v in enumerate(reps) if mask>>i&1)
        for b in B:
            assert rep^b not in table
            table[rep^b] = mask
    assert set(table)==Z
    return table


def complexes(n):
    possible = [s for k in range(1,n+1) for s in it.combinations(range(n),k)]
    for choices in subsets(possible):
        if all(len(f)==1 or all(f[:i]+f[i+1:] in choices for i in range(len(f))) for f in choices):
            yield tuple(sorted(choices,key=lambda s:(len(s),s)))


def aw(faces,p,a,q,b):
    return frozenset(f for f in degree(faces,p+q) if f[:p+1] in a and f[p:] in b)


def interval_cup(faces,p,a,q,b,i):
    # Independent overlapping interval description. Choose cut vertices,
    # concatenate alternating closed intervals. No deleted-index parity.
    if i<0 or i>min(p,q): return frozenset()
    n=p+q-i
    out=set()
    for f in degree(faces,n):
        total=0
        for cuts in it.combinations(range(n+1),i+1):
            ends=(0,)+cuts+(n,)
            left=set(); right=set()
            for k,(lo,hi) in enumerate(zip(ends,ends[1:])):
                (left if k%2==0 else right).update(f[lo:hi+1])
            total+=tuple(sorted(left)) in a and tuple(sorted(right)) in b
        if total%2: out.add(f)
    return frozenset(out)


def bock(faces,d,a):
    # Evaluate mod-four integer lift with independent face enumeration.
    out=set()
    for f in degree(faces,d+1):
        value=sum((1 if i%2==0 else 3) for i in range(len(f))
                  if f[:i]+f[i+1:] in a)%4
        assert value in (0,2)
        if value==2: out.add(f)
    return frozenset(out)


def push(values,vertices):
    return sxor(frozenset([tuple(sorted(vertices[v] for v in f))])
                for f in values if len({vertices[v] for v in f})==len(f))


def pull(source,d,values,vertices):
    return frozenset(f for f in degree(source,d) if len({vertices[v] for v in f})==len(f)
                     and tuple(sorted(vertices[v] for v in f)) in values)


class TopologyAssurance(unittest.TestCase):
    def test_interval_formula_on_4_simplex(self):
        faces=h.complex_from_facets([(0,1,2,3,4)])
        count=0
        for p,q in it.product(range(5),repeat=2):
            for a,b in it.product(degree(faces,p),degree(faces,q)):
                for i in range(min(p,q)+1):
                    expected=interval_cup(faces,p,{a},q,{b},i)
                    actual=o.cup_i(faces,p,encode(faces,p,{a}),q,encode(faces,q,{b}),i)
                    self.assertEqual(decode(faces,p+q-i,actual),expected)
                    count+=1
        print('INTERVAL_CUP_BASIS_CASES',count)

    def test_all_small_complex_quotients(self):
        count=products=squares=betas=0
        for faces in complexes(4):
            packet=o.operations(faces)
            self.assertEqual(o.verify_operations(faces,packet),packet)
            basis=packet['ring']['basis']; top=len(basis)
            tables=[quotient(faces,d,basis[d] if d<top else [],True) for d in range(2*top+1)]
            hom=h.homology(faces)['invariants']['cycle_representatives']
            for d,b in enumerate(hom): quotient(faces,d,b,False)
            for d in range(top):
                for a,c in tables[d].items():
                    am=encode(faces,d,a)
                    for k in range(d+1):
                        expected=interval_cup(faces,d,a,d,a,d-k)
                        actual=o.square(faces,d,k,am)
                        self.assertEqual(decode(faces,d+k,actual),expected)
                        self.assertEqual(tables[d+k][expected],o._apply(packet,d,k,c))
                        squares+=1
                    beta=bock(faces,d,a)
                    self.assertEqual(decode(faces,d+1,o.bockstein(faces,d,am)),beta)
                    self.assertEqual(tables[d+1][beta],o._apply(packet,d,1,c))
                    betas+=1
                    for e in range(top):
                        for b,v in tables[e].items():
                            value=aw(faces,d,a,e,b)
                            self.assertEqual(tables[d+e][value],r._multiply(packet['ring'],d,c,e,v))
                            products+=1
            count+=1
        print('COMPLEXES',count,'PRODUCTS',products,'SQUARES',squares,'BOCKSTEINS',betas)

    def test_small_maps_and_duality(self):
        maps=ordered=cycles=cochains=pairings=0
        for faces in complexes(3):
            verts=[f[0] for f in degree(faces,0)]
            hp=h.homology(faces)['invariants']['cycle_representatives']
            op=o.operations(faces); cp=op['ring']['basis']
            ht=[quotient(faces,d,b,False) for d,b in enumerate(hp)]
            ct=[quotient(faces,d,b,True) for d,b in enumerate(cp)]
            for vals in it.product(verts,repeat=len(verts)):
                f=dict(zip(verts,vals))
                if any(tuple(sorted({f[v] for v in s})) not in faces for s in faces): continue
                packet=m.induced_map(faces,faces,f); maps+=1
                for d,t in enumerate(ht):
                    rec=packet['degrees'][d]; cols=rec['matrix']
                    # Independent image-cardinality rank on quotient coordinates.
                    image={t[push(z,f)] for z in t}
                    self.assertEqual(len(image),1<<rec['rank'])
                    for z,k in t.items():
                        expected=0
                        for i,c in enumerate(cols):
                            if k>>i&1: expected^=c
                        self.assertEqual(t[push(z,f)],expected); cycles+=1
                if any(any(f[a]>f[b] for a,b in zip(s,s[1:])) for s in faces): continue
                pb=r.pullback(faces,faces,f)
                self.assertTrue(o.verify_naturality(faces,faces,f,op,op,pb)); ordered+=1
                for d,t in enumerate(ct):
                    for a,k in t.items():
                        self.assertEqual(t[pull(faces,d,a,f)],r._apply(pb,d,k)); cochains+=1
                        for z in ht[d]:
                            self.assertEqual(len(pull(faces,d,a,f)&z)%2,len(a&push(z,f))%2)
                            pairings+=1
        print('MAPS',maps,'ORDERED',ordered,'CYCLE_IMAGES',cycles,'COCHAIN_IMAGES',cochains,'PAIRINGS',pairings)

    def test_nontrivial_torsion_and_tampering(self):
        rp=h.complex_from_facets([(0,1,2),(0,1,3),(0,2,4),(0,3,5),(0,4,5),
                                  (1,2,5),(1,3,4),(1,4,5),(2,3,4),(2,3,5)])
        packet=o.operations(rp)
        self.assertEqual([len(b) for b in packet['ring']['basis']],[1,1,1])
        self.assertEqual(o._apply(packet,1,1,1),1)
        for field in ('squares','bockstein'):
            bad=copy.deepcopy(packet)
            witness=bad[field][1][1][0] if field=='squares' else bad[field][1][0]
            witness['coordinates']=0
            with self.assertRaises(ValueError): o.verify_operations(rp,bad)
        bad=copy.deepcopy(packet);bad['ring']['products'][1][1][0][0]['coordinates']=0
        with self.assertRaises(ValueError): o.verify_operations(rp,bad)
        # Degree-three circle map: mod-two homology isomorphism, but not
        # integral H1 isomorphism and hence not a homotopy equivalence.
        src=h.complex_from_facets([(i,(i+1)%9) for i in range(9)])
        dst=h.complex_from_facets([(0,1),(1,2),(0,2)])
        f={i:i%3 for i in range(9)}
        cert=m.induced_map(src,dst,f)
        self.assertEqual([q['rank'] for q in cert['degrees']],[1,1])
        self.assertTrue(all(q['kernel_dimension']==q['cokernel_dimension']==0 for q in cert['degrees']))
        traversals=[(f[i],f[(i+1)%9]) for i in range(9)]
        self.assertEqual(traversals.count((0,1))-traversals.count((1,0)),3)
        with self.assertRaises(ValueError): r.pullback(src,dst,f)
        # Binding cannot be reused for a different vertex map.
        with self.assertRaises(ValueError): m.verify_induced_map(src,dst,{i:0 for i in range(9)},cert)
        print('TAMPER_CONTROLS',4,'ORDER_RESTRICTION',1,'CIRCLE_DEGREE',3)


if __name__=='__main__': unittest.main()
