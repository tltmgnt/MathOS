"""Pinned Lean audit of the executable explicit-witness RUP checker."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from tools import tga_improvement_agent as agent
from tools import tga_dual_formal_audit as audit

ROOT=agent.ROOT
SOURCES=("TGACoverageEncoding.lean","TGAConcreteRefutation.lean","TGARupChecker.lean")
NAMES=("checkUP_sound","checkRUP_sound","checkDRUP_sound","concrete_drup",
       "tautological_addition","reject_false_addition","reject_missing_clause",
       "reject_trailing_step","reject_missing_finish")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def write(path,value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")


def run(output):
    current=agent.subject()
    output=output.resolve()
    require(output.is_relative_to(ROOT/"artifacts"),"output path")
    output.mkdir(parents=True,exist_ok=False)
    try:
        version=subprocess.run(["lean","--version"],capture_output=True,text=True,timeout=15)
        require(version.returncode==0 and version.stdout.startswith("Lean (version 4.14.0,"),
                "wrong Lean toolchain")
        sources={name:(ROOT/"formal"/name).read_bytes() for name in SOURCES}
        with tempfile.TemporaryDirectory(prefix="tga-rup-lean-") as tmp:
            root=Path(tmp)
            env={**os.environ,"LEAN_PATH":tmp}
            for name,data in sources.items():
                (root/name).write_bytes(data)
            for name in SOURCES:
                stem=Path(name).stem
                result=subprocess.run(["lean","-DwarningAsError=true","--root="+tmp,
                    "-o",str(root/(stem+".olean")),str(root/name)],
                    env=env,capture_output=True,text=True,timeout=120)
                (output/(stem+"-stdout.txt")).write_text(result.stdout,encoding="utf-8")
                (output/(stem+"-stderr.txt")).write_text(result.stderr,encoding="utf-8")
                require(result.returncode==0,"Lean compilation failed: "+name)
        rows=audit.parse((output/"TGARupChecker-stdout.txt").read_text(),
                         "TGARup",NAMES)
        require(agent.subject()==current and all((ROOT/"formal"/name).read_bytes()==data
                for name,data in sources.items()),"source changed")
        report={"schema":"remetheon.tga.rup-formal/1","subject":current,
            "lean_version":version.stdout.strip(),"theorem_axioms":rows,"theorem_count":len(rows),
            "source_sha256":{name:hashlib.sha256(data).hexdigest() for name,data in sources.items()},
            "scope":"executable Lean explicit unit witness and RUP addition checker soundness",
            "lean_witness_checker_verified":True,"python_refinement_verified":False,
            "fallback_certificates_replayed_in_lean":False,"perfect_rating_earned":False,
            "release_disposition":"HOLD"}
        write(output/"summary.json",report)
        print(json.dumps(report,sort_keys=True))
    except Exception as exc:
        write(output/"incomplete.json",{"subject":current,"error_type":type(exc).__name__,
            "diagnostic":str(exc)[:1000],"release_disposition":"HOLD"})
        raise
    finally:
        (output/"SHA256SUMS").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n"
            for p in sorted(output.iterdir()) if p.name!="SHA256SUMS"),encoding="ascii")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    run(parser.parse_args().output)
