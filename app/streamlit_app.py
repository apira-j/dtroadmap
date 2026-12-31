"""Dashboard (FR10). Presentation layer only: it calls the API, never the pipeline directly.
Run: streamlit run app/streamlit_app.py   (start the API first)
"""
import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

st.set_page_config(page_title="DT Roadmap Generator", layout="wide")

# ---------------- Sidebar ----------------
st.sidebar.title("Settings")
api = st.sidebar.text_input("API URL", config.API_URL)
mode = st.sidebar.selectbox("Routing mode", ["balanced", "eco", "quality", "local_only"],
                            help="balanced: Flash + Pro + Llama | eco: fewer Pro calls | "
                                 "quality: Pro everywhere it matters | local_only: Llama only")
try:
    h = requests.get(f"{api}/health", timeout=20).json()
    st.sidebar.success(f"API ok - {h['index_chunks']} chunks indexed")
    st.sidebar.write(f"Gemini configured: {'yes' if h['gemini_configured'] else 'no'} | "
                     f"Ollama running: {'yes' if h['ollama'] else 'no'}")
except Exception as e:
    st.sidebar.error(f"API not reachable at {api}. Start it with: uvicorn api.main:app\n\n{type(e).__name__}: {e}")
    st.stop()
with st.sidebar.expander("Routing table"):
    st.json(requests.get(f"{api}/pipeline-info", timeout=5).json()["routing"])
if st.sidebar.button("Clear cache"):
    st.sidebar.info(requests.delete(f"{api}/cache", timeout=5).json())

# ---------------- Input ----------------
st.title("Digital Transformation Roadmap Generator")
st.caption("Multi-agent | Multi-LLM | Local RAG over Wade (2015), Peter (2018), Elia et al. (2024)")

if "case" not in st.session_state:
    st.session_state.case = ""

c1, c2 = st.columns([1, 1])
with c1:
    up = st.file_uploader("Upload a business document (PDF)", type="pdf")
    if up is not None and st.button("Extract text"):
        r = requests.post(f"{api}/extract-text", files={"file": (up.name, up.getvalue(), "application/pdf")})
        if r.ok:
            st.session_state.case = r.json()["text"]
        else:
            st.error(r.json().get("detail"))
with c2:
    st.write("Or use the course example")
    if st.button("Load Alexandra's Bikeshop"):
        pdf = next(config.BUSINESS_DIR.glob("*.pdf"))
        r = requests.post(f"{api}/extract-text", files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")})
        st.session_state.case = r.json()["text"]

case = st.text_area("Business case", st.session_state.case, height=220,
                    placeholder="Describe the company, its stakes, objectives and constraints...")

if st.button("Generate roadmap", type="primary", disabled=len(case) < 200):
    with st.spinner("Running the agents... (1-3 minutes on first run, instant when cached)"):
        r = requests.post(f"{api}/run", json={"business_text": case, "mode": mode}, timeout=1200)
    if r.ok:
        st.session_state.result = r.json()
    else:
        st.error(f"Error {r.status_code}: {r.json().get('detail')}")

res = st.session_state.get("result")
if not res:
    st.stop()

# ---------------- Results ----------------
u, ev = res["usage"], res["evaluation"]
m = st.columns(5)
m[0].metric("Quality score", f"{ev['score']}/100")
m[1].metric("LLM calls / cached", f"{u['calls']} / {u['cached_calls']}")
m[2].metric("Tokens", f"{u['input_tokens'] + u['output_tokens']:,}")
m[3].metric("Est. cost", f"${u['est_cost_usd']:.4f}")
m[4].metric("Time", f"{res['total_time_s']} s")

tabs = st.tabs(["Roadmap", "Planner", "Retrieved passages", "Canvas analysis", "Strategy", "Evaluation", "Model log"])
rm = res["roadmap"]

with tabs[0]:
    st.subheader(rm.get("vision", ""))
    st.markdown("**Objectives**")
    st.dataframe(pd.DataFrame(rm.get("objectives", [])), use_container_width=True, hide_index=True)
    inits = rm.get("initiatives", [])
    if inits:
        df = pd.DataFrame(inits)
        df["start"] = pd.to_numeric(df.get("start_month"), errors="coerce").fillna(1)
        df["end"] = df["start"] + pd.to_numeric(df.get("duration_months"), errors="coerce").fillna(1)
        df["label"] = df["id"] + " " + df["title"]
        st.markdown("**Timeline (months)**")
        st.altair_chart(
            alt.Chart(df).mark_bar(cornerRadius=3).encode(
                x=alt.X("start:Q", title="Month"), x2="end:Q",
                y=alt.Y("label:N", sort=None, title=None),
                color=alt.Color("priority:N", scale=alt.Scale(domain=["high", "medium", "low"])),
                tooltip=["title", "owner", "budget_estimate_eur", "phase"],
            ).properties(height=40 * len(df) + 40), use_container_width=True)
        st.markdown("**Initiatives**")
        for i in inits:
            with st.expander(f"{i.get('id')} - {i.get('title')}  |  {i.get('priority')} priority"
                             f"{'  |  quick win' if i.get('quick_win') else ''}"):
                st.write(i.get("description"))
                a, b = st.columns(2)
                a.write(f"**Owner:** {i.get('owner')}  \n**Phase:** {i.get('phase')}  \n"
                        f"**Effort:** {i.get('effort')}  \n**Budget:** {i.get('budget_estimate_eur')} EUR")
                b.write("**Framework links:**")
                b.json(i.get("framework_links", {}))
                st.write("**KPIs:** " + "; ".join(f"{k.get('name')} -> {k.get('target')}" for k in i.get("kpis", [])))
                st.caption("Sources: " + ", ".join(i.get("sources", [])))
    st.markdown("**Phases**")
    st.dataframe(pd.DataFrame(rm.get("phases", [])), use_container_width=True, hide_index=True)
    st.download_button("Download roadmap (JSON)", json.dumps(res, indent=2, ensure_ascii=False),
                       file_name=f"roadmap_{res['run_id']}.json")

with tabs[1]:
    st.json(res["planner"])
with tabs[2]:
    for fw, chunks in res["retrieved"].items():
        st.markdown(f"**{config.FRAMEWORK_LABELS[fw]}**")
        for c in chunks:
            with st.expander(f"[{c['id']}] p.{c['page']}  score {c['score']}"):
                st.caption(f"query: {c.get('query')}")
                st.write(c["text"])
with tabs[3]:
    fields = res["canvas"].get("fields", {})
    if fields:
        cdf = pd.DataFrame([{"field": k, "maturity": v.get("maturity", 0), "priority": v.get("priority")}
                            for k, v in fields.items()])
        st.altair_chart(alt.Chart(cdf).mark_bar().encode(
            x=alt.X("maturity:Q", scale=alt.Scale(domain=[0, 5])), y=alt.Y("field:N", sort=None),
            color="priority:N"), use_container_width=True)
    st.json(res["canvas"])
with tabs[4]:
    st.json(res["strategy"])
with tabs[5]:
    st.write(f"LLM score {ev.get('llm_score')} | automatic checks score {ev.get('auto_score')} | "
             f"stages: {' -> '.join(res['stages'])}")
    st.json(ev)
with tabs[6]:
    st.dataframe(pd.DataFrame(res["trace"]), use_container_width=True, hide_index=True)
