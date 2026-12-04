"""Scoring engine -- 100% deterministic, fully explainable.

Produces Fit (commercial relevance), Intent (migration/modernization likelihood),
Confidence, and a Priority label, each with a "breakdown" so a seller can see
exactly why. The LLM never touches these numbers.
"""
from __future__ import annotations

import math
from datetime import date, datetime

from .models import Scores


def _age_days(iso: str | None) -> float | None:
    if not iso:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S"):
        try:
            d = datetime.strptime(iso[: len(fmt) + 2], fmt).date()
            return max(0.0, (date.today() - d).days)
        except Exception:
            continue
    return None


def _recency(signal_type: str, iso: str | None, cfg: dict) -> float:
    hl = cfg["recency_half_life_days"].get(signal_type, cfg.get("default_half_life_days", 180))
    age = _age_days(iso)
    if age is None:
        return 0.6  # unknown age -> neutral-ish penalty
    return 0.5 ** (age / hl)


def compute_intent(signals, evidence, cfg: dict) -> tuple[int, list[dict]]:
    tiers = cfg["source_tiers"]
    iw = cfg["intent_weights"]
    obs = cfg["observation_multiplier"]
    ev_tier = {e.id: e.tier for e in evidence}
    contribs, total = [], 0.0
    for s in signals:
        w = iw.get(s.type, 0.0)
        if w == 0:
            continue
        tier_w = tiers.get(ev_tier.get(s.evidence_id, "T3"), 0.4)
        rec = _recency(s.type, s.signal_date, cfg)
        om = obs["observed"] if s.observed else obs["inferred"]
        c = w * s.strength * tier_w * om * rec
        total += c
        contribs.append({"claim": s.claim, "type": s.type, "tier": ev_tier.get(s.evidence_id, "T3"),
                          "recency": round(rec, 2), "contribution": round(c, 3)})
    k = cfg.get("intent_saturation_k", 0.45)
    squashed = 100 * (1 - math.exp(-k * max(0.0, total)))
    contribs.sort(key=lambda x: x["contribution"], reverse=True)
    return int(round(squashed)), contribs


def compute_fit(fit_hints: dict, footprint_cloud: str, cfg: dict) -> tuple[int, dict]:
    fw = cfg["fit_weights"]
    di = float((fit_hints or {}).get("data_intensity", 0.5))
    ss = float((fit_hints or {}).get("scale_stage", 0.5))
    aa = float((fit_hints or {}).get("aws_affinity", 0.5))
    cloud = (footprint_cloud or "UNKNOWN").upper()
    if cloud in ("GCP", "AZURE", "MULTI-CLOUD", "ON-PREM", "OCI", "DIGITALOCEAN"):
        non_aws = 1.0
    elif cloud == "AWS":
        non_aws = 0.3
    else:
        non_aws = 0.5
    val = di * fw["data_intensity"] + ss * fw["scale_stage"] + aa * fw["aws_affinity"] + non_aws * fw["non_aws_footprint"]
    breakdown = {"data_intensity": di, "scale_stage": ss, "aws_affinity": aa,
                 "non_aws_footprint": round(non_aws, 2), "cloud": cloud}
    return int(round(val * 100)), breakdown


def compute_confidence(signals, evidence, cfg: dict) -> tuple[str, float, dict]:
    if not signals:
        return "Low", 0.0, {"reason": "no verified signals"}
    tiers = cfg["source_tiers"]
    cc = cfg["confidence"]
    ev_tier = {e.id: e.tier for e in evidence}
    best_tier = max(tiers.get(ev_tier.get(s.evidence_id, "T3"), 0.4) for s in signals)
    distinct_sources = len({s.evidence_id for s in signals})
    corobservation = min(distinct_sources - 1, cc["max_corroboration"]) * cc["corroboration_bonus"]
    verified = any(s.verified for s in signals)
    inferred_only = all(not s.observed for s in signals)
    score = best_tier + corobservation
    if verified:
        score += cc["verified_quote_bonus"]
    if inferred_only:
        score -= cc["inferred_penalty"]
    score = max(0.0, min(1.0, score))
    th = cc["thresholds"]
    label = "High" if score >= th["high"] else "Medium" if score >= th["medium"] else "Low"
    return label, round(score, 2), {
        "best_tier": round(best_tier, 2), "distinct_sources": distinct_sources,
        "corroboration": round(corobservation, 2), "verified_quote": verified,
        "inferred_only": inferred_only,
    }


def compute_priority(intent: int, confidence_label: str, fit: int, cfg: dict) -> tuple[str, str]:
    p = cfg["priority"]
    if intent >= p["intent_hot"] and confidence_label in ("High", "Medium"):
        base = "Hot"
    elif intent >= p["intent_warm"]:
        base = "Warm"
    elif intent > 0:
        base = "Nurture"
    else:
        base = "No-signal"
    note = f"intent={intent}, confidence={confidence_label}, fit={fit}"
    # commercial-relevance nudges
    if base == "Warm" and fit >= 70 and confidence_label != "Low":
        base, note = "Hot", note + " -> bumped (high commercial fit)"
    elif base == "Hot" and fit < 35:
        base, note = "Warm", note + " -> cooled (low commercial fit)"
    return base, note


def score_company(signals, evidence, fit_hints: dict, footprint_cloud: str, cfg: dict) -> Scores:
    intent, intent_contribs = compute_intent(signals, evidence, cfg)
    fit, fit_bd = compute_fit(fit_hints, footprint_cloud, cfg)
    conf_label, conf_score, conf_bd = compute_confidence(signals, evidence, cfg)
    priority, prio_note = compute_priority(intent, conf_label, fit, cfg)
    return Scores(
        fit=fit, intent=intent, confidence_label=conf_label, confidence_score=conf_score,
        priority=priority,
        breakdown={
            "intent_contributions": intent_contribs[:8],
            "fit": fit_bd,
            "confidence": conf_bd,
            "priority": prio_note,
        },
    )
