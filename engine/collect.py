"""Collectors -- gather PUBLIC evidence for a company.

Every collector returns plain "documents": dicts shaped like
    {source_type, tier, url, title, text, date}
so the extractor downstream has one uniform thing to read. Collectors are
defensive: any single failure is swallowed and logged, never fatal.

Sources (all free / keyless unless noted):
  * fingerprint_cloud  -- DNS + published AWS/GCP IP ranges + HTTP headers
  * fetch_ats_jobs     -- Greenhouse / Lever / Ashby public job-board APIs
  * web_search         -- Tavily (if key) -> DuckDuckGo (ddgs) -> empty
  * fetch_clean        -- trafilatura -> r.jina.ai -> BeautifulSoup
"""
from __future__ import annotations

import ipaddress
import json
import socket
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config

CACHE = config.CACHE_DIR
CACHE.mkdir(exist_ok=True)
HEADERS = {"User-Agent": config.USER_AGENT}
TIMEOUT = 12


# --------------------------------------------------------------------------- #
# low-level helpers
# --------------------------------------------------------------------------- #
def _cache_file(key: str) -> Path:
    import hashlib

    return CACHE / (hashlib.sha1(key.encode()).hexdigest()[:16] + ".cache")


def _get(url: str, as_json: bool = False, cache_hours: float = 24.0):
    """GET with on-disk caching. Returns text/json or None on failure."""
    cf = _cache_file(url + ("#json" if as_json else ""))
    if cf.exists() and (time.time() - cf.stat().st_mtime) < cache_hours * 3600:
        try:
            raw = cf.read_text(encoding="utf-8")
            return json.loads(raw) if as_json else raw
        except Exception:
            pass
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code != 200:
            return None
        data = r.json() if as_json else r.text
        try:
            cf.write_text(json.dumps(data) if as_json else data, encoding="utf-8")
        except Exception:
            pass
        return data
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# cloud fingerprinting
# --------------------------------------------------------------------------- #
_RANGES_CACHE = {"nets": None}


def _load_cloud_ranges():
    if _RANGES_CACHE["nets"] is not None:
        return _RANGES_CACHE["nets"]
    nets = []  # (ip_network, provider)
    aws = _get("https://ip-ranges.amazonaws.com/ip-ranges.json", as_json=True, cache_hours=168)
    if aws:
        for p in aws.get("prefixes", []):
            try:
                nets.append((ipaddress.ip_network(p["ip_prefix"]), "AWS", p.get("region", "")))
            except Exception:
                continue
    gcp = _get("https://www.gstatic.com/ipranges/cloud.json", as_json=True, cache_hours=168)
    if gcp:
        for p in gcp.get("prefixes", []):
            pre = p.get("ipv4Prefix") or p.get("ipv6Prefix")
            if not pre:
                continue
            try:
                nets.append((ipaddress.ip_network(pre), "GCP", p.get("scope", "")))
            except Exception:
                continue
    _RANGES_CACHE["nets"] = nets
    return nets


def _resolve_ips(domain: str) -> list[str]:
    ips = set()
    for host in (domain, f"www.{domain}", f"api.{domain}"):
        try:
            for fam, _, _, _, sa in socket.getaddrinfo(host, None):
                if fam in (socket.AF_INET, socket.AF_INET6):
                    ips.add(sa[0])
        except Exception:
            continue
    return sorted(ips)


def _match_ip(ip: str, nets) -> tuple[str, str] | None:
    try:
        addr = ipaddress.ip_address(ip)
    except Exception:
        return None
    for net, provider, region in nets:
        if addr.version == net.version and addr in net:
            return provider, region
    return None


