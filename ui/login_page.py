"""
Login Page — Authentication UI with login and registration forms.
"""

import streamlit as st

from core.workspace.auth_manager import AuthManager


def render_login_page():
    """Render the login/register page."""
    auth = AuthManager()

    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] { display: none !important; }
        </style>
        <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;
                    padding:28px 16px 12px 16px;">
            <div style="text-align:center;margin-bottom:20px;">
                <span style="font-size:56px;">🧠</span>
                <h1 style="font-size:28px;font-weight:800;
                           background:linear-gradient(135deg,#667eea,#a78bfa,#ec4899);
                           -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                           margin:10px 0 4px 0;">RAG Knowledge Assistant</h1>
                <p style="color:#94a3b8;font-size:13px;">Sign in or create an account to access your notebooks</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col2, _ = st.columns([1, 1.5, 1])

    with col2:
        tab_login, tab_register = st.tabs(["🔐 Login", "📝 Register"])

        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                login_user = st.text_input(
                    "Username",
                    key="login_username",
                    placeholder="Enter your username",
                )
                login_pass = st.text_input(
                    "Password",
                    type="password",
                    key="login_password",
                    placeholder="Enter your password",
                )
                remember_me = st.checkbox(
                    "Keep me signed in on this browser",
                    value=True,
                    key="login_remember_me",
                )
                submitted = st.form_submit_button(
                    "🔐 Sign In",
                    use_container_width=True,
                    type="primary",
                )

            if submitted:
                if login_user and login_pass:
                    success, msg, user_data = auth.login(login_user, login_pass)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.user_data = user_data
                        if remember_me:
                            auth.save_session(user_data)
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Please enter both username and password.")

        with tab_register:
            with st.form("register_form", clear_on_submit=False):
                reg_user = st.text_input(
                    "Username",
                    key="reg_username",
                    placeholder="Choose a username (min 3 chars)",
                )
                reg_name = st.text_input(
                    "Display Name",
                    key="reg_display_name",
                    placeholder="Your display name",
                )
                reg_pass = st.text_input(
                    "Password",
                    type="password",
                    key="reg_password",
                    placeholder="Choose a password (min 4 chars)",
                )
                reg_pass2 = st.text_input(
                    "Confirm Password",
                    type="password",
                    key="reg_password2",
                    placeholder="Confirm your password",
                )
                reg_submitted = st.form_submit_button(
                    "📝 Create Account",
                    use_container_width=True,
                    type="primary",
                )

            if reg_submitted:
                if not all([reg_user, reg_pass, reg_pass2]):
                    st.warning("Please fill in all required fields.")
                elif reg_pass != reg_pass2:
                    st.error("Passwords do not match.")
                else:
                    success, msg, _user_id = auth.register(reg_user, reg_name, reg_pass)
                    if success:
                        st.success(f"{msg} You can now sign in on the Login tab.")
                    else:
                        st.error(msg)
