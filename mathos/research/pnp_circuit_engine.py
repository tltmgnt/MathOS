"""Certificate-oriented Boolean circuit research for the P versus NP program.

Finite, acyclic, single-output circuits over a fixed fan-in-two Boolean basis.
No fixed application-level circuit size or input-count cap. Exact SAT
reasoning and sparse algebraic normal forms can still take exponential time.
"""
from remetheon.memory.open_research import cnf, solve_sat, verify_sat


_ARITY = {"false": 0, "true": 0, "not": 1, "and": 2, "or": 2, "xor": 2}


def circuit(n, gates, output):
    """Wires 1..n are inputs; subsequent wires are topologically ordered gates."""
    if type(n) is not int or n < 0 or type(gates) is not list:
        raise ValueError("invalid circuit inputs")
    result = []
    for wire, gate in enumerate(gates, n+1):
        if type(gate) is not dict or set(gate) != {"op", "args"}:
            raise ValueError("invalid circuit gate")
        op, args = gate["op"], gate["args"]
        if (type(op) is not str or op not in _ARITY or type(args) is not list
                or len(args) != _ARITY[op] or any(type(x) is not int or
                                                 not 1 <= x < wire for x in args)):
            raise ValueError("invalid gate arity or wire reference")
        result.append({"op": op, "args": list(args)})
    if type(output) is not int or not 1 <= output <= n+len(gates):
        raise ValueError("invalid output wire")
    return {"n": n, "gates": result, "output": output}


def _read(c):
    if type(c) is not dict or set(c) != {"n", "gates", "output"}:
        raise ValueError("invalid circuit record")
    return circuit(c["n"], c["gates"], c["output"])


def evaluate(c, values):
    c = _read(c)
    values = list(values)
    if len(values) != c["n"] or any(type(x) is not bool for x in values):
        raise ValueError("expected total Boolean input assignment")
    wires = [False, *values]
    for gate in c["gates"]:
        op = gate["op"]
        a = [wires[x] for x in gate["args"]]
        v = (False if op == "false" else True if op == "true" else
             not a[0] if op == "not" else a[0] and a[1] if op == "and" else
             a[0] or a[1] if op == "or" else a[0] != a[1])
        wires.append(v)
    return wires[c["output"]]


def gate_clauses(op, args, z):
    """Constant-size Tseitin equivalences for a fresh output z."""
    if op == "false":
        return [(-z,)]
    if op == "true":
        return [(z,)]
    a = args[0]
    if op == "not":
        return [(a, z), (-a, -z)]
    b = args[1]
    if op == "and":
        return [(-a, -b, z), (a, -z), (b, -z)]
    if op == "or":
        return [(a, b, -z), (-a, z), (-b, z)]
    if op == "xor":
        return [(a, b, -z), (a, -b, z), (-a, b, z), (-a, -b, -z)]
    raise ValueError("unknown gate")


def _encode(c, clauses, cache, next_wire):
    """Share identical gates across encodings; never identify semantic guesses."""
    wires = list(range(c["n"]+1))
    for gate in c["gates"]:
        args = tuple(wires[x] for x in gate["args"])
        op = gate["op"]
        if op in ("and", "or", "xor"):
            args = tuple(sorted(args))
        key = (op, args)
        if key not in cache:
            next_wire += 1
            cache[key] = next_wire
            clauses.extend(gate_clauses(op, args, next_wire))
        wires.append(cache[key])
    return wires[c["output"]], next_wire


def miter(a, b):
    """Satisfiable precisely when the same inputs give different outputs."""
    a, b = _read(a), _read(b)
    if a["n"] != b["n"]:
        raise ValueError("different input universes")
    clauses, cache = [], {}
    x, k = _encode(a, clauses, cache, a["n"])
    y, k = _encode(b, clauses, cache, k)
    clauses.extend([(x, y), (-x, -y)])
    return k, cnf(k, clauses)


def compare(a, b, *, solver=solve_sat):
    n, clauses = miter(a, b)
    proof = solver(n, clauses)
    if not verify_sat(n, clauses, proof):
        raise ValueError("invalid solver certificate")
    result = {"version": "circuit-miter/v1",
              "status": "equivalent" if proof["status"] == "unsat" else "different",
              "evidence": proof}
    if not verify_comparison(a, b, result):
        raise ValueError("circuit comparison replay failed")
    return result


def verify_comparison(a, b, result):
    try:
        if (set(result) != {"version", "status", "evidence"} or
                result["version"] != "circuit-miter/v1"):
            return False
        n, clauses = miter(a, b)
        proof = result["evidence"]
        if not verify_sat(n, clauses, proof):
            return False
        if proof["status"] == "unsat":
            return result["status"] == "equivalent"
        true = set(proof["true"])
        values = [i in true for i in range(1, a["n"]+1)]
        return (result["status"] == "different" and
                evaluate(a, values) != evaluate(b, values))
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def metrics(c):
    """Output-cone gate count and depth, excluding dead gates."""
    c = _read(c)
    n = c["n"]
    depth = [0]*(n+1)
    for gate in c["gates"]:
        args = gate["args"]
        depth.append(1+max((depth[x] for x in args), default=-1))
    seen, pending = set(), [c["output"]]
    while pending:
        x = pending.pop()
        if x in seen:
            continue
        seen.add(x)
        if x > n:
            pending.extend(c["gates"][x-n-1]["args"])
    return {"gates": sum(x>n for x in seen), "depth": depth[c["output"]],
            "reachable_inputs": sum(x<=n for x in seen)}


