"""Direct finite enumeration of the reader free-algebra universal property."""
from itertools import product
import unittest

B = (0, 1)
T = tuple(product(B, repeat=2))
TT = tuple(product(T, repeat=2))
MAPS = tuple(product(B, repeat=4))


def app(g,t):
    return g[T.index(t)]


def diagonal(h):
    return (h[0][0],h[1][1])


class ReaderFree(unittest.TestCase):
    def test_unique_extension(self):
        algebras = cases = 0
        for a in MAPS:
            if not all(app(a,(x,x))==x for x in B):
                continue
            if not all(app(a,diagonal(h))==app(a,tuple(app(a,t) for t in h)) for h in TT):
                continue
            algebras += 1
            for f in T:
                possible = [g for g in MAPS if
                            all(app(g,(x,x))==f[x] for x in B) and
                            all(app(g,diagonal(h))==app(a,tuple(app(g,t) for t in h)) for h in TT)]
                lift = tuple(app(a,tuple(f[x] for x in t)) for t in T)
                self.assertEqual(possible,[lift])
                cases += 1
        self.assertGreater(algebras,0)
        print('READER_FREE',algebras,'algebras',cases,'unique extensions')


if __name__=='__main__':
    unittest.main()
