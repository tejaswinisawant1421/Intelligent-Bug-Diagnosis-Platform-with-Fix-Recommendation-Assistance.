
import html

import streamlit as st
import pandas as pd

from database.db import get_all_bug_reports, get_bug_report_by_id


# =========================================================
# DASHBOARD PAGE STYLES
# =========================================================

def apply_dashboard_styles():

    st.markdown("""
    <style>

    .section-title {
        color: #172554;
        font-size: 20px;
        font-weight: 750;
        margin: 24px 0 10px;
    }

    .section-note {
        color: #64748b;
        font-size: 13px;
        margin-bottom: 15px;
        line-height: 1.6;
    }

    .status-strip {
        background: #ffffff;
        border: 1px solid #dbe5f2;
        border-left: 4px solid #2563eb;
        border-radius: 10px;
        padding: 15px 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        margin: 18px 0 22px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
    }

    .status-left {
        color: #263b5b;
        font-size: 13px;
        font-weight: 600;
        overflow-wrap: anywhere;
    }

    .status-indicator {
        color: #15803d;
        font-size: 11px;
        font-weight: 750;
        white-space: nowrap;
    }

    div[data-testid="stTabs"] button {
        color: #475569 !important;
        font-weight: 600;
    }

    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: #2563eb !important;
        border-bottom-color: #2563eb !important;
    }

    .footer-note {
        color: #94a3b8;
        font-size: 11px;
        text-align: center;
        padding-top: 25px;
        line-height: 1.7;
    }

    @media(max-width: 768px) {
        .status-strip {
            align-items: flex-start;
            flex-direction: column;
        }
    }

    </style>
    """, unsafe_allow_html=True)


# =========================================================
# GENERAL HELPERS
# =========================================================

def safe_value(value, fallback="Not available"):

    if value is None or str(value).strip() == "":
        return fallback

    return value


def get_severity(report):

    try:
        severity = str(report[2] or "Unknown").strip().title()

    except (IndexError, TypeError):
        return "Unknown"

    return severity if severity in (
        "Critical",
        "High",
        "Medium",
        "Low"
    ) else "Unknown"


def normalize_status(value):

    return " ".join(
        str(value or "Unknown")
        .strip()
        .casefold()
        .replace("_", " ")
        .replace("-", " ")
        .split()
    )


# =========================================================
# CONFIDENCE DISPLAY
# Uses Streamlit native progress bar
# =========================================================

def show_confidence(value, label="Confidence"):

    if value is None:
        return

    try:

        confidence = float(value)

        if 0 <= confidence <= 1:
            confidence *= 100

        confidence = max(0, min(100, confidence))

        st.markdown(f"**{html.escape(str(label))}**")

        st.progress(
            confidence / 100,
            text=f"{confidence:.1f}%"
        )

    except (TypeError, ValueError):

        st.caption(f"{label}: {value}")


# =========================================================
# STATUS DISPLAY
# =========================================================

def show_section_status(value):

    status = str(value or "Unknown")

    if status.casefold() in (
        "completed",
        "resolved",
        "approved"
    ):
        st.success(status)

    elif status.casefold() in (
        "pending",
        "failed",
        "error"
    ):
        st.warning(status)

    else:
        st.info(status)


# =========================================================
# HISTORICAL EVIDENCE
# =========================================================

def show_historical_evidence(evidence):

    if not isinstance(evidence, list) or not evidence:

        st.caption(
            "No supporting historical evidence available."
        )

        return

    for index, item in enumerate(evidence, start=1):

        if not isinstance(item, dict):

            st.write(item)
            continue

        bug_id = safe_value(
            item.get("bug_id"),
            "Unknown"
        )

        with st.expander(
            f"Historical Record {index} · {bug_id}"
        ):

            fields = [
                ("Title", "title"),
                ("Source", "source"),
                ("Component", "component"),
                ("Resolution", "resolution"),
                ("Severity", "severity"),
                ("Status", "status")
            ]

            for label, key in fields:

                st.write(
                    f"**{label}:**",
                    safe_value(item.get(key))
                )

            if item.get("distance") is not None:

                try:

                    st.write(
                        "**ChromaDB Distance:**",
                        round(float(item["distance"]), 4)
                    )

                except (TypeError, ValueError):

                    st.write(
                        "**Distance:**",
                        item["distance"]
                    )


# =========================================================
# TRIAGE AGENT
# =========================================================

