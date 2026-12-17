"""Streamlit clerk dashboard. Imports the pipeline directly, so the demo needs no network.

    uv run streamlit run src/kural/dashboard.py
"""
import json
from datetime import datetime

# torch must be imported BEFORE kural.pipeline (which loads FAISS and scikit-learn first otherwise).
# In the other order the OCR crashed the whole server with a segmentation fault on the build Mac
# (probably two OpenMP libraries clashing; importing torch first avoids it).
import torch  # noqa: F401
import streamlit as st

from kural.config import DATA_DIR, DEPARTMENTS, URGENCY
from kural.pipeline import Kural

st.set_page_config(page_title="Kural: petition triage", layout="wide")

WARDS = [f"W{i:02d}" for i in range(1, 21)]
BADGE_COLOUR = {"Critical": "#d32f2f", "High": "#f59e0b", "Normal": "#757575"}


@st.cache_resource(show_spinner="Loading the OCR models (first start only)...")
def get_ocr():
    """Load the OCR reader once. Returns the image_to_text function, or None if easyocr or its
    models are missing (text input still works then)."""
    try:
        from kural.ocr import get_reader, image_to_text
        get_reader()
        return image_to_text
    except Exception as err:  # missing package or missing model files
        print("OCR not available:", err)
        return None


@st.cache_resource(show_spinner="Loading the models (first start only)...")
def get_kural() -> Kural:
    return Kural()


def badge(level: str) -> str:
    return (f"<span style='background:{BADGE_COLOUR[level]};color:white;padding:2px 10px;"
            f"border-radius:10px;font-weight:bold'>{level}</span>")


def needs_human_box(reason: str, top2: list) -> None:
    """A clear box telling the clerk the machine is not sure, with the two most likely departments."""
    st.warning("**Needs a human**  \n" + reason + "  \nTop 2 departments: "
               + ", ".join(f"{d['department']} ({d['prob']:.2f})" for d in top2))


def show_result(r: dict) -> None:
    """The result card for one freshly triaged petition."""
    st.markdown(f"**Urgency:** {badge(r['urgency'])} &nbsp; {r['urgency_reason']}", unsafe_allow_html=True)
    st.markdown(f"**Department:** {r['department']} (confidence {r['dept_confidence']:.2f})")
    if r.get("dept_source") == "translated":
        st.caption("The fast model was unsure, so the petition was translated to English "
                   "and the department was decided on the translation.")
    if r["needs_human"]:
        needs_human_box(r["needs_human_reason"], r["dept_top2"])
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


ocr = get_ocr()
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

    st.divider()
    st.header("Reset")
    st.caption("Empties the queue for a fresh demo. The clerk log is kept as a .bak file, never deleted.")
    sure = st.checkbox("Yes, clear the demo queue")
    if st.button("Clear demo queue", disabled=not sure):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        if kural.overrides_file.exists():  # keep the log: rename, do not delete
            kural.overrides_file.rename(kural.overrides_file.with_name(f"{kural.overrides_file.name}.{stamp}.bak"))
        kural.queue_file.write_text("", encoding="utf-8")
        get_kural.clear()  # the open Kural object still holds the old queue in memory: reload it
        st.session_state.pop("last", None)
        st.rerun()

@st.cache_resource(show_spinner="Loading the handwriting reader (Gemma vision, first use only)...")
def get_handwriting_ocr():
    """Gemma 3 4B vision for handwritten English (D29), or None if mlx-vlm or the model is missing."""
    try:
        from kural.ocr import get_handwriting_reader, handwriting_to_text
        get_handwriting_reader()
        return handwriting_to_text
    except Exception as err:
        print("Handwriting reader not available:", err)
        return None


# ---- triage one petition
st.subheader("New petition")
text_col, photo_col = st.columns([3, 2])
with photo_col:
    # Photo / scan input (D19): printed Tamil or English text only. The OCR result goes into the
    # text box on the left, so the clerk can read and fix it BEFORE pressing Triage.
    kind = st.radio("What is in the photo?", ["Printed (Tamil or English)", "Handwritten English"],
                    horizontal=True)
    photo = st.file_uploader("Photo or scan of a petition (png or jpg)", type=["png", "jpg", "jpeg"],
                             disabled=ocr is None)
    if ocr is None:
        st.caption("OCR is not installed on this machine; type the petition instead.")
    elif photo is not None and st.session_state.get("ocr_file") != (photo.file_id, kind):
        if kind == "Handwritten English":
            reader = get_handwriting_ocr()
            if reader is None:
                st.warning("The handwriting reader is not available here; using the printed-text reader.")
        else:
            reader = None
        with st.spinner("Reading the image..."):
            if reader is not None:
                ocr_text, ocr_secs = reader(photo.getvalue())
                ocr_info = (None, ocr_secs, "Gemma 3 4B vision (handwritten English)")
            else:
                ocr_text, ocr_conf, ocr_secs = ocr(photo.getvalue())
                ocr_info = (ocr_conf, ocr_secs, "EasyOCR (printed Tamil + English)")
        st.session_state["petition_text"] = ocr_text  # fills the text box below (before it is drawn)
        st.session_state["ocr_file"] = (photo.file_id, kind)
        st.session_state["ocr_info"] = ocr_info
    if photo is not None and "ocr_info" in st.session_state:
        conf, secs, how = st.session_state["ocr_info"]
        conf_txt = f"confidence {conf:.0%}, " if conf is not None else ""
        st.caption(f"Read by {how}: {conf_txt}{secs:.1f} s. Reading can make mistakes: check and fix the "
                   "text on the left before pressing Triage. Tamil handwriting is not reliable.")
with text_col:
    text = st.text_area("Petition text (English, Tamil, Hindi, or Tamil mixed with English)", height=160,
                        key="petition_text")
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
        st.caption(f"{q['urgency_reason']} | status: {q['status']}")
        if q["needs_human"]:
            needs_human_box(q["needs_human_reason"], q["dept_top2"])
        # Department and Urgency get a wide row of their own so their labels are not cut off.
        c1, c2, c3 = st.columns([3, 2, 2])
        dept = c1.selectbox("Department", DEPARTMENTS, index=DEPARTMENTS.index(q["final_department"]),
                            key=f"dept-{q['id']}")
        urg = c2.selectbox("Urgency", URGENCY, index=URGENCY.index(q["final_urgency"]), key=f"urg-{q['id']}")
        clerk = c3.text_input("Clerk name", key=f"clerk-{q['id']}")
        c4, c5, c6 = st.columns([6, 1, 1])
        note = c4.text_input("Note", key=f"note-{q['id']}")
        confirm = c5.button("Confirm", key=f"ok-{q['id']}")
        override = c6.button("Override", key=f"ov-{q['id']}")
        if confirm or override:
            if not clerk.strip():
                st.error("Enter your clerk name first.")
            else:
                # Confirm keeps the shown labels; Override uses the dropdown choices.
                if confirm:
                    dept, urg = q["final_department"], q["final_urgency"]
                kural.override(q["id"], clerk, department=dept, urgency=urg, note=note)
                st.rerun()
