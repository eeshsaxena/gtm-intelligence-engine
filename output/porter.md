# Porter — AWS Database Migration Opportunity Brief

**Sector:** Intra-city Logistics / Mobility  |  **Domain:** theporter.in  |  **Generated:** 2026-12-04T10:51:01Z  |  **Extractor:** heuristic

## Priority: **No-signal**
- **Intent:** 0/100  |  **Fit:** 77/100  |  **Confidence:** High (0.8)

### Summary
Porter (Intra-city Logistics / Mobility) shows 2 verified signal(s) relevant to AWS database migration/modernization. Strongest: Already uses an AWS-managed database (Amazon RDS) -- optimization/expansion, not a migration. Cloud footprint: Multi-cloud. Priority No-signal (intent 0/100, fit 77/100, confidence High). See hypotheses and playbook for how to act.

### Cloud & Database Footprint
- **Cloud:** Multi-cloud  
  _basis: named in fetched text (Multi-cloud)_
- **DB:** Amazon RDS (managed: UNKNOWN)
- **Managed posture:** UNKNOWN

### Verified Signals
| Type | Claim | Quote | Source | Date |
|---|---|---|---|---|
| negative | Already uses an AWS-managed database (Amazon RDS) -- optimization/expansion, not | "From YC to AWS: Porter simplifies infrastructure for scaling startups
by AWS \| 22 April 2026
Porter gives startups simple DevOps without sa" | [aws.amazon.com](https://aws.amazon.com/aws-startups/learn/from-yc-to-aws-porter-simplifies-infrastructure-for-scaling-startups/) | — |
| footprint | Uses/mentions Amazon RDS | "The company combines AWS services like Amazon Elastic Compute Cloud (EC2), Amazon Relational Database Service (RDS), and Amazon Elastic Kube" | [aws.amazon.com](https://aws.amazon.com/aws-startups/learn/from-yc-to-aws-porter-simplifies-infrastructure-for-scaling-startups/) | — |

### Who to Approach
- **CTO / VP Engineering** — Owns strategic cloud & data-architecture decisions; entry point for a migration conversation.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Porter") ("CTO" OR "VP Engineering" OR "Head of Engineering")`_
- **Head of Data Platform / Infrastructure / SRE Lead** — Feels the operational pain (scaling, reliability) and scopes the technical solution.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Porter") ("Data Platform" OR "Head of Infrastructure" OR "SRE")`_

### Seller Playbook
- **Hook:** Open on their own words: "From YC to AWS: Porter simplifies infrastructure for scaling startups
by AWS | 22 April 2026
Porter gives startups simple DevOps without sacrificing infrastruct" (aws.amazon.com). Tie it to the cost/operational upside of AWS managed databases.
- **AWS entry offer:** AWS database migration assessment, positioned with the Migration Acceleration Program (MAP) as a funding angle (confirm eligibility with AWS).
- **Discovery questions:**
  - What does your primary transactional data store look like today, and who operates it?
  - Where does database scaling or reliability hurt most right now (reads, writes, failover, cost)?
  - Is any part of the stack on a cloud other than AWS, and is consolidation on the table?
  - What would make a managed-database move worth the switching cost this year?
- **Likely objections:**
  - "We just migrated / we're happy" -> reframe to optimization (cost, Aurora Serverless, right-sizing).
  - "Migrations are risky" -> AWS DMS + phased cut-over + MAP funding de-risks it.
  - "No bandwidth" -> start with a scoped PoC on one service, not a big-bang move.
- **Next action:** No outreach warranted on data-migration grounds; re-scan periodically.  _(when: re-scan in 90 days)_

### Explicit Unknowns
- Decision-maker names are not publicly verified; personas + suggested searches provided instead.

### Verifier dropped 1 unverifiable claim(s)
- [trigger] Signal of data-layer change/pain ('migrat') — _quote not found verbatim in fetched source_