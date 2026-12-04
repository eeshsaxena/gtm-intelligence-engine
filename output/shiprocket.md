# Shiprocket — AWS Database Migration Opportunity Brief

**Sector:** Logistics SaaS / eCommerce Enablement  |  **Domain:** shiprocket.in  |  **Generated:** 2026-12-04T13:59:03Z  |  **Extractor:** heuristic

## Priority: **Nurture**
- **Intent:** 8/100  |  **Fit:** 67/100  |  **Confidence:** High (1.0)

### Summary
Shiprocket (Logistics SaaS / eCommerce Enablement) shows 2 verified signal(s) relevant to AWS database migration/modernization. Strongest: Uses/mentions MySQL. Cloud footprint: AWS. Priority Nurture (intent 8/100, fit 67/100, confidence High). See hypotheses and playbook for how to act.

### Cloud & Database Footprint
- **Cloud:** AWS  
  _basis: named in fetched text (AWS) | fingerprint: AWS: 13.200.201.176 (ap-south-1), 13.207.220.171 (ap-south-1), 16.4.176.103 (ap-south-1) | Cloudflare edge (cf-ray) -- CDN, not origin; Server: cloudflare_
- **DB:** MySQL (managed: UNKNOWN)
- **Managed posture:** UNKNOWN

### Verified Signals
| Type | Claim | Quote | Source | Date |
|---|---|---|---|---|
| footprint | Uses/mentions MySQL | "While this setup was great for flexibility and security, managing more than 1,400 MySQL databases with 50,000+ tables became a monumental ta" | [acme.shiprocket.com](https://acme.shiprocket.com/mysql-databases-in-multi-tenant-architecture/) | — |
| footprint | Hosting infrastructure appears to be AWS (inferred from DNS/IP-range fingerprint | "Resolved IPs: 13.200.201.176, 13.207.220.171, 141.193.213.20, 141.193.213.21, 16.4.176.103, 35.154.198.120, 43.204.72.157, 43.205.165.209. M" | [shiprocket.in](https://shiprocket.in) | — |

### Migration Hypotheses (labelled as hypotheses)
- **Self-managed MySQL/PostgreSQL (EC2/VMs/other cloud) → Amazon Aurora / RDS** — Open-source relational engines in use; Aurora/RDS removes operational burden and scales reads.

### Who to Approach
- **CTO / VP Engineering** — Owns strategic cloud & data-architecture decisions; entry point for a migration conversation.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Shiprocket") ("CTO" OR "VP Engineering" OR "Head of Engineering")`_
- **Head of Data Platform / Infrastructure / SRE Lead** — Feels the operational pain (scaling, reliability) and scopes the technical solution.  
  _name: UNKNOWN; suggested search: `site:linkedin.com/in ("Shiprocket") ("Data Platform" OR "Head of Infrastructure" OR "SRE")`_

### Seller Playbook
- **Hook:** Open on their own words: "While this setup was great for flexibility and security, managing more than 1,400 MySQL databases with 50,000+ tables became a monumental task for Shiprocket." (acme.shiprocket.com). Tie it to the cost/operational upside of AWS managed databases.
- **AWS entry offer:** A scoped Aurora/RDS (or DocumentDB/OpenSearch) proof-of-concept + Well-Architected data-layer review.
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
- Decision-maker names are not publicly verified; personas + suggested searches provided instead.
