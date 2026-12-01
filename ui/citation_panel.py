"""
Citation Panel — Displays sources and citations for the active or latest assistant response.
"""

import os

import streamlit as st


def render_citation_panel():
    """Render the right-side Sources & Citations panel cleanly inside a bordered container."""
    messages = st.session_state.get("messages", [])
    selected_idx = st.session_state.get("selected_message_idx")

    sources = []
    if (
        isinstance(selected_idx, int)
        and 0 <= selected_idx < len(messages)
        and messages[selected_idx].get("role") == "assistant"
        and messages[selected_idx].get("sources")
    ):
        sources = messages[selected_idx]["sources"]
    else:
        for msg in reversed(messages):
            if msg.get("role") == "assistant" and msg.get("sources"):
                sources = msg["sources"]
                break

    with st.container(border=True):
        st.markdown('<div class="section-header">📎 SOURCES & CITATIONS</div>', unsafe_allow_html=True)

        if not sources:
            st.markdown(
                """
                <div style="text-align:center;padding:24px 12px;color:#94a3b8;font-size:13px;">
                    <div style="font-size:32px;margin-bottom:8px;">📭</div>
                    Ask a question to inspect retrieved source chunks and citations here.
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        for idx, source in enumerate(sources, start=1):
            ctype = source.get("content_type", "text")
            type_icon = {"text": "📄", "image": "🖼️", "table": "📊"}.get(ctype, "📄")
            file_name = source.get("source", "Unknown")
            page = source.get("page", "?")

            with st.expander(
                f"{type_icon} Source {idx} — {file_name} (p.{page})",
                expanded=(idx == 1),
            ):
                st.caption(f"Type: **{ctype.title()}** · File: `{file_name}` · Page: **{page}**")
                img_path = source.get("image_path")
                if ctype == "image" and img_path and os.path.exists(img_path):
                    try:
                        st.image(img_path, use_container_width=True)
                    except Exception:
                        pass
                st.markdown(f"> {source.get('preview', '')}")