def _mul(a, b):
    # Boolean quotient ring: x_i^2 = x_i. Coefficients are in GF(2).
    result = set()
    for x in a:
        for y in b:
            m = x | y
            if m in result:
                result.remove(m)
            else:
                result.add(m)
    return result


def _polynomial(op, args):
    if op == "false":
        return set()
    if op == "true":
        return {0}
    a = args[0]
    if op == "not":
        return a ^ {0}
    b = args[1]
    if op == "xor":
        return a ^ b
    product = _mul(a, b)
    return product if op == "and" else a ^ b ^ product


def _trace(c):
    n = c["n"]
    wires = [set(), *({1<<i} for i in range(n))]
    for gate in c["gates"]:
        wires.append(_polynomial(gate["op"], [wires[x] for x in gate["args"]]))
    return wires


def _bounds(poly):
    degree = max((m.bit_count() for m in poly), default=0)
    support = 0
    for monomial in poly:
        support |= monomial
    # For every equivalent circuit over the declared basis, degree <= 2^depth.
    return {"degree": degree, "essential_inputs": support.bit_count(),
            "depth_lower_bound": (degree-1).bit_length() if degree > 1 else 0,
            "binary_gate_lower_bound": max(0, support.bit_count()-1)}


def algebraic_certificate(c):
    """Exact sparse ANF at each gate, plus restricted-basis lower bounds."""
    c = _read(c)
    wires = _trace(c)
    # Hex strings avoid the JSON decimal integer conversion ceiling.
    return {"version": "circuit-anf/v1",
            "trace": [[format(m,"x") for m in sorted(p)] for p in wires[c["n"]+1:]],
            "bounds": _bounds(wires[c["output"]])}


def verify_algebraic(c, certificate):
    """Replay each local polynomial identity, then recompute the output bounds."""
    try:
        c = _read(c)
        if (set(certificate) != {"version","trace","bounds"} or
                certificate["version"] != "circuit-anf/v1" or
                type(certificate["trace"]) is not list or
                len(certificate["trace"]) != len(c["gates"])):
            return False
        n = c["n"]
        wires = [set(), *({1<<i} for i in range(n))]
        for gate, row in zip(c["gates"], certificate["trace"]):
            if type(row) is not list or any(type(x) is not str for x in row):
                return False
            parsed = [int(x,16) for x in row]
            if (any(x<0 or x.bit_length()>n for x in parsed) or
                    row != [format(x,"x") for x in sorted(set(parsed))]):
                return False
            expected = _polynomial(gate["op"], [wires[x] for x in gate["args"]])
            if set(parsed) != expected:
                return False
            wires.append(set(parsed))
        bounds = certificate["bounds"]
        expected = _bounds(wires[c["output"]])
        return (type(bounds) is dict and set(bounds)==set(expected) and
                all(type(bounds[k]) is int and bounds[k]==v for k,v in expected.items()))
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def fold_family(n, op, *, balanced=True):
    """Construct arbitrary finite AND/OR/XOR families, with explicit topology."""
    if type(n) is not int or n<1 or op not in ("and","or","xor"):
        raise ValueError("invalid circuit family")
    gates = []
    def merge(a,b):
        gates.append({"op":op,"args":[a,b]})
        return n+len(gates)
    if balanced:
        layer = list(range(1,n+1))
        while len(layer)>1:
            layer = [merge(layer[i],layer[i+1]) if i+1<len(layer) else layer[i]
                     for i in range(0,len(layer),2)]
        out = layer[0]
    else:
        out = 1
        for i in range(2,n+1):
            out = merge(out,i)
    return circuit(n,gates,out)


def _output_poly(c, cert):
    if c["output"] <= c["n"]:
        return {1 << (c["output"]-1)}
    return {int(m,16) for m in cert["trace"][c["output"]-c["n"]-1]}


def compare_algebraic(a, b):
    """Compare exact Boolean functions by their unique multilinear ANFs."""
    a, b = _read(a), _read(b)
    if a["n"] != b["n"]:
        raise ValueError("different input universes")
    x, y = algebraic_certificate(a), algebraic_certificate(b)
    return {"version": "circuit-anf-comparison/v1", "left": x, "right": y,
            "status": "equivalent" if _output_poly(a,x)==_output_poly(b,y) else "different"}


def verify_algebraic_comparison(a, b, result):
    try:
        a, b = _read(a), _read(b)
        if (a["n"] != b["n"] or set(result) != {"version","left","right","status"}
                or result["version"] != "circuit-anf-comparison/v1"):
            return False
        x, y = result["left"], result["right"]
        return (verify_algebraic(a,x) and verify_algebraic(b,y) and
                result["status"] == ("equivalent" if _output_poly(a,x)==_output_poly(b,y)
                                     else "different"))
    except (ValueError,TypeError,KeyError,AttributeError):
        return False
