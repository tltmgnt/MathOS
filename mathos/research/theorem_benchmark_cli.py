"""Command line for precommitted theorem corpora and proof evidence packages."""
import argparse
import json
from pathlib import Path

from mathos.research.theorem_benchmark import (
    POLICIES,SUPPORTED_POLICIES,validate_corpus,run,verify_package,summarize,
)
from mathos.research.public_theorem_corpus import public_corpus


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write(path,value):
    # Never overwrite an earlier corpus or result.
    with Path(path).open("x",encoding="utf-8") as f:
        json.dump(value,f,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    public=sub.add_parser("public-corpus")
    public.add_argument("output")
    freeze=sub.add_parser("digest")
    freeze.add_argument("corpus")
    coverage=sub.add_parser("coverage")
    coverage.add_argument("manifest")
    coverage.add_argument("corpus")
    for name in ("run","verify"):
        a=sub.add_parser(name)
        a.add_argument("corpus")
        a.add_argument("package")
        a.add_argument("--digest",required=True)
        a.add_argument("--lean")
        a.add_argument("--mathlib-root")
        a.add_argument("--timeout",type=float,required=True)
        if name=="run":
            a.add_argument("--actions",type=int,required=True)
            a.add_argument("--policy",action="append",choices=SUPPORTED_POLICIES)
    a=p.parse_args(argv)
    if a.command=="public-corpus":
        corpus=public_corpus()
        digest=validate_corpus(corpus)
        _write(a.output,corpus)
        print(digest)
    elif a.command=="digest":
        print(validate_corpus(_read(a.corpus)))
    elif a.command=="coverage":
        from mathos.research.benchmark_coverage import audit
        print(json.dumps(audit(_read(a.manifest),_read(a.corpus)),sort_keys=True))
    elif a.command=="run":
        policies=a.policy or POLICIES
        proposer=None
        if "external_proposer" in policies:
            from mathos.research.external_prover import from_environment
            proposer=from_environment()
        package=run(_read(a.corpus),a.digest,actions=a.actions,timeout=a.timeout,
                    policies=policies,lean=a.lean,mathlib_root=a.mathlib_root,
                    proposer=proposer)
        _write(a.package,package)
        print(json.dumps(summarize(package),sort_keys=True))
    else:
        package=_read(a.package)
        if not verify_package(_read(a.corpus),a.digest,package,lean=a.lean,
                              mathlib_root=a.mathlib_root,timeout=a.timeout):
            p.exit(1,"proof package replay failed\n")
        print(json.dumps({"status":"proof_content_replayed","summary":summarize(package)},
                         sort_keys=True))


if __name__=="__main__":
    main()
