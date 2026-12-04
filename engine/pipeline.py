"""Pipeline -- orchestrates resolve -> collect -> extract -> verify -> score -> synthesize.

One function, research_company(), runs the whole thing and returns a CompanyReport.
Every stage is defensive so a single dead URL never kills a run.
"""
from __future__ import annotations

import re
import time

from . import collect, config, extract as extract_mod, score as score_mod, synthesize as syn, verify as verify_mod
from .llm import LLM
from .models import CompanyReport, DatabaseRef, Footprint, Signal

PRESS_HOSTS = ("inc42.com", "entrackr.com", "yourstory.com", "economictimes", "livemint.com",
               "moneycontrol.com", "business-standard.com", "techcrunch.com", "thehindubusinessline",
               "financialexpress.com", "medianama.com")
VENDOR_HOSTS = ("aws.amazon.com", "mongodb.com", "redis.io", "redis.com", "confluent.io",
                "yugabyte.com", "cockroachlabs.com", "aiven.io", "neon.tech", "databricks.com",
                "elastic.co", "snowflake.com")
# Deliberately excluded: LinkedIn/social (ToS + brittle). Stated in LIMITATIONS.
BLOCK_HOSTS = ("linkedin.com", "facebook.com", "twitter.com", "x.com", "instagram.com",
               "youtube.com", "pinterest.com", "glassdoor.")


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def _guess_domain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower()) + ".com"


def _tier_for(url: str, domain: str) -> str:
    u = url.lower()
    if domain and domain.split(".")[0] in u:
        return "T1"
    if any(h in u for h in VENDOR_HOSTS):
        return "T2"
    if any(h in u for h in PRESS_HOSTS):
        return "T2"
    return "T3"


def _stype_for(url: str) -> str:
    u = url.lower()
    if "github.com" in u:
        return "github"
    if any(h in u for h in VENDOR_HOSTS):
        return "case_study"
    if any(h in u for h in PRESS_HOSTS):
        return "news"
    if any(k in u for k in ("blog", "medium.com", "dev.to", "engineering", "/tech")):
        return "blog"
    return "search"


def _queries(name: str) -> list[str]:
    # Quote the company name so results stay ABOUT the company, not generic DB docs.
    return [
        f'"{name}" engineering blog database architecture',
        f'"{name}" tech stack postgres OR mysql OR mongodb OR cassandra',
        f'"{name}" AWS OR GCP OR Azure cloud infrastructure',
        f'"{name}" database scaling OR sharding OR outage OR postmortem',
        f'"{name}" hiring "data platform" OR DBA OR "site reliability"',
        f'"{name}" raises funding round',
    ]


def _relevance_gate(docs: list[dict], name: str, aliases: list[str], domain: str) -> list[dict]:
    """Drop third-party docs that never actually mention the company.

    Precision guard: a generic page that merely contains DB keywords is NOT
    evidence about THIS company. First-party pages (company domain), ATS jobs and
    the infra fingerprint are always kept.
    """
    stem = domain.split(".")[0].lower() if domain else ""
    keys = [name] + list(aliases or []) + ([stem] if len(stem) >= 3 else [])
    # whole-word patterns so "porter" does NOT match "transporter"
    pats = [re.compile(r"\b" + re.escape(k.strip()) + r"\b", re.IGNORECASE) for k in keys if k.strip()]
    kept = []
    for d in docs:
        if d.get("source_type") in ("fingerprint", "job"):
            kept.append(d)
            continue
        url = d.get("url", "").lower()
        if stem and stem in url:  # first-party page
            kept.append(d)
            continue
        blob = d.get("title", "") + " " + d.get("text", "")
        if any(p.search(blob) for p in pats):
            kept.append(d)
    return kept


