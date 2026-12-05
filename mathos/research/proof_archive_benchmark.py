"""Synthetic storage controls; no real proof corpus or speedup claim."""
import argparse
import json
import platform
import tempfile
import time
from pathlib import Path

from remetheon.memory.proof_archive import ProofArchive
from remetheon.memory.theorem_memory import INIT_PROFILE,_digest,_json


def measure(count,path):
    if type(count) is not int or count<0:
        raise ValueError("nonnegative count required")
    a=ProofArchive(path)
    try:
        canonical_bytes=0
        start=time.monotonic_ns()
        for n in range(count):
            body={"version":"theorem-memory/v1","profile":INIT_PROFILE,
                  "graph":{"nodes":[{"op":"nat","value":n},
                                    {"op":"eq","left":0,"right":0}],"root":1},
                  "recipe":{"kind":"strategy","strategy":"reflexivity"},
                  "dependencies":[]}
            canonical_bytes+=len(_json(body).encode("utf-8"))
            a.stage(_digest(body),body)
        return {"synthetic_records":count,"canonical_record_payload_bytes":canonical_bytes,
                "archive":a.stats(),"stage_elapsed_ns":time.monotonic_ns()-start}
    finally:
        a.close()


def benchmark(sizes):
    if not sizes:
        raise ValueError("expected benchmark sizes")
    with tempfile.TemporaryDirectory() as tmp:
        rows=[measure(n,Path(tmp)/f"archive-{i}.sqlite") for i,n in enumerate(sizes)]
    return {"version":"mathos-proof-archive-benchmark/v1",
            "scope":"synthetic candidate storage, common recipe, distinct goals",
            "kernel_verified":False,"independent_evaluation":False,
            "environment":{"python":platform.python_version(),"platform":platform.platform()},
            "rows":rows,
            "caution":"Blob payload bytes exclude archive record/index overhead; logical pages include it. Canonical payload bytes are not native database size."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sizes",nargs="+",type=int,default=[10,100,1000])
    args=p.parse_args()
    print(json.dumps(benchmark(args.sizes),indent=2,sort_keys=True))
