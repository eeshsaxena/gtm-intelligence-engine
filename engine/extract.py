"""Extraction -- turn fetched documents into structured Signals + Evidence.

Two paths, same output schema:
  * LLM path (Gemini): strict JSON, every signal must carry a verbatim quote.
  * Heuristic path (no key): keyword + sentence scan; the quote is literally the
    sentence the keyword was found in, so it is verbatim by construction.

Downstream the verifier re-checks every quote against the source text and drops
anything that does not appear -- so neither path can smuggle in a fabrication.
"""
from __future__ import annotations

import re

from .lexicon import CLOUDS, DATABASES, MIGRATION_TERMS, PAIN_TERMS, ROLE_HINTS
from .models import Evidence, Signal

MAX_SNIPPET = 5000


# --------------------------------------------------------------------------- #
# shared helpers
# --------------------------------------------------------------------------- #
def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [p.strip() for p in parts if len(p.strip()) > 15]


def _word(term: str, text: str):
    """Whole-word match (so 'rds' does NOT match 'standards', 'sre' not 'ensure')."""
    return re.search(r"\b" + re.escape(term.strip()) + r"\b", text, re.IGNORECASE)


def _prefix(term: str, text: str):
    """Word-start prefix match (so 'migrat' matches migrate/migration, not immigration)."""
    return re.search(r"\b" + re.escape(term.strip()), text, re.IGNORECASE)


def _sentence_at(text: str, idx: int, max_len: int = 240) -> str:
    for s in _sentences(text):
        pos = text.find(s)
        if pos != -1 and pos <= idx < pos + len(s):
            return s[:max_len]
    start = max(0, idx - 80)
    return text[start : start + max_len].strip()


def _mk_evidence(doc: dict) -> Evidence:
    return Evidence(
        source_type=doc.get("source_type", "search"),
        tier=doc.get("tier", "T3"),
        url=doc.get("url", ""),
        title=doc.get("title", ""),
        snippet=(doc.get("text", "") or "")[:MAX_SNIPPET],
        published_date=doc.get("date"),
    )


# --------------------------------------------------------------------------- #
# heuristic extractor (keyless)
# --------------------------------------------------------------------------- #
def _negative_hit(text: str) -> str | None:
    low = text.lower()
    for pat in [
        "already on aurora", "already on rds", "already on dynamodb",
        "migrated to aws", "completed migration", "now runs on aws",
        "powered by aws", "built on aws", "migration complete",
    ]:
        if pat in low:
            return pat
    return None


def heuristic_extract(docs: list[dict]) -> tuple[list[Signal], list[Evidence], dict]:
    signals: list[Signal] = []
    evidence: list[Evidence] = []
    found_dbs: dict[str, str] = {}
    found_clouds: set[str] = set()

    for doc in docs:
        ev = _mk_evidence(doc)
        evidence.append(ev)
        text = doc.get("text", "") or ""
        stype = doc.get("source_type")

        # databases (whole-word match -> no 'rds' inside 'standards')
        for key, name in DATABASES.items():
            m = _word(key, text)
            if m:
                found_dbs[name] = ev.id
                q = _sentence_at(text, m.start())
                if q:
                    signals.append(Signal(
                        type="footprint", claim=f"Uses/mentions {name}", quote=q,
                        evidence_id=ev.id, observed=True, strength=0.5,
                        signal_date=doc.get("date"), tags=[name, "database"]))

        # clouds explicitly named
        for key, name in CLOUDS.items():
            if _word(key, text):
                found_clouds.add(name)

        # negative evidence (already migrated)
        neg = _negative_hit(text)
        if neg:
            m = _prefix(neg, text)
            q = _sentence_at(text, m.start()) if m else ""
            signals.append(Signal(
                type="negative", claim="Appears to already run on AWS-managed data services",
                quote=q, evidence_id=ev.id, observed=True, strength=0.7,
                signal_date=doc.get("date"), tags=["already-aws"]))

        # pain / migration intent (prefix match -> migrate/migration/migrating)
        for term in MIGRATION_TERMS + PAIN_TERMS:
            m = _prefix(term, text)
            if m:
                q = _sentence_at(text, m.start())
                if not q:
                    continue
                is_trigger = term in ("migrat", "moderniz", "move to", "moved to", "migrating to", "re-architect")
                signals.append(Signal(
                    type="trigger" if is_trigger else "pain",
                    claim=f"Signal of data-layer change/pain ('{term.strip()}')",
                    quote=q, evidence_id=ev.id,
                    observed=(stype in ("blog", "job", "case_study")),
                    strength=0.6 if stype in ("blog", "job", "case_study") else 0.4,
                    signal_date=doc.get("date"), tags=[term.strip()]))
                break  # one pain/trigger per doc to avoid noise

        # hiring signal: DB/platform role (whole-word match in title or body)
        if stype == "job":
            title = doc.get("title", "") or ""
            for key, fn in ROLE_HINTS.items():
                m = _word(key, title) or _word(key, text)
                if m:
                    src = title if _word(key, title) else text
                    q = _sentence_at(src, m.start()) or title
                    signals.append(Signal(
                        type="pain", claim=f"Hiring for {fn} -- data-platform investment",
                        quote=q, evidence_id=ev.id, observed=True, strength=0.55,
                        signal_date=doc.get("date"), tags=[fn, "hiring"]))
                    break

    footprint = {
        "cloud": sorted(found_clouds)[0] if len(found_clouds) == 1 else ("Multi-cloud" if found_clouds else "UNKNOWN"),
        "cloud_basis": ("named in fetched text: " + ", ".join(sorted(found_clouds))) if found_clouds else "",
        "databases": [{"name": n, "managed": "UNKNOWN", "evidence_id": e} for n, e in found_dbs.items()],
    }
    return _dedupe(signals), evidence, footprint