def research_company(name: str, max_search: int = 5, use_llm: bool = True, verbose: bool = False) -> CompanyReport:
    seed = config.get_seed(name) or {}
    domain = seed.get("domain") or _guess_domain(name)
    sector = seed.get("sector", "")
    cfg = config.scoring()
    llm = LLM() if use_llm else None

    def log(msg):
        if verbose:
            print(f"  . {msg}")

    docs: list[dict] = []
    clog: dict = {"domain": domain, "llm_available": bool(llm and llm.available)}

    # 1) infra fingerprint ---------------------------------------------------
    fp = collect.fingerprint_cloud(domain) if domain else {"cloud": "UNKNOWN", "basis": "no domain", "evidence_doc": None, "ips": []}
    if fp.get("evidence_doc"):
        docs.append(fp["evidence_doc"])
    clog["fingerprint"] = {"cloud": fp.get("cloud"), "ips": fp.get("ips", [])[:6]}
    log(f"fingerprint: {fp.get('cloud')}")

    # 2) ATS job boards ------------------------------------------------------
    boards, jobs = collect.fetch_ats_jobs(seed)
    docs.extend(jobs)
    clog["ats"] = {"boards": boards, "jobs_kept": len(jobs)}
    log(f"ats boards: {boards}; relevant jobs: {len(jobs)}")

    # 3) web search + selective full-text fetch ------------------------------
    block = BLOCK_HOSTS + tuple(h.lower() for h in seed.get("exclude_hosts", []))
    seen, search_docs = set(), []
    for qi, query in enumerate(_queries(name)[:max_search]):
        if qi:
            time.sleep(1.0)  # polite pacing to avoid search rate-limits
        for r in collect.web_search(query, max_results=4):
            url = r.get("url", "")
            if not url or url in seen:
                continue
            seen.add(url)
            if any(h in url.lower() for h in block):
                continue
            search_docs.append({
                "source_type": _stype_for(url), "tier": _tier_for(url, domain), "url": url,
                "title": r.get("title", ""), "text": r.get("snippet", "") or "", "date": r.get("date"),
            })
    enriched = 0
    for d in search_docs:
        if enriched < 6 and d["source_type"] in ("blog", "news", "case_study") and len(d["text"]) < 600:
            full = collect.fetch_clean(d["url"])
            if full:
                d["text"] = full
                enriched += 1
    docs.extend(search_docs)
    clog["search"] = {"queries": _queries(name)[:max_search], "results": len(search_docs), "enriched": enriched}
    log(f"search docs: {len(search_docs)} (full-text fetched: {enriched})")

    # 4) first-party blog / careers landing text ----------------------------
    for key in ("blog_url", "careers_url"):
        u = seed.get(key)
        if u:
            t = collect.fetch_clean(u)
            if t and len(t) > 200:
                docs.append({"source_type": "blog", "tier": "T1", "url": u,
                             "title": f"{name} {key.replace('_', ' ')}", "text": t, "date": None})

    # 4b) relevance gate -- precision guard against misattributed generic pages
    before = len(docs)
    docs = _relevance_gate(docs, name, seed.get("aliases", []), domain)
    clog["relevance_gate"] = {"before": before, "after": len(docs)}
    log(f"relevance gate: {before} -> {len(docs)} docs")

    # 5) extract -------------------------------------------------------------
    signals, evidence, fp_extracted, extractor = extract_mod.extract(name, docs, llm)
    clog["raw_signals"] = len(signals)

    # determine cloud early (explicit mention beats fingerprint inference)
    explicit_cloud = fp_extracted.get("cloud") or "UNKNOWN"
    final_cloud = explicit_cloud if explicit_cloud != "UNKNOWN" else fp.get("cloud", "UNKNOWN")

    # negative signal: already on an AWS-managed DB => optimization/expansion, NOT a migration.
    # This correctly aligns scoring with the "migrate TO AWS" goal (lowers intent for AWS-native shops).
    aws_managed = {"Amazon Aurora", "Amazon RDS", "DynamoDB", "Amazon Redshift",
                   "Amazon DocumentDB", "Amazon OpenSearch"}
    for d in (fp_extracted.get("databases") or []):
        if d.get("name") in aws_managed:
            ev = next((e for e in evidence if e.id == d.get("evidence_id")), None)
            if ev and ev.snippet:
                signals.append(Signal(
                    type="negative",
                    claim=f"Already uses an AWS-managed database ({d['name']}) -- optimization/expansion, not a migration",
                    quote=ev.snippet[:160], evidence_id=ev.id, observed=True, strength=0.7,
                    tags=["already-aws", d["name"]]))
            break

    # deterministic fingerprint footprint signal (machine-derived)
    fp_ev = next((e for e in evidence if e.source_type == "fingerprint"), None)
    if fp_ev and fp.get("cloud") not in (None, "UNKNOWN"):
        signals.append(Signal(
            type="footprint",
            claim=f"Hosting infrastructure appears to be {fp.get('cloud')} (inferred from DNS/IP-range fingerprint)",
            quote=fp_ev.snippet[:200], evidence_id=fp_ev.id, observed=False, strength=0.5,
            tags=["cloud", fp.get("cloud")]))

    # 6) verify --------------------------------------------------------------
    kept, rejected = verify_mod.verify_signals(signals, evidence)
    clog["verified_signals"] = len(kept)
    clog["rejected_signals"] = len(rejected)
    log(f"signals verified: {len(kept)} / rejected: {len(rejected)}")

    # 7) footprint object ----------------------------------------------------
    basis = []
    if explicit_cloud != "UNKNOWN":
        basis.append(f"named in fetched text ({explicit_cloud})")
    if fp.get("cloud") not in (None, "UNKNOWN"):
        basis.append(f"fingerprint: {fp.get('basis')}")
    dbs = [DatabaseRef(name=d.get("name", ""), managed=d.get("managed", "UNKNOWN"), evidence_id=d.get("evidence_id", ""))
           for d in (fp_extracted.get("databases") or []) if d.get("name")]
    footprint = Footprint(cloud=final_cloud, cloud_basis=" | ".join(basis),
                          databases=dbs, managed_posture=fp_extracted.get("managed_posture", "UNKNOWN"))

    # 8) score ---------------------------------------------------------------
    scores = score_mod.score_company(kept, evidence, seed.get("fit_hints", {}), final_cloud, cfg)

    # 9) assemble + synthesize ----------------------------------------------
    report = CompanyReport(
        company=seed.get("name", name), domain=domain, sector=sector,
        extractor=extractor, footprint=footprint, signals=kept, scores=scores,
        evidence=evidence, rejected_claims=rejected, collection_log=clog,
    )
    report.hypotheses = syn.migration_hypotheses(footprint, kept)
    report.personas = syn.personas(kept, sector, report.company)
    report.playbook = syn.build_playbook(report, scores.priority)
    report.summary = syn.write_summary(report, llm)

    # explicit UNKNOWNs
    unknowns = []
    if final_cloud == "UNKNOWN":
        unknowns.append("Cloud provider could not be determined from public sources.")
    if not dbs:
        unknowns.append("No specific database engines identified from public sources.")
    if not any(s.verified for s in kept):
        unknowns.append("No verified migration/modernization signal found (treat opportunity as UNKNOWN).")
    unknowns.append("Decision-maker names are not publicly verified; personas + suggested searches provided instead.")
    report.unknowns = unknowns

    return report
