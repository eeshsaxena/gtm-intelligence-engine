"""GTM Intelligence Engine -- Streamlit dashboard.

    streamlit run app.py

Reads cached reports from output/ (instant, no keys needed) and can research a
brand-new company live from the sidebar. Built for the demo: ranked prospects,
click one, see the evidence timeline, the "why this score" breakdown, the seller
playbook, and the claims the verifier dropped.
"""
from __future__ import annotations

import streamlit as st

from engine import config, pipeline
from engine import report as report_mod

st.set_page_config(page_title="GTM Intelligence Engine", page_icon="🛰️", layout="wide")

PRIORITY_COLORS = {"Hot": "#e8453c", "Warm": "#f49d37", "Nurture": "#4a90d9", "No-signal": "#8a8a8a"}
TYPE_EMOJI = {"footprint": "🗺️", "pain": "🔥", "trigger": "⚡", "negative": "🛑", "fit": "🎯"}


def badge(text, color):
    return (f"<span style='background:{color};color:white;padding:2px 10px;"
            f"border-radius:12px;font-weight:600;font-size:0.85em'>{text}</span>")


@st.cache_data(show_spinner=False)
def _load():
    return report_mod.load_reports()


def refresh():
    _load.clear()


# --------------------------------------------------------------------------- sidebar
st.sidebar.title("🛰️ GTM Intelligence Engine")
st.sidebar.caption("Evidence-first AWS database-migration opportunity detection")

mode = "Gemini LLM" if config.GEMINI_API_KEY else "Heuristic (no key)"
st.sidebar.info(f"**Extractor mode:** {mode}\n\n"
                f"{'Add a GEMINI_API_KEY in .env for best extraction.' if not config.GEMINI_API_KEY else config.GEMINI_MODEL}")

st.sidebar.markdown("### 🔎 Research a new company")
new_co = st.sidebar.text_input("Company name", placeholder="e.g. Zerodha")
if st.sidebar.button("Run live research", type="primary", use_container_width=True) and new_co.strip():
    with st.sidebar:
        with st.spinner(f"Researching {new_co}… (collect → extract → verify → score)"):
            try:
                rep = pipeline.research_company(new_co.strip(), use_llm=bool(config.GEMINI_API_KEY))
                report_mod.save_report(rep)
                refresh()
                st.session_state["selected"] = rep.company
                st.sidebar.success(f"Done: {rep.company} → {rep.scores.priority}")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"Failed: {e}")

reports = _load()
st.sidebar.markdown(f"### 📁 {len(reports)} cached report(s)")

# --------------------------------------------------------------------------- main
st.title("GTM Intelligence — Prospect Board")

if not reports:
    st.warning("No reports yet. Run `python run.py --all` to generate the 10, or use the sidebar to research one live.")
    st.stop()

# ranked overview
counts = {}
for r in reports:
    counts[r["scores"]["priority"]] = counts.get(r["scores"]["priority"], 0) + 1
cols = st.columns(4)
for i, lab in enumerate(["Hot", "Warm", "Nurture", "No-signal"]):
    cols[i].markdown(f"### {counts.get(lab, 0)}")
    cols[i].markdown(badge(lab, PRIORITY_COLORS[lab]), unsafe_allow_html=True)

st.markdown("#### Ranked prospects")
try:
    import pandas as pd

    df = pd.DataFrame([{
        "Company": r["company"], "Priority": r["scores"]["priority"],
        "Intent": r["scores"]["intent"], "Fit": r["scores"]["fit"],
        "Confidence": r["scores"]["confidence_label"], "Cloud": r["footprint"]["cloud"],
        "Signals": len(r["signals"]), "Dropped": len(r["rejected_claims"]),
        "Sector": r["sector"],
    } for r in reports])
    st.dataframe(df, use_container_width=True, hide_index=True)
except Exception:
    st.table([{ "Company": r["company"], "Priority": r["scores"]["priority"],
                "Intent": r["scores"]["intent"], "Fit": r["scores"]["fit"]} for r in reports])

# selection
names = [r["company"] for r in reports]
default_idx = names.index(st.session_state["selected"]) if st.session_state.get("selected") in names else 0
choice = st.selectbox("Open a company brief", names, index=default_idx)
rep = next(r for r in reports if r["company"] == choice)
ev_by_id = {e["id"]: e for e in rep["evidence"]}

st.divider()

# header + metrics
h1, h2 = st.columns([3, 1])
with h1:
    st.subheader(f"{rep['company']}")
    st.caption(f"{rep['sector']}  ·  {rep['domain']}  ·  extractor: {rep['extractor']}  ·  {rep['generated_at']}")
with h2:
    st.markdown(badge(rep["scores"]["priority"], PRIORITY_COLORS[rep["scores"]["priority"]]), unsafe_allow_html=True)

