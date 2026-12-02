"""Independent exact polynomial identity oracle for bounded developer fixtures.

No discovery, theorem memory, or kernel dependency. This checks identities,
not certificate provenance or a formal refinement of the native solver.
"""
from fractions import Fraction as Q


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _dimension(n):
    _need(type(n) is int and n > 0, "oracle invalid dimension")
    return n


def _encode(p):
    return [[list(m), format(v.numerator, "x"), format(v.denominator, "x")]
            for m, v in sorted(p.items()) if v]


def _decode(raw, n):
    _dimension(n)
    _need(type(raw) is list, "oracle polynomial list required")
    out = {}
    for row in raw:
        _need(type(row) is list and len(row) == 3, "oracle invalid term")
        m, a, b = row
        _need(type(m) is list and len(m) == n and
              all(type(k) is int and k >= 0 for k in m), "oracle monomial dimension or exponent")
        _need(type(a) is str and type(b) is str, "oracle coefficient encoding")
        try:
            v = Q(int(a, 16), int(b, 16))
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError("oracle coefficient encoding") from exc
        key = tuple(m)
        _need(key not in out and v != 0, "oracle duplicate or zero term")
        out[key] = v
    _need(_encode(out) == raw, "oracle noncanonical polynomial")
    return out


def _poly(*terms):
    return _encode({tuple(m): Q(v) for m, v in terms})


def _sum(parts):
    out = {}
    for p in parts:
        for m, v in p.items():
            out[m] = out.get(m, Q(0)) + v
    return {m: v for m, v in out.items() if v}


def _scale(p, k):
    return {m: v*k for m, v in p.items() if v*k}


def _shape(p, n):
    _dimension(n)
    _need(all(len(m) == n for m in p), "oracle polynomial dimension mismatch")


def _mul(p, q, n):
    _shape(p, n)
    _shape(q, n)
    return _sum({tuple(x+y for x, y in zip(m, k)): v*w}
                for m, v in p.items() for k, w in q.items())


def _power(p, k, n):
    _shape(p, n)
    _need(type(k) is int and k >= 0, "oracle invalid power")
    result = {(0,)*n: Q(1)}
    for _ in range(k):
        result = _mul(result, p, n)
    return result


def _compose(p, components, n):
    _shape(p, len(components))
    for f in components:
        _shape(f, n)
    terms = []
    for m, v in p.items():
        term = {(0,)*n: v}
        for k, f in zip(m, components):
            term = _mul(term, _power(f, k, n), n)
        terms.append(term)
    return _sum(terms)


def _lie(p, f):
    n = len(f)
    _shape(p, n)
    for q in f:
        _shape(q, n)
    terms = []
    for m, v in p.items():
        for i, k in enumerate(m):
            if k:
                reduced = m[:i]+(k-1,)+m[i+1:]
                terms.append(_mul({reduced: v*k}, f[i], n))
    return _sum(terms)


def _components(system):
    n = _dimension(system["dimension"])
    raw = system["components"]
    _need(type(raw) is list and len(raw) == n, "oracle system dimension mismatch")
    return [_decode(p, n) for p in raw]


def _bridge(system, n, m):
    _need(system["domain"] == n and system["codomain"] == m,
          "oracle bridge dimension mismatch")
    raw = system["components"]
    _need(type(raw) is list and len(raw) == m, "oracle bridge component count")
    return [_decode(p, n) for p in raw]


def _sos(raw, n):
    parts = []
    for term in raw:
        w = Q(term["weight"])
        _need(w > 0, "oracle nonpositive square weight")
        p = _decode(term["polynomial"], n)
        parts.append(_scale(_mul(p, p, n), w))
    return _sum(parts)


def _lyapunov(field, item):
    n = field["dimension"]
    f = _components(field)
    v = _decode(item["polynomial"], n)
    norm = {tuple(2*int(i == j) for i in range(n)): Q(1) for j in range(n)}
    _need(all((0,)*n not in p for p in f), "oracle non-equilibrium")
    _need((0,)*n not in v and v == _sum([norm, _sos(item["positivity"], n)]),
          "oracle positivity")
    _need(_scale(_lie(v, f), -1) == _sos(item["decay"], n), "oracle decay")
    return v, f


def oracle(job, envelope):
    """Exact identity cross-check; native verifier still checks provenance."""
    kind, p, item = job["kind"], job["inputs"], envelope["native"]
    if kind == "discrete_invariant":
        n = p["dimension"]
        q = _decode(item["polynomial"], n)
        _need(q == _compose(q, _components(p), n), "oracle discrete invariant")
    elif kind == "continuous_invariant":
        _need(not _lie(_decode(item["polynomial"], p["dimension"]), _components(p)),
              "oracle continuous invariant")
    elif kind == "discrete_bridge":
        f, g = _components(p["target"]), _components(p["source"])
        n = p["target"]["dimension"]
        h = _bridge(item["bridge"], n, p["source"]["dimension"])
        _need([_compose(q, f, n) for q in h] == [_compose(q, h, n) for q in g], "oracle bridge")
    elif kind == "discrete_closure":
        n = p["system"]["dimension"]
        h = [_decode(x, n) for x in item["basis"]]
        f = _components(p["system"])
        g = _components(item["linear_system"])
        _need(len(h) == len(g), "oracle closure dimension")
        _need(h == _bridge(item["bridge"], n, len(h)), "oracle closure bridge mismatch")
        _need([_compose(q, f, n) for q in h] == [_compose(q, h, n) for q in g], "oracle closure")
        _need(len(p["seeds"]) == len(item["seed_rows"]), "oracle seed count")
        for seed, row in zip(p["seeds"], item["seed_rows"]):
            coeff = _decode(row, 1)
            _need(all(i < len(h) for (i,) in coeff), "oracle seed coordinate range")
            reconstruction = _sum(_scale(h[i], v) for (i,), v in coeff.items())
            _need(reconstruction == _decode(seed, n), "oracle seed reconstruction")
    elif kind == "differential_relation":
        n = p["field"]["dimension"]
        q = _decode(p["observable"], n)
        f = _components(p["field"])
        op = _decode(item["operator"], 1)
        _need(bool(op) and max(op)[0] >= 1, "oracle positive order required")
        terms = []
        for k in range(max(op)[0]+1):
            if (k,) in op:
                terms.append(_scale(q, op[(k,)]))
            if k < max(op)[0]:
                q = _lie(q, f)
        _need(not _sum(terms), "oracle differential relation")
    elif kind == "lyapunov":
        _lyapunov(p["field"], item)
    elif kind == "strict_stability":
        v, f = _lyapunov(p["field"], item["lyapunov"])
        k, beta = item["power"], Q(item["rate"])
        n = p["field"]["dimension"]
        _need(beta > 0 and type(k) is int and k >= 1, "oracle strict parameters")
        expected = _sum([_scale(_power(v, k, n), beta), _sos(item["residual"], n)])
        _need(_scale(_lie(v, f), -1) == expected, "oracle strict decay")
    else:
        raise ValueError("unsupported oracle kind")
