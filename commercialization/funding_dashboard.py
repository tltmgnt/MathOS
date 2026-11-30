"""Offline funding dashboard; separate channels, no payments or external requests."""
import argparse
import html
import json
from pathlib import Path

from commercialization.reconcile import reconcile
from commercialization.sponsorship import assess as assess_sponsors
from commercialization.sustainability import assess as assess_sustainability


def build(sponsors, commercial, sustainability=None):
    s = assess_sponsors(sponsors)
    if commercial.get("channel") != "commercial_services":
        raise ValueError("explicit commercial_services channel required")
    c = reconcile(commercial["ledger"])
    if s["period"] != c["month"] or s["mode"] != c["mode"]:
        raise ValueError("dashboard requires matching periods and evidence modes")
    # Do not combine accounts, cash, or expenses across different recipients.
    readiness = {"status": "NOT_DEMONSTRATED", "policy_pass": None, "blockers": []}
    if sustainability is not None:
        r = assess_sustainability(sustainability)
        if r["mode"] != s["mode"] or r["months"][-1]["month"] != s["period"]:
            raise ValueError("sustainability mode and last completed month must match")
        if sustainability["months"][-1]["ledger"] != commercial["ledger"]:
            raise ValueError("commercial ledger must match sustainability closing month")
        readiness = {"status": r["self_funding"], "policy_pass": r["policy_pass"],
                     "blockers": r["blockers"], "required_reserve_cents": r["required_reserve_cents"],
                     "available_cash_cents": r["available_cash_cents"]}
    return {
        "period": s["period"], "mode": s["mode"],
        "status": "SYNTHETIC_ONLY" if s["mode"] == "synthetic" else "OPERATOR_REPORTED_NOT_AUDITED",
        "sponsorship": {k: s[k] for k in ("sponsorship_totals_cents", "net_processor_receipts_cents",
                         "payouts_cents", "bank_deposits_cents", "research_cash_expenses_cents",
                         "cash_after_reported_research_expenses_cents", "resource_totals",
                         "repository_usage", "blockers", "warnings", "policy_pass")},
        "commercial": {"gross_receipts_cents": c["totals_cents"]["receipt"],
                       "net_processor_receipts_cents": c["processor_net_cents"],
                       "payouts_cents": c["payouts_cents"],
                       "operating_surplus_after_reserve_cents": c["operating_surplus_after_reserve_cents"],
                       "processor_balanced": c["processor_balanced"],
                       "bank_deposits_cents": None},
        "commercial_sustainability": readiness,
        "charitable": {"status": "NOT_ESTABLISHED", "receipts_cents": None},
        "publication_authorized": False, "distribution_authorized": False,
        "combined_surplus_cents": None,
    }


def usd(cents):
    if cents is None:
        return "Unmeasured"
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}${whole:,}.{fraction:02d}"