def show_triage_results(triage):

    if not isinstance(triage, dict):

        st.warning(
            "Triage results are unavailable."
        )

        return

    if triage.get("error"):

        st.warning(triage["error"])
        return

    columns = st.columns(4)

    fields = [
        ("Category", "category"),
        ("Severity", "suggested_severity"),
        ("Priority", "suggested_priority"),
        ("Component", "affected_component")
    ]

    for column, (label, key) in zip(columns, fields):

        with column:

            st.metric(
                label,
                safe_value(
                    triage.get(key),
                    "Unknown"
                )
            )

    show_confidence(
        triage.get("confidence_score"),
        "Triage Confidence"
    )

    with st.expander("Triage Reasoning"):

        st.write(
            safe_value(triage.get("reasoning"))
        )


# =========================================================
# LOG ANALYSIS AGENT
# =========================================================

def show_log_results(log_result):

    if not isinstance(log_result, dict):

        st.warning(
            "Log analysis results are unavailable."
        )

        return

    if log_result.get("error"):

        st.warning(log_result["error"])
        return

    cols = st.columns(3)

    cols[0].metric(
        "Error Detected",
        "Yes" if log_result.get("error_detected") else "No"
    )

    cols[1].metric(
        "Error Type",
        safe_value(
            log_result.get("error_type"),
            "Unknown"
        )
    )

    cols[2].metric(
        "Exception",
        safe_value(
            log_result.get("exception_type"),
            "Unknown"
        )
    )

    st.markdown("**Error Message**")

    st.info(
        safe_value(log_result.get("error_message"))
    )

    if log_result.get("suggestion"):

        st.markdown("**Analysis Suggestion**")

        st.write(log_result["suggestion"])

    show_confidence(
        log_result.get("confidence_score"),
        "Log Analysis Confidence"
    )

    with st.expander("Detailed Log Analysis"):

        st.markdown("**Failure Point**")

        st.json(
            log_result.get("failure_point", {})
        )

        st.markdown("**Affected Code Path**")

        st.write(
            log_result.get("affected_code_path", [])
        )

        st.markdown("**HTTP Status Codes**")

        st.write(
            log_result.get("status_codes", [])
        )

        st.markdown("**Error Lines**")

        error_lines = log_result.get("error_lines", [])

        if isinstance(error_lines, list):

            for line in error_lines:
                st.code(str(line))

        else:

            st.write(error_lines)


# =========================================================
# ROOT CAUSE AGENT
# =========================================================

def show_root_cause_results(root):

    if not isinstance(root, dict):

        st.warning(
            "Root cause results are unavailable."
        )

        return

    if root.get("error"):

        st.warning(root["error"])
        return

    st.markdown("**Possible Root Cause**")

    st.info(
        safe_value(
            root.get("possible_root_cause"),
            "Not identified"
        )
    )

    st.markdown("**Explanation**")

    st.write(
        safe_value(root.get("explanation"))
    )

    show_confidence(
        root.get("confidence_score"),
        "Root Cause Confidence"
    )

    st.markdown("**Recommendation**")

    st.write(
        safe_value(root.get("recommendation"))
    )

    with st.expander("Root Cause Reasoning"):

        st.write(
            safe_value(root.get("reasoning"))
        )

    st.markdown("#### Supporting Historical Evidence")

    show_historical_evidence(
        root.get("supporting_evidence", [])
    )


# =========================================================
# REMEDIATION AGENT
# =========================================================

def show_remediation_results(remediation):

    if not isinstance(remediation, dict):

        st.warning(
            "Remediation results are unavailable."
        )

        return

    if remediation.get("error"):

        st.warning(remediation["error"])
        return

    st.markdown("**Identified Problem**")

    st.info(
        safe_value(
            remediation.get("problem"),
            "Not identified"
        )
    )

    st.markdown("**Recommended Fix**")

    st.success(
        safe_value(
            remediation.get("recommended_fix"),
            "No fix recommendation available."
        )
    )

    show_confidence(
        remediation.get("confidence_score"),
        "Recommendation Confidence"
    )

    st.caption(
        "Recommendation Source: "
        + str(
            remediation.get(
                "recommendation_source",
                "Not available"
            )
        )
    )

    st.markdown("#### Troubleshooting Steps")

    steps = remediation.get("steps", [])

    if isinstance(steps, list) and steps:

        for index, step in enumerate(steps, start=1):

            st.markdown(
                f"**{index}.** {step}"
            )

    else:

        st.caption(
            "No troubleshooting steps available."
        )

    if remediation.get("code_example"):

        with st.expander("Suggested Code Example"):

            st.code(
                remediation["code_example"],
                language="python"
            )

    with st.expander("Recommendation Reasoning"):

        st.write(
            safe_value(remediation.get("reasoning"))
        )

    st.markdown("#### Actionable Historical Fixes")

    fixes = remediation.get("historical_fixes", [])

    if isinstance(fixes, list) and fixes:

        for item in fixes:

            if isinstance(item, dict):

                bug_id = safe_value(
                    item.get("bug_id"),
                    "Unknown"
                )

                resolution = safe_value(
                    item.get(
                        "historical_resolution",
                        item.get("resolution")
                    )
                )

                st.write(
                    f"**{bug_id}:** {resolution}"
                )

            else:

                st.write(item)

    else:

        st.caption(
            "No actionable historical fixes found."
        )

    with st.expander("Remediation Historical Evidence"):

        show_historical_evidence(
            remediation.get("historical_evidence", [])
        )


