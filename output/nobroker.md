# NoBroker — AWS Database Migration Opportunity Brief

**Sector:** PropTech / Real Estate Marketplace  |  **Domain:** nobroker.in  |  **Generated:** 2026-12-04T10:54:09Z  |  **Extractor:** heuristic

## Priority: **Nurture**
- **Intent:** 2/100  |  **Fit:** 75/100  |  **Confidence:** Low (0.35)

### Summary
NoBroker (PropTech / Real Estate Marketplace) shows 1 verified signal(s) relevant to AWS database migration/modernization. Strongest: Hosting infrastructure appears to be GCP (inferred from DNS/IP-range fingerprint). Cloud footprint: GCP. Priority Nurture (intent 2/100, fit 75/100, confidence Low). See hypotheses and playbook for how to act.

### Cloud & Database Footprint
- **Cloud:** GCP  
  _basis: named in fetched text (GCP) | fingerprint: GCP: 34.8.106.105 (global), 34.98.82.31 (global) | Server: nginx_
- **Databases:** UNKNOWN (none identified from public sources)
- **Managed posture:** UNKNOWN

### Verified Signals
| Type | Claim | Quote | Source | Date |
|---|---|---|---|---|
| footprint | Hosting infrastructure appears to be GCP (inferred from DNS/IP-range fingerprint | "Resolved IPs: 34.8.106.105, 34.98.82.31. Match: GCP: 34.8.106.105 (global), 34.98.82.31 (global) \| Server: nginx." | [nobroker.in](https://nobroker.in) | — |

### Migration Hypotheses (labelled as hypotheses)
- **Google Cloud SQL / BigQuery → Amazon Aurora / Redshift** — Footprint points to GCP data services; a cross-cloud move to AWS is the core opportunity.

### Who to Approach
- **CTO / VP Engineering** — Owns strategic cloud & data-architecture decisions; entry point for a migration conversation.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("NoBroker") ("CTO" OR "VP Engineering" OR "Head of Engineering")`_

### Seller Playbook
- **Hook:** Open on their own words: "Resolved IPs: 34.8.106.105, 34.98.82.31. Match: GCP: 34.8.106.105 (global), 34.98.82.31 (global) | Server: nginx." (nobroker.in). Tie it to the cost/operational upside of AWS managed databases.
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
- **Next action:** Low-priority watch; re-scan for fresh signals before investing rep time.  _(when: re-scan in 60 days)_

### Explicit Unknowns
- No specific database engines identified from public sources.
- Decision-maker names are not publicly verified; personas + suggested searches provided instead.
