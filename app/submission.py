
import streamlit as st

from database.db import save_bug_report, save_diagnosis_results
from agents.orchestrator import run_diagnosis


# ==================================================
# COMMON HELPERS
# ==================================================

def safe_value(value, fallback="Not available"):

    if value is None or str(value).strip() == "":
        return fallback

    return value


def show_agent_error(result, agent_name):

    if isinstance(result, dict) and result.get("error"):
        st.warning(f"{agent_name} failed: {result['error']}")
        return True

    return False


def show_confidence(label, confidence):

    if confidence is not None:
        st.metric(label, confidence)


def normalize_status(status):

    return " ".join(
        str(status or "Unknown")
        .strip()
        .casefold()
        .replace("_", " ")
        .replace("-", " ")
        .split()
    )


# ==================================================
# HISTORICAL EVIDENCE
# ==================================================

def show_historical_evidence(
    evidence,
    heading="Historical Evidence"
):

    st.markdown(f"#### {heading}")

    if not isinstance(evidence, list) or not evidence:
        st.info("No supporting historical evidence available.")
        return

    for index, bug in enumerate(evidence, start=1):

        if not isinstance(bug, dict):
            continue

        bug_id = bug.get("bug_id", "Unknown")

        with st.expander(f"Historical Record {index} · {bug_id}"):

            st.write("**Title:**", safe_value(bug.get("title")))
            st.write("**Source:**", safe_value(bug.get("source")))
            st.write("**Component:**", safe_value(bug.get("component")))
            st.write("**Resolution:**", safe_value(bug.get("resolution")))
            st.write("**Severity:**", safe_value(bug.get("severity")))
            st.write("**Status:**", safe_value(bug.get("status")))

            distance = bug.get("distance")

            if distance is not None:
                try:
                    st.write(
                        "**ChromaDB Distance:**",
                        round(float(distance), 4)
                    )
                except (ValueError, TypeError):
                    st.write("**ChromaDB Distance:**", distance)


# ==================================================
# 1. TRIAGE RESULTS
# ==================================================

def show_triage_results(triage):

    st.markdown("### Bug Triage")

    if show_agent_error(triage, "Triage Agent"):
        return

    if not isinstance(triage, dict):
        st.warning("Triage results are unavailable.")
        return

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Category",
            safe_value(triage.get("category"), "Unknown")
        )

        st.metric(
            "Severity",
            safe_value(triage.get("suggested_severity"), "Unknown")
        )

    with col2:

        st.metric(
            "Priority",
            safe_value(triage.get("suggested_priority"), "Unknown")
        )

        st.metric(
            "Affected Component",
            safe_value(triage.get("affected_component"), "Unknown")
        )

    show_confidence(
        "Triage Confidence Indicator",
        triage.get("confidence_score")
    )

    with st.expander("View Triage Reasoning"):
        st.write(safe_value(triage.get("reasoning")))


# ==================================================
# 2. LOG ANALYSIS RESULTS
# ==================================================

def show_log_results(log_result):

    st.markdown("### Log Analysis")

    if show_agent_error(log_result, "Log Analysis Agent"):
        return

    if not isinstance(log_result, dict):
        st.warning("Log analysis results are unavailable.")
        return

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Error Detected",
            "Yes" if log_result.get("error_detected") else "No"
        )

        st.write(
            "**Error Type:**",
            safe_value(log_result.get("error_type"), "Unknown")
        )

        st.write(
            "**Exception Type:**",
            safe_value(log_result.get("exception_type"), "Unknown")
        )

    with col2:

        st.write(
            "**Error Message:**",
            safe_value(log_result.get("error_message"))
        )

        show_confidence(
            "Log Analysis Confidence",
            log_result.get("confidence_score")
        )

    with st.expander("View Detailed Log Analysis"):

        st.markdown("**Failure Point**")
        st.json(log_result.get("failure_point", {}))

        st.markdown("**Affected Code Path**")
        st.write(log_result.get("affected_code_path", []))

        st.markdown("**HTTP Status Codes**")
        st.write(log_result.get("status_codes", []))

        st.markdown("**Error Lines**")
        st.write(log_result.get("error_lines", []))

        st.markdown("**Analysis Suggestion**")
        st.write(safe_value(log_result.get("suggestion")))