# =========================================================
# DUPLICATE DETECTION AGENT
# =========================================================

def show_duplicate_results(duplicates):

    if not isinstance(duplicates, dict):

        st.warning(
            "Duplicate detection results are unavailable."
        )

        return

    if duplicates.get("error"):

        st.warning(duplicates["error"])
        return

    raw_status = str(
        duplicates.get("status", "Unknown")
    ).strip()

    status = normalize_status(raw_status)

    if status in (
        "duplicate",
        "potential duplicate",
        "possible duplicate"
    ):

        st.warning("Potential Duplicate Found")

        st.caption(
            "Review the candidates before confirming that they "
            "describe the same defect."
        )

    elif status in (
        "related",
        "related bug",
        "related bugs"
    ):

        st.info(
            "Related Historical Bug Reports Found"
        )

    elif status in (
        "new",
        "no match",
        "no matches"
    ):

        st.success(
            "No qualifying historical match identified."
        )

    elif status in (
        "unable to compare",
        "comparison unavailable"
    ):

        st.warning(
            "Unable to Compare Historical Reports"
        )

    else:

        st.info(
            f"Detection Status: {raw_status}"
        )

    st.markdown("**Detection Reasoning**")

    st.write(
        safe_value(
            duplicates.get("reasoning"),
            "No detection reasoning available."
        )
    )

    matches = duplicates.get("matches", [])

    if not isinstance(matches, list):
        matches = []

    if not matches:

        st.caption(
            "No candidate reports were returned by historical retrieval."
        )

        return

    st.markdown("#### Similar Historical Bug Reports")

    st.caption(
        "These are semantic retrieval candidates. Similarity alone "
        "does not prove an exact duplicate. Lower ChromaDB distance "
        "indicates a closer match."
    )

    for index, item in enumerate(matches, start=1):

        if not isinstance(item, dict):

            st.write(item)
            continue

        bug_id = safe_value(
            item.get("bug_id"),
            "Unknown"
        )

        title = safe_value(
            item.get("title"),
            "Title not available"
        )

        with st.expander(
            f"Historical Candidate {index} · {bug_id} · {title}"
        ):

            st.write(
                "**Component:**",
                safe_value(item.get("component"))
            )

            st.write(
                "**Exception:**",
                safe_value(item.get("exception"))
            )

            st.write(
                "**Resolution:**",
                safe_value(item.get("resolution"))
            )

            st.write(
                "**Severity:**",
                safe_value(item.get("severity"))
            )

            st.write(
                "**Status:**",
                safe_value(item.get("status"))
            )

            if item.get("distance") is not None:

                try:

                    st.write(
                        "**ChromaDB Distance:**",
                        round(float(item["distance"]), 4)
                    )

                except (TypeError, ValueError):

                    st.write(
                        "**ChromaDB Distance:**",
                        item["distance"]
                    )

            if item.get("similarity_score") is not None:

                try:

                    st.write(
                        "**Similarity Indicator:**",
                        f"{float(item['similarity_score']):.2f}%"
                    )

                except (TypeError, ValueError):

                    st.write(
                        "**Similarity Indicator:**",
                        item["similarity_score"]
                    )


# =========================================================
# MAIN DASHBOARD
# =========================================================

