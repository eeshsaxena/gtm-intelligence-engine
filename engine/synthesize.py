"""Synthesis -- turn verified facts into something a SELLER can act on.

Migration-path hypotheses (labelled as hypotheses), decision-maker personas
(names only if publicly found, else UNKNOWN + a search to run), and a playbook
(hook, discovery questions, AWS entry offer, objections, next action). The brief
is written by the LLM when available, strictly from verified facts; otherwise a
deterministic template. Nothing here invents a fact.
"""
from __future__ import annotations

from .models import MigrationHypothesis, Persona, Playbook


# --------------------------------------------------------------------------- #
def _db_names(footprint) -> str:
    """Databases may be DatabaseRef objects or plain dicts; handle both."""
    out = []
    for d in (footprint.databases or []):
        out.append((getattr(d, "name", None) or (d.get("name") if isinstance(d, dict) else "") or "").lower())
    return " ".join(out)


def migration_hypotheses(footprint, signals) -> list[MigrationHypothesis]:
    dbs = _db_names(footprint)
    tags = " ".join(t.lower() for s in signals for t in (s.tags or [])) + " " + \
        " ".join(s.claim.lower() for s in signals)
    cloud = (footprint.cloud or "UNKNOWN").upper()
    out: list[MigrationHypothesis] = []

    def add(fr, to, why):
        out.append(MigrationHypothesis(from_state=fr, to_state=to, rationale=why))

    if "mysql" in dbs or "postgres" in dbs or "mariadb" in dbs:
        add("Self-managed MySQL/PostgreSQL (EC2/VMs/other cloud)", "Amazon Aurora / RDS",
            "Open-source relational engines in use; Aurora/RDS removes operational burden and scales reads.")
    if cloud == "GCP" or "cloud sql" in dbs or "bigquery" in dbs:
        add("Google Cloud SQL / BigQuery", "Amazon Aurora / Redshift",
            "Footprint points to GCP data services; a cross-cloud move to AWS is the core opportunity.")
    if cloud == "AZURE" or "cosmos" in dbs or "sql server" in dbs:
        add("Azure SQL / Cosmos DB / SQL Server", "Amazon Aurora / DynamoDB",
            "Azure/SQL Server footprint; Aurora + DynamoDB are the standard AWS targets.")
    if "mongo" in dbs:
        add("MongoDB (self-managed or Atlas)", "Amazon DocumentDB / DynamoDB",
            "Document workload; DocumentDB (Mongo-compatible) or DynamoDB depending on access pattern.")
    if "elasticsearch" in dbs:
        add("Self-managed Elasticsearch", "Amazon OpenSearch Service",
            "Search/log workload; OpenSearch is the managed AWS equivalent.")
    if "oracle" in dbs or "db2" in dbs:
        add("Oracle / Db2 (licensed)", "Amazon Aurora PostgreSQL",
            "Commercial-licence escape is a classic, high-value migration driver.")
    if any(w in tags for w in ("warehouse", "analytics", "clickhouse", "druid", "snowflake", "redshift")):
        add("Analytics / warehouse workload", "Amazon Redshift / Athena",
            "Analytical workload indicated; Redshift/Athena are the managed AWS targets.")
    return out[:5]


# --------------------------------------------------------------------------- #
def personas(signals, sector: str, company: str) -> list[Persona]:
    types = {s.type for s in signals}
    tags = " ".join(t.lower() for s in signals for t in (s.tags or []))
    has_hiring = "hiring" in tags
    has_cost = any(w in tags for w in ("cost", "licen", "cost optimi"))
    has_data_platform = any(w in tags for w in ("data platform", "sre", "platform", "dba", "database"))

    def q(roles):
        return f'site:linkedin.com/in ("{company}") ({roles})'

    out = [Persona(role="CTO / VP Engineering",
                   why="Owns strategic cloud & data-architecture decisions; entry point for a migration conversation.",
                   linkedin_search=q('"CTO" OR "VP Engineering" OR "Head of Engineering"'))]
    if has_data_platform or "pain" in types or "trigger" in types:
        out.append(Persona(role="Head of Data Platform / Infrastructure / SRE Lead",
                            why="Feels the operational pain (scaling, reliability) and scopes the technical solution.",
                            linkedin_search=q('"Data Platform" OR "Head of Infrastructure" OR "SRE"')))
    if has_hiring:
        out.append(Persona(role="Engineering Manager (Platform/Data)",
                            why="Active hiring in this area signals budget and a live initiative to anchor to.",
                            linkedin_search=q('"Engineering Manager" (Platform OR Data OR Infrastructure)')))
    if has_cost:
        out.append(Persona(role="CFO / FinOps Lead",
                            why="A cost/licence angle resonates at the finance level; useful multi-threading contact.",
                            linkedin_search=q('"FinOps" OR "CFO" OR "VP Finance"')))
    return out