m = st.columns(4)
m[0].metric("Priority", rep["scores"]["priority"])
m[1].metric("Intent", f"{rep['scores']['intent']}/100")
m[2].metric("Fit", f"{rep['scores']['fit']}/100")
m[3].metric("Confidence", rep["scores"]["confidence_label"])

st.markdown("##### 🧭 Seller brief")
st.info(rep["summary"] or "—")

# footprint
fc1, fc2 = st.columns(2)
with fc1:
    st.markdown("##### ☁️ Cloud & DB footprint")
    st.write(f"**Cloud:** {rep['footprint']['cloud']}")
    st.caption(f"basis: {rep['footprint']['cloud_basis'] or 'n/a'}")
    dbs = rep["footprint"]["databases"]
    if dbs:
        for d in dbs:
            st.write(f"- **{d['name']}** (managed: {d['managed']})")
    else:
        st.write("- Databases: **UNKNOWN**")
    st.caption(f"Managed posture: {rep['footprint']['managed_posture']}")
with fc2:
    st.markdown("##### 🧮 Why this score")
    bd = rep["scores"]["breakdown"]
    st.caption(bd.get("priority", ""))
    ic = bd.get("intent_contributions", [])
    if ic:
        st.write("**Top intent contributions:**")
        for c in ic[:5]:
            st.write(f"- {c['type']} · {c['tier']} · recency {c['recency']} → **+{c['contribution']}** — {c['claim'][:70]}")
    st.write(f"**Fit inputs:** {bd.get('fit', {})}")
    st.write(f"**Confidence:** {bd.get('confidence', {})}")

# signals timeline
st.markdown("##### 🧾 Verified signals (evidence timeline)")
if rep["signals"]:
    for s in sorted(rep["signals"], key=lambda x: (x.get("signal_date") or "", x["strength"]), reverse=True):
        ev = ev_by_id.get(s["evidence_id"], {})
        host = ev.get("url", "").split("/")[2] if "//" in ev.get("url", "") else ev.get("url", "")
        with st.container(border=True):
            st.markdown(f"{TYPE_EMOJI.get(s['type'], '•')} **{s['type'].upper()}** — {s['claim']}  "
                        f"{'✅ verified' if s['verified'] else ''}  ·  _{'observed' if s['observed'] else 'inferred'}_")
            st.markdown(f"> {s['quote'].strip()}")
            st.caption(f"[{host}]({ev.get('url','')})  ·  {ev.get('source_type','')}  ·  {ev.get('tier','')}  ·  {s.get('signal_date') or 'date unknown'}")
else:
    st.write("_No verified signals — treat as UNKNOWN, not an opportunity._")

# hypotheses
if rep["hypotheses"]:
    st.markdown("##### 🔀 Migration hypotheses")
    st.caption("Hypotheses, not facts — directional targets for a discovery conversation.")
    for h in rep["hypotheses"]:
        st.write(f"- **{h['from_state']} → {h['to_state']}** — {h['rationale']}")

# personas + playbook
p1, p2 = st.columns(2)
with p1:
    st.markdown("##### 👤 Who to approach")
    for p in rep["personas"]:
        st.write(f"- **{p['role']}**")
        st.caption(f"{p['why']}  ·  name: {p['name']}  ·  search: `{p['linkedin_search']}`")
with p2:
    st.markdown("##### 🎯 Seller playbook")
    pb = rep["playbook"]
    st.write(f"**Hook:** {pb['hook']}")
    st.write(f"**AWS entry offer:** {pb['aws_entry_offer']}")
    with st.expander("Discovery questions & objections"):
        for q in pb["discovery_questions"]:
            st.write(f"- {q}")
        st.write("**Objections:**")
        for o in pb["objections"]:
            st.write(f"- {o}")
    st.write(f"**Next action:** {pb['next_action']}  _(when: {pb['timeframe']})_")

# unknowns + rejected
u1, u2 = st.columns(2)
with u1:
    st.markdown("##### ❓ Explicit unknowns")
    for u in rep["unknowns"]:
        st.write(f"- {u}")
with u2:
    st.markdown(f"##### 🛑 Verifier dropped {len(rep['rejected_claims'])} claim(s)")
    if rep["rejected_claims"]:
        with st.expander("Show dropped (unverifiable) claims"):
            for rc in rep["rejected_claims"]:
                st.write(f"- **[{rc['type']}]** {rc['claim']}")
                st.caption(f"quote: \"{(rc.get('quote') or '')[:120]}\" — {rc['reason']}")
    else:
        st.caption("Nothing dropped this run.")

st.divider()
st.caption("Evidence-first GTM Intelligence Engine · facts are quote-verified against source text · "
           "unknowns are reported, not guessed.")
