"""External-corpus evaluator: exact observation matching, not prize solving."""
import argparse
import json
import time
from mathos.research.domain_router import obligation_id,compute,verify
from remetheon.memory.theorem_memory import _json


def evaluate(rows):
    """Each external row provides an obligation and an expected observation.

    Unknown/unresolved cases never count as solved. The evaluator does not
    train on expectations or tune routes. Corpus independence is the
    caller's responsibility.
    """
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"obligation","expected"}:
            raise ValueError("invalid evaluation row")
        body=row["obligation"]
        rid=obligation_id(body)
        if rid in seen:
            raise ValueError("duplicate evaluation obligation")
        seen.add(rid)
        start=time.monotonic()
        try:
            e=verify(body,compute(body))
        except (ValueError,TypeError,ArithmeticError):
            e=None
        actual=None if e is None else e["observation"]
        solved=(e is not None and e["resolved"] and
                _json(actual)==_json(row["expected"]))
        yield {"id":rid,"domain":body["domain"],"operation":body["operation"],
               "outcome":"matched" if solved else "unresolved" if e is None or not e["resolved"] else "mismatch",
               "actual":actual,"expected":row["expected"],"elapsed_seconds":time.monotonic()-start,
               "assurance":None if e is None else e["assurance"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",help="JSONL file with external expected results")
    a=p.parse_args()
    with open(a.corpus,encoding="utf-8") as f:
        for event in evaluate(json.loads(line) for line in f if line.strip()):
            print(json.dumps(event,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
