#!/usr/bin/env python3
"""Deterministic Python/Rust differential check for linear equations."""
from __future__ import annotations
import argparse
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

def load_python_engine(root: Path):
    spec = importlib.util.spec_from_file_location("remetheon_math_engine", root / "remetheon" / "math_engine.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load Python reference implementation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.MathEngine()

def rust_result(binary: Path, equation: str):
    proc = subprocess.run([str(binary), "math", equation], capture_output=True, text=True, check=False)
    if proc.returncode:
        message = proc.stderr.strip()
        if message.startswith("error: "):
            message = message[7:]
        return ("error", message)
    return ("result", json.loads(proc.stdout))

def python_result(engine, equation: str):
    try:
        return ("result", engine.solve_linear(equation))
    except Exception as exc:
        return ("error", str(exc))

def cases():
    rng = random.Random(20261205)
    examples = [
        "x=0", "-x + 3 = 7", "2*x-5=0", "+2 x + 1 = +5",
        "0x + 4 = 4", "0x+4=5", "2x + 1 = 2.5",
        "2x + 1 = y", "2x + 1 = 2 = 2", "2x + 1",
        "2x + -1 = 3", "2x + 1 = 3 trailing",
        f"{10**50}x = {10**50}", f"{10**50}x = 1",
        f"{-(10**70)}x + {10**65} = {10**60}",
    ]
    for _ in range(300):
        a = rng.randint(-10**80, 10**80) or 1
        b = rng.randint(-10**80, 10**80)
        c = rng.randint(-10**80, 10**80)
        sign = "+" if b >= 0 else "-"
        coefficient = str(a) if a not in (1, -1) else ("+" if a == 1 else "-")
        examples.append(f"{coefficient}*x {sign} {abs(b)} = {c}")
    return examples

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    root = args.root.resolve()
    binary = root / "rust" / "target" / "debug" / "remetheon"
    if not binary.exists():
        sys.exit(f"Rust CLI not built: {binary}")
    engine = load_python_engine(root)
    all_cases = cases()
    failures = []
    for equation in all_cases:
        expected, actual = python_result(engine, equation), rust_result(binary, equation)
        if expected != actual:
            failures.append((equation, expected, actual))
    print(f"Python/Rust differential inputs: {len(all_cases)}")
    if failures:
        for equation, expected, actual in failures[:20]:
            print(f"MISMATCH {equation!r}\n Python: {expected}\n Rust: {actual}")
        sys.exit(1)
    print("All differential cases match exactly.")

if __name__ == "__main__":
    main()
