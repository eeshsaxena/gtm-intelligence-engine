# Rapido — AWS Database Migration Opportunity Brief

**Sector:** Mobility / Ride-hailing  |  **Domain:** rapido.bike  |  **Generated:** 2026-12-04T10:53:00Z  |  **Extractor:** heuristic

## Priority: **Hot**
- **Intent:** 42/100  |  **Fit:** 79/100  |  **Confidence:** High (1.0)

### Summary
Rapido (Mobility / Ride-hailing) shows 6 verified signal(s) relevant to AWS database migration/modernization. Strongest: Signal of data-layer change/pain ('bottleneck'). Cloud footprint: GCP. Priority Hot (intent 42/100, fit 79/100, confidence High). See hypotheses and playbook for how to act.

### Cloud & Database Footprint
- **Cloud:** GCP  
  _basis: named in fetched text (GCP) | fingerprint: GCP: 34.100.227.7 (asia-south1)_
- **DB:** Apache Kafka (managed: UNKNOWN)
- **DB:** PostgreSQL (managed: UNKNOWN)
- **Managed posture:** UNKNOWN

### Verified Signals
| Type | Claim | Quote | Source | Date |
|---|---|---|---|---|
| pain | Signal of data-layer change/pain ('bottleneck') | "Soon we realised this single Trino cluster is becoming a bottleneck for two main reasons:" | [medium.com](https://medium.com/rapido-labs/data-platform-rapido-part-i-cheap-efficient-and-scalable-analytics-52662111b2d2) | — |
| pain | Signal of data-layer change/pain ('downtime') | "Sphinx allows users to evolve schemas over time without downtime, ensuring data integrity and quality." | [medium.com](https://medium.com/rapido-labs/data-platform-rapido-part-ii-self-served-configurable-automated-ingestions-2e35e6fea353) | — |
| footprint | Uses/mentions Apache Kafka | "We get millions of events every day through our event bus (Kafka) which is persisted in our warehouse with “at least once” guarantee (our br" | [medium.com](https://medium.com/rapido-labs/data-platform-rapido-part-i-cheap-efficient-and-scalable-analytics-52662111b2d2) | — |
| footprint | Uses/mentions Apache Kafka | "Extend compatibility to handle various data sources (HDFS, CSV’s) beyond event streams, such as Kafka." | [medium.com](https://medium.com/rapido-labs/data-platform-rapido-part-ii-self-served-configurable-automated-ingestions-2e35e6fea353) | — |
| footprint | Uses/mentions PostgreSQL | "Mar 7, 2026 · Database Stack Overview The Rapido Sur system uses PostgreSQL 15 (Alpine) as its relational database, orchestrated through Doc" | [deepwiki.com](https://deepwiki.com/sebitabravo/rapido-sur/10-database-layer) | — |
| footprint | Hosting infrastructure appears to be GCP (inferred from DNS/IP-range fingerprint | "Resolved IPs: 34.100.227.7. Match: GCP: 34.100.227.7 (asia-south1)." | [rapido.bike](https://rapido.bike) | — |

### Migration Hypotheses (labelled as hypotheses)
- **Self-managed MySQL/PostgreSQL (EC2/VMs/other cloud) → Amazon Aurora / RDS** — Open-source relational engines in use; Aurora/RDS removes operational burden and scales reads.
- **Google Cloud SQL / BigQuery → Amazon Aurora / Redshift** — Footprint points to GCP data services; a cross-cloud move to AWS is the core opportunity.

### Who to Approach
- **CTO / VP Engineering** — Owns strategic cloud & data-architecture decisions; entry point for a migration conversation.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Rapido") ("CTO" OR "VP Engineering" OR "Head of Engineering")`_
- **Head of Data Platform / Infrastructure / SRE Lead** — Feels the operational pain (scaling, reliability) and scopes the technical solution.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Rapido") ("Data Platform" OR "Head of Infrastructure" OR "SRE")`_

### Seller Playbook
- **Hook:** Open on their own words: "Soon we realised this single Trino cluster is becoming a bottleneck for two main reasons:" (medium.com). Tie it to the cost/operational upside of AWS managed databases.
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
- **Next action:** Personalized, evidence-led outreach to the CTO/Platform lead THIS WEEK.  _(when: within 1 week)_

### Explicit Unknowns
- Decision-maker names are not publicly verified; personas + suggested searches provided instead.
