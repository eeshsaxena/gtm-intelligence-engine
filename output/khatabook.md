# Khatabook — AWS Database Migration Opportunity Brief

**Sector:** FinTech / SMB Bookkeeping  |  **Domain:** khatabook.com  |  **Generated:** 2026-12-04T14:01:45Z  |  **Extractor:** heuristic

## Priority: **Nurture**
- **Intent:** 2/100  |  **Fit:** 60/100  |  **Confidence:** Low (0.35)

### Summary
Khatabook (FinTech / SMB Bookkeeping) shows 1 verified signal(s) relevant to AWS database migration/modernization. Strongest: Hosting infrastructure appears to be AWS (inferred from DNS/IP-range fingerprint). Cloud footprint: AWS. Priority Nurture (intent 2/100, fit 60/100, confidence Low). See hypotheses and playbook for how to act.

### Cloud & Database Footprint
- **Cloud:** AWS  
  _basis: named in fetched text (AWS) | fingerprint: AWS: 13.235.3.169 (ap-south-1), 18.164.202.120 (GLOBAL), 18.164.202.60 (GLOBAL) | CloudFront (AWS CDN) in response headers; Server: AmazonS3_
- **Databases:** UNKNOWN (none identified from public sources)
- **Managed posture:** UNKNOWN

### Verified Signals
| Type | Claim | Quote | Source | Date |
|---|---|---|---|---|
| footprint | Hosting infrastructure appears to be AWS (inferred from DNS/IP-range fingerprint | "Resolved IPs: 104.18.2.230, 104.18.3.230, 13.235.3.169, 18.164.202.120, 18.164.202.60, 18.164.202.71, 18.164.202.82, 52.66.73.173. Match: AW" | [khatabook.com](https://khatabook.com) | — |

### Who to Approach
- **CTO / VP Engineering** — Owns strategic cloud & data-architecture decisions; entry point for a migration conversation.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Khatabook") ("CTO" OR "VP Engineering" OR "Head of Engineering")`_

### Seller Playbook
- **Hook:** Open on their own words: "Resolved IPs: 104.18.2.230, 104.18.3.230, 13.235.3.169, 18.164.202.120, 18.164.202.60, 18.164.202.71, 18.164.202.82, 52.66.73.173. Match: AWS: 13.235.3.169 (ap-south-1), 18.164.202.120 (GLOBAL), 18.16" (khatabook.com). Tie it to the cost/operational upside of AWS managed databases.
- **AWS entry offer:** A short discovery call + Well-Architected data-layer review to qualify the opportunity.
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
