# app.py
import json, os
import streamlit as st
from main import run_pipeline
from render import render_markdown

st.set_page_config(page_title="Content Pack Agent", page_icon="📝", layout="wide")
st.title("Weekly Content Pack Agent")
st.caption("planner → researcher → writer → reviewer. Demo content, not real brand marketing.")

brand = json.load(open("brand.json"))
LOG = "logs/tool_calls.jsonl"

def log_count():
    return sum(1 for _ in open(LOG)) if os.path.exists(LOG) else 0

with st.sidebar:
    st.header("Brand")
    st.write(f"**{brand['name']}**")
    st.write(f"Theme: {brand['week_theme']}")
    fresh = st.checkbox("Fresh run (no cache, costs a few cents)", value=False)
    can_reuse = os.path.exists("output/research.json")
    reuse = st.checkbox("Reuse saved research (cheaper)", value=False, disabled=not can_reuse)

if st.button("Generate content pack", type="primary"):
    os.environ["USE_CACHE"] = "0" if fresh else "1"
    start = log_count()
    with st.status("Running pipeline...", expanded=True) as status:
        def progress(stage, data=None):
            st.write(f"✓ {stage} done")
        result = run_pipeline(brand, reuse_research=reuse, progress=progress)
        status.update(label="Pipeline finished", state="complete")
    st.session_state["result"] = result
    with open(LOG) as f:
        st.session_state["calls"] = [json.loads(l) for l in f.readlines()[start:]]

if "result" in st.session_state:
    r = st.session_state["result"]
    s = r["summary"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Verified facts", s["facts_verified"])
    c2.metric("Rejected facts", s["facts_rejected"])
    c3.metric("Reviewer catches (1st draft)", s["issues_initial"])
    c4.metric("Remaining after revision", s["issues_final"])
    st.info(f"Final verdict: **{s['final_verdict']}** | run time {s['seconds']}s")

    tab_pack, tab_review, tab_sources, tab_log = st.tabs(
        ["Content pack", "Reviewer catches", "Sources", "Tool-call log"])

    with tab_pack:
        clean = render_markdown(r["final"], r["research"], clean=True)
        cited = st.toggle("Show [S#] citations", value=False)
        st.markdown(render_markdown(r["final"], r["research"], clean=not cited))
        st.download_button("Download content pack (.md)", clean, file_name="content_pack.md")

    with tab_review:
        st.subheader("First draft")
        st.dataframe(r["review_initial"]["issues"], width="stretch")
        st.subheader("After revision")
        if r["review_final"]["issues"]:
            st.dataframe(r["review_final"]["issues"], width="stretch")
        else:
            st.success("No remaining issues")

    with tab_sources:
        rows = [{"id": k, "type": v["type"], "title": v["title"], "url": v["url"]}
                for k, v in r["research"]["sources"].items()]
        st.dataframe(rows, width="stretch")
        with st.expander("Rejected facts"):
            st.json(r["research"]["rejected"])

    with tab_log:
        calls = st.session_state["calls"]
        st.write(f"{len(calls)} tool calls logged in this run")
        st.dataframe([{"tool": c["tool"], "status": c["status"], "seconds": c["duration_s"],
                       "input": json.dumps(c["input"], default=str)[:120]} for c in calls],
                     width="stretch")
else:
    st.write("Click **Generate content pack** to run the agent.")