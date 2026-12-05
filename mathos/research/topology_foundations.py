"""Exact finite topological spaces via the specialization preorder.

Order convention: x <= y iff every open neighborhood of x contains y.
The minimal open neighborhood of x is its upward closure. All results
are finite-model evidence, not kernel-checked continuum theorems.
"""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class FiniteTopology:
    neighborhoods: tuple

    def __post_init__(self):
        rows = self.neighborhoods
        if type(rows) is not tuple or any(type(row) is not frozenset for row in rows):
            raise ValueError("expected immutable neighborhood rows")
        n = len(rows)
        for i, row in enumerate(rows):
            if any(type(j) is not int or not 0 <= j < n for j in row) or i not in row:
                raise ValueError("invalid reflexive neighborhood")
        if any(not rows[j] <= row for row in rows for j in row):
            raise ValueError("nontransitive specialization order")

    @classmethod
    def from_rows(cls, rows):
        if type(rows) is not list or any(type(r) is not list for r in rows):
            raise ValueError("expected list of neighborhood lists")
        if any(type(j) is not int for row in rows for j in row):
            raise ValueError("expected integer point indices")
        if any(len(set(row)) != len(row) for row in rows):
            raise ValueError("duplicate neighborhood point")
        return cls(tuple(frozenset(row) for row in rows))

    @property
    def size(self):
        return len(self.neighborhoods)

    def subset(self, values):
        if type(values) not in (list, tuple, set, frozenset):
            raise ValueError("expected subset")
        if any(type(x) is not int or not 0 <= x < self.size for x in values):
            raise ValueError("invalid point")
        return frozenset(values)

    def is_open(self, values):
        s = self.subset(values)
        return all(self.neighborhoods[x] <= s for x in s)

    def interior(self, values):
        s = self.subset(values)
        return [x for x, row in enumerate(self.neighborhoods) if row <= s]

    def closure(self, values):
        s = self.subset(values)
        return [x for x, row in enumerate(self.neighborhoods) if row & s]

    def components(self):
        # A clopen set is exactly a union of undirected comparability components.
        adj = [set(row) for row in self.neighborhoods]
        for x, row in enumerate(self.neighborhoods):
            for y in row:
                adj[y].add(x)
        unseen = set(range(self.size))
        result = []
        while unseen:
            todo = [min(unseen)]
            unseen.remove(todo[0])
            component = []
            while todo:
                x = todo.pop()
                component.append(x)
                new = adj[x] & unseen
                unseen.difference_update(new)
                todo.extend(new)
            result.append(sorted(component))
        return result

    def separation(self):
        # Finite T1 and finite Hausdorff spaces are exactly the discrete spaces.
        t0 = len(set(self.neighborhoods)) == self.size
        discrete = all(row == {x} for x, row in enumerate(self.neighborhoods))
        return {"T0": t0, "T1": discrete, "Hausdorff": discrete}

    def subcover(self, cover):
        if type(cover) is not list:
            raise ValueError("expected finite list of open subsets")
        rows = [self.subset(s) for s in cover]
        if not all(self.is_open(s) for s in rows):
            raise ValueError("cover contains a nonopen set")
        remaining = set(range(self.size))
        chosen = []
        for i, s in enumerate(rows):
            if s & remaining:
                chosen.append(i)
                remaining.difference_update(s)
        if remaining:
            raise ValueError("not a cover")
        return chosen

    def periodic_limits(self, period):
        """All limits of an infinite eventually periodic sequence, given its tail period.

        The omitted finite prefix cannot affect convergence. A limit x exists
        iff every repeating point lies in the minimal neighborhood of x.
        """
        p = self.subset(period)
        if not p:
            raise ValueError("period must be nonempty")
        return [x for x, row in enumerate(self.neighborhoods) if p <= row]


def _mapping(source, target, images):
    if type(images) is not list or len(images) != source.size:
        raise ValueError("wrong map domain")
    target.subset(images)
    return images


def map_certificate(source, target, images):
    """A continuous-map witness or explicit counterexample to monotonicity."""
    f = _mapping(source, target, images)
    for x, row in enumerate(source.neighborhoods):
        for y in sorted(row):
            if f[y] not in target.neighborhoods[f[x]]:
                return {"schema": "mathos.finite-topology.map/1", "continuous": False,
                        "witness": [x, y], "homeomorphism": False}
    bijective = source.size == target.size and len(set(f)) == target.size
    homeo = bijective and all(
        (y in source.neighborhoods[x]) == (f[y] in target.neighborhoods[f[x]])
        for x in range(source.size) for y in range(source.size))
    return {"schema": "mathos.finite-topology.map/1", "continuous": True,
            "witness": None, "homeomorphism": homeo}


def verify_map(source, target, images, cert):
    """Recompute by open-neighborhood inverse images; do not trust claimed status."""
    try:
        f = _mapping(source, target, images)
        if (type(cert) is not dict or set(cert) != {"schema", "continuous", "witness", "homeomorphism"}
                or cert["schema"] != "mathos.finite-topology.map/1"
                or type(cert["continuous"]) is not bool or type(cert["homeomorphism"]) is not bool):
            return False
        continuous = all(source.is_open([x for x in range(source.size) if f[x] in row])
                         for row in target.neighborhoods)
        if cert["continuous"] != continuous:
            return False
        if not continuous:
            w = cert["witness"]
            if type(w) is not list or len(w) != 2 or cert["homeomorphism"]:
                return False
            source.subset(w)
            x, y = w
            return y in source.neighborhoods[x] and f[y] not in target.neighborhoods[f[x]]
        if cert["witness"] is not None:
            return False
        bijective = source.size == target.size and len(set(f)) == target.size
        homeo = bijective and all(target.is_open([f[x] for x in row])
                                 for row in source.neighborhoods)
        return cert["homeomorphism"] == homeo
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return False


def finite_metric(distances):
    """Validate an exact rational finite metric; return its discrete topology."""
    if type(distances) is not list:
        raise ValueError("expected matrix")
    n = len(distances)
    if any(type(row) is not list or len(row) != n for row in distances):
        raise ValueError("metric must be square")
    if any(type(q) not in (int, str, Fraction) for row in distances for q in row):
        raise ValueError("use exact rationals, not floats or bools")
    try:
        d = [[Fraction(q) for q in row] for row in distances]
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("invalid rational") from exc
    for i in range(n):
        for j in range(n):
            if (d[i][j] < 0 or (d[i][j] == 0) != (i == j)
                    or d[i][j] != d[j][i]):
                raise ValueError("metric separation or symmetry failure")
            if any(d[i][j] > d[i][k] + d[k][j] for k in range(n)):
                raise ValueError("triangle inequality failure")
    return FiniteTopology.from_rows([[i] for i in range(n)])
