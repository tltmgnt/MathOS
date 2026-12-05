#!/usr/bin/env python3
"""Validate the Rust replication parity registry without third-party packages."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STATES = {
    "not_inventoried", "inventoried", "contract_frozen", "port_in_progress",
    "differential_tests_pending", "parity_verified", "deprecated_with_approval",
}
PRIORITIES = {"P0", "P1", "P2"}


def validate(registry_path: Path, root: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read registry: {exc}"]

    capabilities = data.get("capabilities")
    if not isinstance(capabilities, list) or not capabilities:
        return ["capabilities must be a non-empty array"]

    by_id: dict[str, dict] = {}
    for index, item in enumerate(capabilities):
        where = f"capabilities[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object")
            continue
        identifier = item.get("id")
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append(f"{where}.id must be a non-empty string")
            continue
        if identifier in by_id:
            errors.append(f"duplicate capability id: {identifier}")
        by_id[identifier] = item
        for field in ("name", "priority", "status", "acceptance"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                errors.append(f"{identifier}: {field} must be a non-empty string")
        if item.get("priority") not in PRIORITIES:
            errors.append(f"{identifier}: invalid priority {item.get('priority')!r}")
        if item.get("status") not in STATES:
            errors.append(f"{identifier}: invalid status {item.get('status')!r}")
        for field in ("python", "rust", "dependencies", "tests"):
            if not isinstance(item.get(field), list) or any(
                not isinstance(path, str) or not path.strip() for path in item.get(field, [])
            ):
                errors.append(f"{identifier}: {field} must be an array of non-empty strings")
        for field in ("python", "rust", "tests"):
            for relative in item.get(field, []):
                if not (root / relative).exists():
                    errors.append(f"{identifier}: referenced {field} path does not exist: {relative}")
        if item.get("status") == "parity_verified":
            if not item.get("tests") or not item.get("acceptance_evidence"):
                errors.append(
                    f"{identifier}: parity_verified requires tests and acceptance_evidence"
                )

    graph: dict[str, list[str]] = {}
    for identifier, item in by_id.items():
        deps = item.get("dependencies", [])
        if not isinstance(deps, list):
            continue
        graph[identifier] = deps
        for dependency in deps:
            if dependency not in by_id:
                errors.append(f"{identifier}: unknown dependency {dependency}")

    # Three-color DFS detects cycles and reports a concrete path.
    color: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> None:
        color[node] = 1
        stack.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in graph:
                continue
            if color.get(neighbor, 0) == 0:
                visit(neighbor)
            elif color.get(neighbor) == 1:
                start = stack.index(neighbor)
                errors.append("dependency cycle: " + " -> ".join(stack[start:] + [neighbor]))
        stack.pop()
        color[node] = 2

    for node in graph:
        if color.get(node, 0) == 0:
            visit(node)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument(
        "--registry", type=Path, default=Path("rust/parity/registry.json"),
        help="registry path relative to repository root",
    )
    args = parser.parse_args()
    errors = validate(args.root / args.registry, args.root)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print("Rust parity registry valid (structural checks only; this does not certify parity).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
