"""AgentForge web app (Streamlit). Start it with: python -m agentforge web

Run locally, or deploy as a Streamlit app. Visitors bring their own API keys for live research.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Prefer the copy of agentforge in this checkout over any installed copy. A hosted deployment can
# otherwise import an older installed package and fail on names that exist only in this checkout.
_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
# A hosted server can keep an older agentforge already imported across redeploys; drop it so the
# checkout's modules load instead.
for _name in [m for m in list(sys.modules) if m == "agentforge" or m.startswith("agentforge.")]:
    del sys.modules[_name]

import streamlit as st  # noqa: E402

from agentforge.services.runner import DEMO_QUESTION  # noqa: E402
from agentforge.web.logic import (  # noqa: E402
    ALLOWED_MODELS,
    DEFAULT_DEPTH,
    DEFAULT_MODEL,
    WebRequest,
    run_web_request,
)

DEPTH_OPTIONS = ["quick", "standard", "deep"]

EXAMPLE_QUESTION = (
    "What are the commercial opportunities, technical architecture, competitive landscape, "
    "market risks and regulatory implications of an AI-native cybersecurity startup in Europe?"
)

st.set_page_config(page_title="Shodh-Research", page_icon="🔎", layout="wide")

st.title("Shodh-Research: AI research assistant")
st.write(
    "Type a question. Shodh-Research splits it into parts, sends specialist AI agents to search the "
    "web, checks each claim against the sources it found, and writes a report with a list of "
    "references. Claims without a source are marked, and gaps in the evidence are listed."
)

with st.sidebar:
    st.header("How to use it")
    st.markdown(
        "1. **Try the demo** first. It needs no keys, but it uses made-up example data.\n"
        "2. For **real research**, get two free keys:\n"
        "   - Gemini key: [Google AI Studio](https://aistudio.google.com/apikey)\n"
        "   - Serper key (web search): [serper.dev](https://serper.dev)\n"
        "3. Paste your keys, type your question, and press **Run live research**.\n"
        "4. A run takes several minutes. Keep the page open until it finishes."
    )
    st.header("About your keys")
    st.markdown(
        "- Your keys are used only for the run you start.\n"
        "- They are kept in memory, not saved to disk, and not written to logs.\n"
        "- This server handles them while the run is active. Only paste keys you are happy to use "
        "here, and revoke them afterwards if you are unsure.\n"
        "- Reports are not a substitute for reading the sources. Check any claim that matters."
    )

mode_label = st.radio(
    "What do you want to do?",
    ["Try the demo (no keys needed)", "Run live research (your own keys)"],
    horizontal=True,
)
mode = "demo" if mode_label.startswith("Try") else "live"

if mode == "demo":
    st.info(
        "DEMO MODE: the agents use made-up example data under example.com. The report is not real "
        "research. Use it to see how the report looks."
    )
    question = st.text_area("Research question", value=DEMO_QUESTION, height=100)
    depth = st.radio(
        "Depth",
        DEPTH_OPTIONS,
        index=DEPTH_OPTIONS.index(DEFAULT_DEPTH),
        horizontal=True,
        help="quick: 1 research round (fastest). standard: 2 rounds. deep: 3 rounds (slowest).",
    )
    gemini_key = serper_key = ""
    model = DEFAULT_MODEL
else:
    question = st.text_area("Research question", value=EXAMPLE_QUESTION, height=100)
    col1, col2 = st.columns(2)
    with col1:
        gemini_key = st.text_input("Gemini API key", type="password", help="Starts with AIza...")
        model = st.selectbox(
            "Model",
            list(ALLOWED_MODELS),
            index=list(ALLOWED_MODELS).index(DEFAULT_MODEL),
            help="gemini-3.1-flash-lite is the one used for the verified run.",
        )
    with col2:
        serper_key = st.text_input("Serper API key", type="password")
        depth = st.radio(
            "Depth",
            DEPTH_OPTIONS,
            index=DEPTH_OPTIONS.index(DEFAULT_DEPTH),
            horizontal=True,
            help="quick: 1 research round (fastest). standard: 2 rounds. deep: 3 rounds (slowest).",
        )

run_clicked = st.button("Run demo" if mode == "demo" else "Run live research", type="primary")

if run_clicked:
    request = WebRequest(
        mode=mode,
        question=question,
        depth=depth,
        model=model,
        gemini_key=gemini_key,
        serper_key=serper_key,
    )
    with st.status("Running research. This can take several minutes...", expanded=True) as status:
        result = run_web_request(request)
        # Keys are referenced only by the request object above; drop the local names now.
        gemini_key = serper_key = ""
        request = None
        if result.status == "completed":
            status.update(label="Finished", state="complete", expanded=False)
        else:
            status.update(label="Stopped", state="error", expanded=True)

    if result.status == "completed" and result.report_markdown:
        if result.mode == "demo":
            st.warning("DEMO MODE: this report uses made-up example data, not real research.")
        st.success(
            f"Report ready. Research rounds: {result.research_rounds}. "
            f"Revision rounds: {result.revision_rounds}."
        )
        st.markdown(result.report_markdown)
        st.download_button(
            "Download report (Markdown)",
            data=result.report_markdown.encode("utf-8"),
            file_name="agentforge-report.md",
            mime="text/markdown",
        )
    elif result.status == "invalid" or result.status == "busy" or result.status == "error":
        st.error(result.error or "Something went wrong.")
    else:
        st.error(
            "No report was produced, because a quality check did not pass. The reason is below. "
            "Try a broader question or a deeper setting."
        )
        if result.halt_reason:
            st.code(result.halt_reason)

    if result.events:
        with st.expander("What the agents did (step log)"):
            for event in result.events:
                step = event.get("step", "")
                message = event.get("message", "")
                st.text(f"[{step}] {message}")