def render(report):
    esc = lambda value: html.escape(str(value), quote=True)
    def metrics(rows):
        return "<dl>" + "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in rows) + "</dl>"
    def alerts(values):
        return "<ul>" + "".join("<li>" + esc(v) + "</li>" for v in values) + "</ul>" if values else "<p>None reported for declared scope.</p>"
    s, c, r = report["sponsorship"], report["commercial"], report["commercial_sustainability"]
    resources = s["resource_totals"]
    rows = []
    for name, item in sorted(s["repository_usage"].items()):
        u, limits = item["usage"], item["limits"]
        def cell(k):
            value = u[k]
            fmt = str if k == "runner_minutes" else usd
            limit = limits[k] if limits is not None else None
            text = fmt(value) + " / " + (fmt(limit) if limit is not None else "Unbudgeted")
            state = "over" if k in item["exceeded"] else "warn" if limit and value*5 >= limit*4 else ""
            return f'<td class="{state}">{esc(text)}</td>'
        rows.append("<tr><th scope='row'>" + esc(name) + "</th>" +
                    "".join(cell(k) for k in ("gross_cents", "billed_cents", "cash_paid_cents", "runner_minutes")) + "</tr>")
    missing = sorted(x.split(":",1)[1] for x in s["blockers"] if x.startswith("missing_usage:"))
    for name in missing:
        rows.append("<tr><th scope='row'>" + esc(name) + "</th><td colspan='4' class='over'>Missing usage (not zero)</td></tr>")
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Research Funding Intelligence</title><style>
*{box-sizing:border-box}body{margin:0;background:#f1f5f9;color:#172b3a;font:16px/1.55 system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:24px}h1{font-size:2rem;margin-bottom:0}h2{font-size:1.25rem}
.panel{background:white;border:1px solid #cbd5e1;border-radius:10px;padding:20px;margin:16px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px}
dl{display:grid;grid-template-columns:1fr auto;gap:8px 12px}dd{font-weight:650;margin:0;text-align:right}
table{width:100%;border-collapse:collapse}th,td{padding:12px;text-align:left;border-bottom:1px solid #cbd5e1}
.scroll{overflow-x:auto}.warn{background:#fef3c7;color:#78350f}.over{background:#fee2e2;color:#991b1b}
.note{border-left:4px solid #0f766e;padding:12px;background:#e6f6f3}small{color:#475569}
</style></head><body><main><h1>Research Funding Intelligence Ω</h1>""" + (
        "<p class='note'><strong>" + esc(report["status"]) + "</strong> · " + esc(report["period"]) +
        " · Private review only. No funds or publications authorized.</p><div class='grid'>"
        "<section class='panel'><h2>GitHub sponsorships</h2>" + metrics([
            ("Gross receipts", usd(s["sponsorship_totals_cents"]["receipt"])),
            ("Net processor receipts", usd(s["net_processor_receipts_cents"])),
            ("Payout transfers", usd(s["payouts_cents"])),
            ("Bank deposits", usd(s["bank_deposits_cents"])),
            ("Reported research cash expenses", usd(s["research_cash_expenses_cents"])),
            ("Cash remainder (not profit)", usd(s["cash_after_reported_research_expenses_cents"]))]) +
        "</section><section class='panel'><h2>Precision Loop commercial services</h2>" + metrics([
            ("Gross receipts", usd(c["gross_receipts_cents"])),
            ("Net processor receipts", usd(c["net_processor_receipts_cents"])),
            ("Payout transfers", usd(c["payouts_cents"])),
            ("Bank deposits (not verified by this ledger)", "Unmeasured"),
            ("Reported operating surplus after reserve", usd(c["operating_surplus_after_reserve_cents"])),
            ("Processor reconciled", str(c["processor_balanced"]))]) +
        "</section></div><section class='panel'><h2>Research compute — declared scope only</h2>" + metrics([
            ("Gross metered usage", usd(resources["gross_cents"])), ("Discounts", usd(resources["discount_cents"])),
            ("Net billed usage", usd(resources["billed_cents"])), ("Cash paid", usd(resources["cash_paid_cents"])),
            ("Runner minutes", f'{resources["runner_minutes"]:,}')]) +
        "<p>Actual / proposed advisory limit; amber = at least 80%, red = over limit or missing.</p>"
        "<div class='scroll'><table><thead><tr><th>Repository</th><th>Gross</th><th>Billed</th><th>Paid</th><th>Minutes</th></tr></thead><tbody>" +
        "".join(rows) + "</tbody></table></div><h3>Blockers</h3>" + alerts(s["blockers"]) +
        "<h3>Warnings</h3>" + alerts(s["warnings"]) + "</section><div class='grid'>"
        "<section class='panel'><h2>Commercial sustainability</h2><p>" + esc(r["status"]) +
        "</p>" + metrics([("Required reserve", usd(r.get("required_reserve_cents"))),
                            ("Available cash", usd(r.get("available_cash_cents")))]) +
        alerts(r["blockers"]) + "</section><section class='panel'><h2>Stewardship of Life and Knowledge</h2>"
        "<p>Proposed initiative. Charitable receipts unmeasured; no fundraising or tax-exempt status established.</p>"
        "</section></div><p class='note'>No combined surplus is calculated. Different channels and recipients must remain separate. "
        "Records are not authenticated; budget checks are advisory, not enforcement. No claim of actual funding or solvency.</p>"
        "</main></body></html>")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sponsorship", type=Path)
    p.add_argument("commercial", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--sustainability", type=Path)
    args = p.parse_args()
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    report = build(load(args.sponsorship), load(args.commercial),
                   load(args.sustainability) if args.sustainability else None)
    # New local directory only; do not overwrite previous evidence.
    args.output.mkdir(parents=False, exist_ok=False)
    (args.output / "index.html").write_text(render(report), encoding="utf-8")
    (args.output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
