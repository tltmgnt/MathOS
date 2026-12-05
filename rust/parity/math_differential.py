#!/usr/bin/env python3
"""Deterministic Python/Rust differential check for the linear-equation contract.

Run from any directory: python rust/parity/math_differential.py --root .
The Rust CLI must already be built at rust/target/debug/remetheon.
This is a focused corpus, not proof of full repository parity.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

ERROR = "Unsupported equation. Example: 2x + 5 = 13"


def load_python_engine(root: Path):
    path = root / "remetheon" / "math_engine.py"
    spec = importlib.util.spec_from_file_location("remetheon_math_engine", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load Python reference: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.MathEngine()


def rust_result(binary: Path, equation: str):
    proc = subprocess.run(
        [str(binary), "math", equation],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode:
        message = proc.stderr.strip()
        if message.startswith("error: "):
            message = message[len("error: "):]
        return ("error", message)
    try:
        return ("result", json.loads(proc.stdout))
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Rust CLI emitted invalid JSON for {equation!r}: {proc.stdout}") from exc


def python_result(engine, equation: str):
    try:
        return ("result", engine.solve_linear(equation))
    except Exception as exc:
        return ("error", str(exc))


def generated_cases():
    # Reproducible random arithmetic; bounded so current Rust i128 exact checks
    # remain safe. The separately declared large-integer case tracks a known gap.
    rng = random.Random(20261205)
    cases = [
        "x=0", "-x + 3 = 7", "2*x-5=0", "+2 x + 1 = +5",
        "0x + 4 = 4", "0x+4=5", "2x + 1 = 2.5",
        "2x + 1 = y", "2x + 1 = 2 = 2", "2x + 1",
        "2x + -1 = 3", "2x + 1 = 3 trailing",
    ]
    for _ in range(240):
        a = rng.randint(-10**12, 10**12)
        if a == 0:
            a = 1
        b = rng.randint(-10**12, 10**12)
        c = rng.randint(-10**12, 10**12)
        sign = "+" if b >= 0 else "-"
        magnitude = abs(b)
        coefficient = str(a) if a not in (1, -1) else ("+" if a == 1 else "-")
        cases.append(f"{coefficient} * x {sign} {magnitude} = {c}")
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--strict", action="store_true",
                        help="also fail for the explicitly recorded Python-bigint/Rust-i128 gap")
    args = parser.parse_args()
    root = args.root.resolve()
    binary = root / "rust" / "target" / "debug" / "remetheon"
    if not binary.exists():
        sys.exit(f"Rust CLI not built: {binary} (run cargo build --bin remetheon in rust/)")
    engine = load_python_engine(root)

    failures = []
    checked = 0
    for equation in generated_cases():
        expected = python_result(engine, equation)
        actual = rust_result(binary, equation)
        checked += 1
        if expected != actual:
            failures.append((equation, expected, actual))

    # Python's Fraction/int contract is arbitrary precision; Rust currently
    # parses coefficients into i128. Verify and report this known, explicit gap.
    huge = f"{10**50}x = {10**50}"
    py_huge = python_result(engine, huge)
    rust_huge = rust_result(binary, huge)
    known_gap = py_huge[0] == "result" and rust_huge[0] == "error"
    if not known_gap:
        failures.append(("known bigint boundary", py_huge, rust_huge))

    print(f"Differential cases checked: {checked}")
    print("Known contract gap (Python arbitrary precision vs Rust i128): "
          + ("reproduced" if known_gap else "NOT reproduced"))
    if failures:
        for equation, expected, actual in failures[:20]:
            print(f"MISMATCH {equation!r}\n  Python: {expected}\n  Rust:   {actual}")
        sys.exit(1)
    if args.strict and known_gap:
        sys.exit("strict parity mode: known arbitrary-precision mismatch remains")
    print("Supported corpus matches; capability remains differential_tests_pending.")


if __name__ == "__main__":
    main()