# ==================================================
# 3. ROOT CAUSE RESULTS
# ==================================================

def show_root_cause_results(root_cause):

    st.markdown("### Root Cause Analysis")

    if show_agent_error(root_cause, "Root Cause Agent"):
        return

    if not isinstance(root_cause, dict):
        st.warning("Root cause results are unavailable.")
        return

    st.markdown("#### Possible Root Cause")

    st.info(
        safe_value(
            root_cause.get("possible_root_cause"),
            "Not identified"
        )
    )

    st.markdown("**Explanation**")
    st.write(safe_value(root_cause.get("explanation")))

    show_confidence(
        "Root Cause Confidence",
        root_cause.get("confidence_score")
    )

    st.markdown("**Recommendation**")
    st.write(safe_value(root_cause.get("recommendation")))

    with st.expander("View Root Cause Reasoning"):
        st.write(safe_value(root_cause.get("reasoning")))

    show_historical_evidence(
        root_cause.get("supporting_evidence", []),
        "Root Cause Supporting Evidence"
    )


# ==================================================
# 4. REMEDIATION RESULTS
# ==================================================

def show_remediation_results(remediation):

    st.markdown("### Fix Recommendations")

    if show_agent_error(remediation, "Remediation Agent"):
        return

    if not isinstance(remediation, dict):
        st.warning("Remediation results are unavailable.")
        return

    st.markdown("#### Identified Problem")

    st.write(
        safe_value(
            remediation.get("problem"),
            "Not identified"
        )
    )

    st.markdown("#### Recommended Fix")

    st.success(
        safe_value(
            remediation.get("recommended_fix"),
            "No fix recommendation available."
        )
    )

    show_confidence(
        "Recommendation Confidence",
        remediation.get("confidence_score")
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

    st.markdown("#### Suggested Troubleshooting Steps")

    steps = remediation.get("steps", [])

    if isinstance(steps, list) and steps:

        for index, step in enumerate(steps, start=1):
            st.markdown(f"**{index}.** {step}")

    else:
        st.info("No troubleshooting steps available.")

    code_example = remediation.get("code_example", "")

    if code_example:

        with st.expander("View Suggested Code Example"):
            st.code(code_example, language="python")

    with st.expander("View Recommendation Reasoning"):
        st.write(safe_value(remediation.get("reasoning")))

    st.markdown("#### Actionable Historical Fixes")

    historical_fixes = remediation.get("historical_fixes", [])

    if isinstance(historical_fixes, list) and historical_fixes:

        for fix in historical_fixes:

            if isinstance(fix, dict):

                st.write(
                    f"**{fix.get('bug_id', 'Unknown')}:** "
                    f"{fix.get('historical_resolution', 'Not available')}"
                )

            else:
                st.write(fix)

    else:
        st.info("No actionable historical fixes found.")

    show_historical_evidence(
        remediation.get("historical_evidence", []),
        "Remediation Historical Evidence"
    )


# ==================================================
# 5. DUPLICATE DETECTION RESULTS
# ==================================================

def show_duplicate_results(duplicates):

    st.markdown("### Duplicate Detection")

    if show_agent_error(duplicates, "Duplicate Detection Agent"):
        return

    if not isinstance(duplicates, dict):
        st.warning("Duplicate detection results are unavailable.")
        return

    raw_status = duplicates.get("status", "Unknown")
    status = normalize_status(raw_status)

    if status in (
        "duplicate",
        "potential duplicate",
        "possible duplicate"
    ):

        st.warning("Potential Duplicate Found")

    elif status == "related":

        st.info("Related Historical Bug Reports Found")

    elif status == "new":

        st.success("No close historical match identified")

    elif status in ("unable to compare", "unknown"):

        st.warning("Duplicate detection could not be completed.")

    else:

        st.info(f"Detection Status: {safe_value(raw_status)}")

    st.markdown("**Detection Reasoning**")

    st.write(
        safe_value(duplicates.get("reasoning"))
    )

    matches = duplicates.get("matches", [])

    if not isinstance(matches, list) or not matches:

        st.info("No similar historical bug reports found.")
        return

    st.markdown("#### Similar Historical Bug Reports")

    st.caption(
        "These are potential matches based on ChromaDB retrieval. "
        "Similarity does not establish that two reports are exact duplicates. "
        "Lower distance indicates a closer match."
    )

    for index, bug in enumerate(matches, start=1):

        if not isinstance(bug, dict):
            continue

        bug_id = bug.get("bug_id", "Unknown")

        with st.expander(f"Historical Match {index} · {bug_id}"):

            st.write("**Title:**", safe_value(bug.get("title")))
            st.write("**Component:**", safe_value(bug.get("component")))
            st.write("**Exception:**", safe_value(bug.get("exception")))
            st.write("**Resolution:**", safe_value(bug.get("resolution")))
            st.write("**Severity:**", safe_value(bug.get("severity")))
            st.write("**Status:**", safe_value(bug.get("status")))

            distance = bug.get("distance")

            if distance is not None:
                try:
                    st.write(
                        "**ChromaDB Distance:**",
                        round(float(distance), 4)
                    )
                except (ValueError, TypeError):
                    st.write("**ChromaDB Distance:**", distance)


# ==================================================
# SUBMISSION PAGE
# ==================================================

def show_submission_form():

    # --------------------------------------------------
    # PAGE STYLING
    # --------------------------------------------------

    st.markdown("""
    <style>

    .submission-eyebrow {
        color: #2563eb;
        font-size: 12px;
        font-weight: 750;
        letter-spacing: 1.4px;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    .submission-title {
        color: #172554;
        font-size: 32px;
        font-weight: 800;
        letter-spacing: -0.8px;
        margin-bottom: 6px;
    }

    .submission-subtitle {
        color: #64748b;
        font-size: 14px;
        line-height: 1.7;
        margin-bottom: 24px;
    }

    .submission-section {
        color: #172554;
        font-size: 20px;
        font-weight: 750;
        margin-top: 18px;
        margin-bottom: 12px;
    }

    .report-banner {
        background: #ffffff;
        border: 1px solid #dbeafe;
        border-left: 4px solid #2563eb;
        border-radius: 12px;
        padding: 17px 20px;
        margin-bottom: 22px;
    }

    .report-banner-title {
        color: #172554;
        font-size: 15px;
        font-weight: 700;
        margin-bottom: 6px;
    }

    .report-banner-text {
        color: #64748b;
        font-size: 13px;
        line-height: 1.7;
    }

    div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 15px 17px;
    }

    div[data-testid="stExpander"] {
        border: 1px solid #e2e8f0;
        border-radius: 11px;
        background: #ffffff;
    }

    div[data-testid="stForm"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 22px;
    }

    div[data-testid="stTabs"] button {
        font-weight: 600;
    }

    </style>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # HEADER
    # --------------------------------------------------

    st.markdown("""
    <div class="submission-eyebrow">
        BugSense AI · Bug Reporting Workspace
    </div>

    <div class="submission-title">
        Submit a Bug Report
    </div>

    <div class="submission-subtitle">
        Provide the details of your software issue.
        BugSense AI will analyze the report and generate
        possible root causes and fix recommendations.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="report-banner">
        <div class="report-banner-title">
            How the diagnosis works
        </div>
        <div class="report-banner-text">
            Submit your bug details → Run automated analysis →
            Review root cause, historical matches and fix recommendations.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # BUG SUBMISSION FORM
    # --------------------------------------------------

    st.markdown(
        '<div class="submission-section">Bug Information</div>',
        unsafe_allow_html=True
    )

    with st.form("bug_submission_form"):

        title = st.text_input(
            "Bug Title",
            placeholder="Example: Database Connection Timeout"
        )

        description = st.text_area(
            "Bug Description",
            placeholder=(
                "Describe the issue, what happened, "
                "and what you expected to happen..."
            ),
            height=130
        )

        steps_to_reproduce = st.text_area(
            "Steps to Reproduce (Optional)",
            placeholder=(
                "1. Open the application\n"
                "2. Navigate to the required page\n"
                "3. Perform the action\n"
                "4. Observe the error"
            ),
            height=110
        )

        st.markdown("---")

        st.markdown(
            '<div class="submission-section">Error Logs and Attachments</div>',
            unsafe_allow_html=True
        )

        log_text = st.text_area(
            "Paste Error Logs or Stack Trace (Optional)",
            placeholder=(
                "Paste your error message, exception, "
                "or stack trace here..."
            ),
            height=160
        )

        uploaded_file = st.file_uploader(
            "Upload a Log File (Optional)",
            type=["txt", "log", "md", "json"],
            help="Supported formats: TXT, LOG, MD and JSON. Maximum size: 2 MB."
        )

        st.caption(
            "You can submit a report using its title, description, "
            "logs, or an uploaded file."
        )

        submitted = st.form_submit_button(
            "Analyze Bug",
            type="primary",
            width="stretch"
        )

    if not submitted:
        return

    # --------------------------------------------------
    # INPUT VALIDATION
    # --------------------------------------------------

    if (
        not title.strip()
        and not description.strip()
        and not log_text.strip()
        and uploaded_file is None
    ):

        st.warning(
            "Please provide at least a bug title, description, "
            "or error log."
        )

        return

    # --------------------------------------------------
    # READ UPLOADED FILE
    # --------------------------------------------------

    if uploaded_file is not None:

        if uploaded_file.size > 2 * 1024 * 1024:

            st.error("File size must be less than 2 MB.")
            return

        try:

            uploaded_text = uploaded_file.getvalue().decode(
                "utf-8",
                errors="replace"
            )

            log_text = (
                log_text + "\n" + uploaded_text
            ).strip()

        except Exception as error:

            st.error(f"Unable to read uploaded file: {error}")
            return

    # --------------------------------------------------
    # PREPARE BUG REPORT
    # --------------------------------------------------

    bug_report = {
        "title": title.strip() or "Bug Report from Log Submission",
        "description": description.strip(),
        "steps_to_reproduce": steps_to_reproduce.strip(),
        "log_text": log_text.strip()
    }

    # --------------------------------------------------
    # SAVE AND RUN DIAGNOSIS
    # --------------------------------------------------

    try:

        with st.spinner("Saving your bug report..."):

            bug_id = save_bug_report(bug_report)

        st.success(
            f"Bug report saved successfully! Bug ID: {bug_id}"
        )

        with st.spinner(
            "BugSense AI agents are analyzing your report..."
        ):

            diagnosis_results = run_diagnosis(bug_report)

        if not isinstance(diagnosis_results, dict):

            raise ValueError(
                "The diagnosis process did not return a valid result."
            )

        with st.spinner("Saving diagnosis results..."):

            save_diagnosis_results(
                bug_id,
                diagnosis_results
            )

        st.success(
            "Bug diagnosis completed and saved successfully!"
        )

        # --------------------------------------------------
        # DIAGNOSIS REPORT HEADER
        # --------------------------------------------------

        st.divider()

        st.markdown("""
        <div class="submission-eyebrow">
            BugSense AI · Analysis Results
        </div>

        <div class="submission-title">
            Diagnosis Report
        </div>

        <div class="submission-subtitle">
            Review the results generated by the bug diagnosis agents.
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Bug ID", f"#{bug_id}")

        with col2:
            st.metric(
                "Diagnosis Status",
                "Completed"
            )

        st.markdown("**Bug Title**")
        st.write(bug_report["title"])

        st.divider()

        # --------------------------------------------------
        # AGENT RESULTS IN TABS
        # --------------------------------------------------

        triage_tab, log_tab, root_tab, fix_tab, duplicate_tab = st.tabs([
            "1. Bug Triage",
            "2. Log Analysis",
            "3. Root Cause",
            "4. Fix Recommendations",
            "5. Duplicate Detection"
        ])

        with triage_tab:

            show_triage_results(
                diagnosis_results.get("triage", {})
            )

        with log_tab:

            show_log_results(
                diagnosis_results.get("log_analysis", {})
            )

        with root_tab:

            show_root_cause_results(
                diagnosis_results.get("root_cause", {})
            )

        with fix_tab:

            show_remediation_results(
                diagnosis_results.get("remediation", {})
            )

        with duplicate_tab:

            show_duplicate_results(
                diagnosis_results.get("duplicates", {})
            )

        st.divider()

        st.success(
            f"Diagnosis report saved successfully for Bug ID: {bug_id}"
        )

    except Exception as error:

        st.error(
            "An error occurred during bug submission or diagnosis: "
            f"{error}"
        )
