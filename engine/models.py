"""Core data model.

Everything the engine produces is built from these structures, so the CLI, the
dashboard and the JSON on disk all share ONE schema. Every factual claim is
anchored to an Evidence record (url + fetched_at + optional published date), and
nothing is emitted without either evidence or an explicit UNKNOWN.
"""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Optional

UNKNOWN = "UNKNOWN"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Evidence:
    source_type: str                       # job | blog | news | case_study | github | fingerprint | search
    tier: str                              # T1 | T2 | T3 | T4
    url: str
    title: str = ""
    snippet: str = ""                      # the raw text we actually fetched (the verifier reads this)
    published_date: Optional[str] = None   # ISO date if known, else None
    fetched_at: str = field(default_factory=now_iso)
    id: str = ""

    def __post_init__(self):
        if not self.id:
            h = hashlib.sha1((self.url + self.snippet[:160]).encode("utf-8", "ignore")).hexdigest()[:10]
            self.id = f"ev_{h}"


@dataclass
class Signal:
    type: str                 # footprint | pain | trigger | negative | fit
    claim: str                # the fact, in our words
    quote: str                # verbatim text from the source (must survive the verifier)
    evidence_id: str          # which Evidence this came from
    observed: bool = True     # observed (explicitly stated) vs inferred
    strength: float = 0.5     # 0..1 intrinsic strength BEFORE recency decay
    signal_date: Optional[str] = None
    verified: bool = False    # set True only if the quote is found in the source text
    tags: list = field(default_factory=list)


@dataclass
class MigrationHypothesis:
    from_state: str
    to_state: str
    rationale: str


@dataclass
class Persona:
    role: str
    why: str
    name: str = UNKNOWN            # only filled if a real public name is found
    linkedin_search: str = ""     # a suggested search the seller can run


@dataclass
class Playbook:
    hook: str = ""
    discovery_questions: list = field(default_factory=list)
    aws_entry_offer: str = ""
    objections: list = field(default_factory=list)
    next_action: str = ""
    timeframe: str = ""


@dataclass
class DatabaseRef:
    name: str
    managed: str = UNKNOWN        # managed | self-managed | UNKNOWN
    evidence_id: str = ""


@dataclass
class Footprint:
    cloud: str = UNKNOWN          # AWS | GCP | Azure | Multi-cloud | UNKNOWN
    cloud_basis: str = ""         # how we concluded it
    databases: list = field(default_factory=list)   # list[DatabaseRef]
    managed_posture: str = UNKNOWN  # managed | self-managed | mixed | UNKNOWN


@dataclass
class Scores:
    fit: int = 0                  # 0..100 commercial relevance
    intent: int = 0               # 0..100 migration/modernization likelihood
    confidence_label: str = "Low"
    confidence_score: float = 0.0
    priority: str = "No-signal"   # Hot | Warm | Nurture | No-signal
    breakdown: dict = field(default_factory=dict)   # "why this score"


@dataclass
class CompanyReport:
    company: str
    domain: str = ""
    sector: str = ""
    generated_at: str = field(default_factory=now_iso)
    engine_version: str = "0.1.0"
    extractor: str = "heuristic"           # heuristic | gemini
    footprint: Footprint = field(default_factory=Footprint)
    signals: list = field(default_factory=list)          # list[Signal]
    scores: Scores = field(default_factory=Scores)
    hypotheses: list = field(default_factory=list)       # list[MigrationHypothesis]
    personas: list = field(default_factory=list)         # list[Persona]
    playbook: Playbook = field(default_factory=Playbook)
    summary: str = ""                                    # one-paragraph seller-facing brief
    evidence: list = field(default_factory=list)         # list[Evidence]
    unknowns: list = field(default_factory=list)         # list[str] -- explicitly unknown fields
    rejected_claims: list = field(default_factory=list)  # claims dropped by the verifier (shown in demo)
    collection_log: dict = field(default_factory=dict)   # what sources were tried / counts

    def to_dict(self) -> dict:
        return asdict(self)
