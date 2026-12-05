"""Build a static preview or reviewed inquiry-only package. Never deploy or charge."""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

from commercialization.demo import build_report, replay

ROOT = Path(__file__).resolve().parent
GATES = {
    "offer_review", "business_contact_review", "privacy_review",
    "terms_review", "delivery_capacity_review", "compute_budget_review",
    "host_permission_review", "rollback_review",
}


def gate_status(config):
    if config.get("schema_version") != 1 or config.get("mode") not in {"preview", "inquiry"}:
        raise ValueError("expected release schema v1 and preview or inquiry mode")
    gates = config.get("gates", {})
    if set(gates) != GATES:
        raise ValueError("unexpected release gate identifiers")
    missing = []
    for name, value in gates.items():
        if value.get("status") not in {"open", "reviewed"}:
            raise ValueError("invalid gate status")
        if value["status"] == "reviewed":
            ref = value.get("evidence_ref")
            if not isinstance(ref, str) or not ref.strip():
                raise ValueError("reviewed gate needs evidence reference")
        else:
            missing.append(name)
    return sorted(missing)


def text_page(title, text):
    return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>" + html.escape(title) + "</title>"
            "<style>body{max-width:75ch;margin:2rem auto;padding:1rem;"
            "font:16px/1.6 system-ui;color:#142c3a}pre{white-space:pre-wrap;"
            "overflow-wrap:anywhere}a{color:#126a65}</style>"
            "<a href='index.html'>Back to offer</a><h1>" + html.escape(title)
            + "</h1><pre>" + html.escape(text) + "</pre></html>")


def build(config, destination):
    missing = gate_status(config)
    mode = config["mode"]
    if mode == "inquiry" and missing:
        raise ValueError("open release gates: " + ", ".join(missing))
    source = (ROOT / "acquisition" / "index.html").read_text(encoding="utf-8")
    page = source.replace('href="PILOT_BRIEF.md"', 'href="pilot-brief.html"')
    page = page.replace('href="../PILOT_TEMPLATE.md"', 'href="pilot-scope.html"')
    page = page.replace('href="../demo.py"', 'href="synthetic-evidence.html"')
    page = page.replace("Inspect demonstration source", "Inspect synthetic evidence")
    if mode == "inquiry":
        email = config.get("public_business_email", "")
        if not isinstance(email, str) or not re.fullmatch(
                r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
            raise ValueError("approved public business email required")
        link = "mailto:" + quote(email, safe="@.+_-")
        notice = ("<p><a class='button' href='" + html.escape(link, quote=True)
                  + "'>Request a scoped discussion</a></p>"
                  "<p>Send only a general inquiry. Do not send confidential data. "
                  "No checkout or payment collection is enabled.</p>")
        page = page.replace("</main>", notice + "</main>")
    else:
        page = page.replace("<main>", "<main><p class='notice'>"
                            "PREVIEW ONLY — not open for customer engagement.</p>")
    bundle = build_report()
    if not replay(bundle):
        raise ValueError("synthetic replay failed")
    payload = {
        "index.html": page,
        "pilot-brief.html": text_page("Pilot qualification brief", (ROOT / "acquisition" / "PILOT_BRIEF.md").read_text(encoding="utf-8")),
        "pilot-scope.html": text_page("Pilot scope template", (ROOT / "PILOT_TEMPLATE.md").read_text(encoding="utf-8")),
        "synthetic-evidence.html": text_page("Synthetic evidence — not customer evidence", json.dumps(bundle, indent=2, sort_keys=True)),
        "synthetic-evidence.json": json.dumps(bundle, indent=2, sort_keys=True) + "\n",
    }
    # Only explicit public templates and synthetic evidence are exported.
    # Never copy the config, repository, ledger, pipeline or private references.
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    for name, content in payload.items():
        (destination / name).write_bytes(content.encode("utf-8"))
    manifest = {
        "schema_version": 1, "mode": mode,
        "status": "PREVIEW_ONLY" if mode == "preview" else "OPERATOR_REVIEWED_INQUIRY_PACKAGE",
        "files_sha256": {name: hashlib.sha256(content.encode("utf-8")).hexdigest() for name, content in sorted(payload.items())},
        "payments_enabled": False, "deployment_performed": False,
        "note": "Review attestations are not independently verified. No hosting or publication performed.",
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    print(json.dumps(build(json.loads(args.config.read_text(encoding="utf-8")), args.destination), indent=2))


if __name__ == "__main__":
    main()
