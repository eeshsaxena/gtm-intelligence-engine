# Architecture & Design Decisions

## The problem, restated

A seller needs to know, for a given company: *is there a credible reason to believe they have a
database that could move to / modernize on AWS, how sure are we, who do we call, and what do we
say?* The hard part is not calling an LLM — it's doing this **without fabricating**, from only
public data, in a way a seller will trust and act on.

## Guiding principle: evidence before inference

The whole system is organized so that **facts are grounded and separable from judgement**:

- **Collection** gathers raw text and records *where* and *when* it came from.
- **Extraction** turns text into candidate signals, each carrying a verbatim quote.
- **Verification** is a hard gate: a signal survives only if its quote is literally present in the
  fetched source. This is what stops an LLM (or a careless keyword match) from smuggling in a
  plausible-sounding but unsupported claim.
- **Scoring** is deterministic Python driven by `config/scoring.yaml`. The LLM never produces a
  number. This makes rankings reproducible and defensible in a sales review.
- **Synthesis** (the brief and playbook) is written *only from already-verified facts*.

## Pipeline stages

| Stage | File | Responsibility |
|---|---|---|
| Resolve | `pipeline.py` / `config.py` | Map a name to domain + ATS probes + blog (seed registry, or auto-guess) |
| Collect | `collect.py` | Infra fingerprint, ATS job APIs, web search + clean fetch, first-party pages |
| Relevance gate | `pipeline.py` | Drop third-party pages that never mention the company (precision) |
| Extract | `extract.py` | Gemini (strict JSON, verbatim quotes) **or** deterministic heuristic |
| Verify | `verify.py` | Quote-in-source check; rejects go to `rejected_claims` |
| Score | `score.py` | Fit, Intent, Confidence, Priority — all with breakdowns |
| Synthesize | `synthesize.py` | Migration hypotheses, personas, playbook, brief |
| Output | `report.py` | JSON, Markdown brief, ranked CSV |

## Key design decisions (and the trade-offs)

**1. Two interchangeable extractors, one schema.** The LLM path (Gemini) and the heuristic path
emit the exact same `Signal` objects, each with a verbatim `quote`. Benefit: the prototype runs and
demos **with zero API keys**, and the LLM is a pure quality upgrade rather than a hard dependency.
The heuristic quote is literally the sentence a keyword was found in, so it is verbatim by
construction and passes the same verifier. Trade-off: heuristic recall/precision is lower than
Gemini's; this is an explicit, honest floor, not the ceiling.

**2. The verifier is the differentiator.** `quote_in_source()` normalizes whitespace/case and uses a
fuzzy partial match (rapidfuzz, with a difflib fallback) so minor punctuation differences don't
cause false rejects, but a paraphrase or invention fails. Rejected claims are *kept* in
`rejected_claims` so the demo can show a hallucination being thrown out live.

**3. Scores are config, not code-magic.** `config/scoring.yaml` holds source-tier trust, per-type
recency half-lives, intent weights (negatives subtract), the fit blend, and confidence thresholds.
Anyone can open it and change the sales thesis without touching Python. Every report embeds a
`breakdown` showing each signal's contribution.

**4. Separate Intent from Fit.** *Intent* = how likely a migration/modernization is (from signals,
decayed by recency). *Fit* = commercial relevance (data-intensity, scale, AWS headroom), largely
independent of whether a signal fired this week. A big data-heavy company with no fresh signal is
`Nurture` with high Fit (worth watching), not `Hot`. Priority combines them.

**5. Negative & inferred evidence are modelled explicitly.** "Already on Aurora / already migrated"
is a **negative** signal that *subtracts* intent and flips the motion to an *optimization* play.
Each signal is tagged `observed` (explicitly stated) vs `inferred`; inferred evidence is discounted
and lowers confidence.

**6. Source tiers.** T1 first-party (their job post / blog / official case study) › T2 reputable
press or vendor-partner page › T3 inference/aggregator/fingerprint › T4 unverified. Tier feeds both
intent weighting and confidence.

**7. LinkedIn excluded on purpose.** Scraping LinkedIn violates its ToS and is brittle; we exclude
it and all social hosts, and instead give the seller decision-maker *personas* plus a ready-to-run
search query. Honest and durable beats a fragile scrape.

## The data model (`engine/models.py`)

`CompanyReport` → `Footprint`, `list[Signal]`, `Scores`, `list[MigrationHypothesis]`,
`list[Persona]`, `Playbook`, `list[Evidence]`, `unknowns[]`, `rejected_claims[]`, `collection_log`.
Each `Signal` references an `Evidence.id`; each `Evidence` carries `url`, `tier`, `source_type`,
`fetched_at`, and the `snippet` the verifier checks against. Because one schema backs the CLI, the
JSON on disk and the dashboard, there is a single source of truth.

## Scoring model (precise)

- **Intent** = `100 · (1 − e^(−k·Σ))` where `Σ = Σ_signals weight[type] · strength · tier · obs_mult · recency`,
  `recency = 0.5^(age_days / half_life[type])`, negatives contribute negative terms. Saturating so a
  flood of weak signals can't dominate one strong one.
- **Fit** = weighted blend of `data_intensity, scale_stage, aws_affinity` (priors in `seeds.yaml`) and
  `non_aws_footprint` (derived from the detected cloud: GCP/Azure/multi-cloud → more headroom to move TO AWS).
- **Confidence** = best corroborated source tier + corroboration bonus (distinct sources) + verified-quote
  bonus − inferred-only penalty, thresholded into High/Medium/Low.
- **Priority** = Intent bucket × Confidence, nudged by Fit (high Fit can warm→hot; very low Fit can hot→warm).

## Limitations

- **Inference, not certainty.** Public data rarely states the production database; most footprint
  findings are inferences with a confidence, flagged as such.
- **Publishing bias.** Companies that blog/hire publicly look "more active"; quiet companies can be
  real `No-signal` or a coverage gap — the engine cannot tell which, so it says `UNKNOWN`.
- **Entity resolution.** Common names (e.g. "Porter") can resolve to the wrong entity; the seed
  registry mitigates this for the 10, generic resolution is best-effort for new names.
- **ATS coverage.** Many Indian startups use Keka/Zoho/own careers pages, not Greenhouse/Lever/Ashby,
  so the richest signal (job posts) is sometimes unavailable.
- **Decision-maker names** are generally not publicly verifiable → personas + search queries, not names.
- **Free-tier rate limits** (search engines) cap throughput; the scaling design swaps in a paid
  search API and a triage/deep two-pass strategy.
- **Recency dates** are only as good as what sources expose; when unknown, a neutral decay is applied.

## What I'd add with more time

Change-detection diff between runs ("what's new since last scan"), a seller feedback loop that
recalibrates `scoring.yaml` weights from won/lost outcomes, GitHub-org stack mining (Dockerfiles/
Helm), and a small labelled eval set to track extraction precision over time.
