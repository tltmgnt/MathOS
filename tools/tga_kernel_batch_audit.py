"""Aggregate current-subject kernel job evidence, not a second Lean execution."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from tools import tga_concrete_kernel as k

ROOT = k.ROOT
MAX_BYTES = 32 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_members(folder):
    require(folder.is_dir() and not folder.is_symlink(), "batch directory")
    paths = list(folder.iterdir())
    require(len(paths) <= 220 and all(p.is_file() and not p.is_symlink() for p in paths),
            "batch file shape")
    require(sum(p.stat().st_size for p in paths) <= MAX_BYTES, "batch byte limit")
    files = {p.name: p.read_bytes() for p in paths}
    require("SHA256SUMS" in files, "missing manifest")
    manifest = {}
    for line in files["SHA256SUMS"].decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.-]+)", line)
        require(match is not None, "manifest syntax")
        digest, name = match.groups()
        require(name not in manifest and name != "SHA256SUMS", "manifest duplicate")
        manifest[name] = digest
    require(set(manifest) == set(files)-{"SHA256SUMS"}, "manifest coverage")
    require(all(sha(files[name]) == digest for name,digest in manifest.items()),
            "manifest hash")
    return files


def load(files,name):
    return json.loads(files[name].decode("utf-8"))


def audit_batch(files,batch,selected,rows,plan,binding,source_hashes):
    require("incomplete.json" not in files, "incomplete batch")
    expected = {"SHA256SUMS","summary.json","batch-plan.json","campaign-binding.json",
                "case-progress.json","TGACoverageEncoding-stdout.txt",
                "TGACoverageEncoding-stderr.txt","TGAConcreteRefutation-stdout.txt",
                "TGAConcreteRefutation-stderr.txt","negative.json","negative.lean",
                "negative-stdout.txt","negative-stderr.txt"}
    expected.update(f"case-{i:02d}{suffix}" for i in range(len(selected))
                    for suffix in (".json",".lean","-stdout.txt","-stderr.txt"))
    require(set(files)==expected,"unexpected or missing batch member")
    require(load(files,"batch-plan.json")==plan and load(files,"campaign-binding.json")==binding,
            "batch plan/campaign binding")
    s=load(files,"summary.json")
    require(s["schema"]=="remetheon.tga.concrete-kernel/1" and s["batch"]==batch
            and s["subject"]==binding["subject"] and s["campaign_sha256"]==binding["campaign_sha256"]
            and s["batch_plan_sha256"]==k.c.digest(plan) and s["source_sha256"]==source_hashes,
            "summary binding")
    require(s["lean_version"].startswith("Lean (version 4.14.0,")
            and s["false_premise_rejected"] is True
            and s["python_refinement_verified"] is False
            and s["perfect_rating_earned"] is False and s["release_disposition"]=="HOLD",
            "summary acceptance scope")
    helpers=k.audit.parse(files["TGAConcreteRefutation-stdout.txt"].decode("utf-8"),
                          "TGAKernel",k.HELPERS)
    require(helpers==s["helper_axioms"],"helper axioms")
    k.audit.parse(files["TGACoverageEncoding-stdout.txt"].decode("utf-8"),
                  "TGACoverage",k.audit.ENCODING_NAMES)
    require(not files["TGACoverageEncoding-stderr.txt"]
            and not files["TGAConcreteRefutation-stderr.txt"],"helper diagnostics")
    require(len(s["cases"])==s["case_count"]==len(selected),"batch case count")
    require(load(files,"case-progress.json")=={
        "batch":batch,"expected":len(selected),"completed":s["cases"]},"progress mismatch")
    records=[]
    for i,key in enumerate(selected):
        cnf,n,packet=rows[key]
        stem=f"case-{i:02d}"
        data={"case":key[0],"variant":key[1],"clauses":cnf,"n":n,"refutation":packet}
        require(load(files,stem+".json")==data,"concrete formula/packet mismatch")
        source=k.translate(cnf,n,packet,deferred_case=key[0] if batch in k.DEFERRED_BATCHES else None).encode("utf-8")
        require(files[stem+".lean"]==source,"generated source mismatch")
        ax=k.audit.parse(files[stem+"-stdout.txt"].decode("utf-8"),
                         "ConcreteTGA",("certificate_unsat",))
        require(not files[stem+"-stderr.txt"],"positive proof diagnostics")
        record={"case":key[0],"variant":key[1],"stem":stem,"n":n,"clauses":len(cnf),
                "steps":len(packet["steps"]),"cnf_sha256":k.c.digest(cnf),
                "refutation_sha256":k.c.digest(packet),"source_sha256":sha(source),"axioms":ax}
        require(s["cases"][i]==record,"positive record mismatch")
        records.append(record)
    require(s["steps_checked"]==sum(r["steps"] for r in records),"step count")
    cnf=[[1]]
    packet={"schema":"remetheon.tga.explicit-refutation/1","cnf_sha256":k.c.digest(cnf),
            "n":1,"steps":[["conflict",0]]}
    require(load(files,"negative.json")=={"clauses":cnf,"n":1,"refutation":packet}
            and files["negative.lean"]==k.translate(cnf,1,packet).encode("utf-8"),
            "negative formula/source mismatch")
    diagnostic=(files["negative-stdout.txt"]+files["negative-stderr.txt"]).decode("utf-8")
    require("error:" in diagnostic and "tactic 'decide' proved that the proposition" in diagnostic
            and "is false" in diagnostic,"negative premise rejection missing")
    return {"batch":batch,"case_count":len(records),"steps":s["steps_checked"],
            "manifest_sha256":sha(files["SHA256SUMS"]),"lean_version":s["lean_version"],
            "case_keys":[list(key) for key in selected]}


def run(input_dir,output,*,full=False):
    current=k.agent.subject()
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    try:
        campaign=k.agent.campaign(current)
        b=campaign["body"]
        require(b["status"]=="AUTOMATED_PROFILE_COMPLETE"
                and campaign["sha256"]==k.c.digest(b),"current campaign incomplete")
        rows=k.catalog(b["results"])
        batches,plan=k.partition(rows)
        names=k.BATCHES
        if full:
            batches.update(k.deferred_batches(rows,plan))
            names+=k.DEFERRED_BATCHES
        binding={"subject":current,"campaign_sha256":campaign["sha256"],
                 "encoding_task_sha256":k.c.digest(b["results"]["encoding"]),
                 "refutation_task_sha256":k.c.digest(b["results"]["refutation"])}
        source_hashes={name:sha((ROOT/"formal"/name).read_bytes()) for name in
                       ("TGACoverageEncoding.lean","TGAConcreteRefutation.lean")}
        require(input_dir.is_dir() and not input_dir.is_symlink(),"input root")
        require({p.name for p in input_dir.iterdir()}==
                {"tga-concrete-kernel-"+name for name in names},"batch set mismatch")
        reports=[]
        for name in names:
            report=audit_batch(read_members(input_dir/("tga-concrete-kernel-"+name)),
                               name,batches[name],rows,plan,binding,source_hashes)
            reports.append(report)
            k.write(output/"progress.json",{"subject":current,"batches":reports})
        keys=[tuple(key) for report in reports for key in report["case_keys"]]
        require(len(keys)==len(set(keys))==(417 if full else 407) and set(keys)=={
            (r["case"],r["variant"]) for r in plan["cases"] if full or r["batch"]!="deferred"},
            "aggregate case coverage")
        require(len({r["lean_version"] for r in reports})==1,"toolchain drift")
        require(k.agent.subject()==current,"source changed")
        k.write(output/"summary.json",{
            "schema":"remetheon.tga.kernel-batch-audit/1","subject":current,
            "campaign_binding":binding,"batch_plan_sha256":k.c.digest(plan),
            "source_sha256":source_hashes,"batches":reports,"batch_count":len(reports),
            "reported_kernel_accepted_cases":len(keys),
            "reported_steps":sum(r["steps"] for r in reports),
            "deferred":[r for r in plan["cases"] if not full and r["batch"]=="deferred"],
            "scope":"aggregate current-subject kernel job reports and exact generated sources; no fresh kernel execution",
            "python_refinement_verified":False,"perfect_rating_earned":False,"release_disposition":"HOLD"})
        print(f"Verified {len(reports)} batch reports covering {len(keys)} cases.")
    except Exception as exc:
        k.write(output/"incomplete.json",{"subject":current,"error_type":type(exc).__name__,
                "diagnostic":str(exc)[:1000],"release_disposition":"HOLD"})
        raise
    finally:
        (output/"SHA256SUMS").write_text("".join(sha(p.read_bytes())+"  "+p.name+"\n"
            for p in sorted(output.iterdir()) if p.name!="SHA256SUMS"),encoding="ascii")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--full",action="store_true")
    args=p.parse_args()
    run(args.input,args.output,full=args.full)
