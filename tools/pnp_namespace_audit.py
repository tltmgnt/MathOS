"""Scoped PNP migration dependency and compatibility audit, not proof certification."""
import argparse
import ast
from graphlib import TopologicalSorter, CycleError
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "remetheon.research"
LEGACY = "math" + "os.research"
SCOPE = frozenset((
    "pnp_abstraction_frontier",
    "pnp_adaptive_decision",
    "pnp_adaptive_frontier",
    "pnp_analogy",
    "pnp_analogy_frontier",
    "pnp_budget_scheduler",
    "pnp_budget_scheduler_frontier",
    "pnp_certified_learning",
    "pnp_composite_paths",
    "pnp_composite_paths_frontier",
    "pnp_external_satlib",
    "pnp_external_satlib_frontier",
    "pnp_external_satlib_reference",
    "pnp_guarded_library_portfolio",
    "pnp_guarded_library_portfolio_frontier",
    "pnp_guarded_paths",
    "pnp_guarded_paths_frontier",
    "pnp_guided_frontier",
    "pnp_guided_inference",
    "pnp_implication_paths",
    "pnp_implication_paths_frontier",
    "pnp_knowledge_frontier",
    "pnp_knowledge_library",
    "pnp_learned_gate",
    "pnp_learned_gate_frontier",
    "pnp_learning_frontier",
    "pnp_library_ablation",
    "pnp_library_adaptive",
    "pnp_library_adaptive_frontier",
    "pnp_library_admission",
    "pnp_library_admission_frontier",
    "pnp_library_canonical",
    "pnp_library_canonical_frontier",
    "pnp_library_failure_cones",
    "pnp_library_failure_cones_frontier",
    "pnp_library_frontier",
    "pnp_library_guard_refinement",
    "pnp_library_guard_refinement_frontier",
    "pnp_library_incidence",
    "pnp_library_incidence_frontier",
    "pnp_library_lemma_macros",
    "pnp_library_lemma_macros_frontier",
    "pnp_library_memo",
    "pnp_library_memo_frontier",
    "pnp_library_orbit_split",
    "pnp_library_orbit_split_frontier",
    "pnp_proof_abstraction",
    "pnp_proof_library",
    "pnp_schema_portfolio",
    "pnp_schema_portfolio_frontier",
    "pnp_semantic_frontier",
    "pnp_semantic_implication",
    "pnp_signed_horn",
    "pnp_signed_horn_frontier",
))


