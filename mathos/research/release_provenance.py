"""Scoped release provenance audit for public, explicitly listed artifacts.

Git objects are read from the selected checkout, not arbitrary filesystem
paths. No content is published or copied. The result is a structural review
aid, not a secret scanner, signature, license opinion, or release approval.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

from remetheon.memory.theorem_memory import _digest, _json

KINDS={"source","documentation","dataset","model","configuration","license"}
CLASSIFICATIONS={"public","restricted","unknown"}
REVIEW_FIELDS=("security","privacy","model_data_provenance","licensing",
               "verification","release_scope")
_SHA=re.compile(r"[0-9a-f]{40}")
_HASH=re.compile(r"[0-9a-f]{64}")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def _text(value):
    return type(value) is str and bool(value.strip())


def _path(value):
    require(_text(value) and "\\" not in value and "\x00" not in value
            and "\n" not in value and "\r" not in value,"invalid artifact path")
    p=PurePosixPath(value)
    require(not p.is_absolute() and str(p)==value and
            all(x not in ("",".","..",".git") for x in p.parts),
            "invalid artifact path")
    return value


def _seal(body):
    body=json.loads(_json(body))
    return {**body,"id":_digest(body)}


def validate_inventory(inventory):
    require(type(inventory) is dict and set(inventory)==
            {"version","scope","artifacts","model_use"} and
            inventory["version"]=="mathos-release-inventory/v1" and
            _text(inventory["scope"]) and type(inventory["artifacts"]) is list
            and bool(inventory["artifacts"]),"invalid inventory")
    seen=set()
    for a in inventory["artifacts"]:
        require(type(a) is dict and set(a)==
                {"path","kind","classification","origin","license","redistribution"},
                "invalid artifact fields")
        p=_path(a["path"])
        require(p not in seen and a["kind"] in KINDS and
                a["classification"] in CLASSIFICATIONS and _text(a["origin"]) and
                (a["license"] is None or _text(a["license"])) and
                a["redistribution"] in ("unknown","declared_allowed","prohibited"),
                "invalid artifact metadata")
        seen.add(p)
    m=inventory["model_use"]
    require(type(m) is dict and set(m)=={"status","identifier","revision","license","notes"}
            and m["status"] in ("unknown","none_declared","declared")
            and _text(m["notes"])
            and all(m[k] is None or _text(m[k]) for k in ("identifier","revision","license")),
            "invalid model metadata")
    if m["status"]=="none_declared":
        require(all(m[k] is None for k in ("identifier","revision","license")),
                "inconsistent no-model declaration")
    return inventory


def _git(root,*args):
    proc=subprocess.run(["git","-C",str(root),*args],capture_output=True,check=False)
    require(proc.returncode==0,"git inspection failed")
    return proc.stdout


def inspect(root,inventory,*,source_sha):
    """Bind declared metadata and hashes to a clean selected Git commit.

    Only public, listed regular Git blobs are hashed. Restricted/unknown
    rows are counted without exposing their paths, provenance or hashes.
    The report binds the inventory digest; keep the inventory private
    if it includes restricted rows. This does not scan unlisted content.
    """
    inventory=validate_inventory(inventory)
    require(type(source_sha) is str and _SHA.fullmatch(source_sha),"invalid selected commit")
    root=Path(root).resolve()
    require(Path(_git(root,"rev-parse","--show-toplevel").decode().strip()).resolve()==root,
            "expected checkout root")
    require(_git(root,"rev-parse","HEAD").decode().strip()==source_sha,
            "selected commit differs from checkout")
    require(not _git(root,"status","--porcelain=v1","--untracked-files=all"),
            "checkout must be clean; keep audit output outside checkout")
    tree={}
    for record in _git(root,"ls-tree","-r","-z",source_sha).split(b"\x00"):
        if not record:
            continue
        metadata,name=record.split(b"\t",1)
        mode,kind,oid=metadata.decode("ascii").split()
        tree[name.decode("utf-8")]=(mode,kind,oid)
    public=[]
    withheld=0
    blockers=[]
    for a in inventory["artifacts"]:
        if a["classification"]!="public":
            withheld+=1
            continue
        entry=tree.get(a["path"])
        require(entry is not None and entry[0] in ("100644","100755") and entry[1]=="blob",
                "public artifact must be a tracked regular file")
        blob=_git(root,"cat-file","blob",entry[2])
        public.append({**a,"sha256":hashlib.sha256(blob).hexdigest(),"bytes":len(blob)})
        if a["license"] is None or a["redistribution"]!="declared_allowed":
            blockers.append({"reason":"license_or_redistribution_unresolved","path":a["path"]})
    if withheld:
        blockers.append({"reason":"nonpublic_or_unknown_artifacts_withheld","count":withheld})
    m=inventory["model_use"]
    if m["status"]=="unknown" or (m["status"]=="declared" and
                                  not all(m[k] for k in ("identifier","revision","license"))):
        blockers.append({"reason":"model_provenance_unresolved"})
    # Free-form model identifiers/notes may disclose private information;
    # keep them in the original inventory rather than in the report.
    return _seal({"version":"mathos-release-provenance/v1","source_sha":source_sha,
                  "inventory":_digest(inventory),"scope":inventory["scope"],
                  "public_artifacts":public,"withheld_count":withheld,
                  "model_status":m["status"],"blockers":blockers,
                  "full_repository_scanned":False,"review_authenticated":False,
                  "release_authorized":False})


def verify(root,inventory,report):
    require(type(report) is dict,"invalid provenance report")
    return _json(inspect(root,inventory,source_sha=report["source_sha"]))==_json(report)


def review(root,inventory,report,decision):
    """Check a human-declared checklist bound to a freshly inspected report.

    No metadata-only review can authorize release or authenticate the reviewer.
    """
    require(verify(root,inventory,report),"provenance report mismatch")
    require(type(decision) is dict and set(decision)==
            {"version","report","reviewer","reference","checks"} and
            decision["version"]=="mathos-release-review/v1" and
            decision["report"]==report["id"] and _text(decision["reviewer"]) and
            _text(decision["reference"]) and type(decision["checks"]) is dict and
            set(decision["checks"])==set(REVIEW_FIELDS) and
            all(type(v) is bool for v in decision["checks"].values()),
            "invalid review binding")
    pending=[k for k in REVIEW_FIELDS if not decision["checks"][k]]
    return _seal({"version":"mathos-release-review-result/v1","report":report["id"],
                  "review":_digest(decision),"pending_checks":pending,
                  "recorded_checklist_complete":not pending and not report["blockers"],
                  "review_authenticated":False,"release_authorized":False})


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("."))
    p.add_argument("--inventory",type=Path,required=True)
    p.add_argument("--source-sha",required=True)
    p.add_argument("--review",type=Path)
    args=p.parse_args(argv)
    inventory=json.loads(args.inventory.read_text(encoding="utf-8"))
    report=inspect(args.root,inventory,source_sha=args.source_sha)
    result=review(args.root,inventory,report,json.loads(args.review.read_text(encoding="utf-8"))) if args.review else report
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
