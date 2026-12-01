"""Dispatch missing exact-main release checks, leaving admission to the live auditor."""
import argparse
import subprocess

from mathos.research.release_evidence import REPO, REQUIRED_WORKFLOWS, audit


def dispatch(sha):
    evidence = audit(sha)
    if (not evidence["on_main"] or evidence.get("error") or
            {r["workflow"] for r in evidence["workflows"]} != set(REQUIRED_WORKFLOWS)):
        raise RuntimeError("release inventory incomplete")
    for check in evidence["workflows"]:
        if check["status"] != "missing_exact_release_run":
            continue
        head = subprocess.check_output(
            ["gh", "api", f"repos/{REPO}/git/ref/heads/main", "--jq", ".object.sha"],
            text=True).strip()
        if head != sha:
            raise RuntimeError("main moved; select and audit the new release")
        subprocess.run(["gh", "workflow", "run", check["workflow"],
                        "--repo", REPO, "--ref", "main"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_sha")
    dispatch(parser.parse_args().release_sha)
