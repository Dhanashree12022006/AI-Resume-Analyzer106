import io
import json
import re
import uuid
from urllib.parse import quote_plus
import streamlit as st
from google import genai
from google.genai import types
from pypdf import PdfReader
from supabase import create_client
from supabase.client import ClientOptions


# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide"
)


# =====================================================
# SUPABASE CONNECTION
# =====================================================

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"],
    options=ClientOptions(
        flow_type="pkce"
    )
)


# =====================================================
# SESSION STATE
# =====================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user" not in st.session_state:
    st.session_state.user = None

if "show_forgot" not in st.session_state:
    st.session_state.show_forgot = False

if "show_reset_email" not in st.session_state:
    st.session_state.show_reset_email = False

if "reset_mode" not in st.session_state:
    st.session_state.reset_mode = False

if "reset_requested" not in st.session_state:
    st.session_state.reset_requested = False

if "remember_me" not in st.session_state:
    st.session_state.remember_me = False

if "password_updated" not in st.session_state:
    st.session_state.password_updated = False

if "reset_access_token" not in st.session_state:
    st.session_state.reset_access_token = None

if "reset_refresh_token" not in st.session_state:
    st.session_state.reset_refresh_token = None


# =====================================================
# COMMON CSS
# =====================================================

st.markdown(
    """
    <style>

    .stApp {
        background-color: #f8f6f2 !important;
    }

    .block-container {
        padding-top: 2rem;
        max-width: 1100px;
    }

    .main-title {
        text-align: center;
        color: #681C2A !important;
        font-size: 38px;
        font-weight: 800;
        margin-top: 25px;
    }

    .subtitle {
        text-align: center;
        color: #555555 !important;
        font-size: 16px;
        margin-bottom: 30px;
    }

    div[data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #ffffff !important;
        border-radius: 12px;
        padding: 6px;
        border: 1px solid #eadde1;
    }

    button[data-baseweb="tab"] {
        background-color: #ffffff !important;
        color: #681C2A !important;
        border-radius: 9px !important;
        font-weight: 700 !important;
        font-size: 16px !important;
        border: none !important;
    }

    button[data-baseweb="tab"] p {
        color: #681C2A !important;
        font-weight: 700 !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        background-color: #681C2A !important;
        color: #ffffff !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] p {
        color: #ffffff !important;
    }

    div[data-baseweb="input"] {
        background-color: #ffffff !important;
        border: 1px solid #cccccc !important;
        border-radius: 8px !important;
    }

    div[data-baseweb="input"] input {
        background-color: #ffffff !important;
        color: #222222 !important;
        -webkit-text-fill-color: #222222 !important;
    }

    div[data-baseweb="input"] input::placeholder {
        color: #888888 !important;
        -webkit-text-fill-color: #888888 !important;
        opacity: 1 !important;
    }

    textarea {
        background-color: #ffffff !important;
        color: #222222 !important;
    }

    label {
        color: #333333 !important;
    }

    label p {
        color: #333333 !important;
        font-weight: 600 !important;
    }

    div[data-testid="stCheckbox"] label p {
        color: #333333 !important;
    }

    div.stButton > button {
        background-color: #681C2A !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 9px !important;
        min-height: 45px;
        font-weight: 700 !important;
    }

    div.stButton > button p {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    div.stButton > button:hover {
        background-color: #52151f !important;
        color: #ffffff !important;
    }

    h1, h2, h3, h4, h5, h6 {
        color: #681C2A !important;
    }

    .stMarkdown,
    .stMarkdown p,
    .stText,
    p {
        color: #333333;
    }

    .dashboard-title {
        font-size: 36px;
        font-weight: 800;
        color: #681C2A !important;
    }

    .dashboard-subtitle {
        color: #666666 !important;
        font-size: 16px;
        margin-bottom: 25px;
    }

    .card {
        background: #ffffff !important;
        padding: 22px;
        border-radius: 18px;
        border: 1px solid #eadde1;
        box-shadow: 0 5px 20px rgba(0,0,0,0.05);
        min-height: 120px;
    }

    .card-title {
        color: #681C2A !important;
        font-size: 17px;
        font-weight: 700;
    }

    .card-number {
        color: #222222 !important;
        font-size: 30px;
        font-weight: 800;
        margin-top: 8px;
    }

    .section {
        color: #681C2A !important;
        font-size: 23px;
        font-weight: 750;
        margin-top: 30px;
        margin-bottom: 10px;
    }

    section[data-testid="stSidebar"] {
        background-color: #ffffff !important;
    }

    section[data-testid="stSidebar"] * {
        color: #333333;
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #681C2A !important;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def logout_user():

    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    st.session_state.logged_in = False
    st.session_state.user = None
    st.session_state.show_auth_page = False
    st.session_state.show_forgot = False
    st.session_state.show_reset_email = False
    st.session_state.reset_mode = False
    st.session_state.reset_requested = False

    st.session_state.reset_access_token = None
    st.session_state.reset_refresh_token = None

    st.rerun()


def get_user_name(user):

    if not user:
        return "User"

    try:

        metadata = user.user_metadata

        if metadata:

            name = metadata.get("full_name")

            if name:
                return name

    except Exception:
        pass

    try:

        email = user.email

        if email:
            return email.split("@")[0].title()

    except Exception:
        pass

    return "User"


# =====================================================
# PASSWORD RESET LINK HANDLER
# =====================================================

try:

    token_hash = st.query_params.get("token_hash")
    token_type = st.query_params.get("type")

    if token_hash and token_type == "recovery":

        try:

            response = supabase.auth.verify_otp(
                {
                    "token_hash": token_hash,
                    "type": "recovery"
                }
            )

            if response and response.session:

                # -----------------------------------------
                # SAVE RECOVERY SESSION
                # -----------------------------------------

                st.session_state.reset_access_token = (
                    response.session.access_token
                )

                st.session_state.reset_refresh_token = (
                    response.session.refresh_token
                )

                # -----------------------------------------
                # SET SUPABASE SESSION
                # -----------------------------------------

                supabase.auth.set_session(
                    response.session.access_token,
                    response.session.refresh_token
                )

                # -----------------------------------------
                # SAVE USER
                # -----------------------------------------

                st.session_state.user = response.user
                st.session_state.logged_in = False

                st.session_state.reset_mode = True
                st.session_state.reset_requested = False
                st.session_state.show_forgot = False
                st.session_state.show_reset_email = False

                # -----------------------------------------
                # REMOVE TOKEN FROM URL
                # -----------------------------------------

                st.query_params.clear()

                st.rerun()

            else:

                st.error(
                    "❌ Reset session could not be created."
                )

        except Exception as e:

            st.error(
                f"❌ Reset link verification failed: {str(e)}"
            )

except Exception:
    pass


# =====================================================
# CREATE NEW PASSWORD SCREEN
# =====================================================

if st.session_state.reset_mode:

    st.markdown(
        '<div class="main-title">🔐 Create New Password</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Create a new password for your account'
        '</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:

        st.info(
            "🔒 Your new password must be different from your old password."
        )

        new_password = st.text_input(
            "New Password",
            type="password",
            placeholder="Enter new password",
            key="new_password"
        )

        confirm_password = st.text_input(
            "Confirm New Password",
            type="password",
            placeholder="Re-enter new password",
            key="confirm_password"
        )

        update_password = st.button(
            "🔐 Update Password",
            use_container_width=True
        )

        if update_password:

            # -----------------------------------------
            # VALIDATION
            # -----------------------------------------

            if not new_password or not confirm_password:

                st.warning(
                    "⚠️ Please fill both password fields."
                )

            elif len(new_password) < 6:

                st.warning(
                    "⚠️ Password must contain at least 6 characters."
                )

            elif new_password != confirm_password:

                st.error(
                    "❌ New password and confirm password do not match."
                )

            else:

                try:

                    # ---------------------------------
                    # GET SAVED RESET SESSION
                    # ---------------------------------

                    access_token = st.session_state.get(
                        "reset_access_token"
                    )

                    refresh_token = st.session_state.get(
                        "reset_refresh_token"
                    )

                    if not access_token or not refresh_token:

                        st.error(
                            "❌ Password reset session is missing."
                        )

                        st.info(
                            "Please request a new password reset link."
                        )

                        st.stop()

                    # ---------------------------------
                    # RESTORE SUPABASE SESSION
                    # ---------------------------------

                    supabase.auth.set_session(
                        access_token,
                        refresh_token
                    )

                    # ---------------------------------
                    # UPDATE PASSWORD
                    # ---------------------------------

                    response = supabase.auth.update_user(
                        {
                            "password": new_password
                        }
                    )

                    if response and response.user:

                        st.session_state.password_updated = True

                        st.success(
                            "✅ Password updated successfully!"
                        )

                        st.toast(
                            "Password changed successfully!",
                            icon="🔐"
                        )

                        st.info(
                            "Your old password is no longer valid. "
                            "Please login using your new password."
                        )

                        # ---------------------------------
                        # SIGN OUT
                        # ---------------------------------

                        try:
                            supabase.auth.sign_out()
                        except Exception:
                            pass

                        # ---------------------------------
                        # CLEAR RESET SESSION
                        # ---------------------------------

                        st.session_state.reset_access_token = None
                        st.session_state.reset_refresh_token = None

                        st.session_state.reset_mode = False
                        st.session_state.logged_in = False
                        st.session_state.user = None
                        st.session_state.show_forgot = False
                        st.session_state.show_reset_email = False
                        st.session_state.reset_requested = False

                        if "new_password" in st.session_state:
                            del st.session_state["new_password"]

                        if "confirm_password" in st.session_state:
                            del st.session_state["confirm_password"]

                        st.rerun()

                    else:

                        st.error(
                            "❌ Password could not be updated."
                        )

                except Exception as e:

                    error_message = str(e).lower()

                    # ---------------------------------
                    # SAME PASSWORD
                    # ---------------------------------

                    if (
                        "same_password" in error_message
                        or
                        "same password" in error_message
                        or
                        "different password" in error_message
                    ):

                        st.error(
                            "❌ New password cannot be the same "
                            "as your old password."
                        )

                        st.warning(
                            "Please choose a different password."
                        )

                    # ---------------------------------
                    # SESSION ERROR
                    # ---------------------------------

                    elif "auth session missing" in error_message:

                        st.error(
                            "❌ Password reset session is missing."
                        )

                        st.info(
                            "Please request a fresh password reset link "
                            "and try again."
                        )

                    # ---------------------------------
                    # OTHER ERROR
                    # ---------------------------------

                    else:

                        st.error(
                            f"❌ Password update failed: {str(e)}"
                        )

    st.stop()



# =====================================================
# LANDING PAGE (shown before login/signup)
# =====================================================
if not st.session_state.logged_in and not st.session_state.get("show_auth_page", False):
    st.markdown(
        """
        <style>
        .landing-wrap { padding: 28px 0 12px 0; }
        .landing-kicker { color:#681C2A; font-weight:800; letter-spacing:1.2px; font-size:13px; }
        .landing-title { color:#681C2A; font-size:48px; line-height:1.12; font-weight:850; margin:12px 0; }
        .landing-copy { color:#555; font-size:18px; line-height:1.6; }
        .landing-panel { background:#fff; border:1px solid #eadde1; border-radius:20px; padding:24px; box-shadow:0 8px 28px rgba(40,20,25,.06); }
        .landing-chip { display:inline-block; background:#f8f0f2; color:#681C2A; border:1px solid #eadde1; border-radius:999px; padding:8px 12px; margin:5px 5px 0 0; font-size:13px; font-weight:650; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="landing-wrap">', unsafe_allow_html=True)
    hero_left, hero_right = st.columns([1.15, 0.85], gap="large")
    with hero_left:
        st.markdown('<div class="landing-kicker">AI-POWERED CAREER COMPANION</div>', unsafe_allow_html=True)
        st.markdown('<div class="landing-title">Your Career.<br>Smarter with AI.</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="landing-copy">Analyze your resume against a job description, discover skill gaps, build a stronger resume, and plan your next learning steps — all in one place.</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        cta1, cta2 = st.columns(2)
        with cta1:
            if st.button("🚀 Get Started", use_container_width=True, key="landing_get_started"):
                st.session_state.show_auth_page = True
                st.rerun()
        with cta2:
            if st.button("🔐 Login / Sign Up", use_container_width=True, key="landing_login"):
                st.session_state.show_auth_page = True
                st.rerun()
        st.markdown(
            '<span class="landing-chip">Resume Analysis</span><span class="landing-chip">Skill Gap Insights</span><span class="landing-chip">Career Roadmap</span>',
            unsafe_allow_html=True,
        )
    with hero_right:
        st.markdown(
            """
            <div class="landing-panel">
              <div style="font-size:13px;font-weight:800;letter-spacing:1px;color:#681C2A;">YOUR CAREER TOOLKIT</div>
              <h3 style="margin:14px 0 6px 0;color:#681C2A;">Everything you need to move forward</h3>
              <p style="color:#555;">Get practical feedback based on your resume and the role you want.</p>
              <hr style="border:0;border-top:1px solid #eadde1;margin:18px 0;">
              <div style="display:flex;gap:12px;align-items:flex-start;margin:14px 0;">
                <div style="font-size:24px;">📄</div><div><b style="color:#681C2A;">Resume Analyzer</b><br><span style="color:#555;">Review job alignment, keywords, and missing skills.</span></div>
              </div>
              <div style="display:flex;gap:12px;align-items:flex-start;margin:14px 0;">
                <div style="font-size:24px;">📝</div><div><b style="color:#681C2A;">Resume Builder</b><br><span style="color:#555;">Organize your experience and projects into a polished resume.</span></div>
              </div>
              <div style="display:flex;gap:12px;align-items:flex-start;margin:14px 0;">
                <div style="font-size:24px;">🎯</div><div><b style="color:#681C2A;">Personalized Learning</b><br><span style="color:#555;">Turn skill gaps into focused practice and learning steps.</span></div>
              </div>
              <div style="font-size:12px;color:#777;margin-top:18px;">Scores are estimates for guidance, not official ATS results.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("### Built for your next career step")
    feature_cols = st.columns(3)
    features = [
        ("📊", "Understand your resume", "Compare your resume with a target job description."),
        ("🧭", "Know what to learn next", "Identify missing skills and create a practical roadmap."),
        ("📌", "Keep your journey organized", "Use your dashboard to access career tools in one place."),
    ]
    for col, (emoji, title, description) in zip(feature_cols, features):
        with col:
            st.markdown(
                f'<div class="landing-panel" style="min-height:150px;"><div style="font-size:26px;">{emoji}</div><h4 style="color:#681C2A;">{title}</h4><p style="color:#555;">{description}</p></div>',
                unsafe_allow_html=True,
            )
    st.markdown("")
    st.stop()


# =====================================================
# LOGIN / SIGNUP PAGE
# =====================================================

if not st.session_state.logged_in:

    st.markdown(
        '<div class="main-title">📄 AI Resume Analyzer</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'AI-powered resume analysis and career guidance'
        '</div>',
        unsafe_allow_html=True
    )

    # =================================================
    # LOGIN / SIGNUP TABS
    # =================================================

    tab_login, tab_signup = st.tabs(
        [
            "🔐 Login",
            "📝 Sign Up"
        ]
    )

    # =================================================
    # LOGIN
    # =================================================

    with tab_login:

        st.subheader("Welcome Back 👋")

        email = st.text_input(
            "Email",
            placeholder="Enter your email",
            key="login_email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            key="login_password"
        )

        remember_me = st.checkbox(
            "Remember Me",
            key="remember_me"
        )

        login_clicked = st.button(
            "🔐 Login",
            use_container_width=True
        )

        # =============================================
        # LOGIN
        # =============================================

        if login_clicked:

            st.session_state.show_forgot = False

            if not email.strip():

                st.warning(
                    "Please enter your email."
                )

            elif not password:

                st.warning(
                    "Please enter your password."
                )

            else:

                try:

                    response = supabase.auth.sign_in_with_password(
                        {
                            "email": email.strip(),
                            "password": password
                        }
                    )

                    if response.user:

                        st.session_state.user = response.user
                        st.session_state.logged_in = True
                        st.session_state.show_forgot = False
                        st.session_state.show_reset_email = False

                        st.success(
                            "✅ Login successful!"
                        )

                        st.rerun()

                except Exception as e:

                    error_message = str(e).lower()

                    # =================================
                    # EMAIL NOT VERIFIED
                    # =================================

                    if (
                        "email not confirmed" in error_message
                        or
                        "email_not_confirmed" in error_message
                    ):

                        st.error(
                            "📩 Please verify your email before logging in."
                        )

                        st.info(
                            "Check your email inbox and click "
                            "the verification link."
                        )

                        st.session_state.show_forgot = False

                    # =================================
                    # WRONG LOGIN
                    # =================================

                    elif (
                        "invalid login credentials" in error_message
                        or
                        "invalid_credentials" in error_message
                    ):

                        st.error(
                            "❌ Incorrect email or password."
                        )

                        st.session_state.show_forgot = True

                    # =================================
                    # OTHER ERROR
                    # =================================

                    else:

                        st.error(
                            f"Login Error: {str(e)}"
                        )

                        st.session_state.show_forgot = False

        # =================================================
        # FORGOT PASSWORD
        # ONLY AFTER WRONG LOGIN
        # =================================================

        if st.session_state.show_forgot:

            st.markdown("---")

            st.warning(
                "Having trouble logging in?"
            )

            forgot_clicked = st.button(
                "🔑 Forgot Password?",
                use_container_width=True
            )

            if forgot_clicked:

                st.session_state.show_forgot = False
                st.session_state.show_reset_email = True

                st.rerun()

        # =================================================
        # RESET EMAIL FORM
        # =================================================

        if st.session_state.show_reset_email:

            st.markdown("---")

            st.subheader(
                "🔑 Reset Your Password"
            )

            st.write(
                "Enter your registered email address "
                "and we will send you a password reset link."
            )

            reset_email = st.text_input(
                "Registered Email",
                placeholder="example@gmail.com",
                key="reset_email"
            )

            send_reset = st.button(
                "📩 Send Reset Link",
                use_container_width=True
            )

            if send_reset:

                if not reset_email.strip():

                    st.warning(
                        "Please enter your email."
                    )

                else:

                    try:

                        supabase.auth.reset_password_for_email(
                            reset_email.strip(),
                            options={
                                "redirect_to":
                                "http://localhost:8501"
                            }
                        )

                        st.session_state.reset_requested = True

                        st.success(
                            "📩 Password reset link sent!"
                        )

                        st.info(
                            "Check your email inbox or Spam folder "
                            "and click the reset link."
                        )

                    except Exception as e:

                        st.error(
                            f"Reset Error: {str(e)}"
                        )

    # =================================================
    # SIGN UP
    # =================================================

    with tab_signup:

        st.subheader(
            "Create Your Account 🚀"
        )

        full_name = st.text_input(
            "Full Name",
            placeholder="Enter your full name",
            key="signup_name"
        )

        signup_email = st.text_input(
            "Email",
            placeholder="Enter your email",
            key="signup_email"
        )

        signup_password = st.text_input(
            "Password",
            type="password",
            placeholder="Minimum 6 characters",
            key="signup_password"
        )

        confirm_signup_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Re-enter your password",
            key="signup_confirm_password"
        )

        terms_accepted = st.checkbox(
            "I agree to the Terms & Conditions and Privacy Policy.",
            key="terms_accepted"
        )

        signup_clicked = st.button(
            "📝 Create Account",
            use_container_width=True
        )

        # =============================================
        # SIGNUP
        # =============================================

        if signup_clicked:

            if not full_name.strip():

                st.warning(
                    "Please enter your full name."
                )

            elif not signup_email.strip():

                st.warning(
                    "Please enter your email."
                )

            elif not signup_password:

                st.warning(
                    "Please enter a password."
                )

            elif len(signup_password) < 6:

                st.warning(
                    "Password must contain at least 6 characters."
                )

            elif signup_password != confirm_signup_password:

                st.error(
                    "❌ Passwords do not match."
                )

            elif not terms_accepted:

                st.warning(
                    "Please accept the Terms & Conditions "
                    "to create your account."
                )

            else:

                try:

                    response = supabase.auth.sign_up(
                        {
                            "email": signup_email.strip(),
                            "password": signup_password,
                            "options": {
                                "data": {
                                    "full_name":
                                    full_name.strip()
                                },
                                "email_redirect_to":
                                "http://localhost:8501"
                            }
                        }
                    )

                    st.success(
                        "🎉 Account created successfully!"
                    )

                    st.info(
                        "📩 Verification email sent. "
                        "Please verify your email before logging in."
                    )

                except Exception as e:

                    error_message = str(e).lower()

                    if (
                        "already registered" in error_message
                        or
                        "user already registered" in error_message
                    ):

                        st.error(
                            "❌ This email is already registered. "
                            "Please login instead."
                        )

                    else:

                        st.error(
                            f"Signup Error: {str(e)}"
                        )

    st.stop()


# =====================================================
# PERSONAL DASHBOARD
# =====================================================

user = st.session_state.user

user_name = get_user_name(user)


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown(
        "## 📄 AI Resume Analyzer"
    )

    st.markdown("---")

    st.markdown(
        f"### 👋 {user_name}"
    )

    st.markdown("---")

    # =============================================
    # NAVIGATION
    # =============================================

    st.page_link(
        "app.py",
        label="🏠 Dashboard"
    )

    st.page_link(
        "pages/1_Resume_Analyzer.py",
        label="📄 Resume Analyzer"
    )

    st.page_link(
        "pages/2_Resume_Builder.py",
        label="📝 Resume Builder"
    )

    st.page_link(
        "pages/3_Job_Search.py",
        label="🔎 Job Search"
    )

    st.page_link(
        "pages/4_Application_Tracker.py",
        label="📊 Application Tracker"
    )

    st.page_link(
        "pages/5_AI_Chatbot.py",
        label="🤖 AI Chatbot"
    )

    st.page_link(
        "pages/6_Profile.py",
        label="👤 Profile"
    )

    st.page_link(
        "pages/7_Settings.py",
        label="⚙️ Settings"
    )

    st.markdown("---")

    # =============================================
    # LOGOUT
    # =============================================

    if st.button(
        "🚪 Logout",
        use_container_width=True
    ):

        logout_user()


# =====================================================
# DASHBOARD HEADER
# =====================================================

st.markdown(
    f"""
    <div class="dashboard-title">
        Welcome back, {user_name}! 👋
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="dashboard-subtitle">
        Manage your resume, applications and career journey
        from one place.
    </div>
    """,
    unsafe_allow_html=True
)


# =====================================================
# QUICK RESUME ANALYSIS (DASHBOARD)
# =====================================================
st.markdown('<div class="section">📄 Analyze Your Resume</div>', unsafe_allow_html=True)
st.caption("Upload a PDF and paste the job description to start your personalized analysis.")

with st.form("dashboard_quick_analysis", clear_on_submit=False):
    dashboard_pdf = st.file_uploader(
        "Upload Resume (PDF only)",
        type=["pdf"],
        help="PDF only, maximum 8 MB. Text-based PDFs work best.",
        key="dashboard_resume_pdf",
    )
    dashboard_job_title = st.text_input(
        "Target Job Title (optional)",
        placeholder="e.g. Data Analyst / Python Developer",
        key="dashboard_target_job_title",
    )
    dashboard_job_description = st.text_area(
        "Enter Your Job Description (required)",
        height=150,
        placeholder="Paste the job description here, including required skills and responsibilities.",
        key="dashboard_job_description",
    )
    dashboard_analyze = st.form_submit_button(
        "✨ Analyze My Resume",
        use_container_width=True,
    )

if dashboard_analyze:
    if not dashboard_pdf:
        st.error("Please upload your resume as a PDF.")
    elif not dashboard_job_description.strip():
        st.error("Please enter the job description before analysis.")
    elif len(dashboard_pdf.getvalue()) > 8 * 1024 * 1024:
        st.error("PDF is too large. Please upload a PDF under 8 MB.")
    else:
        try:
            with st.spinner("Reading your PDF resume..."):
                reader = PdfReader(io.BytesIO(dashboard_pdf.getvalue()))
                resume_text = "\n".join(page.extract_text() or "" for page in reader.pages)[:45000]
            if not resume_text.strip() or len(resume_text.strip()) < 80:
                st.error("No readable text found. Please upload a text-based PDF; scanned PDFs may require OCR.")
                st.stop()

            gemini_client = genai.Client(
                api_key=st.secrets["GEMINI_API_KEY"],
                http_options=types.HttpOptions(timeout=60000),  # stop waiting after 60 seconds
            )
            prompt = f"""You are an evidence-based resume reviewer. Compare the resume only with the supplied job description. Do not invent qualifications or achievements. Scores are estimates, not official ATS results. Return ONLY JSON with keys:
{{
 "ats_score": integer 0-100, "semantic_score": integer 0-100, "keyword_score": integer 0-100, "readiness": integer 0-100,
 "skills": [string], "missing_skills": [string], "required_skills": [string], "preferred_skills": [string], "optional_skills": [string],
 "strengths": [string], "weaknesses": [string], "improvements": [string], "grammar_and_formatting": [string],
 "summary": string,
 "learning_plan": [{{"skill":string,"priority":"High|Medium|Low","category":"Required|Preferred|Optional","why":string,"task":string,"project":string}}],
 "interview_prep": [string]
}}
Keep lists to 8 items maximum. Include specific evidence and practical actions. Use integers for scores.
TARGET JOB TITLE: {dashboard_job_title.strip() or "Not specified"}
JOB DESCRIPTION:
{dashboard_job_description.strip()[:15000]}
RESUME TEXT:
{resume_text}
"""
            with st.spinner("AI is analyzing your resume and preparing detailed feedback..."):
                response = gemini_client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2,
                        max_output_tokens=5000,
                    ),
                )
            raw = (response.text or "").strip()
            raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
            raw = re.sub(r"\s*```$", "", raw)
            start, end = raw.find("{"), raw.rfind("}")
            if start < 0 or end < start:
                raise ValueError("AI did not return valid JSON. Please try again.")
            result = json.loads(raw[start:end + 1])

            def safe_score(value):
                try:
                    return max(0, min(100, int(round(float(value)))))
                except (TypeError, ValueError):
                    raise ValueError("AI returned an invalid score. Please retry the analysis.")

            for required_key in ("ats_score", "semantic_score", "keyword_score", "readiness"):
                if required_key not in result:
                    raise ValueError(f"AI response was missing {required_key}. Please try again.")
            score_values = {
                "ats_score": safe_score(result["ats_score"]),
                "semantic_score": safe_score(result["semantic_score"]),
                "keyword_score": safe_score(result["keyword_score"]),
                "readiness": safe_score(result["readiness"]),
            }
            st.session_state["dashboard_inline_analysis"] = {
                "result": result,
                "scores": score_values,
                "resume_name": dashboard_pdf.name,
                "job_title": dashboard_job_title.strip() or "Target role not specified",
                "job_description": dashboard_job_description.strip(),
            }

            # Best-effort save: analysis remains visible even if Supabase storage/policies fail.
            try:
                resume_id = str(uuid.uuid4())
                safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", dashboard_pdf.name).strip("._") or "resume.pdf"
                storage_path = f"{user.id}/{resume_id}_{safe_name}"
                supabase.storage.from_("resumes").upload(
                    path=storage_path,
                    file=dashboard_pdf.getvalue(),
                    file_options={"content-type": "application/pdf", "upsert": "false"},
                )
                resume_row = supabase.table("resumes").insert({
                    "id": resume_id,
                    "user_id": user.id,
                    "file_name": dashboard_pdf.name,
                    "file_type": "application/pdf",
                    "file_path": storage_path,
                    "extracted_text": resume_text,
                }).execute()
                saved_id = resume_id
                if resume_row.data:
                    saved_id = resume_row.data[0].get("id", resume_id)
                skills = result.get("skills", []) if isinstance(result.get("skills", []), list) else []
                missing = result.get("missing_skills", []) if isinstance(result.get("missing_skills", []), list) else []
                supabase.table("resume_analysis").insert({
                    "user_id": user.id,
                    "resume_id": saved_id,
                    "ats_score": score_values["ats_score"],
                    "semantic_score": score_values["semantic_score"],
                    "keyword_score": score_values["keyword_score"],
                    "skills_count": len(set(str(x) for x in skills)),
                    "skills": skills,
                    "missing_skills": missing,
                    "readiness": score_values["readiness"],
                    "job_description": dashboard_job_description.strip(),
                }).execute()
                st.session_state["dashboard_inline_analysis"]["saved"] = True
            except Exception as save_exc:
                st.session_state["dashboard_inline_analysis"]["saved"] = False
                st.session_state["dashboard_inline_analysis"]["save_error"] = f"{type(save_exc).__name__}: {save_exc}"

        except Exception as exc:
            st.error("Resume analysis did not finish. The Gemini request may have timed out or the model/API may have returned an error. Please try once more.")
            st.caption(f"Technical detail: {type(exc).__name__}: {exc}")

# Show results on THIS dashboard page, directly below the upload form.
analysis_data = st.session_state.get("dashboard_inline_analysis")
if analysis_data:
    result = analysis_data["result"]
    scores = analysis_data["scores"]
    st.markdown("---")
    st.markdown('<div class="section">📊 Your AI Resume Analysis</div>', unsafe_allow_html=True)
    st.caption(f"Resume: {analysis_data['resume_name']}  ·  Target role: {analysis_data['job_title']}")
    st.info("These AI-generated scores are estimates for guidance only; they are not official ATS results or a hiring guarantee.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("ATS Score", f"{scores['ats_score']}/100")
    m2.metric("Semantic Match", f"{scores['semantic_score']}/100")
    m3.metric("Keyword Match", f"{scores['keyword_score']}/100")
    m4.metric("Role Readiness", f"{scores['readiness']}%")

    def display_points(title, items, empty_message="No specific items were returned by the analysis."):
        st.markdown(f"### {title}")
        if isinstance(items, list) and items:
            for item in items:
                st.markdown(f"- {item}")
        else:
            st.caption(empty_message)

    st.markdown("### 🧾 AI-generated resume summary")
    st.write(result.get("summary", "Summary was not provided by the AI response."))

    col_a, col_b = st.columns(2)
    with col_a:
        display_points("✅ Skills identified", result.get("skills"))
        display_points("💪 Strengths", result.get("strengths"))
        display_points("⚠️ Weaknesses / evidence gaps", result.get("weaknesses"))
        display_points("✍️ Grammar & formatting review", result.get("grammar_and_formatting"))
    with col_b:
        display_points("🎯 Missing skills / skill gaps", result.get("missing_skills"))
        display_points("🧰 Required skills", result.get("required_skills"))
        display_points("⭐ Preferred skills", result.get("preferred_skills"))
        display_points("➕ Optional skills", result.get("optional_skills"))
        display_points("🚀 Resume improvement suggestions", result.get("improvements"))

    st.markdown("### 🗺️ Personalized skill-gap learning plan")
    learning_plan = result.get("learning_plan", [])
    if isinstance(learning_plan, list) and learning_plan:
        for idx, item in enumerate(learning_plan, start=1):
            if not isinstance(item, dict):
                continue
            with st.expander(f"{idx}. {item.get('skill', 'Skill')} · {item.get('priority', 'Priority not specified')} priority"):
                st.write(f"**Category:** {item.get('category', 'Not specified')}")
                st.write(f"**Why it matters:** {item.get('why', 'Not specified')}")
                st.write(f"**Practice task:** {item.get('task', 'Not specified')}")
                st.write(f"**Portfolio project:** {item.get('project', 'Not specified')}")
                skill_query = quote_plus(str(item.get("skill", "")) + " tutorial beginner")
                st.markdown(f"[Find tutorials on YouTube](https://www.youtube.com/results?search_query={skill_query})")
                st.markdown(f"[Find practice exercises](https://www.google.com/search?q={quote_plus(str(item.get('skill', '')) + ' practice exercises')})")
    display_points("🎤 Interview preparation", result.get("interview_prep"))
    if analysis_data.get("saved"):
        st.success("Analysis saved to your account.")
    else:
        st.warning("Analysis is displayed, but saving to your account did not complete.")
        if analysis_data.get("save_error"):
            st.caption(analysis_data["save_error"])
    st.caption("Your results are shown below the form on this same Dashboard page; no page navigation is used.")



# =====================================================
# DASHBOARD CARDS
# =====================================================

col1, col2, col3, col4 = st.columns(4)


with col1:

    st.markdown(
        """
        <div class="card">

        <div class="card-title">
            📄 Resume Score
        </div>

        <div class="card-number">
            --
        </div>

        </div>
        """,
        unsafe_allow_html=True
    )


with col2:

    st.markdown(
        """
        <div class="card">

        <div class="card-title">
            💼 Applications
        </div>

        <div class="card-number">
            0
        </div>

        </div>
        """,
        unsafe_allow_html=True
    )


with col3:

    st.markdown(
        """
        <div class="card">

        <div class="card-title">
            🎯 Skills
        </div>

        <div class="card-number">
            0
        </div>

        </div>
        """,
        unsafe_allow_html=True
    )


with col4:

    st.markdown(
        """
        <div class="card">

        <div class="card-title">
            📈 Readiness
        </div>

        <div class="card-number">
            --
        </div>

        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# QUICK ACTIONS
# =====================================================

st.markdown(
    '<div class="section">🚀 Quick Actions</div>',
    unsafe_allow_html=True
)

col1, col2, col3 = st.columns(3)


with col1:

    st.page_link(
        "pages/1_Resume_Analyzer.py",
        label="📄 Analyze My Resume",
        use_container_width=True
    )


with col2:

    st.page_link(
        "pages/2_Resume_Builder.py",
        label="📝 Create Resume",
        use_container_width=True
    )


with col3:

    st.page_link(
        "pages/3_Job_Search.py",
        label="🔎 Find Jobs",
        use_container_width=True
    )


# Previous duplicate upload section removed; use the quick analysis form above.\n\n# =====================================================
# CAREER GUIDANCE
# =====================================================

st.markdown(
    '<div class="section">💡 Career Guidance</div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="card">

    <div class="card-title">
        Build your career with AI 🚀
    </div>

    <p>
        Analyze your resume, identify missing skills,
        search for suitable jobs, track your applications
        and get AI-powered career guidance.
    </p>

    </div>
    """,
    unsafe_allow_html=True
)


# =====================================================
# FOOTER
# =====================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center; color:#777;">

        AI Resume Analyzer & Intelligent Automation System

        <br>

        Built with Python, Streamlit, Supabase & AI

    </div>
    """,
    unsafe_allow_html=True
)