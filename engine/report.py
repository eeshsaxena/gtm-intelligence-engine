"""Output writers: JSON (full), Markdown (one-page seller brief), CSV (ranked table)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from . import config

PRIORITY_RANK = {"Hot": 0, "Warm": 1, "Nurture": 2, "No-signal": 3}


def _slug(name: str) -> str:
    import re

    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def save_report(report, out_dir=None) -> str:
    out = Path(out_dir or config.OUTPUT_DIR)
    out.mkdir(exist_ok=True)
    slug = _slug(report.company)
    out.joinpath(f"{slug}.json").write_text(
        json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    out.joinpath(f"{slug}.md").write_text(render_markdown(report), encoding="utf-8")
    return slug


def render_markdown(report) -> str:
    r = report
    ev_by_id = {e.id: e for e in r.evidence}
    L = []
    L.append(f"# {r.company} — AWS Database Migration Opportunity Brief")
    L.append("")
    L.append(f"**Sector:** {r.sector or 'UNKNOWN'}  |  **Domain:** {r.domain}  |  "
             f"**Generated:** {r.generated_at}  |  **Extractor:** {r.extractor}")
    L.append("")
    L.append(f"## Priority: **{r.scores.priority}**")
    L.append(f"- **Intent:** {r.scores.intent}/100  |  **Fit:** {r.scores.fit}/100  |  "
             f"**Confidence:** {r.scores.confidence_label} ({r.scores.confidence_score})")
    L.append("")
    L.append("### Summary")
    L.append(r.summary or "_(none)_")
    L.append("")
    L.append("### Cloud & Database Footprint")
    L.append(f"- **Cloud:** {r.footprint.cloud}  \n  _basis: {r.footprint.cloud_basis or 'n/a'}_")
    if r.footprint.databases:
        for d in r.footprint.databases:
            L.append(f"- **DB:** {d.name} (managed: {d.managed})")
    else:
        L.append("- **Databases:** UNKNOWN (none identified from public sources)")
    L.append(f"- **Managed posture:** {r.footprint.managed_posture}")
    L.append("")
    L.append("### Verified Signals")
    if r.signals:
        L.append("| Type | Claim | Quote | Source | Date |")
        L.append("|---|---|---|---|---|")
        for s in sorted(r.signals, key=lambda x: x.strength, reverse=True):
            ev = ev_by_id.get(s.evidence_id)
            src = (ev.url if ev else "")
            host = src.split("/")[2] if "//" in src else src
            q = s.quote.strip().replace("|", "\\|")[:140]
            L.append(f"| {s.type} | {s.claim.replace('|','\\|')[:80]} | \"{q}\" | [{host}]({src}) | {s.signal_date or '—'} |")
    else:
        L.append("_No verified signals._")
    L.append("")
    if r.hypotheses:
        L.append("### Migration Hypotheses (labelled as hypotheses)")
        for h in r.hypotheses:
            L.append(f"- **{h.from_state} → {h.to_state}** — {h.rationale}")
        L.append("")
    L.append("### Who to Approach")
    for p in r.personas:
        name = p.name if p.name != "UNKNOWN" else "UNKNOWN"
        L.append(f"- **{p.role}** — {p.why}  \n  _name: {name}; suggested search: `{p.linkedin_search}`_")
    L.append("")
    L.append("### Seller Playbook")
    L.append(f"- **Hook:** {r.playbook.hook}")
    L.append(f"- **AWS entry offer:** {r.playbook.aws_entry_offer}")
    L.append("- **Discovery questions:**")
    for q in r.playbook.discovery_questions:
        L.append(f"  - {q}")
    L.append("- **Likely objections:**")
    for o in r.playbook.objections:
        L.append(f"  - {o}")
    L.append(f"- **Next action:** {r.playbook.next_action}  _(when: {r.playbook.timeframe})_")
    L.append("")
    L.append("### Explicit Unknowns")
    for u in r.unknowns:
        L.append(f"- {u}")
    L.append("")
    if r.rejected_claims:
        L.append(f"### Verifier dropped {len(r.rejected_claims)} unverifiable claim(s)")
        for rc in r.rejected_claims[:5]:
            L.append(f"- [{rc['type']}] {rc['claim']} — _{rc['reason']}_")
    return "\n".join(L)


def write_summary_csv(reports, out_dir=None) -> Path:
    out = Path(out_dir or config.OUTPUT_DIR)
    out.mkdir(exist_ok=True)
    path = out / "summary.csv"
    rows = sorted(reports, key=lambda r: (PRIORITY_RANK.get(r.scores.priority, 9), -r.scores.intent))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["company", "sector", "priority", "intent", "fit", "confidence",
                    "cloud", "verified_signals", "rejected_signals", "top_signal", "next_action"])
        for r in rows:
            top = sorted([s for s in r.signals], key=lambda x: x.strength, reverse=True)
            w.writerow([r.company, r.sector, r.scores.priority, r.scores.intent, r.scores.fit,
                        r.scores.confidence_label, r.footprint.cloud, len(r.signals),
                        len(r.rejected_claims), (top[0].claim if top else ""), r.playbook.next_action])
    return path


def write_summary_csv_from_dicts(dicts, out_dir=None) -> Path:
    """Rebuild summary.csv from saved JSON dicts (no re-scraping)."""
    out = Path(out_dir or config.OUTPUT_DIR)
    path = out / "summary.csv"
    rows = sorted(dicts, key=lambda d: (PRIORITY_RANK.get(d["scores"]["priority"], 9), -d["scores"]["intent"]))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["company", "sector", "priority", "intent", "fit", "confidence",
                    "cloud", "verified_signals", "rejected_signals", "top_signal", "next_action"])
        for d in rows:
            sig = sorted(d["signals"], key=lambda x: x["strength"], reverse=True)
            w.writerow([d["company"], d["sector"], d["scores"]["priority"], d["scores"]["intent"],
                        d["scores"]["fit"], d["scores"]["confidence_label"], d["footprint"]["cloud"],
                        len(d["signals"]), len(d["rejected_claims"]),
                        (sig[0]["claim"] if sig else ""), d["playbook"]["next_action"]])
    return path


def write_combined_md(dicts, out_dir=None) -> Path:
    """One combined research-output document: ranked table + every company brief."""
    out = Path(out_dir or config.OUTPUT_DIR)
    rows = sorted(dicts, key=lambda d: (PRIORITY_RANK.get(d["scores"]["priority"], 9), -d["scores"]["intent"]))
    L = ["# GTM Intelligence — Research Output (10 companies)", "",
         f"_Generated by the GTM Intelligence Engine. Extractor: "
         f"{rows[0]['extractor'] if rows else 'n/a'}. Every claim is quote-verified against its source._", "",
         "## Ranked prospects", "",
         "| # | Company | Priority | Intent | Fit | Confidence | Cloud | Signals |",
         "|---|---|---|---|---|---|---|---|"]
    for i, d in enumerate(rows, 1):
        s = d["scores"]
        L.append(f"| {i} | {d['company']} | **{s['priority']}** | {s['intent']} | {s['fit']} | "
                 f"{s['confidence_label']} | {d['footprint']['cloud']} | {len(d['signals'])} |")
    L.append("\n---\n")
    for d in rows:
        md_path = out / (_slug(d["company"]) + ".md")
        if md_path.exists():
            L.append(md_path.read_text(encoding="utf-8"))
            L.append("\n---\n")
    path = out / "RESEARCH_OUTPUT.md"
    path.write_text("\n".join(L), encoding="utf-8")
    return path


def load_reports(out_dir=None) -> list[dict]:
    out = Path(out_dir or config.OUTPUT_DIR)
    if not out.exists():
        return []
    data = []
    for p in sorted(out.glob("*.json")):
        try:
            data.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    data.sort(key=lambda d: (PRIORITY_RANK.get(d.get("scores", {}).get("priority", "No-signal"), 9),
                             -d.get("scores", {}).get("intent", 0)))
    return data
