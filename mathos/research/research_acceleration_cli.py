"""File-based operator interface for typed research tasks and proof exchange."""
import argparse
import json
import os
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE, MATHLIB_PROFILE
from mathos.research.research_acceleration import GapAgenda, solve_request


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--lean")
    parser.add_argument("--mathlib-root")
    parser.add_argument("--timeout", type=float, default=60)
    sub = parser.add_subparsers(dest="command", required=True)
    submit = sub.add_parser("submit")
    submit.add_argument("track")
    submit.add_argument("gap")
    submit.add_argument("graph")
    submit.add_argument("--profile", choices=[INIT_PROFILE, MATHLIB_PROFILE], default=INIT_PROFILE)
    submit.add_argument("--depends", action="append", default=[])
    request = sub.add_parser("request")
    request.add_argument("job")
    request.add_argument("output")
    solve = sub.add_parser("solve")
    solve.add_argument("request")
    solve.add_argument("output")
    solve.add_argument("--actions", required=True, type=int)
    accept = sub.add_parser("accept")
    accept.add_argument("job")
    accept.add_argument("packet")
    status = sub.add_parser("status")
    status.add_argument("job")
    step = sub.add_parser("step")
    step.add_argument("--actions", required=True, type=int)
    for name in ("signed-request", "signed-solve", "signed-accept"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--worker", required=True)
        if name == "signed-request":
            cmd.add_argument("job")
            cmd.add_argument("output")
            cmd.add_argument("--lifetime", type=int, default=600)
        else:
            cmd.add_argument("request")
            if name == "signed-solve":
                cmd.add_argument("output")
                cmd.add_argument("--actions", type=int, required=True)
            else:
                cmd.add_argument("packet")
    a = parser.parse_args(argv)
    if a.command.startswith("signed-"):
        from mathos.research import authenticated_exchange as exchange
        try:
            key = bytes.fromhex(os.environ.get("MATHOS_WORKER_KEY", ""))
            exchange._key(key)
        except ValueError:
            parser.error("MATHOS_WORKER_KEY must be at least 32 random bytes in hex")
    m = TheoremMemory(a.db, lean=a.lean, mathlib_root=a.mathlib_root, timeout=a.timeout)
    try:
        agenda = GapAgenda(m)
        if a.command == "submit":
            result = {"job": agenda.submit(a.track, a.gap, read(a.graph),
                      profile=a.profile, dependencies=a.depends)}
        elif a.command == "request":
            write(a.output, agenda.request(a.job))
            result = {"status": "request_written"}
        elif a.command == "solve":
            packet = solve_request(m, read(a.request), actions=a.actions)
            if packet is None:
                result = {"status": "unresolved"}
            else:
                write(a.output, packet)
                result = {"status": "proof_packet_written"}
        elif a.command == "accept":
            result = {"status": agenda.accept(a.job, read(a.packet))}
        elif a.command == "signed-request":
            write(a.output, exchange.issue(agenda, a.job, a.worker, key, lifetime=a.lifetime))
            result = {"status": "signed_request_written"}
        elif a.command == "signed-solve":
            packet = exchange.respond(m, read(a.request), a.worker, key, actions=a.actions)
            result = {"status": "unresolved"}
            if packet is not None:
                write(a.output, packet)
                result = {"status": "signed_proof_packet_written"}
        elif a.command == "signed-accept":
            result = {"status": exchange.accept(agenda, read(a.request), read(a.packet), a.worker, key)}
        elif a.command == "status":
            result = {"status": agenda.status(a.job)}
        else:
            result = agenda.step(actions=a.actions)
        print(json.dumps(result, sort_keys=True))
    finally:
        m.close()


if __name__ == "__main__":
    main()
