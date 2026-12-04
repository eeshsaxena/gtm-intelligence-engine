# Scaling to 2,000 companies

The prototype runs one company at a time on a laptop. Scaling to 2,000 (and keeping them fresh) is
a throughput, cost and orchestration problem — not a rewrite. The pipeline stages stay the same;
they just run as distributed, cached, scheduled workers. Framed on **AWS**, which is both the right
tool and on-message for Shellkode.

## Target architecture (AWS-native)

```
          ┌────────────┐     ┌──────────┐     ┌──────────────────────────┐
company   │  S3: list  │ ──► │   SQS    │ ──► │  Workers (Lambda / Fargate) │
list  ──► │  of names  │     │  queue   │     │  resolve→collect→extract→   │
          └────────────┘     └──────────┘     │  verify→score→synthesize    │
                                              └───────────┬─────────────────┘
                     raw pages → S3 (cache, hashed)       │  structured
                     LLM via Amazon Bedrock               ▼
                                              ┌──────────────────────────┐
   EventBridge (schedules refresh) ─────────► │ Aurora PostgreSQL         │
   Step Functions (orchestrates stages)       │  companies / signals /    │
                                              │  evidence / scores        │
                                              └───────────┬───────────────┘
                                                          ▼
                                   Dashboard (ECS/Amplify) + CRM sync (HubSpot/Salesforce)
```

- **Queue + workers**: a company list in **S3** feeds an **SQS** queue; **Lambda** (short jobs) or
  **Fargate** (longer fetches) run the collectors with bounded concurrency and per-domain rate limits.
- **Cache**: raw fetched pages in **S3**, keyed by content hash; re-fetch only when the hash changes.
- **Store**: evidence, signals and scores in **Aurora PostgreSQL** (relational, queryable for the
  dashboard and CRM sync).
- **LLM**: **Amazon Bedrock** (Claude Haiku / Nova-class model) for extraction + synthesis — no
  external API dependency, keeps data in-account.
- **Orchestration**: **Step Functions** sequences the stages per company; **EventBridge** schedules
  refreshes. Sellers' won/lost outcomes feed back to recalibrate `scoring.yaml` weights.

## The single biggest cost lever: tiered research

Don't deep-research all 2,000 equally.

1. **Triage pass (all 2,000):** fingerprint + 1 search + 1 small LLM call → a cheap Fit/Intent estimate.
2. **Deep pass (top ~15–25%):** full collection + rich extraction only for companies that triage
   flags as promising.

This cuts the expensive per-company work by ~4–6× while keeping the prospects that matter.

## Refresh policy

Hot weekly · Warm monthly · the rest quarterly · re-fetch only hash-changed pages. Most refreshes
touch little new data, so steady-state cost is far below the initial run.

## Cost estimate

Stated as **estimates against explicit assumptions** (verify against current pricing before quoting).
Assumptions: ~30–50k LLM tokens/company on the deep pass, ~5k on triage; ~10–15 search/extract calls
per deep company; cheap managed model; small Aurora; bounded worker concurrency.

| Item | Initial 2k run | Monthly refresh (steady state) |
|---|---|---|
| LLM (Bedrock, cheap model) | ~$60–150 | ~$20–50 |
| Search / extraction API (paid at this scale) | ~$100–250 | ~$30–80 |
| Compute (Lambda/Fargate), SQS, S3 | ~$50–100 | ~$50–100 |
| Aurora PostgreSQL (small) | included above | ~$50–90 |
| **Total** | **~$250–500** | **~$100–250 / month** |

≈ **$0.10–0.25 per company** for a full research pass, versus tens of minutes of manual analyst
time each — the automation pays for itself at the first qualified opportunity.

## Why a paid search API appears at scale

The prototype uses DuckDuckGo / Tavily free tier, which rate-limit hard. At 2,000 companies × ~15
queries, you need a reliable paid search (e.g. Serper/Bing/Tavily paid). This is the dominant
variable cost and the main reason triage-before-deep matters.

## Operational concerns handled by the design

- **Rate limits / politeness**: per-domain throttling, `robots.txt` respect, content-hash caching.
- **Idempotency & retries**: SQS + Step Functions give at-least-once with safe re-runs.
- **Data freshness vs cost**: priority-based refresh cadence.
- **Quality drift**: a labelled eval set + the seller feedback loop track extraction precision over time.
- **Compliance**: public data only; Bedrock keeps LLM traffic in-account; PII avoided (personas, not scraped profiles).
