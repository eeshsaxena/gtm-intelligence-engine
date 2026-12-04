"""Verifier -- the anti-fabrication gate.

A signal survives ONLY if its quote actually appears in the source text we
fetched. Paraphrases, hallucinations and "helpful" summaries are dropped and
recorded in rejected_claims (which the demo shows, live). This is the single
control that separates this engine from a "scraper + LLM summary".
"""
from __future__ import annotations

import re


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def quote_in_source(quote: str, source: str, threshold: float = 0.85) -> bool:
    q, src = _norm(quote), _norm(source)
    if len(q) < 8 or not src:
        return False
    if q in src:
        return True
    # tolerate minor whitespace/punctuation/ellipsis differences
    try:
        from rapidfuzz import fuzz

        return fuzz.partial_ratio(q, src) >= threshold * 100
    except Exception:
        import difflib

        m = difflib.SequenceMatcher(None, q, src).find_longest_match(0, len(q), 0, len(src))
        return m.size >= max(14, int(len(q) * threshold))


def verify_signals(signals, evidence):
    """Return (kept_signals, rejected_claims)."""
    by_id = {e.id: e for e in evidence}
    kept, rejected = [], []
    for s in signals:
        ev = by_id.get(s.evidence_id)
        src = ev.snippet if ev else ""
        if s.quote and quote_in_source(s.quote, src):
            s.verified = True
            kept.append(s)
        else:
            rejected.append(
                {
                    "type": s.type,
                    "claim": s.claim,
                    "quote": s.quote,
                    "evidence_id": s.evidence_id,
                    "reason": "quote not found verbatim in fetched source" if s.quote else "no quote supplied",
                }
            )
    return kept, rejected
