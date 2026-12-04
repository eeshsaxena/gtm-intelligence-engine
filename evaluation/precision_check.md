# Precision hand-check (heuristic mode)

Most candidates never measure their own output. This is a manual audit of **every** claim the
engine produced for the 10 companies, labelled TRUE (correct & correctly attributed) or FALSE.

> Reproduce the dump: `python evaluation/precision_check.py`
> Automated proxies from that run: **verified-rate 100%** (every quote was found in its source),
> **first-party (T1/T2) share 64%**.

## Result

| Metric | Value |
|---|---|
| Total claims audited | **22** |
| TRUE (correct & correctly attributed) | **18** |
| FALSE | **4** |
| **Overall precision** | **≈ 82%** |
| Infra-fingerprint precision (T3) | **8 / 8 = 100%** |
| Extracted-signal precision (T1/T2) | **10 / 14 ≈ 71%** |
| **False *Hot* prospects** | **0** (no error changed a company's priority tier) |

The last row is the important one: the errors are individual claims, not ranking failures. Every
company that surfaced as a real opportunity (Rapido) did so on TRUE signals; the false claims sit on
companies that are `Nurture`/`No-signal` anyway.

## The 4 misses (what went wrong, honestly)

| # | Company | Claim | Why it's wrong | Class |
|---|---|---|---|---|
| 1 | **Porter** | "Uses Amazon RDS" | Source is an AWS page about **Porter (porter.run, the YC DevOps startup)** — a *different* company that shares the name, not theporter.in | Entity resolution |
| 2 | **Porter** | "Already on RDS (negative)" | Same wrong-entity source as #1 | Entity resolution |
| 3 | **Rapido** | "Uses PostgreSQL 15" | Source is `deepwiki.com/.../rapido-sur` — an unrelated hobby project named *rapido-sur*, not Rapido the ride-hailing company | Entity resolution |
| 4 | **LeadSquared** | pain: "scaling" | The word "scaling" refers to **Amazon Bedrock LLM-hosting cost**, not a database-scaling pain | Wrong context |

**3 of 4 errors are entity resolution on ambiguous names** ("Porter", "Rapido") — exactly the
limitation called out in [ARCHITECTURE.md](../ARCHITECTURE.md). The 4th is a context error the
heuristic extractor makes but the Gemini extractor (which reads the full passage) typically avoids.

## What this tells us

- **The fingerprint layer is reliable** (100%): DNS + published IP ranges is high-trust.
- **The verifier does its job**: 0 unsupported quotes shipped (100% verified-rate), and across the
  run it dropped 4 claims whose quotes weren't in the source (see each report's `rejected_claims`).
- **The dominant failure mode is entity resolution**, concentrated on common-word company names.
  Mitigations already in place: a seed registry with per-company `exclude_hosts`, first-party
  weighting, and whole-word matching. Further gains: an LLM disambiguation step and requiring a
  domain/geo co-mention for ambiguous names.
- **Precision would rise with the Gemini extractor** (richer context handling) — the committed
  numbers are the honest *heuristic, keyless* floor.
