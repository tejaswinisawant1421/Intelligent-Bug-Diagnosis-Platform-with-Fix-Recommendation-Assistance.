
import sys
from pathlib import Path

import streamlit as st

# Add the project root to Python's module search path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import (
    initialize_database,
    get_all_bug_reports_with_diagnosis
)

from app.submission import show_submission_form
from app.dashboard import show_dashboard
from app.analytics import show_analytics


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="BugSense AI | Bug Diagnosis Platform",
    page_icon="🐞",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_database()


# ==================================================
# GLOBAL DESIGN SYSTEM
# ==================================================

st.markdown("""
<style>

/* -----------------------------------------------
   GLOBAL APPLICATION
------------------------------------------------ */

.stApp {
    background-color: #f4f7fc;
    color: #172033;
    font-family: 'Segoe UI', sans-serif;
}

html, body, [class*="css"] {
    font-family: 'Segoe UI', sans-serif;
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

#MainMenu,
footer {
    visibility: hidden;
}

header[data-testid="stHeader"] {
    background: transparent;
}

/* -----------------------------------------------
   SIDEBAR
------------------------------------------------ */

section[data-testid="stSidebar"] {
    background-color: #111c30;
    border-right: 1px solid #26344c;
}

section[data-testid="stSidebar"] > div {
    background-color: #111c30;
}

section[data-testid="stSidebar"] * {
    color: #e8eef8;
}

section[data-testid="stSidebar"] .stRadio label {
    color: #dce6f5 !important;
    font-size: 14px;
    font-weight: 500;
}

section[data-testid="stSidebar"] .stRadio > div {
    gap: 8px;
}

section[data-testid="stSidebar"] .stRadio label[data-checked="true"] {
    color: #ffffff !important;
    font-weight: 700;
}

section[data-testid="stSidebar"] hr {
    border-color: #34435b;
}

section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #9aabc3;
}

/* -----------------------------------------------
   SIDEBAR BRANDING
------------------------------------------------ */

.brand-container {
    padding: 10px 4px 20px 4px;
}

.brand-name {
    color: #ffffff;
    font-size: 25px;
    font-weight: 800;
    letter-spacing: -0.8px;
    margin-bottom: 5px;
}

.brand-tagline {
    color: #9aabc3;
    font-size: 12px;
    line-height: 1.5;
}

.sidebar-label {
    color: #8fa2bd;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin: 18px 0 10px 4px;
}

/* -----------------------------------------------
   GLOBAL TYPOGRAPHY
------------------------------------------------ */

.home-eyebrow,
.submission-eyebrow,
.analytics-eyebrow,
.dashboard-eyebrow {
    color: #2563eb;
    font-size: 12px;
    font-weight: 750;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-bottom: 9px;
}

.home-title,
.submission-title,
.analytics-title,
.dashboard-title {
    color: #172554;
    font-size: 32px;
    font-weight: 800;
    letter-spacing: -0.8px;
    line-height: 1.25;
    margin-bottom: 8px;
}

.home-subtitle,
.submission-subtitle,
.analytics-subtitle,
.dashboard-subtitle {
    color: #64748b;
    font-size: 14px;
    line-height: 1.7;
    margin-bottom: 24px;
}

/* -----------------------------------------------
   SECTION HEADINGS
------------------------------------------------ */

.section-heading {
    color: #172554;
    font-size: 21px;
    font-weight: 750;
    margin-top: 28px;
    margin-bottom: 15px;
}

.section-description {
    color: #64748b;
    font-size: 14px;
    margin-top: -8px;
    margin-bottom: 18px;
}

/* -----------------------------------------------
   WELCOME BANNER
------------------------------------------------ */

.welcome-banner {
    background: linear-gradient(120deg, #172554, #1d4ed8);
    border-radius: 16px;
    padding: 25px 28px;
    margin: 22px 0 28px 0;
    color: #ffffff;
}

.welcome-title {
    color: #ffffff;
    font-size: 21px;
    font-weight: 750;
    margin-bottom: 7px;
}

.welcome-description {
    color: #dbeafe;
    font-size: 14px;
    line-height: 1.7;
}

/* -----------------------------------------------
   FEATURE CARDS
------------------------------------------------ */

.feature-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 22px;
    min-height: 185px;
    height: 100%;
    box-shadow: 0 2px 7px rgba(15, 23, 42, 0.025);
}

.feature-icon {
    font-size: 25px;
    margin-bottom: 14px;
}

.feature-title {
    color: #1e3a8a;
    font-size: 17px;
    font-weight: 750;
    margin-bottom: 9px;
}

.feature-description {
    color: #64748b;
    font-size: 13px;
    line-height: 1.7;
}

/* -----------------------------------------------
   WORKFLOW CARDS
------------------------------------------------ */

.workflow-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 17px;
    min-height: 125px;
}

.workflow-number {
    color: #2563eb;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1px;
    margin-bottom: 9px;
}

.workflow-title {
    color: #172554;
    font-size: 15px;
    font-weight: 700;
    margin-bottom: 6px;
}

.workflow-description {
    color: #64748b;
    font-size: 12px;
    line-height: 1.6;
}

/* -----------------------------------------------
   METRIC CARDS
------------------------------------------------ */

div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 15px 17px;
    box-shadow: 0 2px 7px rgba(15, 23, 42, 0.025);
}

div[data-testid="stMetricLabel"] {
    color: #64748b;
    font-weight: 600;
}

div[data-testid="stMetricValue"] {
    color: #172554;
    font-weight: 750;
}

/* -----------------------------------------------
   FORMS AND INPUTS
------------------------------------------------ */

div[data-testid="stForm"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 20px;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] div[data-baseweb="select"],
div[data-testid="stMultiSelect"] div[data-baseweb="select"] {
    border-radius: 9px;
}

div[data-testid="stFileUploader"] {
    background: #ffffff;
    border: 1px dashed #bfdbfe;
    border-radius: 11px;
    padding: 12px;
}

/* -----------------------------------------------
   EXPANDERS AND TABS
------------------------------------------------ */

div[data-testid="stExpander"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 11px;
}

div[data-testid="stTabs"] button {
    font-weight: 600;
}

/* -----------------------------------------------
   DATAFRAMES
------------------------------------------------ */

div[data-testid="stDataFrame"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    overflow: hidden;
}

/* -----------------------------------------------
   BUTTONS
------------------------------------------------ */

div.stButton > button,
div.stFormSubmitButton > button {
    border-radius: 9px;
    font-weight: 600;
    min-height: 40px;
}

/* -----------------------------------------------
   FOOTER
------------------------------------------------ */

.app-footer {
    border-top: 1px solid #e2e8f0;
    margin-top: 45px;
    padding-top: 18px;
    color: #94a3b8;
    font-size: 12px;
    line-height: 1.8;
    text-align: center;
}

/* -----------------------------------------------
   RESPONSIVE
------------------------------------------------ */

@media (max-width: 768px) {

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
    }

    .home-title,
    .submission-title,
    .analytics-title,
    .dashboard-title {
        font-size: 27px;
    }

    .home-subtitle,
    .submission-subtitle,
    .analytics-subtitle,
    .dashboard-subtitle {
        font-size: 13px;
    }

    .welcome-banner {
        padding: 20px;
    }

}

</style>
""", unsafe_allow_html=True)


