"""Explicit finite coverage model for the Lean executable certificate checker.

The translation describes supplied supports, not their authenticity. Record
replay and the mathematical interpretation of withdrawals remain separate.
"""
from mathos.memory.theorem_memory import _id
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def compile_model(supports, scenarios, *, limits=None):
    """Translate disjointness into a deterministic dense route-ID model."""
    budget = Budget(Limits() if limits is None else limits)
    if type(supports) is not dict or type(scenarios) is not dict:
        raise ValueError("expected dictionaries")
    if len(supports) + len(scenarios) > budget.limits.max_nodes:
        raise ResourceLimitError("model node limit exceeded")
    universe, edges = set(), 0

    def normalize(values):
        nonlocal edges
        if type(values) not in (tuple, list):
            raise ValueError("expected record IDs")
        result = set()
        for value in values:
            budget.tick()
            _id(value)
            universe.add(value)
            result.add(value)
            edges += 1
            if (len(universe) > budget.limits.max_nodes or
                    edges > budget.limits.max_edges):
                raise ResourceLimitError("model support limit exceeded")
        return result

    normalized = {}
    for root, support in supports.items():
        budget.tick()
        _id(root)
        normalized[root] = normalize(support)
        if root not in normalized[root]:
            raise ValueError("support omits root")
    roots = sorted(normalized)
    checked = {}
    for name, row in scenarios.items():
        budget.tick()
        if (type(name) is not str or not name or
                type(row) not in (tuple, list) or len(row) != 2 or
                type(row[1]) is not int or row[1] < 0):
            raise ValueError("invalid scenario")
        checked[name] = (normalize(row[0]), row[1])
    names = sorted(checked)
    rows, incidences = [], 0
    for name in names:
        removed, weight = checked[name]
        live = []
        for i, root in enumerate(roots):
            budget.tick(1 + min(len(normalized[root]), len(removed)))
            if normalized[root].isdisjoint(removed):
                live.append(i)
                incidences += 1
                if incidences > budget.limits.max_edges:
                    raise ResourceLimitError("model incidence limit exceeded")
        rows.append({"weight": weight, "live": live})
    return {"routes": list(range(len(roots))), "scenarios": rows,
            "root_ids": roots, "scenario_names": names,
            "work_units": budget.work}


def _prepare(model, k, selected, budget):
    if type(k) is not int or k < 0 or type(selected) is not list:
        raise ValueError("invalid capacity or selection")
    if type(model) is not dict:
        raise ValueError("invalid model")
    routes, rows = model.get("routes"), model.get("scenarios")
    if type(routes) is not list or type(rows) is not list:
        raise ValueError("invalid model rows")
    if len(routes) + len(rows) > budget.limits.max_nodes:
        raise ResourceLimitError("certificate model node limit exceeded")
    if any(type(r) is not int or r < 0 for r in routes):
        raise ValueError("invalid route IDs")
    allowed = set(routes)
    if len(selected) > k or any(type(r) is not int or r not in allowed
                                for r in selected):
        raise ValueError("infeasible selected routes")
    budget.tick(1 + len(routes) + len(selected))
    chosen = set(selected)
    lower, gains, incidences = 0, {r: 0 for r in routes}, 0
    for row in rows:
        budget.tick()
        if (type(row) is not dict or type(row.get("weight")) is not int
                or row["weight"] < 0 or type(row.get("live")) is not list):
            raise ValueError("invalid model scenario")
        live = set()
        for r in row["live"]:
            budget.tick()
            incidences += 1
            if incidences > budget.limits.max_edges:
                raise ResourceLimitError("certificate incidence limit exceeded")
            if type(r) is not int or r < 0:
                raise ValueError("invalid survival ID")
            live.add(r)
        if live & chosen:
            lower += row["weight"]
        else:
            for r in live & allowed:
                budget.tick()
                gains[r] += row["weight"]
    return lower, max(gains.values(), default=0)


def make_certificate(model, k, selected, *, limits=None):
    """Build the tight residual-max cap for an arbitrary feasible selection."""
    budget = Budget(Limits() if limits is None else limits)
    lower, cap = _prepare(model, k, selected, budget)
    return {"selected": list(selected), "lower": lower, "cap": cap,
            "upper": lower + k * cap}


def check_certificate(model, k, cert, *, limits=None):
    """Check the executable Lean predicate's arithmetic on well-formed input.

    This is a Python diagnostic, not a Lean invocation or proof admission.
    Malformed inputs raise, and resource exhaustion is never acceptance.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(cert) is not dict or any(type(cert.get(n)) is not int or cert[n] < 0
                                     for n in ("lower", "cap", "upper")):
        raise ValueError("invalid certificate fields")
    lower, cap = _prepare(model, k, cert.get("selected"), budget)
    return (cert["lower"] == lower and cert["cap"] >= cap
            and cert["upper"] == lower + k * cert["cap"])


def lean_check_expression(model, k, cert):
    """Render only validated natural-number/list syntax, for CI comparison."""
    # Validate shape even for a false arithmetic certificate.
    check_certificate(model, k, cert)

    def nat_list(values):
        return "[" + ", ".join(str(n) for n in values) + "]"

    scenarios = ", ".join(
        "⟨" + str(s["weight"]) + ", " + nat_list(s["live"]) + "⟩"
        for s in model["scenarios"])
    return ("PortfolioExecutableCertificate.check ⟨" +
            nat_list(model["routes"]) + ", [" + scenarios + "]⟩ " +
            str(k) + " ⟨" + nat_list(cert["selected"]) + ", " +
            str(cert["lower"]) + ", " + str(cert["cap"]) + ", " +
            str(cert["upper"]) + "⟩")
