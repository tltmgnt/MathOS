"""Read-only REMETHEON governance audit; never an independent attestation.

GitHub account separation is observable, but not evidence of independent
scientific competence, reviewer independence, or effective security policy.
"""
import argparse
from datetime import datetime
import json

from mathos.research import release_evidence as release

VERSION="remetheon-release-governance/v1"
# Fixed scope. Stacked PRs need merge ancestry, not a fictitious main target.
PROJECT_PRS={
    542:"main",544:"main",546:"main",549:"main",552:"main",
    553:"integrate/remetheon-project-replay-20261130",
    556:"integrate/remetheon-project-replay-20261130",561:"main",
}
PRODUCT_WORKFLOWS=("tect-x-faculty-review.yml",)
REVIEW_LIMIT=100
DECISIVE={"APPROVED","CHANGES_REQUESTED","DISMISSED"}
KNOWN=DECISIVE|{"COMMENTED","PENDING"}


def _account(value):
    if type(value) is not dict or type(value.get("id")) is not int or value["id"]<=0:
        raise release.EvidenceUnavailable("unavailable account identity")
    return value["id"]


def _date(value):
    if type(value) is not str:
        raise release.EvidenceUnavailable("unavailable event date")
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None:
        raise release.EvidenceUnavailable("event date lacks timezone")
    return dt


def _main():
    branch=release._get("/branches/main")
    if branch.get("name")!="main" or type(branch.get("protected")) is not bool:
        raise release.EvidenceUnavailable("main metadata unavailable")
    return release._sha(branch["commit"]["sha"]),branch["protected"]


def _project_pr(number,target,sha):
    p=release._get("/pulls/"+str(number))
    out={"pr":number,"expected_base":target,"inclusion":"not_verified",
         "account_separated_review":"not_evaluated"}
    if (p.get("number")!=number or p.get("merged") is not True or p.get("state")!="closed"
            or p.get("base",{}).get("ref")!=target
            or not release._repo(p.get("base",{}).get("repo"))
            or not release._repo(p.get("head",{}).get("repo"))):
        return out
    merge=release._sha(p["merge_commit_sha"])
    head=release._sha(p["head"]["sha"])
    out.update(merge_sha=merge,head_sha=head)
    # Require ancestry of both the merge and exact reviewed source head.
    # A squash merge is not silently equated to original source history.
    if not release._ancestor(merge,sha) or not release._ancestor(head,sha):
        out["inclusion"]="ancestry_not_established"
        return out
    out["inclusion"]="included"
    author=_account(p["user"])
    merger=_account(p["merged_by"])
    merged_at=_date(p["merged_at"])
    reviews=release._get_list("/pulls/"+str(number)+"/reviews?per_page=100")
    if len(reviews)>=REVIEW_LIMIT:
        raise release.EvidenceUnavailable("review history may be incomplete")
    latest={}
    for review in reviews:
        state=review.get("state")
        if state not in KNOWN:
            raise release.EvidenceUnavailable("unknown review state")
        if state not in DECISIVE:
            continue
        user=_account(review["user"])
        if user in (author,merger):
            continue
        when=_date(review["submitted_at"])
        if when>merged_at:
            continue
        rid=review["id"]
        if type(rid) is not int or rid<=0:
            raise release.EvidenceUnavailable("invalid review identity")
        if user not in latest or (when,rid)>latest[user][0]:
            latest[user]=((when,rid),review)
    approvals=[]
    objections=[]
    for _,review in latest.values():
        state=review["state"]
        if state=="CHANGES_REQUESTED":
            objections.append(review["id"])
        if (state=="APPROVED" and review.get("commit_id")==head
                and review.get("author_association") in ("OWNER","MEMBER","COLLABORATOR")
                and review.get("user",{}).get("type")=="User"):
            approvals.append(review["id"])
    out["qualifying_review_ids"]=sorted(approvals)
    out["unresolved_change_request_ids"]=sorted(objections)
    out["account_separated_review"]=("changes_requested" if objections else
        "recorded" if approvals else "not_recorded")
    return out


def audit(sha):
    sha=release._sha(sha)
    body={"version":VERSION,"repository":release.REPO,"release_sha":sha,
          "status":"incomplete","main_protection_reported":None,
          "consolidation":None,"product_workflows":[],"project_prs":[],
          "account_review_coverage":False,"automated_evidence_complete":False,
          "independent_acceptance":False,"deployment_authorized":False}
    try:
        if not release._repo(release._get("")):
            raise release.EvidenceUnavailable("repository identity unavailable")
        before,protected=_main()
        body["main_protection_reported"]=protected
        if before!=sha:
            body["status"]="not_current_main"
            return body
        body["consolidation"]=release.audit(sha)
        for workflow in PRODUCT_WORKFLOWS:
            body["product_workflows"].append(release._workflow(workflow,sha))
        for number,target in PROJECT_PRS.items():
            body["project_prs"].append(_project_pr(number,target,sha))
        after,protected_after=_main()
        if after!=sha or protected_after!=protected:
            body["status"]="main_changed_during_audit"
            return body
        body["automated_evidence_complete"]=(
            body["consolidation"].get("accepted") is True
            and all(w["status"]=="passed" for w in body["product_workflows"])
            and all(p["inclusion"]=="included" for p in body["project_prs"]))
        body["account_review_coverage"]=all(
            p["account_separated_review"]=="recorded" for p in body["project_prs"])
        body["status"]="observed"
    except (release.EvidenceUnavailable,ValueError,TypeError,KeyError,AttributeError,OverflowError):
        body["status"]="unavailable"
        body["error"]="incomplete or unavailable repository metadata"
    return body


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("release_sha")
    p.add_argument("--approve-live-read",action="store_true")
    a=p.parse_args(argv)
    if not a.approve_live_read:
        p.error("explicit live GitHub read approval required")
    try:
        result=audit(a.release_sha)
    except ValueError:
        p.error("full lowercase SHA required")
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    if result["status"]!="observed":
        return 1
    return 0 if (result["automated_evidence_complete"] and result["account_review_coverage"]
                 and result["main_protection_reported"] is True) else 2


if __name__=="__main__":
    raise SystemExit(main())
