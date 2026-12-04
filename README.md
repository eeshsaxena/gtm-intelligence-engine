# GTM Intelligence Engine

**Takes a company name → researches it from public sources → surfaces credible signals of a
database-migration / modernization opportunity to AWS, with evidence, confidence, the people to
approach, and how a seller should act.**

Built for the Shellkode GTM Engineering assignment. The design goal is not "scraper + LLM
summary" (what most candidates will build) but an **evidence-first** system that a seller can
actually trust:

1. **Every claim is quote-verified.** The LLM may only extract facts it can quote verbatim from
   text we actually fetched. A separate verifier re-checks each quote against the source and
   **drops anything it can't find** (shown live in the demo). Nothing is asserted without a URL.
2. **Confidence and commercial relevance are scored separately, deterministically, and explained.**
   The LLM extracts facts; it never decides a score. Every score ships with a "why this score"
   breakdown.
3. **`UNKNOWN` is a first-class result.** For several of the 10 companies the honest answer is
   "no credible public signal" — and the engine says so instead of inventing one.

---

## Quickstart

```bash
# 1. environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

# 2. (optional but recommended) add a free Gemini key for richer extraction
cp .env.example .env            # then paste GEMINI_API_KEY=...   (https://aistudio.google.com/app/apikey)

# 3. run the engine
python run.py --all             # research all 10 seeded companies -> output/
python run.py "Zerodha"         # research ANY new company (auto-resolved)
python run.py --file companies.txt

# 4. open the dashboard
streamlit run app.py
```

> **No key? It still runs.** Without `GEMINI_API_KEY` the engine runs in deterministic
> **heuristic mode** (keyword + sentence extraction). With a key, the *same pipeline* uses Gemini
> for much richer extraction and writes the seller brief. Collection, verification and scoring are
> identical either way. The sample outputs committed in `output/` were generated in **heuristic,
> keyless mode** and are **not hand-edited** — run `python run.py --all` to reproduce them.

---

## What you get per company

- **Priority**: `Hot / Warm / Nurture / No-signal` (Intent × Confidence, nudged by Fit)
- **Cloud & DB footprint**: inferred cloud (AWS/GCP/Azure/Multi-cloud) + databases named in public text
- **Verified signals**: each with a verbatim quote, source URL, source tier (T1–T4) and date
- **Scores**: Fit (0–100 commercial relevance), Intent (0–100 migration likelihood), Confidence — all with breakdowns
- **Migration hypotheses**: e.g. *GCP Cloud SQL → Aurora*, *self-managed Mongo → DocumentDB* (clearly labelled as hypotheses)
- **Who to approach**: decision-maker *personas* (names only if publicly found, else `UNKNOWN` + a search to run)
- **Seller playbook**: evidence-led hook, discovery questions, AWS entry offer (MAP / Database Freedom / Well-Architected), objections, next action
- **Dropped claims**: what the verifier rejected (the anti-hallucination proof)

Outputs: `output/<company>.json` (full), `output/<company>.md` (one-page brief), `output/summary.csv` (CRM-importable ranking).

---

## Results on the 10 companies (heuristic, keyless run)

| Rank | Company | Priority | Intent | Cloud | Headline signal |
|---|---|---|---|---|---|
| 1 | **Rapido** | 🔴 Hot | 42 | **GCP** | Trino cluster "becoming a bottleneck"; Kafka + PostgreSQL (eng blog) — classic GCP→AWS target |
| 2 | Cashfree Payments | 🟡 Nurture | 16 | AWS | "began in 2015 as a monolithic PHP…" (modernization) |
| 3 | LeadSquared | 🟡 Nurture | 8 | AWS | Already on **Aurora + Bedrock** → *optimization, not migration* (negative signal) |
| 4 | Shiprocket | 🟡 Nurture | 8 | AWS | "managing more than **1,400 MySQL** databases, 50,000+ tables" |
| 5 | KreditBee | 🟡 Nurture | 7 | UNKNOWN | "scaled its **PostgreSQL** to 20K TPS, saved $350K" (MyDBops case study) |
| 6–9 | Khatabook / Ninjacart / NoBroker / Practo | 🟡 Nurture | 2 | AWS / GCP | fingerprint only — no intent signal (honest `Nurture`) |
| 10 | Porter | ⚪ No-signal | 0 | Multi-cloud | ambiguous name; no credible signal for *theporter.in* |

