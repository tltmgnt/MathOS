"""Versioned visible explanation/transfer pilot and review-bound scoring.

The machine checks exact answers, split integrity and review binding, not
the mathematical quality of free-form prose. Public fixtures are never
independent held-out evidence. A review is declared metadata, not an
authenticated reviewer identity.
"""
import argparse
import json
import re
from pathlib import Path
from remetheon.memory.theorem_memory import _digest, _json

DIMENSIONS=("mathematical_correctness","justification","assumption_scope","clarity")
_SPLITS={"dev","test"}
_SHA=re.compile(r"[0-9a-f]{64}")


def _require(ok,message):
    if not ok:
        raise ValueError(message)


def _text(x):
    return type(x) is str and bool(x.strip())


def _exact(x):
    return type(x) in (bool,int)


def validate(dataset):
    _require(type(dataset) is dict and set(dataset)==
             {"version","dataset","provenance","rubric","items"},"invalid dataset fields")
    _require(dataset["version"]=="mathos-explanation-transfer/v1"
             and _text(dataset["dataset"]),"unsupported dataset")
    p=dataset["provenance"]
    _require(type(p) is dict and set(p)=={"author_type","source","visibility","independent_held_out"}
             and p["author_type"]=="developer_authored" and _text(p["source"])
             and p["visibility"]=="public_in_repository" and p["independent_held_out"] is False,
             "pilot cannot claim independent held-out provenance")
    r=dataset["rubric"]
    _require(type(r) is dict and set(r)=={"version","dimensions","scale"}
             and r["version"]=="explanation-rubric/v1" and r["dimensions"]==list(DIMENSIONS)
             and type(r["scale"]) is dict and set(r["scale"])=={"0","1","2"}
             and all(_text(v) for v in r["scale"].values()),"invalid rubric")
    rows=dataset["items"]
    _require(type(rows) is list and bool(rows),"empty dataset")
    by_id={}
    families={}
    prompts=set()
    for row in rows:
        _require(type(row) is dict and set(row)==
                 {"id","split","family","role","source_id","prompt","expected","key"},
                 "invalid item fields")
        _require(all(_text(row[k]) for k in ("id","family","prompt","key"))
                 and row["split"] in _SPLITS and row["role"] in ("source","transfer")
                 and _exact(row["expected"]),"invalid item")
        _require(row["id"] not in by_id,"duplicate item")
        normalized=" ".join(row["prompt"].casefold().split())
        _require(normalized not in prompts,"duplicate prompt")
        prompts.add(normalized)
        _require(families.setdefault(row["family"],row["split"])==row["split"],
                 "family crosses evaluation splits")
        by_id[row["id"]]=row
    _require(set(families.values())==_SPLITS,"both splits required")
    for row in rows:
        if row["role"]=="source":
            _require(row["source_id"] is None,"source item has parent")
        else:
            parent=by_id.get(row["source_id"])
            _require(parent is not None and parent["role"]=="source"
                     and parent["family"]==row["family"] and parent["split"]==row["split"],
                     "invalid transfer parent")
    _require(all(any(t["source_id"]==s["id"] for t in rows)
                 for s in rows if s["role"]=="source"),"source lacks transfer case")
    return dataset


def dataset_id(dataset):
    return _digest(validate(dataset))


def prompts(dataset,split):
    """Candidate-facing projection excludes answer keys and expected values.

    This is not secrecy: the entire pilot is public.
    """
    validate(dataset)
    _require(split in _SPLITS,"invalid split")
    return {"version":"mathos-explanation-prompts/v1","dataset":dataset_id(dataset),
            "split":split,"items":[{k:v for k,v in r.items() if k not in ("expected","key")}
                                  for r in dataset["items"] if r["split"]==split]}