def show_dashboard():

    apply_dashboard_styles()

    reports = get_all_bug_reports() or []

    st.markdown("""
    <div class="dashboard-eyebrow">
        BUGSENSE AI · MONITORING
    </div>

    <div class="dashboard-title">
        Bug Monitoring
    </div>

    <div class="dashboard-subtitle">
        Overview of submitted software defects and AI-assisted diagnosis.
    </div>
    """, unsafe_allow_html=True)

    if not reports:

        st.info(
            "No bug reports have been submitted yet."
        )

        return

    total = len(reports)

    levels = [
        "Critical",
        "High",
        "Medium",
        "Low",
        "Unknown"
    ]

    counts = {
        level: sum(
            1 for report in reports
            if get_severity(report) == level
        )
        for level in levels
    }

    classified = total - counts["Unknown"]

    # --------------------------------------------------
    # STATUS BANNER
    # --------------------------------------------------

    st.markdown("""
    <div class="status-strip">
        <div class="status-left">
            BUG MONITORING REPORT
        </div>
        <div class="status-indicator">
            SYSTEM READY
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # PLATFORM OVERVIEW
    # --------------------------------------------------

    st.markdown(
        '<div class="section-title">Platform Overview</div>',
        unsafe_allow_html=True
    )

    metric_items = [
        ("Total Bug Reports", total),
        ("Critical Issues", counts["Critical"]),
        ("High Severity", counts["High"]),
        ("Medium Severity", counts["Medium"]),
        ("Low Severity", counts["Low"]),
        ("Classified Reports", classified)
    ]

    metric_cols = st.columns(3)

    for index, (label, value) in enumerate(metric_items):

        with metric_cols[index % 3]:

            st.metric(
                label,
                value
            )

    # --------------------------------------------------
    # SEVERITY MONITORING
    # Native Streamlit progress bars
    # --------------------------------------------------

    left, right = st.columns([1.35, 1])

    with left:

        st.markdown(
            '<div class="section-title">Severity Monitoring</div>',
            unsafe_allow_html=True
        )

        for level in levels:

            count = counts[level]

            percentage = (
                count / total * 100
                if total else 0
            )

            st.markdown(f"**{level}**")

            st.progress(
                percentage / 100,
                text=f"{count} reports · {percentage:.1f}%"
            )

    # --------------------------------------------------
    # CLASSIFICATION HEALTH
    # --------------------------------------------------

    with right:

        st.markdown(
            '<div class="section-title">Classification Health</div>',
            unsafe_allow_html=True
        )

        st.metric(
            "Recognized Severity",
            f"{classified / total * 100:.1f}%"
        )

        st.metric(
            "Unclassified Reports",
            counts["Unknown"]
        )

        st.progress(
            classified / total if total else 0
        )

        st.caption(
            "Percentage of reports with a recognized severity value."
        )

    st.divider()

    # --------------------------------------------------
    # BUG REPORT EXPLORER
    # --------------------------------------------------

    st.markdown(
        '<div class="section-title">Bug Report Explorer</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-note">'
        'Filter and inspect the submitted software defect reports.'
        '</div>',
        unsafe_allow_html=True
    )

    filter_col, search_col = st.columns([1, 2])

    with filter_col:

        severity_filter = st.selectbox(
            "Severity",
            [
                "All",
                "Critical",
                "High",
                "Medium",
                "Low",
                "Unknown"
            ],
            key="dashboard_severity_filter"
        )

    with search_col:

        search_text = st.text_input(
            "Search",
            placeholder="Search by Bug ID or title...",
            key="dashboard_search"
        )

    filtered = []

    for report in reports:

        severity = get_severity(report)

        if (
            severity_filter != "All"
            and severity != severity_filter
        ):
            continue

        bug_id = str(
            report[0]
        ) if len(report) > 0 else ""

        title = str(
            report[1]
        ) if len(report) > 1 else ""

        if search_text and search_text.casefold() not in (
            f"{bug_id} {title}".casefold()
        ):
            continue

        filtered.append(report)

    if filtered:

        rows = []

        for report in filtered:

            rows.append({
                "Bug ID": f"#{report[0]}",
                "Bug Title": str(report[1] or "Untitled"),
                "Severity": get_severity(report),
                "Priority": str(
                    report[3] or "Unknown"
                ),
                "Submitted At": str(
                    report[4] or "Not available"
                )
            })

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"Displaying {len(filtered)} of {total} reports."
        )

    else:

        st.warning(
            "No matching bug reports found."
        )

    st.divider()

    # --------------------------------------------------
    # BUG INVESTIGATION
    # --------------------------------------------------

    st.markdown(
        '<div class="section-title">Bug Investigation</div>',
        unsafe_allow_html=True
    )

    bug_ids = [
        report[0]
        for report in reports
    ]

    selected_id = st.selectbox(
        "Select Bug Report",
        bug_ids,
        format_func=lambda bug_id: (
            f"#{bug_id} · "
            + str(
                next(
                    (
                        report[1]
                        for report in reports
                        if report[0] == bug_id
                    ),
                    "Unknown"
                )
            )
        ),
        key="dashboard_selected_bug"
    )

    bug = get_bug_report_by_id(selected_id)

    if not bug:

        st.warning(
            "Bug report not found."
        )

        return

    safe_title = html.escape(
        str(
            safe_value(
                bug.get("title"),
                "Untitled"
            )
        )
    )

    st.markdown(f"""
    <div class="status-strip">
        <div class="status-left">
            BUG #{html.escape(str(selected_id))} · {safe_title}
        </div>
        <div class="status-indicator">
            REPORT LOADED
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # SELECTED BUG OVERVIEW
    # --------------------------------------------------

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Severity",
        safe_value(
            bug.get("severity"),
            "Unknown"
        )
    )

    c2.metric(
        "Priority",
        safe_value(
            bug.get("priority"),
            "Unknown"
        )
    )

    c3.metric(
        "Diagnosis Status",
        safe_value(
            bug.get("diagnosis_status"),
            "Unknown"
        )
    )

    # --------------------------------------------------
    # SUBMITTED INFORMATION
    # --------------------------------------------------

    with st.expander(
        "Bug Description and Submitted Logs",
        expanded=True
    ):

        st.markdown("**Description**")

        st.write(
            safe_value(bug.get("description"))
        )

        st.markdown("**Submitted At**")

        st.write(
            safe_value(bug.get("created_at"))
        )

        st.markdown("**Attachment**")

        st.write(
            safe_value(
                bug.get("attachment_name"),
                "No attachment"
            )
        )

        if bug.get("log_text"):

            st.markdown("**Submitted Error Logs**")

            st.code(
                str(bug["log_text"])
            )

    # --------------------------------------------------
    # AI DIAGNOSIS WORKSPACE
    # --------------------------------------------------

    st.markdown(
        '<div class="section-title">AI Diagnosis Workspace</div>',
        unsafe_allow_html=True
    )

    diagnosis = bug.get("diagnosis_results")

    if not isinstance(diagnosis, dict) or not diagnosis:

        st.warning(
            "Diagnosis results are not available for this bug report."
        )

        return

    show_section_status(
        bug.get(
            "diagnosis_status",
            "Completed"
        )
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "01 · Triage",
        "02 · Logs",
        "03 · Root Cause",
        "04 · Fix",
        "05 · Duplicates"
    ])

    with tab1:

        show_triage_results(
            diagnosis.get("triage", {})
        )

    with tab2:

        show_log_results(
            diagnosis.get("log_analysis", {})
        )

    with tab3:

        show_root_cause_results(
            diagnosis.get("root_cause", {})
        )

    with tab4:

        show_remediation_results(
            diagnosis.get("remediation", {})
        )

    with tab5:

        duplicates = diagnosis.get("duplicates", {})

        if (
            isinstance(duplicates, dict)
            and any(
                key in duplicates
                for key in ("matches", "status", "error")
            )
        ):

            show_duplicate_results(duplicates)

        elif (
            isinstance(duplicates, dict)
            and duplicates.get("result") is not None
        ):

            result = duplicates["result"]

            if isinstance(result, dict):

                show_duplicate_results(result)

            else:

                st.info(
                    "No structured duplicate-detection result available."
                )

        elif isinstance(duplicates, (list, tuple)):

            st.info(
                "These are historical retrieval matches, "
                "not confirmed duplicates."
            )

            for index, item in enumerate(duplicates, start=1):

                if isinstance(item, dict):

                    bug_id = safe_value(
                        item.get("bug_id"),
                        "Unknown"
                    )

                    with st.expander(
                        f"Historical Match {index} · {bug_id}"
                    ):

                        st.write(
                            "**Title:**",
                            safe_value(item.get("title"))
                        )

                        st.write(
                            "**Resolution:**",
                            safe_value(item.get("resolution"))
                        )

                        if item.get("distance") is not None:

                            try:

                                st.write(
                                    "**Distance:**",
                                    round(
                                        float(item["distance"]),
                                        4
                                    )
                                )

                            except (TypeError, ValueError):

                                st.write(
                                    "**Distance:**",
                                    item["distance"]
                                )

                else:

                    st.write(item)

        else:

            st.info(
                "No duplicate-detection results available."
            )

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    st.markdown("""
    <div class="footer-note">
        BUGSENSE AI · INTELLIGENT BUG DIAGNOSIS PLATFORM
    </div>
    """, unsafe_allow_html=True)