# --------------------------------------------------------------------------- #
# LLM extractor (Gemini)
# --------------------------------------------------------------------------- #
_EXTRACT_PROMPT = """You are a precise information-extraction engine for a B2B sales team \
that sells AWS database migration & modernization services. You are given text that was \
ALREADY fetched from public sources about the company "{company}".

From ONLY the text provided, extract signals relevant to a potential DATABASE migration or \
modernization to AWS. Do NOT use outside knowledge. Do NOT infer facts that are not grounded \
in the text.

Return STRICT JSON:
{{
  "footprint": {{"cloud": "AWS|GCP|Azure|Multi-cloud|UNKNOWN",
                 "databases": [{{"name": "...", "managed": "managed|self-managed|UNKNOWN", "doc": <int>}}],
                 "managed_posture": "managed|self-managed|mixed|UNKNOWN"}},
  "signals": [
    {{"type": "footprint|pain|trigger|negative",
      "claim": "<short factual claim in your words>",
      "quote": "<VERBATIM substring copied exactly from that document's text, <=240 chars>",
      "doc": <int index of the source document>,
      "observed": true/false,
      "strength": 0.0-1.0,
      "signal_date": "YYYY-MM-DD or null"}}
  ]
}}

Rules:
- "quote" MUST be an exact substring of the referenced document's text. If you cannot quote it verbatim, DROP the signal.
- "observed"=true only if the text explicitly states it; "observed"=false if you are inferring from the text.
- "negative" = evidence they ALREADY migrated / already use AWS-managed DBs (this LOWERS opportunity).
- If nothing relevant, return empty "signals".

Documents:
{documents}
"""


def llm_extract(company: str, docs: list[dict], llm) -> tuple[list[Signal], list[Evidence], dict]:
    evidence = [_mk_evidence(d) for d in docs]
    blob = "\n\n".join(
        f"[doc {i}] ({d.get('source_type')}, {d.get('tier')}) {d.get('title','')}\n{(d.get('text','') or '')[:3500]}"
        for i, d in enumerate(docs)
    )
    data = llm.json(_EXTRACT_PROMPT.format(company=company, documents=blob))
    if not data:
        return [], evidence, {}

    signals: list[Signal] = []
    for s in data.get("signals", []):
        try:
            di = int(s.get("doc", -1))
        except Exception:
            di = -1
        if di < 0 or di >= len(evidence):
            continue
        ev = evidence[di]
        signals.append(Signal(
            type=s.get("type", "pain"),
            claim=s.get("claim", "")[:300],
            quote=(s.get("quote", "") or "")[:300],
            evidence_id=ev.id,
            observed=bool(s.get("observed", False)),
            strength=float(s.get("strength", 0.5) or 0.5),
            signal_date=s.get("signal_date") or ev.published_date,
            tags=[],
        ))

    fp = data.get("footprint", {}) or {}
    dbs = []
    for d in fp.get("databases", []):
        di = d.get("doc")
        eid = evidence[di].id if isinstance(di, int) and 0 <= di < len(evidence) else ""
        dbs.append({"name": d.get("name", ""), "managed": d.get("managed", "UNKNOWN"), "evidence_id": eid})
    footprint = {
        "cloud": fp.get("cloud", "UNKNOWN"),
        "cloud_basis": "extracted from fetched text",
        "databases": dbs,
        "managed_posture": fp.get("managed_posture", "UNKNOWN"),
    }
    return _dedupe(signals), evidence, footprint


# --------------------------------------------------------------------------- #
def _dedupe(signals: list[Signal]) -> list[Signal]:
    seen, out = set(), []
    for s in signals:
        k = (s.type, s.claim.lower()[:60], s.evidence_id)
        if k in seen:
            continue
        seen.add(k)
        out.append(s)
    return out


def extract(company: str, docs: list[dict], llm) -> tuple[list[Signal], list[Evidence], dict, str]:
    """Returns (signals, evidence, footprint_dict, extractor_name)."""
    if llm and getattr(llm, "available", False):
        sig, ev, fp = llm_extract(company, docs, llm)
        if sig or fp:
            return sig, ev, fp, "gemini"
    sig, ev, fp = heuristic_extract(docs)
    return sig, ev, fp, "heuristic"
