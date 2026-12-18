
import streamlit as st
import pandas as pd


# ==================================================
# ANALYTICS DATA PREPARATION
# ==================================================

def prepare_analytics_data(reports):

    rows = []

    for report in reports:

        diagnosis = report.get("diagnosis_results") or {}

        if not isinstance(diagnosis, dict):
            diagnosis = {}

        triage = diagnosis.get("triage") or {}
        log = diagnosis.get("log_analysis") or {}
        root = diagnosis.get("root_cause") or {}
        remediation = diagnosis.get("remediation") or {}

        if not isinstance(triage, dict):
            triage = {}

        if not isinstance(log, dict):
            log = {}

        if not isinstance(root, dict):
            root = {}

        if not isinstance(remediation, dict):
            remediation = {}

        rows.append({
            "Bug ID": report.get("id"),
            "Title": report.get("title") or "Untitled",
            "Submitted At": report.get("created_at"),

            "Severity": (
                triage.get("suggested_severity")
                or report.get("severity")
                or "Unknown"
            ),

            "Priority": (
                triage.get("suggested_priority")
                or report.get("priority")
                or "Unknown"
            ),

            "Component": (
                triage.get("affected_component")
                or "Unknown"
            ),

            "Category": triage.get("category") or "Unknown",

            "Exception Type": (
                log.get("exception_type")
                or "Unknown"
            ),

            "Error Type": (
                log.get("error_type")
                or "Unknown"
            ),

            "Root Cause": (
                root.get("possible_root_cause")
                or "Unknown"
            ),

            "Recommended Fix": (
                remediation.get("recommended_fix")
                or "Not available"
            ),

            "Diagnosis Status": (
                report.get("diagnosis_status")
                or "Unknown"
            )
        })

    return pd.DataFrame(rows)


# ==================================================
# SUMMARY TABLE HELPER
# ==================================================

def create_distribution_table(data, column_name):

    counts = (
        data[column_name]
        .fillna("Unknown")
        .astype(str)
        .value_counts()
        .reset_index()
    )

    counts.columns = [column_name, "Number of Bugs"]

    total = counts["Number of Bugs"].sum()

    counts["Percentage"] = (
        counts["Number of Bugs"] / total * 100
    ).round(1).astype(str) + "%"

    return counts


# ==================================================
# ANALYTICS PAGE STYLING
# ==================================================

def apply_analytics_styles():

    st.markdown("""
    <style>

    /* Page header */

    .analytics-eyebrow {
        color: #2563eb;
        font-size: 12px;
        font-weight: 750;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    .analytics-title {
        color: #172554;
        font-size: 32px;
        font-weight: 800;
        letter-spacing: -0.8px;
        line-height: 1.25;
        margin-bottom: 8px;
    }

    .analytics-subtitle {
        color: #64748b;
        font-size: 14px;
        line-height: 1.7;
        margin-bottom: 24px;
        max-width: 850px;
    }

    /* Section headings */

    .analytics-section {
        color: #172554;
        font-size: 20px;
        font-weight: 750;
        margin-top: 24px;
        margin-bottom: 12px;
    }

    .analytics-section-note {
        color: #64748b;
        font-size: 13px;
        line-height: 1.6;
        margin-top: -5px;
        margin-bottom: 15px;
    }

    /* Metric cards */

    div[data-testid="stMetric"] {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 12px !important;
        padding: 16px !important;
        box-shadow: 0 2px 7px rgba(15, 23, 42, 0.025);
    }

    div[data-testid="stMetricLabel"] {
        color: #64748b !important;
        font-weight: 500 !important;
    }

    div[data-testid="stMetricValue"] {
        color: #172554 !important;
        font-weight: 750 !important;
    }

    /* Filters */

    div[data-testid="stSelectbox"] label,
    div[data-testid="stTextInput"] label {
        color: #334155 !important;
        font-weight: 600 !important;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {
        background: #ffffff !important;
        border-color: #cbd5e1 !important;
        border-radius: 8px !important;
    }

    div[data-baseweb="select"] *,
    div[data-baseweb="input"] input {
        color: #263b5b !important;
    }

    /* Containers */

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #e2e8f0 !important;
        border-radius: 12px !important;
        background: #ffffff;
    }

    /* Data tables */

    div[data-testid="stDataFrame"] {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 10px !important;
        overflow: hidden;
    }

    /* Charts */

    div[data-testid="stVegaLiteChart"],
    div[data-testid="stArrowVegaLiteChart"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 10px;
    }

    /* Progress */

    div[data-testid="stProgress"] > div {
        background: #e2e8f0;
        border-radius: 20px;
    }

    div[data-testid="stProgress"] > div > div {
        background: #2563eb;
        border-radius: 20px;
    }

    /* Alerts */

    div[data-testid="stAlert"] {
        border-radius: 10px !important;
    }

    /* Buttons */

    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 40px;
    }

    /* General spacing */

    hr {
        border-color: #e2e8f0 !important;
    }

    /* Footer */

    .analytics-footer {
        border-top: 1px solid #e2e8f0;
        margin-top: 35px;
        padding-top: 18px;
        color: #94a3b8;
        font-size: 12px;
        line-height: 1.7;
        text-align: center;
    }

    /* Responsive */

    @media (max-width: 768px) {

        .analytics-title {
            font-size: 26px;
        }

        .analytics-subtitle {
            font-size: 13px;
        }

        .analytics-section {
            font-size: 18px;
        }

    }

    </style>
    """, unsafe_allow_html=True)