def _answers(dataset,split,submission):
    _require(type(submission) is dict and set(submission)==
             {"version","dataset","split","system","answers"},"invalid submission")
    _require(submission["version"]=="mathos-explanation-submission/v1"
             and submission["dataset"]==dataset_id(dataset) and submission["split"]==split
             and _text(submission["system"]) and type(submission["answers"]) is list,
             "submission binding mismatch")
    ids={r["id"] for r in dataset["items"] if r["split"]==split}
    answers={}
    for a in submission["answers"]:
        _require(type(a) is dict and set(a)=={"id","status","answer","explanation"}
                 and a["id"] in ids and a["id"] not in answers
                 and type(a["explanation"]) is str,"invalid answer")
        _require((a["status"]=="answered" and _exact(a["answer"]) and _text(a["explanation"]))
                 or (a["status"]=="abstained" and a["answer"] is None),"invalid answer status")
        answers[a["id"]]=a
    return answers


def _reviews(dataset,submission,answers,review):
    if review is None:
        return {}
    _require(type(review) is dict and set(review)==
             {"version","dataset","submission","reviewer","scores"},"invalid review")
    _require(review["version"]=="mathos-explanation-review/v1"
             and review["dataset"]==dataset_id(dataset)
             and review["submission"]==_digest(submission)
             and _text(review["reviewer"]) and type(review["scores"]) is list,
             "review binding mismatch")
    scores={}
    for row in review["scores"]:
        _require(type(row) is dict and set(row)=={"id","ratings","rationale"}
                 and row["id"] in answers and answers[row["id"]]["status"]=="answered"
                 and row["id"] not in scores and _text(row["rationale"]),"invalid review row")
        ratings=row["ratings"]
        _require(type(ratings) is dict and set(ratings)==set(DIMENSIONS)
                 and all(type(v) is int and 0<=v<=2 for v in ratings.values()),"invalid ratings")
        scores[row["id"]]=row
    return scores


def evaluate(dataset,split,submission,*,review=None):
    """Score exact answers separately from declared human rubric ratings.

    Missing and abstained items stay in the denominator. Transfer success
    requires both source and target correct. No text matching masquerades
    as explanation-quality assessment.
    """
    validate(dataset)
    _require(split in _SPLITS,"invalid split")
    answers=_answers(dataset,split,submission)
    reviews=_reviews(dataset,submission,answers,review)
    rows=[]
    for item in dataset["items"]:
        if item["split"]!=split:
            continue
        a=answers.get(item["id"])
        status="missing" if a is None else a["status"]
        correct=(status=="answered" and _json(a["answer"])==_json(item["expected"]))
        rows.append({"id":item["id"],"family":item["family"],"role":item["role"],
                     "source_id":item["source_id"],"status":status,"correct":correct,
                     "review":reviews.get(item["id"])})
    by_id={r["id"]:r for r in rows}
    transfers=[r for r in rows if r["role"]=="transfer"]
    reviewed=[r["review"] for r in rows if r["review"] is not None]
    return {"version":"mathos-explanation-report/v1","dataset":dataset_id(dataset),
            "submission":_digest(submission),"split":split,
            "independent_held_out":False,"reviewer_authenticated":False,
            "total":len(rows),"answered":sum(r["status"]=="answered" for r in rows),
            "correct":sum(r["correct"] for r in rows),
            "missing":sum(r["status"]=="missing" for r in rows),
            "abstained":sum(r["status"]=="abstained" for r in rows),
            "transfer_total":len(transfers),
            "transfer_target_correct":sum(r["correct"] for r in transfers),
            "transfer_pairs_correct":sum(r["correct"] and by_id[r["source_id"]]["correct"]
                                         for r in transfers),
            "reviewed":len(reviewed),"rubric_points":
                {d:sum(r["ratings"][d] for r in reviewed) for d in DIMENSIONS}
                if reviewed else None,
            "rubric_max_per_dimension":2*len(reviewed),
            "items":rows}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,default=Path("docs/portfolio/EXPLANATION_TRANSFER.v1.json"))
    p.add_argument("--split",choices=sorted(_SPLITS),default="dev")
    p.add_argument("--submission",type=Path)
    p.add_argument("--review",type=Path)
    args=p.parse_args(argv)
    dataset=validate(json.loads(args.dataset.read_text(encoding="utf-8")))
    if args.review and not args.submission:
        p.error("--review requires --submission")
    result=(evaluate(dataset,args.split,json.loads(args.submission.read_text(encoding="utf-8")),
                    review=json.loads(args.review.read_text(encoding="utf-8")) if args.review else None)
            if args.submission else prompts(dataset,args.split))
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
