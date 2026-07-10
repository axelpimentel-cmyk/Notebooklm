"""NotebookLM-style source-grounded Q&A app, powered by the Claude API."""
import os

import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
MAX_CHARS_PER_SOURCE = 60_000  # keep each source within a reasonable context budget

st.set_page_config(page_title="NotebookLM Lite", page_icon="📓", layout="wide")


def extract_text(uploaded_file) -> str:
    name = uploaded_file.name.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(uploaded_file)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return uploaded_file.read().decode("utf-8", errors="ignore")


def get_client() -> Anthropic:
    api_key = st.session_state.get("api_key") or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("No Anthropic API key set.")
    return Anthropic(api_key=api_key)


def build_sources_block() -> str:
    parts = []
    for i, source in enumerate(st.session_state.sources, start=1):
        text = source["content"][:MAX_CHARS_PER_SOURCE]
        parts.append(f'<source id="{i}" name="{source["name"]}">\n{text}\n</source>')
    return "\n\n".join(parts)


def system_prompt() -> str:
    return (
        "You are a research assistant that answers questions strictly using the "
        "provided sources. Every claim in your answer must be grounded in the "
        "sources below and cited inline like [Source N] using the source's id. "
        "If the sources don't contain the answer, say so plainly instead of "
        "guessing.\n\n" + build_sources_block()
    )


if "sources" not in st.session_state:
    st.session_state.sources = []
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("📓 Sources")

    default_key = os.environ.get("ANTHROPIC_API_KEY", "")
    st.session_state.api_key = st.text_input(
        "Anthropic API key", value=default_key, type="password",
        help="Or set ANTHROPIC_API_KEY in the environment / .env file.",
    )

    uploaded_files = st.file_uploader(
        "Add sources (.txt, .md, .pdf)",
        type=["txt", "md", "pdf"],
        accept_multiple_files=True,
    )
    if uploaded_files:
        existing_names = {s["name"] for s in st.session_state.sources}
        for f in uploaded_files:
            if f.name not in existing_names:
                st.session_state.sources.append({"name": f.name, "content": extract_text(f)})

    if st.session_state.sources:
        st.caption(f"{len(st.session_state.sources)} source(s) loaded")
        for i, source in enumerate(st.session_state.sources):
            cols = st.columns([4, 1])
            cols[0].write(f"**{i + 1}.** {source['name']}")
            if cols[1].button("✕", key=f"remove_{i}"):
                st.session_state.sources.pop(i)
                st.rerun()
        if st.button("Clear all sources"):
            st.session_state.sources = []
            st.session_state.messages = []
            st.rerun()
    else:
        st.info("Upload one or more documents to get started.")

st.title("NotebookLM Lite")
st.caption("Ask questions and generate summaries grounded in your own documents.")

chat_tab, summary_tab = st.tabs(["💬 Chat", "📝 Summary"])

with chat_tab:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("Ask a question about your sources...")
    if question:
        if not st.session_state.sources:
            st.warning("Add at least one source before asking questions.")
        else:
            st.session_state.messages.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.markdown(question)

            try:
                client = get_client()
                with st.chat_message("assistant"):
                    with st.spinner("Thinking..."):
                        response = client.messages.create(
                            model=MODEL,
                            max_tokens=1024,
                            system=system_prompt(),
                            messages=[
                                {"role": m["role"], "content": m["content"]}
                                for m in st.session_state.messages
                            ],
                        )
                        answer = response.content[0].text
                        st.markdown(answer)
                st.session_state.messages.append({"role": "assistant", "content": answer})
            except Exception as exc:
                st.error(f"Request failed: {exc}")

with summary_tab:
    st.write("Generate a grounded overview of everything currently loaded as a source.")
    if st.button("Generate summary", disabled=not st.session_state.sources):
        try:
            client = get_client()
            with st.spinner("Summarizing..."):
                response = client.messages.create(
                    model=MODEL,
                    max_tokens=1024,
                    system=system_prompt(),
                    messages=[
                        {
                            "role": "user",
                            "content": (
                                "Write a concise overview of the sources, then list the "
                                "key topics as bullet points. Cite the relevant [Source N] "
                                "for each point."
                            ),
                        }
                    ],
                )
                st.markdown(response.content[0].text)
        except Exception as exc:
            st.error(f"Request failed: {exc}")
    elif not st.session_state.sources:
        st.info("Add sources in the sidebar first.")
