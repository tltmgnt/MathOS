"""Portable theorem recipes, replayed rather than trusted on import."""
from remetheon.memory.theorem_memory import _digest, _contract, _dependencies, _id


def export_records(memory, root):
    """Yield a dependency-first stream of immutable theorem records.

    Check the root and its dependencies before exporting. The receiving
    kernel must replay them again; no worker's status flag is trusted.
    """
    memory.replay(root)
    done, active, stack = set(), set(), [(root, None)]
    while stack:
        rid, body = stack.pop()
        if rid in done:
            continue
        if body is not None:
            active.remove(rid)
            done.add(rid)
            yield {"id": rid, "body": body}
            continue
        if rid in active:
            raise ValueError("cyclic portable dependencies")
        body = memory._load(rid)
        active.add(rid)
        stack.append((rid, body))
        stack.extend((d, None) for d in reversed(body["dependencies"]))


def import_records(memory, records, root, graph, profile):
    """Replay a topologically ordered stream and bind the exact final goal.

    Individually valid intermediate records may remain if a later record
    fails. Import never treats a digest or a claimed worker result as proof.
    """
    _id(root)
    expected = _contract(profile, graph)
    seen = set()
    for record in records:
        if type(record) is not dict or set(record) != {"id", "body"}:
            raise ValueError("invalid portable theorem record")
        rid, body = _id(record["id"]), record["body"]
        if (type(body) is not dict or set(body) != {
                "version", "profile", "graph", "recipe", "dependencies"}
                or body["version"] != "theorem-memory/v1"
                or body["profile"] != profile or _digest(body) != rid
                or _dependencies(body["recipe"]) != body["dependencies"]):
            raise ValueError("portable theorem identity mismatch")
        if rid in seen or any(dep not in seen for dep in body["dependencies"]):
            raise ValueError("duplicate or out-of-order portable record")
        actual = memory.admit(body["graph"], body["recipe"], profile=profile)
        if actual != rid:
            raise ValueError("portable theorem changed identity")
        seen.add(rid)
    if root not in seen:
        raise ValueError("portable root absent")
    result = memory.replay(root)
    if any(result["evidence"].get(k) != v for k, v in expected.items()):
        raise ValueError("portable proof targets a different goal")
    return result
