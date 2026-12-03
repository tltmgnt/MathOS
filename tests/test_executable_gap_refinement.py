"""Kernel-checked finite fixtures linking executable Lean and Python coverage."""
import itertools
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive


def lean_list(value):
    if isinstance(value, list):
        return "[" + ", ".join(lean_list(v) for v in value) + "]"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int and value >= 0:
        return str(value)
    raise ValueError("fixture must contain only nonnegative integers and lists/booleans")


def fixture(graph, target, *, restrict=False):
    original = analyze_recursive(graph, target)
    if restrict:
        # Independent worklist projection; whole graph already validated.
        keep, pending = set(), [target]
        while pending:
            key = pending.pop()
            if key not in keep:
                keep.add(key)
                pending.extend(d for route in graph[key].routes for d in route)
        graph = {k: graph[k] for k in keep}
    ids = {key: i for i, key in enumerate(sorted(graph, reverse=restrict))}
    seeds = [[] for _ in graph]
    routes = [[] for _ in graph]
    opens = []
    for key, claim in graph.items():
        i = ids[key]
        if claim.state == "open":
            seeds[i] = [[i]]
            opens.append(key)
        elif claim.state == "established_external":
            seeds[i] = [[]]
        else:
            routes[i] = [[ids[d] for d in (dict.fromkeys(r) if restrict else r)]
                         for r in claim.routes]
    bound = sum(c.state == "derived" for c in graph.values())
    family = original["minimal_completion_sets"]
    if restrict and bound != original["productive_round_bound"]:
        raise AssertionError("reachable derived bound mismatch")
    assignments = []
    expected = []
    for n in range(len(opens) + 1):
        for s in itertools.combinations(sorted(opens), n):
            assignments.append([ids[k] for k in s])
            expected.append(any(set(p) <= set(s) for p in family))
    # All generated data are finite numeric lists, not user-provided Lean code.
    return (
        "example : ((" + lean_list(assignments) + " : List (List Nat)).map "
        "(fun s => coveredB (execRound "
        "(fun a => (" + lean_list(seeds) + " : List ExecFamily)[a]?.getD []) "
        "(fun a => (" + lean_list(routes) + " : List (List (List Nat)))[a]?.getD []) "
        + str(bound) + " " + str(ids[target]) + ") s)) = "
        + lean_list(expected) + " := by decide\n"
    )


def derived(*routes):
    return Claim("derived", "derived", routes)


class ExecutableGapRefinementTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_fixture_correspondence(self):
        choices = [
            (("x",),), (("y",),), (("a",),), (("b",),),
            (("a", "b"),), (("x", "y"),), (("a",), ("y",)), (("b",), ("x",)),
        ]
        checks = []
        for left, right in itertools.product(choices, repeat=2):
            graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                     "x": derived(*left), "y": derived(*right)}
            checks.extend(fixture(graph, target) for target in ("x", "y"))
        graph = {"a": Claim("a", "open"), "e": Claim("e", "established_external"),
                 "x": derived(("a", "a"), ("e",)), "y": derived(("x", "x"), ("y",))}
        checks.extend(fixture(graph, target) for target in ("e", "x", "y"))
        self.assertEqual(len(checks), 131)
        for left, right in itertools.product(choices, repeat=2):
            graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                     "x": derived(*(r + r for r in left)),
                     "y": derived(*(r + r for r in right)),
                     "unrelated": derived(("unrelated",))}
            checks.extend(fixture(graph, target, restrict=True) for target in ("x", "y"))
        self.assertEqual(len(checks), 259)
        source = Path(__file__).resolve().parents[1] / "formal" / "RecursiveGapPlanning.lean"
        with tempfile.TemporaryDirectory() as directory:
            generated = Path(directory) / "GapFixtureReplay.lean"
            generated.write_text(source.read_text(encoding="utf-8") +
                                 "\nopen RecursiveGapPlanning\nset_option maxRecDepth 4096\n"
                                 "set_option maxHeartbeats 1000000\n" + "".join(checks),
                                 encoding="utf-8")
            result = subprocess.run(["lean", str(generated)], capture_output=True,
                                    text=True, timeout=180)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("sorryAx", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
