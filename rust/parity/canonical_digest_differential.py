#!/usr/bin/env python3
"""Compare Python's evidence-contract canonical JSON digest to Rust CLI."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
binary = root / "rust" / "target" / "debug" / "remetheon"
vectors = json.loads((root / "rust/crates/remetheon/tests/canonical_digest_vectors.json").read_text())
for i, vector in enumerate(vectors):
    canonical = json.dumps(vector["value"], sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
    expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if expected != vector["sha256"]:
        raise SystemExit(f"Python fixture {i} hash mismatch: {expected}")
    proc = subprocess.run([str(binary), "digest", canonical], text=True,
                          capture_output=True, check=False)
    if proc.returncode or proc.stdout.strip() != expected:
        raise SystemExit(f"Rust digest mismatch for vector {i}: "
                         f"stdout={proc.stdout.strip()!r}, stderr={proc.stderr.strip()!r}")
print(f"Cross-language canonical digest vectors matched: {len(vectors)}")
