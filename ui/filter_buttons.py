"""
Filter Buttons — Inline pill-style content type filter.
"""

import streamlit as st


def render_filter_buttons():
    """
    Render content type filter buttons.
    Returns active filter value: None, 'text', 'image', or 'table'.
    """
    if "content_filter" not in st.session_state:
        st.session_state.content_filter = None

    current = st.session_state.get("content_filter")
    col1, col2, col3, col4 = st.columns(4)

    options = [
        (col1, "🔍 All", None, "filter_all"),
        (col2, "📄 Text", "text", "filter_text"),
        (col3, "🖼️ Images", "image", "filter_image"),
        (col4, "📊 Tables", "table", "filter_table"),
    ]

    for col, label, value, key in options:
        with col:
            if st.button(
                label,
                use_container_width=True,
                type="primary" if current == value else "secondary",
                key=key,
            ):
                if st.session_state.content_filter != value:
                    st.session_state.content_filter = value
                    st.rerun()

    return st.session_state.get("content_filter")
