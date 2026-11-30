"""Finite coset oracle, independent of pivot/rank/projection routines.

Run against the exact #507/#511 source stack, not an unintegrated main.
All computations are finite-instance evidence, not general Lean proofs.
"""
import copy
import itertools
import unittest
from mathos.memory import split_chain_certificates as sc
from mathos.memory import relative_exact_sequences as rel


def mv(rows, cols, x):
    return sum((sum(((c >> i) & 1) * ((x >> j) & 1)
                    for j, c in enumerate(cols)) % 2) << i for i in range(rows))


def image(rows, cols):
    return {mv(rows, cols, x) for x in range(1 << len(cols))}


def cosets(cycles, boundaries):
    assert boundaries <= cycles
    return {x: min(x ^ b for b in boundaries) for x in cycles}


def subsets(n):
    return [[i for i in range(n) if (mask >> i) & 1] for mask in range(1 << n)]


def embed(x, indices):
    return sum(((x >> i) & 1) << j for i, j in enumerate(indices))


def matrices(rows, cols):
    return itertools.product(range(1 << rows), repeat=cols)


class HomologyAssurance(unittest.TestCase):
    def test_exhaustive_local_cosets(self):
        valid = invalid = comparisons = 0
        for m, n, p in itertools.product(range(3), repeat=3):
            for A, D in itertools.product(matrices(m, n), matrices(n, p)):
                A, D = list(A), list(D)
                B = image(n, D)
                Z = {x for x in range(1 << n) if mv(m, A, x) == 0}
                if not B <= Z:
                    invalid += 1
                    with self.assertRaises(ValueError):
                        sc.local_certificate(m, n, A, D)
                    continue
                valid += 1
                classes = cosets(Z, B)
                packet = sc.local_certificate(m, n, A, D)
                checked = sc.verify_local(m, n, A, D, packet)
                h, H = checked['betti'], checked['basis']
                self.assertEqual(1 << h, len(set(classes.values())))
                coords = {}
                for x in range(1 << n):
                    if x not in Z:
                        with self.assertRaises(ValueError):
                            sc.cycle_coordinates(m, n, A, D, packet, x)
                        continue
                    w = sc.cycle_coordinates(m, n, A, D, packet, x)
                    c, lift = w['coordinates'], w['boundary_lift']
                    self.assertTrue(0 <= c < 1 << h)
                    self.assertTrue(0 <= lift < 1 << p)
                    self.assertEqual(x, mv(n, H, c) ^ mv(n, D, lift))
                    self.assertEqual(mv(n, checked['F'], x), mv(n, H, c))
                    coords[x] = c
                self.assertEqual(set(coords.values()), set(range(1 << h)))
                for x, y in itertools.product(Z, repeat=2):
                    comparisons += 1
                    self.assertEqual(coords[x] == coords[y], classes[x] == classes[y])
                    self.assertEqual(coords[x ^ y], coords[x] ^ coords[y])
        print(f'LOCAL valid={valid} invalid={invalid} cycle_pairs={comparisons}')

    def test_relative_ambient_coset_oracle(self):
        # All three-degree chains of dimensions (2,2,2) and every coordinate
        # subset. Oracle uses ambient vectors, not constructed quotient matrices.
        dims = [2, 2, 2]
        valid_chains = valid_pairs = invalid_pairs = map_inputs = exact_terms = 0
        for A, D in itertools.product(matrices(2, 2), repeat=2):
            ds = [[0, 0], list(A), list(D)]
            if any(mv(2, A, c) for c in D):
                continue
            valid_chains += 1
            def diff(d, x):
                return mv(2 if d else 0, ds[d], x)
            for ss in itertools.product(subsets(2), repeat=3):
                ss = list(ss)
                S = [{embed(x, s) for x in range(1 << len(s))} for s in ss]
                if any(diff(d, x) not in S[d-1] for d in (1, 2) for x in S[d]):
                    invalid_pairs += 1
                    with self.assertRaises(ValueError):
                        rel.sequence_certificate(dims, ds, ss)
                    continue
                valid_pairs += 1
                comp = [[i for i in range(2) if i not in s] for s in ss]
                packet = rel.sequence_certificate(dims, ds, ss)
                result = rel.verify_sequence(dims, ds, ss, packet)
                classes, reps = {}, {}
                for d in range(3):
                    Z = {x for x in range(4) if diff(d, x) == 0}
                    B = {diff(d+1, x) for x in range(4)} if d < 2 else {0}
                    SB = {diff(d+1, x) for x in S[d+1]} if d < 2 else {0}
                    RZ = {x for x in range(4) if diff(d, x) in (S[d-1] if d else {0})}
                    RB = {x ^ y for x in S[d] for y in B}
                    for tag, C, boundaries, indices, betti in (
                        ('sub', Z & S[d], SB, ss[d], result['sub_betti'][d]),
                        ('ambient', Z, B, [0, 1], result['ambient_betti'][d]),
                        ('relative', RZ, RB, comp[d], result['relative_betti'][d])):
                        oracle = cosets(C, boundaries)
                        classes[tag,d] = oracle
                        # Packet basis positions are derived from its claimed split ranks.
                        local = packet[tag][d]
                        b = local['incoming']['rank']
                        basis = local['P'][b:b+betti]
                        self.assertEqual(len(set(oracle.values())), 1 << betti)
                        actual = [embed(mv(len(indices), basis, x), indices)
                                  for x in range(1 << betti)]
                        self.assertEqual({oracle[x] for x in actual}, set(oracle.values()))
                        reps[tag,d] = actual
                seq = [(tag,d) for d in (2,1,0) for tag in ('sub','ambient','relative')]
                self.assertEqual(len(result['arrows']), len(seq)-1)
                maps = []
                for i, (source, target) in enumerate(zip(seq,seq[1:])):
                    matrix = result['arrows'][i]
                    src, dst = reps[source], reps[target]
                    self.assertEqual(len(matrix), (len(src)).bit_length()-1)
                    mapping = []
                    for c, x in enumerate(src):
                        y = diff(source[1], x) if source[0] == 'relative' else x
                        out = mv((len(dst)).bit_length()-1, matrix, c)
                        self.assertEqual(classes[target][dst[out]], classes[target][y])
                        # All representatives of each class, not only basis vectors.
                        for xx, xxclass in classes[source].items():
                            if xxclass == classes[source][x]:
                                yy = diff(source[1], xx) if source[0] == 'relative' else xx
                                self.assertEqual(classes[target][yy], classes[target][y])
                                map_inputs += 1
                        mapping.append(out)
                    maps.append(mapping)
                for i, key in enumerate(seq):
                    incoming = set(maps[i-1]) if i else {0}
                    kernel = {c for c, out in enumerate(maps[i]) if out == 0} if i < len(maps) else set(range(len(reps[key])))
                    self.assertEqual(incoming, kernel)
                    exact_terms += 1
        print(f'RELATIVE chains={valid_chains} valid_pairs={valid_pairs} invalid_pairs={invalid_pairs} map_representatives={map_inputs} exact_terms={exact_terms}')

    def test_tamper_substitution_and_valid_alternative_basis(self):
        # A,D same shapes and ranks but different images: stale packet fails.
        A, D = [0,0,0], [1]
        p = sc.local_certificate(1,3,A,D)
        with self.assertRaises(ValueError):
            sc.verify_local(1,3,A,[2],p)
        for field, value in [('P',[1,1,4]),('Q',[1,0,4]),('P',[True,2,4])]:
            q = copy.deepcopy(p); q[field] = value
            with self.assertRaises(ValueError):
                sc.verify_local(1,3,A,D,q)
        # A different legitimate basis may give different coordinates.
        zero = sc.local_certificate(0,2,[0,0],[])
        alternate = copy.deepcopy(zero)
        alternate['P'] = alternate['Q'] = [2,1]
        self.assertEqual(sc.verify_local(0,2,[0,0],[],alternate)['betti'], 2)
        self.assertNotEqual(sc.cycle_coordinates(0,2,[0,0],[],zero,1)['coordinates'],
                            sc.cycle_coordinates(0,2,[0,0],[],alternate,1)['coordinates'])
        dims, ds, ss = [2,1], [[0,0],[3]], [[0,1],[]]
        p = rel.sequence_certificate(dims,ds,ss)
        for field, value in [('coordinates',0),('coordinates',True),('boundary_lift',1)]:
            q = copy.deepcopy(p); q['maps'][1]['connecting'][0][field] = value
            with self.assertRaises(ValueError):
                rel.verify_sequence(dims,ds,ss,q)
        q = copy.deepcopy(p); q['exactness'].pop()
        with self.assertRaises(ValueError): rel.verify_sequence(dims,ds,ss,q)
        for dims, ds, ss in [([],[],[]),([0],[[]],[[]])]:
            p = rel.sequence_certificate(dims,ds,ss)
            rel.verify_sequence(dims,ds,ss,p)

    def test_lean_core_scope_counterexample(self):
        # All eight ChainSplit.check equations hold, but F is not a projection
        # on the whole ambient space. Its restriction to cycles is correct.
        A,D,E,F,G,U,S = [0,1],[1],[1,1],[0,1],[0,2],[1,1],[2]
        def mul(rows,left,right): return [mv(rows,left,x) for x in right]
        self.assertEqual(mul(1,A,D),[0])
        self.assertEqual([e^f^g for e,f,g in zip(E,F,G)],[1,2])
        self.assertEqual(E,mul(2,D,U)); self.assertEqual(G,mul(2,S,A))
        self.assertEqual(mul(2,E,D),D); self.assertEqual(mul(2,F,D),[0])
        self.assertEqual(mul(1,A,E),[0,0]); self.assertEqual(mul(1,A,F),[0,0])
        self.assertNotEqual(mul(2,F,F),F)
        self.assertEqual(len(image(2,F)),2)
        self.assertEqual(len(set(cosets({0,1},{0,1}).values())),1)


if __name__ == '__main__': unittest.main()
