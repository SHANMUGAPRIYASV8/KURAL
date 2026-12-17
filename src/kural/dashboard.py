"""Streamlit clerk dashboard. Imports the pipeline directly, so the demo needs no network.

    uv run streamlit run src/kural/dashboard.py
"""
import json

import streamlit as st

from kural.config import DATA_DIR, DEPARTMENTS, URGENCY
from kural.pipeline import Kural

st.set_page_config(page_title="Kural: petition triage", layout="wide")

WARDS = [f"W{i:02d}" for i in range(1, 21)]
BADGE_COLOUR = {"Critical": "#d32f2f", "High": "#f59e0b", "Normal": "#757575"}


@st.cache_resource(show_spinner="Loading the models (first start only)...")
def get_kural() -> Kural:
    return Kural()


def badge(level: str) -> str:
    return (f"<span style='background:{BADGE_COLOUR[level]};color:white;padding:2px 10px;"
            f"border-radius:10px;font-weight:bold'>{level}</span>")


def show_result(r: dict) -> None:
    """The result card for one freshly triaged petition."""
    st.markdown(f"**Urgency:** {badge(r['urgency'])} &nbsp; {r['urgency_reason']}", unsafe_allow_html=True)
    st.markdown(f"**Department:** {r['department']} (confidence {r['dept_confidence']:.2f})")
    if r["needs_human"]:
        st.warning(f"Needs a human: {r['needs_human_reason']}")
        st.write("Top 2 departments: " + ", ".join(f"{d['department']} ({d['prob']:.2f})" for d in r["dept_top2"]))
    st.markdown(f"**Summary:** {r['summary']}  \n<small>summary method: `{r['summary_method']}`</small>",
                unsafe_allow_html=True)
    if r["duplicates"]:
        st.markdown("**Possible duplicates:**")
        for d in r["duplicates"]:
            st.write(f"- {d['id']} ({d['language']}), similarity {d['similarity']:.2f}: {d['text_snippet']}")
    else:
        st.write("No duplicates found.")
    st.caption(f"Language: {r['language']} | summary by {r['summary_method']} | {r['latency_ms']:.0f} ms")
    st.text_area("Stored (masked) text", r["masked_text"], disabled=True, key=f"masked-{r['id']}")


kural = get_kural()
st.title("Kural: petition triage")

# ---- sidebar: sample petitions so the demo queue is never empty
with st.sidebar:
    st.header("Demo")
    if st.button("Load 10 sample petitions"):
        rows = [json.loads(line) for line in open(DATA_DIR / "generated" / "petitions.jsonl", encoding="utf-8")]
        picked, per_language = [], {}
        for row in rows:  # up to 3 per language, in file order, until we have 10 (mixed languages)
            if per_language.get(row["language"], 0) < 3 and len(picked) < 10:
                per_language[row["language"]] = per_language.get(row["language"], 0) + 1
                picked.append(row)
        for row in picked:
            kural.process(row["text"], ward=row["ward"])
        st.success(f"Added {len(picked)} petitions to the queue.")

# ---- triage one petition
st.subheader("New petition")
text = st.text_area("Petition text (English, Tamil, Hindi or Tanglish)", height=120)
ward = st.selectbox("Ward", WARDS)
if st.button("Triage", type="primary") and text.strip():
    st.session_state["last"] = kural.process(text, ward=ward)
if "last" in st.session_state:
    show_result(st.session_state["last"])

# ---- the clerk queue
st.subheader("Queue (most urgent first)")
queue = kural.queue()
if not queue:
    st.info("The queue is empty. Triage a petition or load the sample petitions.")
for q in queue:
    with st.container(border=True):
        top, mid = st.columns([3, 5])
        top.markdown(f"{badge(q['final_urgency'])} &nbsp; **{q['final_department']}** &nbsp; `{q['id']}` &nbsp; "
                     f"{q.get('ward') or ''}", unsafe_allow_html=True)
        mid.write(q["summary"])
        mid.caption(f"summary method: {q.get('summary_method', 'n/a')}")
        st.caption(f"{q['urgency_reason']} | status: {q['status']}"
                   + (f" | NEEDS HUMAN: {q['needs_human_reason']}" if q["needs_human"] else ""))
        c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 3, 2])
        dept = c1.selectbox("Department", DEPARTMENTS, index=DEPARTMENTS.index(q["final_department"]),
                            key=f"dept-{q['id']}")
        urg = c2.selectbox("Urgency", URGENCY, index=URGENCY.index(q["final_urgency"]), key=f"urg-{q['id']}")
        clerk = c3.text_input("Clerk name", key=f"clerk-{q['id']}")
        note = c4.text_input("Note", key=f"note-{q['id']}")
        confirm = c5.button("Confirm", key=f"ok-{q['id']}")
        override = c5.button("Override", key=f"ov-{q['id']}")
        if confirm or override:
            if not clerk.strip():
                st.error("Enter your clerk name first.")
            else:
                # Confirm keeps the shown labels; Override uses the dropdown choices.
                if confirm:
                    dept, urg = q["final_department"], q["final_urgency"]
                kural.override(q["id"], clerk, department=dept, urgency=urg, note=note)
                st.rerun()