# --------------------------------------------------------------------------- #
def _entry_offer(signals, footprint) -> str:
    types = {s.type for s in signals}
    dbs = _db_names(footprint)
    cloud = (footprint.cloud or "UNKNOWN").upper()
    if "negative" in types and types == {"negative"}:
        return ("AWS Well-Architected Review / cost-optimization assessment "
                "(this looks like an OPTIMIZATION play, not a migration).")
    if cloud in ("GCP", "AZURE", "MULTI-CLOUD"):
        return ("AWS database migration assessment, positioned with the Migration Acceleration "
                "Program (MAP) as a funding angle (confirm eligibility with AWS).")
    if "oracle" in dbs or "db2" in dbs or "sql server" in dbs:
        return "AWS Database Freedom + an Aurora PostgreSQL proof-of-concept (commercial-licence escape)."
    if dbs:
        return "A scoped Aurora/RDS (or DocumentDB/OpenSearch) proof-of-concept + Well-Architected data-layer review."
    return "A short discovery call + Well-Architected data-layer review to qualify the opportunity."


def build_playbook(report, cfg_priority_label: str) -> Playbook:
    verified = sorted([s for s in report.signals if s.verified], key=lambda s: s.strength, reverse=True)
    top = verified[0] if verified else None
    ev_by_id = {e.id: e for e in report.evidence}

    if top:
        src = ev_by_id.get(top.evidence_id)
        src_host = (src.url.split("/")[2] if src and "//" in src.url else (src.url if src else ""))
        hook = (f'Open on their own words: "{top.quote.strip()}" '
                f'({src_host}{", " + (src.published_date or "") if src and src.published_date else ""}). '
                f"Tie it to the cost/operational upside of AWS managed databases.")
    else:
        hook = ("No public migration signal yet -- do NOT force a database pitch. Lead with a relevant "
                "peer case study and a light-touch question about their data-scaling roadmap.")

    discovery = [
        "What does your primary transactional data store look like today, and who operates it?",
        "Where does database scaling or reliability hurt most right now (reads, writes, failover, cost)?",
        "Is any part of the stack on a cloud other than AWS, and is consolidation on the table?",
        "What would make a managed-database move worth the switching cost this year?",
    ]
    objections = [
        '"We just migrated / we\'re happy" -> reframe to optimization (cost, Aurora Serverless, right-sizing).',
        '"Migrations are risky" -> AWS DMS + phased cut-over + MAP funding de-risks it.',
        '"No bandwidth" -> start with a scoped PoC on one service, not a big-bang move.',
    ]
    label = report.scores.priority
    nxt = {
        "Hot": ("Personalized, evidence-led outreach to the CTO/Platform lead THIS WEEK.", "within 1 week"),
        "Warm": ("Add to a nurture sequence; send a peer case study and a soft discovery ask.", "2-4 weeks"),
        "Nurture": ("Low-priority watch; re-scan for fresh signals before investing rep time.", "re-scan in 60 days"),
        "No-signal": ("No outreach warranted on data-migration grounds; re-scan periodically.", "re-scan in 90 days"),
    }.get(label, ("Qualify further before investing rep time.", "TBD"))

    return Playbook(
        hook=hook,
        discovery_questions=discovery,
        aws_entry_offer=_entry_offer(report.signals, report.footprint),
        objections=objections,
        next_action=nxt[0],
        timeframe=nxt[1],
    )


# --------------------------------------------------------------------------- #
_SUMMARY_PROMPT = """Write a concise 4-6 sentence GTM intelligence brief for an AWS seller about \
"{company}" ({sector}). Use ONLY the verified facts below -- do not add anything not present here. \
Where something is unknown, say so plainly. Be direct and commercial, not marketing fluff.

Priority: {priority} | Intent: {intent}/100 | Fit: {fit}/100 | Confidence: {confidence}
Cloud footprint: {cloud}
Verified signals:
{facts}

Migration hypotheses (label them clearly as hypotheses):
{hyps}
"""


def write_summary(report, llm) -> str:
    verified = [s for s in report.signals if s.verified]
    facts = "\n".join(f"- [{s.type}] {s.claim} -- \"{s.quote.strip()[:160]}\"" for s in verified) or "- (no verified signals found)"
    hyps = "\n".join(f"- {h.from_state} -> {h.to_state}" for h in report.hypotheses) or "- (none)"
    if llm and getattr(llm, "available", False):
        txt = llm.generate(
            _SUMMARY_PROMPT.format(
                company=report.company, sector=report.sector or "unknown sector",
                priority=report.scores.priority, intent=report.scores.intent,
                fit=report.scores.fit, confidence=report.scores.confidence_label,
                cloud=report.footprint.cloud, facts=facts, hyps=hyps),
            temperature=0.3,
        )
        if txt:
            return txt.strip()
    # deterministic fallback
    n = len(verified)
    if n == 0:
        return (f"{report.company} ({report.sector}): no credible public signal of a database migration or "
                f"modernization need was found. Cloud footprint: {report.footprint.cloud}. "
                f"Priority {report.scores.priority}; treat as UNKNOWN rather than an opportunity until fresh signals appear.")
    top = sorted(verified, key=lambda s: s.strength, reverse=True)[0]
    return (f"{report.company} ({report.sector}) shows {n} verified signal(s) relevant to AWS database "
            f"migration/modernization. Strongest: {top.claim}. Cloud footprint: {report.footprint.cloud}. "
            f"Priority {report.scores.priority} (intent {report.scores.intent}/100, fit {report.scores.fit}/100, "
            f"confidence {report.scores.confidence_label}). See hypotheses and playbook for how to act.")