def _edge_headers(domain: str) -> dict:
    for scheme in ("https://", "http://"):
        try:
            r = requests.get(scheme + domain, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
            return {k.lower(): v for k, v in r.headers.items()}
        except Exception:
            continue
    return {}


def fingerprint_cloud(domain: str) -> dict:
    """Infer the hosting cloud. Returns dict with cloud, basis, and an evidence doc.

    This is deterministic inference (tier T3), not a first-party statement.
    """
    nets = _load_cloud_ranges()
    ips = _resolve_ips(domain)
    hits = {}
    for ip in ips:
        m = _match_ip(ip, nets)
        if m:
            hits.setdefault(m[0], []).append(f"{ip} ({m[1]})")

    headers = _edge_headers(domain)
    hdr_notes = []
    server = headers.get("server", "")
    via = headers.get("via", "")
    if "cloudfront" in (via + server).lower() or "x-amz-cf-id" in headers:
        hdr_notes.append("CloudFront (AWS CDN) in response headers")
    if "cf-ray" in headers:
        hdr_notes.append("Cloudflare edge (cf-ray) -- CDN, not origin")
    if "x-goog-" in " ".join(headers.keys()) or "gws" in server.lower():
        hdr_notes.append("Google infrastructure header present")
    if server:
        hdr_notes.append(f"Server: {server[:60]}")

    cloud = "UNKNOWN"
    if len(hits) == 1:
        cloud = next(iter(hits))
    elif len(hits) > 1:
        cloud = "Multi-cloud"
    elif any("CloudFront" in n for n in hdr_notes):
        cloud = "AWS"  # CDN only; weak

    basis_parts = []
    if hits:
        basis_parts.append("; ".join(f"{k}: {', '.join(v[:3])}" for k, v in hits.items()))
    if hdr_notes:
        basis_parts.append("; ".join(hdr_notes))
    if not ips:
        basis_parts.append("DNS did not resolve to a public IP")
    basis = " | ".join(basis_parts) or "no conclusive signal"

    doc = {
        "source_type": "fingerprint",
        "tier": "T3",
        "url": f"https://{domain}",
        "title": f"Infrastructure fingerprint for {domain}",
        "text": f"Resolved IPs: {', '.join(ips) or 'none'}. Match: {basis}.",
        "date": None,
    }
    return {"cloud": cloud, "basis": basis, "ips": ips, "evidence_doc": doc}


# --------------------------------------------------------------------------- #
# ATS job boards (public APIs)
# --------------------------------------------------------------------------- #
def _strip_html(html: str) -> str:
    try:
        from bs4 import BeautifulSoup

        import html as _h

        return BeautifulSoup(_h.unescape(html or ""), "html.parser").get_text(" ", strip=True)
    except Exception:
        return html or ""


def greenhouse_jobs(token: str) -> list[dict]:
    data = _get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true", as_json=True)
    out = []
    if not data or "jobs" not in data:
        return out
    for j in data["jobs"]:
        out.append(
            {
                "source_type": "job",
                "tier": "T1",
                "url": j.get("absolute_url", ""),
                "title": j.get("title", ""),
                "text": _strip_html(j.get("content", ""))[:6000],
                "date": (j.get("updated_at") or "")[:10] or None,
                "provider": "greenhouse",
            }
        )
    return out


def lever_jobs(token: str) -> list[dict]:
    data = _get(f"https://api.lever.co/v0/postings/{token}?mode=json", as_json=True)
    out = []
    if not isinstance(data, list):
        return out
    for j in data:
        ts = j.get("createdAt")
        date = None
        if ts:
            try:
                date = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                date = None
        text = j.get("descriptionPlain") or _strip_html(j.get("description", ""))
        out.append(
            {
                "source_type": "job",
                "tier": "T1",
                "url": j.get("hostedUrl", ""),
                "title": j.get("text", ""),
                "text": (text or "")[:6000],
                "date": date,
                "provider": "lever",
            }
        )
    return out


def ashby_jobs(token: str) -> list[dict]:
    data = _get(
        f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=false",
        as_json=True,
    )
    out = []
    if not data or "jobs" not in data:
        return out
    for j in data["jobs"]:
        out.append(
            {
                "source_type": "job",
                "tier": "T1",
                "url": j.get("jobUrl", ""),
                "title": j.get("title", ""),
                "text": (j.get("descriptionPlain") or "")[:6000],
                "date": (j.get("publishedAt") or "")[:10] or None,
                "provider": "ashby",
            }
        )
    return out


_ATS = {"greenhouse": greenhouse_jobs, "lever": lever_jobs, "ashby": ashby_jobs}


def fetch_ats_jobs(seed: dict) -> tuple[list[dict], list[dict]]:
    """Try each candidate ATS token; keep only ones that return real jobs.

    Returns (validated_boards, jobs). Only DB/infra-relevant jobs are kept.
    """
    boards, jobs = [], []
    for probe in (seed or {}).get("ats_probe", []):
        fn = _ATS.get(probe.get("provider"))
        if not fn:
            continue
        found = fn(probe.get("token", ""))
        if found:
            boards.append({"provider": probe["provider"], "token": probe["token"], "count": len(found)})
            jobs.extend(found)
    return boards, _filter_relevant_jobs(jobs)


def _filter_relevant_jobs(jobs: list[dict]) -> list[dict]:
    import re as _re

    from .lexicon import DATABASES, MIGRATION_TERMS, ROLE_HINTS

    keys = list(DATABASES) + MIGRATION_TERMS + list(ROLE_HINTS) + ["aws", "cloud", "database"]
    patterns = [_re.compile(r"\b" + _re.escape(k.strip()), _re.IGNORECASE) for k in keys]
    scored = []
    for j in jobs:
        blob = j.get("title", "") + " " + j.get("text", "")
        score = sum(1 for p in patterns if p.search(blob))
        if score:
            j = dict(j)
            j["_relevance"] = score
            scored.append(j)
    scored.sort(key=lambda x: x["_relevance"], reverse=True)
    return scored[:12]


# --------------------------------------------------------------------------- #
# web search + clean fetch
# --------------------------------------------------------------------------- #
def web_search(query: str, max_results: int = 6) -> list[dict]:
    if config.TAVILY_API_KEY:
        try:
            from tavily import TavilyClient

            res = TavilyClient(api_key=config.TAVILY_API_KEY).search(
                query, max_results=max_results, search_depth="basic"
            )
            return [
                {"title": r.get("title", ""), "url": r.get("url", ""),
                 "snippet": r.get("content", ""), "date": r.get("published_date")}
                for r in res.get("results", [])
            ]
        except Exception:
            pass
    # keyless fallback: DuckDuckGo via ddgs, with retry/backoff for rate limits
    for attempt in range(3):
        try:
            from ddgs import DDGS

            with DDGS() as d:
                rows = d.text(query, max_results=max_results)
            out = []
            for r in rows or []:
                out.append(
                    {"title": r.get("title", ""), "url": r.get("href") or r.get("url", ""),
                     "snippet": r.get("body") or r.get("snippet", ""), "date": None}
                )
            if out:
                return out
        except Exception:
            pass
        time.sleep(2.5 * (attempt + 1))  # back off on throttle / reset
    return []


def fetch_clean(url: str, max_chars: int = 6000) -> str:
    """Return clean readable text from a URL (best-effort)."""
    if not url:
        return ""
    try:
        import trafilatura

        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            txt = trafilatura.extract(downloaded, include_comments=False, include_tables=False)
            if txt and len(txt) > 200:
                return txt[:max_chars]
    except Exception:
        pass
    # r.jina.ai: keyless clean-markdown reader
    jina = _get("https://r.jina.ai/" + url, cache_hours=72)
    if jina and len(jina) > 200:
        return jina[:max_chars]
    # last resort: raw HTML -> text
    html = _get(url)
    if html:
        return _strip_html(html)[:max_chars]
    return ""
