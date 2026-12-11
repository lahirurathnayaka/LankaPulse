"""AI analyst and report export.

The written brief always works. With a GEMINI_API_KEY in .env you can also ask
free-form questions answered from the live data.
"""
from __future__ import annotations

import html
import os
import re
from datetime import date

import streamlit as st
from dotenv import load_dotenv

from lankapulse.services import brief
from lankapulse.settings import ENV_FILE
from lankapulse.ui import components as ui

load_dotenv(ENV_FILE)

SYSTEM_PROMPT = (
    "You are an economist specialising in Sri Lanka, helping a business-economics undergraduate. Use the DATA "
    "block as your main evidence, cite the year of each figure, explain concepts simply, and say clearly when the "
    "data does not cover something. Keep answers under 250 words."
)


def _ask_gemini(question: str, context: str) -> str:
    from google import genai  # optional dependency: pip install google-genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=f"{SYSTEM_PROMPT}\n\nDATA (latest Sri Lanka indicators):\n{context}\n\nQUESTION: {question}",
    )
    return response.text or "The model returned an empty answer. Try rephrasing the question."


def _markdown_to_html(md: str) -> str:
    out = []
    for line in md.splitlines():
        line = html.escape(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        line = re.sub(r"_(.+?)_", r"<i>\1</i>", line)
        if line.startswith("#"):
            out.append(f"<h2>{line.lstrip('#').strip()}</h2>")
        elif line.strip():
            out.append(f"<p>{line}</p>")
    return ("<html><head><meta charset='utf-8'><title>Sri Lanka economic brief</title><style>"
            "body{font-family:'IBM Plex Sans',Segoe UI,Arial,sans-serif;max-width:720px;margin:48px auto;"
            "line-height:1.6;color:#1B2433}h2{color:#15243B}</style></head><body>" + "\n".join(out) + "</body></html>")


def render() -> None:
    ui.page_header("AI analyst and report", "A written analysis of the latest data, ready to download for your report.")
    with st.spinner("Collecting the latest figures"):
        snap = brief.snapshot()
    text = brief.build_brief(snap)
    with st.container(border=True):
        st.markdown(text)
    c1, c2, _ = st.columns([1, 1, 2])
    c1.download_button("Download as Markdown", text.encode("utf-8"), file_name=f"sri_lanka_brief_{date.today()}.md",
                       mime="text/markdown", icon=":material/description:")
    c2.download_button("Download as HTML (print to PDF)", _markdown_to_html(text).encode("utf-8"),
                       file_name=f"sri_lanka_brief_{date.today()}.html", mime="text/html", icon=":material/print:")

    ui.section("Ask a question")
    if not os.environ.get("GEMINI_API_KEY"):
        st.info("To turn on AI answers, create a file named **.env** in the project folder containing\n\n"
                "`GEMINI_API_KEY=your-key-here`\n\nGet a free key at aistudio.google.com and restart the app. "
                "Never upload the .env file to GitHub.")
        return

    st.session_state.setdefault("chat", [])
    for role, message in st.session_state.chat:
        st.chat_message(role).markdown(message)
    question = st.chat_input("For example: Why is the Central Bank raising rates?")
    if question:
        st.session_state.chat.append(("user", question))
        st.chat_message("user").markdown(question)
        with st.chat_message("assistant"), st.spinner("Thinking"):
            try:
                answer = _ask_gemini(question, brief.snapshot_as_text(snap))
            except Exception as exc:
                answer = f"The AI request failed: {exc}. Check the key in .env and your internet connection."
            st.markdown(answer)
        st.session_state.chat.append(("assistant", answer))