def import_targets(tree, package):
    """Collect explicit imports, including package-form and function-local imports."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                yield item.name
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                module = importlib.util.resolve_name("." * node.level + module, package)
            yield module
            if module in (CANONICAL, LEGACY):
                for item in node.names:
                    if item.name.startswith("pnp_"):
                        yield module + "." + item.name
            elif module == LEGACY.split(".")[0]:
                for item in node.names:
                    if item.name == "research":
                        yield LEGACY


def dependencies(tree):
    targets = set(import_targets(tree, CANONICAL))
    canonical = {t[len(CANONICAL) + 1:].split(".")[0] for t in targets
                 if t.startswith(CANONICAL + ".pnp_")}
    legacy = sorted(t for t in targets if t == LEGACY or t.startswith(LEGACY + "."))
    return canonical, legacy


def cycle(graph):
    try:
        tuple(TopologicalSorter(graph).static_order())
        return []
    except CycleError as error:
        return list(error.args[1])


def expected_alias(name, cli):
    kind = "module and CLI alias" if cli else "module alias"
    forwarding = ('if __name__ == "__main__":\n'
                  '    raise SystemExit(_implementation.main())\n\n') if cli else ""
    return (f'"""Transitional {kind} for canonical {name}."""\n'
            'import sys\n'
            f'from remetheon.research import {name} as _implementation\n\n'
            + forwarding + 'sys.modules[__name__] = _implementation\n')


def audit(root):
    canonical = root / "remetheon" / "research"
    legacy = root / LEGACY.split(".")[0] / "research"
    canonical_names = {p.stem for p in canonical.glob("*.py")}
    legacy_names = {p.stem for p in legacy.glob("*.py")}
    graph = {}
    legacy_imports = {}
    for path in sorted(canonical.glob("pnp_*.py")):
        targets, old = dependencies(ast.parse(path.read_text(encoding="utf-8"),
                                              filename=str(path)))
        graph[path.stem] = targets
        if old:
            legacy_imports[path.stem] = old
    missing = {n: sorted(graph.get(n, set()) - canonical_names)
               for n in sorted(SCOPE) if graph.get(n, set()) - canonical_names}
    scoped_graph = {n: graph.get(n, set()) & SCOPE for n in sorted(SCOPE)}
    scoped_legacy = {n: legacy_imports[n] for n in sorted(SCOPE & legacy_imports.keys())}
    aliases = {}
    for name in sorted(SCOPE):
        path = legacy / (name + ".py")
        if not path.is_file():
            aliases[name] = "missing"
            continue
        source = path.read_bytes()
        matches = [cli for cli in (False, True)
                   if source == expected_alias(name, cli).encode("utf-8")]
        aliases[name] = ("cli" if matches[0] else "module") if matches else "unexpected"
    # Wider graph cycles are reported, not treated as a new acceptance gate.
    wider_graph = {n: deps & graph.keys() for n, deps in graph.items()}
    report = {
        "scope": sorted(SCOPE),
        "canonical_python_files": len(canonical_names),
        "legacy_python_files": len(legacy_names),
        "legacy_only_python_files": len(legacy_names - canonical_names),
        "missing_canonical_modules": sorted(SCOPE - canonical_names),
        "missing_scoped_dependencies": missing,
        "scoped_legacy_imports": scoped_legacy,
        "all_canonical_pnp_legacy_imports": legacy_imports,
        "scoped_dependencies": {n: sorted(graph.get(n, set())) for n in sorted(SCOPE)},
        "scoped_cycle": cycle(scoped_graph),
        "wider_canonical_pnp_cycle": cycle(wider_graph),
        "aliases": aliases,
        "alias_counts": {kind: list(aliases.values()).count(kind)
                         for kind in ("module", "cli", "missing", "unexpected")},
    }
    report["static_ok"] = not (report["missing_canonical_modules"] or missing
                               or scoped_legacy or report["scoped_cycle"]
                               or any(v not in ("module", "cli") for v in aliases.values()))
    return report


def runtime(root, report):
    """Run both import orders in fresh interpreters, then check CLI forwarding."""
    script = (
        "import importlib,json,sys\n"
        "names,first,second=json.loads(sys.argv[1])\n"
        "for name in names:\n"
        " a=importlib.import_module(first+'.'+name)\n"
        " b=importlib.import_module(second+'.'+name)\n"
        " if a is not b or a.__package__!='remetheon.research':\n"
        "  raise RuntimeError(name+' identity mismatch')\n"
    )
    results = []
    for first, second in ((CANONICAL, LEGACY), (LEGACY, CANONICAL)):
        p = subprocess.run([sys.executable, "-c", script,
                            json.dumps([sorted(SCOPE), first, second])],
                           cwd=root, capture_output=True, text=True, timeout=120)
        results.append({"kind": "import_order", "first": first,
                        "ok": p.returncode == 0, "stderr": p.stderr[-2000:]})
    for name, kind in report["aliases"].items():
        if kind != "cli":
            continue
        for package in (CANONICAL, LEGACY):
            p = subprocess.run([sys.executable, "-m", package + "." + name, "--help"],
                               cwd=root, capture_output=True, text=True, timeout=30)
            results.append({"kind": "cli_help", "module": package + "." + name,
                            "ok": p.returncode == 0, "stderr": p.stderr[-2000:]})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--runtime", action="store_true")
    args = parser.parse_args()
    report = audit(ROOT)
    if args.runtime and report["static_ok"]:
        report["runtime_checks"] = runtime(ROOT, report)
        report["runtime_ok"] = all(r["ok"] for r in report["runtime_checks"])
    output = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["static_ok"] and (not args.runtime or report.get("runtime_ok")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
