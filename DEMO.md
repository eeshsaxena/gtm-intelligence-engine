# Demo script (3–4 minutes)

A tight walkthrough that shows the *engineering judgement*, not just a working app. Record with the
dashboard open (`streamlit run app.py`). Five beats:

### 1. The prospect board (20s)
Open the dashboard. "One name in, a researched, ranked opportunity board out." Point to the
`Hot / Warm / Nurture / No-signal` counts and the ranked table across all 10 companies.
> Talking point: *the engine is opinionated about where a seller should spend time.*

### 2. Evidence, not vibes (45s)
Open a **Hot/Warm** company. Scroll the **Verified signals timeline** — each has a verbatim quote,
a clickable source, a tier (T1–T4) and a date. Click a source link to show it's real.
> Talking point: *every claim is anchored to something we actually fetched.*

### 3. Why this score (30s)
Expand **Why this score**. Show the per-signal intent contributions, the fit inputs, and the
confidence breakdown.
> Talking point: *the LLM extracts facts; the score is deterministic Python from a YAML the sales
> team can edit. No black box.*

### 4. The anti-hallucination gate (30s) — the money shot
Scroll to **Verifier dropped N claim(s)** and expand it (or run a live company that produces one).
Show a claim the engine threw away because its quote wasn't in the source.
> Talking point: *this is the one control that separates this from "scraper + GPT summary". If it
> can't be quoted, it doesn't ship.*

### 5. `UNKNOWN` is a result + run something unseen (45s)
Open a **No-signal** company: "the honest answer is *no credible public signal* — we say so instead
of inventing one." Then, in the sidebar, type a company that is **not** in the list (e.g. *Zerodha*)
and click **Run live research**. Watch it collect → extract → verify → score in real time.
> Talking point: *accepts any company beyond the 10, with no code change.*

### Close (10s)
"Seller playbook per company — evidence-led hook, discovery questions, the AWS entry offer, next
action. And it scales to 2,000 on AWS with a triage-then-deep pass for ~$0.10–0.25/company — details
in SCALING.md."

---

## Backup / CLI demo (if no network during the call)

The 10 reports are cached in `output/`, so the dashboard works offline:

```bash
streamlit run app.py            # reads cached output/, no network needed
python run.py "Ninjacart"       # live single-company run
cat output/ninjacart.md         # the one-page seller brief
open output/summary.csv         # CRM-importable ranked table
```

## Talking points to have ready

- **Why heuristic + LLM?** Runs with zero keys for the demo; Gemini is a quality upgrade, not a hard dependency.
- **Why no LinkedIn?** ToS + brittleness; we give personas + a search instead. Honest and durable.
- **Biggest risk?** Public data is sparse/biased → we model confidence and report `UNKNOWN` rather than overclaim.
- **How would you productionize?** See SCALING.md: SQS → Lambda/Fargate → Aurora, Bedrock for the LLM, tiered research, feedback loop.