# ==================================================
# SIDEBAR BRANDING AND NAVIGATION
# ==================================================

with st.sidebar:

    st.markdown("""
    <div class="brand-container">
        <div class="brand-name">🐞 BugSense AI</div>
        <div class="brand-tagline">
            Intelligent Bug Diagnosis Platform
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown(
        '<div class="sidebar-label">Main Workspace</div>',
        unsafe_allow_html=True
    )

    page = st.radio(
        "Navigation",
        [
            "🏠 Home",
            "📝 Submit Bug",
            "📊 Dashboard",
            "📈 Defect Analytics"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    st.markdown("""
    <div style="
        background:#1b2a43;
        border:1px solid #34435b;
        border-radius:11px;
        padding:14px;
        margin-top:15px;
    ">
        <div style="
            color:#ffffff;
            font-size:13px;
            font-weight:700;
            margin-bottom:6px;
        ">
            AI-Assisted Diagnosis
        </div>
        <div style="
            color:#a9bad2;
            font-size:11px;
            line-height:1.6;
        ">
            Analyze software bugs, explore possible root causes,
            and review recommended troubleshooting steps.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.caption("BugSense AI | Project Workspace")


# ==================================================
# HOME PAGE
# ==================================================

if page == "🏠 Home":

    reports = get_all_bug_reports_with_diagnosis() or []

    total_reports = len(reports)

    completed_reports = sum(
        1 for report in reports
        if report.get("diagnosis_status") == "Completed"
    )

    pending_reports = total_reports - completed_reports

    st.markdown("""
    <div class="home-eyebrow">
        Intelligent Debugging Workspace
    </div>

    <div class="home-title">
        Intelligent Bug Diagnosis Platform
    </div>

    <div class="home-subtitle">
        Analyze software issues, identify possible root causes,
        discover similar historical bugs, and receive
        troubleshooting recommendations through an AI-assisted workflow.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="welcome-banner">
        <div class="welcome-title">
            Welcome to BugSense AI
        </div>
        <div class="welcome-description">
            Your centralized workspace for software bug analysis
            and resolution assistance. Submit a bug report to begin
            the diagnosis process.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # PLATFORM STATISTICS
    # --------------------------------------------------

    st.markdown(
        '<div class="section-heading">Platform Overview</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-description">'
        'A quick overview of the bug reports currently stored in the system.'
        '</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Bug Reports",
        total_reports,
        help="Total bug reports stored in the application database."
    )

    col2.metric(
        "Completed Diagnoses",
        completed_reports,
        help="Bug reports whose diagnosis workflow is completed."
    )

    col3.metric(
        "Other Diagnosis Status",
        pending_reports,
        help="Reports not currently marked as Completed."
    )

    # --------------------------------------------------
    # PLATFORM FEATURES
    # --------------------------------------------------

    st.markdown(
        '<div class="section-heading">Platform Capabilities</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3, gap="medium")

    with col1:

        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📝</div>
            <div class="feature-title">Bug Submission</div>
            <div class="feature-description">
                Submit software bug reports with descriptions,
                error messages, and log files for analysis.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">🤖</div>
            <div class="feature-title">Intelligent Diagnosis</div>
            <div class="feature-description">
                Analyze severity, inspect logs, identify possible
                root causes, and detect similar historical issues.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col3:

        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">🛠️</div>
            <div class="feature-title">Fix Recommendations</div>
            <div class="feature-description">
                Review suggested troubleshooting steps and
                historical resolution evidence to support debugging.
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --------------------------------------------------
    # WORKFLOW
    # --------------------------------------------------

    st.markdown(
        '<div class="section-heading">How BugSense AI Works</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4, gap="medium")

    workflow_steps = [
        (
            "01",
            "Submit Bug",
            "Provide the bug description and relevant error logs."
        ),
        (
            "02",
            "Analyze Issue",
            "Run classification and log analysis."
        ),
        (
            "03",
            "Investigate",
            "Explore root-cause hypotheses and similar bugs."
        ),
        (
            "04",
            "Review Fix",
            "Review suggested troubleshooting steps."
        )
    ]

    for column, step in zip(
        [col1, col2, col3, col4],
        workflow_steps
    ):

        number, title, description = step

        with column:

            st.markdown(f"""
            <div class="workflow-card">
                <div class="workflow-number">STEP {number}</div>
                <div class="workflow-title">{title}</div>
                <div class="workflow-description">
                    {description}
                </div>
            </div>
            """, unsafe_allow_html=True)

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    st.markdown("""
    <div class="app-footer">
        BugSense AI · Intelligent Bug Diagnosis Platform<br>
        AI-assisted software debugging and resolution support
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# BUG SUBMISSION PAGE
# ==================================================

elif page == "📝 Submit Bug":

    show_submission_form()


# ==================================================
# DASHBOARD PAGE
# ==================================================

elif page == "📊 Dashboard":

    show_dashboard()


# ==================================================
# DEFECT ANALYTICS PAGE
# ==================================================

elif page == "📈 Defect Analytics":

    reports = get_all_bug_reports_with_diagnosis() or []

    show_analytics(reports)
