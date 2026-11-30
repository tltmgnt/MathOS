"""Diagnostic only. Demonstrates trust boundaries, never proof evidence."""
from pathlib import Path
import tempfile
from unittest.mock import patch
from mathos.memory import general_theorem as gt, theorem_memory as tm
from mathos.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes) - 1}


T = graph({"op": "const", "name": "True"})
F = graph({"op": "const", "name": "False"})
T_TERM = graph({"op": "const", "name": "True.intro"})
ARROW = graph({"op": "const", "name": "True"}, {"op": "arrow", "left": 0, "right": 0})
IDENTITY = graph({"op": "const", "name": "True"}, {"op": "var", "binder": 0},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 1})


def simulated(g, **kwargs):
    return {**obligation(g), "status": "kernel_checked"}


def probe():
    # Deliberately substitute the trusted executable in an isolated temp directory.
    with tempfile.TemporaryDirectory() as d:
        fake = Path(d) / "not-lean"
        fake.write_text("#!/bin/sh\nif [ \"$1\" = --version ]; then\n"
                        "  echo 'Lean (version 4.14.0, simulated)'\nelse\n"
                        "  echo \"'MathOSUMIR.checked' does not depend on any axioms\"\nfi\n")
        fake.chmod(0o700)
        report = gt.check(F, strategy="decide", lean=str(fake))
        mem = tm.TheoremMemory(":memory:", lean=str(fake))
        try:
            rid = mem.admit(F, {"kind": "strategy", "strategy": "decide"})
            print("UNTRUSTED_EXECUTABLE", report["status"], mem.replay(rid)["evidence"]["status"])
        finally:
            mem.close()
    # One writer and one reader: quarantine commits during in-flight dependency replay.
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "memory.sqlite"
        writer, reader = tm.TheoremMemory(path), tm.TheoremMemory(path)
        try:
            with patch.object(gt, "check", side_effect=simulated):
                a = writer.admit(T, {"kind": "term", "term": T_TERM})
                f = writer.admit(ARROW, {"kind": "term", "term": IDENTITY})
                b = writer.compose(T, f, [a])
            def revoke_during_leaf(g, **kwargs):
                if kwargs.get("proof_term") == T_TERM:
                    writer.quarantine(a, "revoked during replay")
                return simulated(g, **kwargs)
            with patch.object(gt, "check", side_effect=revoke_during_leaf):
                result = reader.replay(b)
                print("IN_FLIGHT_QUARANTINE", result["evidence"]["status"])
                try:
                    reader.replay(b)
                except ValueError as e:
                    print("SUBSEQUENT_REPLAY", str(e))
                else:
                    raise AssertionError("later replay failed to enforce quarantine")
        finally:
            reader.close(); writer.close()


if __name__ == "__main__":
    probe()
