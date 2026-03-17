"""
app.py
------
Streamlit UI for Contract Ghostwriter.
100% local — no API key, no internet required.

Run: streamlit run app.py
"""

import sys
import tempfile
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Contract Ghostwriter",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stButton > button {
    background-color: #1a1a2e; color: white;
    border-radius: 8px; padding: 0.5rem 2rem;
    font-size: 1rem; font-weight: 600;
    border: none; width: 100%;
}
.stButton > button:hover { background-color: #16213e; border: 1px solid #e94560; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚖️ Contract Ghostwriter")
    st.markdown("**100% Local AI — No API Key Needed**")
    st.markdown("---")

    model = st.selectbox(
        "Ollama Model",
        ["mistral", "llama3", "llama3.2", "phi3", "gemma2"],
        index=0,
        help="Must be pulled in Ollama first. mistral is recommended.",
    )

    rewrites = st.slider("Clauses to Rewrite", 1, 5, 3)

    st.markdown("---")
    st.markdown("**Setup reminder:**")
    st.code("ollama pull mistral", language="bash")
    st.markdown("⚠️ *Analysis only — not legal advice.*")

# ── Main ──────────────────────────────────────────────────────────────────────
st.title("⚖️ Contract Risk Analyser")
st.markdown(
    "Upload a contract (PDF or TXT) and get a full risk report powered by a "
    "**local AI model running on your computer**. No data leaves your machine."
)

uploaded = st.file_uploader("Upload Contract", type=["pdf", "txt"])

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    go = st.button("⚖️ Analyse Contract", disabled=uploaded is None)

if go and uploaded:
    suffix = ".pdf" if uploaded.name.endswith(".pdf") else ".txt"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.getbuffer())
        tmp_path = tmp.name

    sys.path.insert(0, str(Path(__file__).parent))

    with st.spinner(f"Analysing with {model}… this can take 2–5 minutes on first run."):
        bar = st.progress(10, text="Loading contract...")
        try:
            from contract_analyzer import analyze_contract
            bar.progress(30, text="Detecting clauses...")
            report, results, rewrites_data = analyze_contract(
                file_path=tmp_path,
                model_name=model,
                rewrite_top_n=rewrites,
            )
            bar.progress(100, text="Done!")
        except Exception as e:
            st.error(f"Error: {e}")
            st.info("Make sure Ollama is running: open a terminal and run `ollama serve`")
            st.stop()
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    st.success(f"✅ Analysis complete — {len(results)} clauses reviewed.")

    high = sum(1 for r in results if r.risk_level == "High")
    mod  = sum(1 for r in results if r.risk_level == "Moderate")
    low  = sum(1 for r in results if r.risk_level == "Low")
    avg  = sum(r.risk_score for r in results) / len(results) if results else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Clauses", len(results))
    c2.metric("🔴 High Risk", high)
    c3.metric("🟡 Moderate", mod)
    c4.metric("🟢 Low Risk", low)
    st.markdown(f"**Average Risk Score:** `{avg:.1f} / 10`")

    st.markdown("---")
    tab1, tab2, tab3 = st.tabs(["📊 Risk Table", "✍️ Rewrites", "📄 Full Report"])

    with tab1:
        st.subheader("Clause Risk Analysis")
        if results:
            import pandas as pd
            df = pd.DataFrame([{
                "Clause Type": r.clause_type,
                "Risk Score":  f"{r.risk_score}/10",
                "Risk Level":  r.risk_level,
                "Top Issue":   r.issues[0] if r.issues else "—",
                "Preview":     r.original_text[:130] + ("…" if len(r.original_text) > 130 else ""),
            } for r in results])

            def colour(val):
                if val == "High":     return "color:#e94560;font-weight:bold"
                if val == "Moderate": return "color:#f5a623;font-weight:bold"
                return "color:#27ae60;font-weight:bold"

            st.dataframe(df.style.applymap(colour, subset=["Risk Level"]), use_container_width=True)

    with tab2:
        st.subheader("Top-Risk Clause Rewrites")
        if rewrites_data:
            for rw in rewrites_data:
                with st.expander(f"🔴 {rw['clause_type']} — {rw['risk_score']}/10", expanded=True):
                    ca, cb = st.columns(2)
                    with ca:
                        st.markdown("**Original**")
                        st.text_area("", value=rw["original_text"], height=180,
                                     key=f"o_{rw['clause_type']}", disabled=True)
                    with cb:
                        st.markdown("**Suggested Revision**")
                        st.text_area("", value=rw["rewritten_clause"], height=180,
                                     key=f"r_{rw['clause_type']}")
                    if rw.get("changes_explanation"):
                        st.info(f"**What changed:** {rw['changes_explanation']}")
                    if rw.get("issues"):
                        st.warning("**Issues:** " + "; ".join(rw["issues"]))
        else:
            st.info("No high-risk clauses found.")

    with tab3:
        st.subheader("Full Report")
        st.markdown(report)
        st.download_button(
            "⬇️ Download Report (.md)",
            data=report,
            file_name=f"analysis_{uploaded.name}.md",
            mime="text/markdown",
        )