Full briefs: [`output/RESEARCH_OUTPUT.md`](output/RESEARCH_OUTPUT.md) · ranked CSV: `output/summary.csv` ·
self-audit: [`evaluation/precision_check.md`](evaluation/precision_check.md) (**precision ≈ 82%**,
verified-rate 100%, **0 false Hot prospects**). Numbers vary slightly run-to-run (free search).

## How it works (pipeline)

```
company name
  → resolve     seed registry (domain, ATS, blog) or auto-guess for new names
  → collect     infra fingerprint · ATS job APIs · web search + clean fetch · first-party pages
  → relevance   drop third-party pages that never mention the company (precision guard)
  → extract     Gemini (strict JSON, verbatim quotes) OR deterministic heuristic
  → VERIFY      each quote must appear in the source text, else the claim is dropped
  → score       deterministic Fit / Intent / Confidence / Priority (weights in config/scoring.yaml)
  → synthesize  migration hypotheses · personas · seller playbook · brief (LLM from verified facts only)
  → output      JSON · Markdown brief · summary.csv · Streamlit dashboard
```

See **[ARCHITECTURE.md](ARCHITECTURE.md)** for design decisions and **[SCALING.md](SCALING.md)**
for the 2,000-company AWS design + cost estimate.

## Data sources (all free / keyless unless noted)

| Source | What it gives | Tier |
|---|---|---|
| DNS + published AWS/GCP IP ranges + HTTP headers | cloud hosting (inferred) | T3 |
| Greenhouse / Lever / Ashby public job-board APIs | databases & roles they hire for | T1 |
| Company engineering blog / careers pages | first-party stack statements | T1 |
| Web search (Tavily free tier → DuckDuckGo fallback) | blogs, news, case studies | T1–T3 |
| Indian tech press (Inc42, Entrackr, YourStory…) | funding, scale, regulatory triggers | T2 |

**LinkedIn and other social networks are deliberately excluded** (ToS + brittleness) — see LIMITATIONS below.

## Repo layout

```
run.py              CLI (one company / --file / --all)
app.py              Streamlit dashboard
config/seeds.yaml   the 10 companies (domain, ATS probes, fit priors) — add a block to add a company
config/scoring.yaml all scoring weights, tiers, recency half-lives (inspectable, no black box)
engine/
  collect.py        fingerprint + ATS + search/fetch
  extract.py        LLM + heuristic extractors (both emit verbatim quotes)
  verify.py         the quote verifier (anti-fabrication gate)
  score.py          deterministic Fit/Intent/Confidence/Priority
  synthesize.py     hypotheses, personas, playbook, brief
  pipeline.py       orchestration
  report.py         JSON/MD/CSV writers
output/             generated reports (committed samples)
evaluation/         precision hand-check of extracted claims
```

## Limitations (stated honestly — see ARCHITECTURE.md §Limitations)

- Public data rarely names the actual database, so most findings are **inferences with a stated confidence**, not certainties.
- Blogs/jobs bias toward companies that publish a lot; quiet companies look like `No-signal` (often correct, sometimes a coverage gap).
- Entity resolution can mis-fire on common names (e.g. "Porter").
- Many Indian startups don't use Greenhouse/Lever/Ashby, so the (richest) job signal is sometimes empty.
- Decision-maker names are usually not publicly verifiable → personas + suggested searches instead.
- Free search tiers rate-limit, which caps throughput (addressed in the scaling design).

## Do-not-fabricate guarantees

- No claim without a verbatim quote + source URL that the verifier confirmed.
- Scores are pure Python from `config/scoring.yaml` — reproducible and auditable.
- Missing information is emitted as `UNKNOWN`, never guessed.