# ==================================================
# ANALYTICS PAGE
# ==================================================

def show_analytics(reports):

    apply_analytics_styles()

    # --------------------------------------------------
    # HEADER
    # --------------------------------------------------

    st.markdown("""
    <div class="analytics-eyebrow">
        BUGSENSE AI · INSIGHTS AND REPORTING
    </div>

    <div class="analytics-title">
        Defect Pattern Analytics
    </div>

    <div class="analytics-subtitle">
        Understand defect distribution, identify recurring patterns,
        monitor affected components and explore stored diagnosis results.
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # PREPARE DATA
    # --------------------------------------------------

    df = prepare_analytics_data(reports or [])

    if df.empty:

        st.info(
            "No bug reports are available for analytics. "
            "Submit a bug report to begin exploring defect patterns."
        )

        return

    df["Submitted At"] = pd.to_datetime(
        df["Submitted At"],
        errors="coerce"
    )

    text_columns = [
        "Severity",
        "Priority",
        "Component",
        "Category",
        "Exception Type",
        "Error Type",
        "Root Cause",
        "Diagnosis Status"
    ]

    for column in text_columns:

        df[column] = (
            df[column]
            .fillna("Unknown")
            .astype(str)
            .replace("", "Unknown")
        )

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">Filter Analytics</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="analytics-section-note">'
        'Narrow down the analytics using component, severity, priority '
        'and exception type.'
        '</div>',
        unsafe_allow_html=True
    )

    with st.container(border=True):

        col1, col2, col3 = st.columns(3)

        with col1:

            component_options = [
                "All"
            ] + sorted(df["Component"].unique().tolist())

            selected_component = st.selectbox(
                "Affected Component",
                component_options,
                key="analytics_component_filter"
            )

        with col2:

            severity_options = [
                "All"
            ] + sorted(df["Severity"].unique().tolist())

            selected_severity = st.selectbox(
                "Severity Level",
                severity_options,
                key="analytics_severity_filter"
            )

        with col3:

            priority_options = [
                "All"
            ] + sorted(df["Priority"].unique().tolist())

            selected_priority = st.selectbox(
                "Priority Level",
                priority_options,
                key="analytics_priority_filter"
            )

        selected_exception = st.selectbox(
            "Exception Type",
            ["All"] + sorted(
                df["Exception Type"].unique().tolist()
            ),
            key="analytics_exception_filter"
        )

    filtered = df.copy()

    if selected_component != "All":
        filtered = filtered[
            filtered["Component"] == selected_component
        ]

    if selected_severity != "All":
        filtered = filtered[
            filtered["Severity"] == selected_severity
        ]

    if selected_priority != "All":
        filtered = filtered[
            filtered["Priority"] == selected_priority
        ]

    if selected_exception != "All":
        filtered = filtered[
            filtered["Exception Type"] == selected_exception
        ]

    if filtered.empty:

        st.warning(
            "No defect records match the selected filters. "
            "Try changing your filter selections."
        )

        return

    # --------------------------------------------------
    # OVERVIEW METRICS
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">Analytics Overview</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="analytics-section-note">'
        'A summary of the currently selected defect records.'
        '</div>',
        unsafe_allow_html=True
    )

    total = len(filtered)

    high_severity = filtered["Severity"].isin(
        ["Critical", "High"]
    ).sum()

    components = filtered["Component"].nunique()

    diagnosed = filtered["Diagnosis Status"].str.lower().eq(
        "completed"
    ).sum()

    metric_columns = st.columns(4)

    metrics = [
        ("Total Bug Reports", total),
        ("Critical / High", int(high_severity)),
        ("Affected Components", components),
        ("Diagnosed Reports", int(diagnosed))
    ]

    for column, metric in zip(metric_columns, metrics):

        with column:
            st.metric(metric[0], metric[1])

    diagnosis_ratio = diagnosed / total if total else 0

    st.caption(
        f"Diagnosis completion: {diagnosis_ratio * 100:.1f}%"
    )

    st.progress(diagnosis_ratio)

    st.divider()

    # --------------------------------------------------
    # DEFECT DISTRIBUTION
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">Defect Distribution</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("#### Severity Distribution")

        severity_data = create_distribution_table(
            filtered,
            "Severity"
        )

        st.dataframe(
            severity_data,
            width="stretch",
            hide_index=True
        )

    with col2:

        st.markdown("#### Component Distribution")

        component_data = create_distribution_table(
            filtered,
            "Component"
        )

        st.dataframe(
            component_data,
            width="stretch",
            hide_index=True
        )

    st.divider()

    # --------------------------------------------------
    # TECHNICAL DEFECT PATTERNS
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">Technical Defect Patterns</div>',
        unsafe_allow_html=True
    )

    col3, col4 = st.columns(2)

    with col3:

        st.markdown("#### Exception Types")

        exception_data = create_distribution_table(
            filtered,
            "Exception Type"
        ).head(10)

        st.dataframe(
            exception_data,
            width="stretch",
            hide_index=True
        )

    with col4:

        st.markdown("#### Root Cause Patterns")

        root_data = create_distribution_table(
            filtered,
            "Root Cause"
        ).head(10)

        st.dataframe(
            root_data,
            width="stretch",
            hide_index=True
        )

    st.divider()

    # --------------------------------------------------
    # BUG SUBMISSION TREND
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">Bug Submission Trend</div>',
        unsafe_allow_html=True
    )

    dated = filtered.dropna(
        subset=["Submitted At"]
    ).copy()

    if not dated.empty:

        dated["Submission Date"] = (
            dated["Submitted At"]
            .dt.date.astype(str)
        )

        trend = (
            dated.groupby("Submission Date")
            .size()
            .rename("Number of Bugs")
            .to_frame()
        )

        st.line_chart(
            trend,
            width="stretch"
        )

        st.caption(
            "Number of bug reports submitted over time."
        )

    else:

        st.info(
            "Submission dates are not available for the selected records."
        )

    st.divider()

    # --------------------------------------------------
    # RECOMMENDED FIX PATTERNS
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">'
        'AI Recommended Fix Patterns'
        '</div>',
        unsafe_allow_html=True
    )

    fixes = filtered[
        filtered["Recommended Fix"].notna()
        & (
            filtered["Recommended Fix"].astype(str).str.strip()
            != "Not available"
        )
    ]

    if not fixes.empty:

        st.caption(
            "These are diagnosis recommendations. Review and test them "
            "before treating them as confirmed fixes."
        )

        st.dataframe(
            fixes[
                [
                    "Bug ID",
                    "Title",
                    "Component",
                    "Root Cause",
                    "Recommended Fix"
                ]
            ],
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No fix recommendations are available "
            "for the selected bug reports."
        )

    st.divider()

    # --------------------------------------------------
    # FILTERED DEFECT RECORDS
    # --------------------------------------------------

    st.markdown(
        '<div class="analytics-section">Filtered Defect Records</div>',
        unsafe_allow_html=True
    )

    search_text = st.text_input(
        "Search Defect Records",
        placeholder=(
            "Search by bug ID, title, component or root cause..."
        ),
        key="analytics_record_search"
    )

    display_df = filtered.copy()

    if search_text.strip():

        searchable = display_df.astype(str).apply(
            lambda column: column.str.contains(
                search_text,
                case=False,
                na=False,
                regex=False
            )
        ).any(axis=1)

        display_df = display_df[searchable]

    display_df = display_df.drop(
        columns=["Submitted At"]
    )

    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True
    )

    st.caption(
        f"Displaying {len(display_df)} of {len(filtered)} filtered records."
    )

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    st.markdown("""
    <div class="analytics-footer">
        BUGSENSE AI · DEFECT PATTERN ANALYTICS<br>
        Analytics are generated from submitted bug reports
        and their stored diagnosis results.
    </div>
    """, unsafe_allow_html=True)
