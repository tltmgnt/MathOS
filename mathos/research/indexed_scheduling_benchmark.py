"""Reproducible local queue scaling controls; no network throughput claim."""
import argparse
import json
import platform
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from mathos.research import domain_router as router
from mathos.research.indexed_scheduling import IndexedResearch
from mathos.research.unified_research import UnifiedResearch


def measure(queue_type, count, path):
    q=queue_type(path)
    try:
        for n in range(count):
            q.enqueue(router.request("prime.count",{"n":n}))
        target=q.enqueue(router.request("elliptic.local",{
            "curve":{"a":0,"b":-2},"prime":5}))["id"]
        with patch.object(router,"obligation_id",wraps=router.obligation_id) as checked:
            start=time.monotonic_ns()
            claim=q.claim_domain("benchmark",domains=["bsd"])
            elapsed=time.monotonic_ns()-start
            validations=checked.call_count
        if claim is None or claim["id"]!=target:
            raise ValueError("incorrect selected task")
        pages=q.db.execute("PRAGMA page_count").fetchone()[0]
        page_size=q.db.execute("PRAGMA page_size").fetchone()[0]
        return {"incompatible_tasks":count,"selected_exactly":True,
                "task_identity_validations":validations,
                "elapsed_wall_ns":elapsed,"sqlite_logical_page_bytes":pages*page_size}
    finally:
        q.close()


def benchmark(sizes):
    if not sizes or any(type(n) is not int or n<0 for n in sizes):
        raise ValueError("nonnegative benchmark sizes required")
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,n in enumerate(sizes):
            baseline=measure(UnifiedResearch,n,Path(tmp)/f"baseline-{i}.sqlite")
            indexed=measure(IndexedResearch,n,Path(tmp)/f"indexed-{i}.sqlite")
            rows.append({"baseline":baseline,"indexed":indexed})
    return {"version":"mathos-indexed-scheduling-benchmark/v1",
            "scope":"local synthetic compatible-claim controls",
            "python":platform.python_version(),"platform":platform.platform(),
            "rows":rows,"independent_evaluation":False,
            "timing_scope":"one filtered claim; excludes population and index creation",
            "storage_scope":"logical SQLite pages, not total filesystem or proof storage"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sizes",nargs="+",type=int,default=[10,100,1000])
    args=p.parse_args()
    print(json.dumps(benchmark(args.sizes),indent=2,sort_keys=True))
