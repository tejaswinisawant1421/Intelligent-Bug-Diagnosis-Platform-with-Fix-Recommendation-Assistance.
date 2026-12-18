
import html
import streamlit as st

from database.db import (
    get_all_bug_reports_with_diagnosis,
    update_bug_resolution,
    approve_bug_for_knowledge_base,
    get_bug_report_by_id
)

from rag.knowledge_base import add_resolved_bug_to_knowledge_base


def safe_text(value, fallback="Not provided"):
    """Safely format values before displaying them in HTML."""
    if value is None or str(value).strip() == "":
        return fallback

    return html.escape(str(value))


def show_knowledge_base():

    # --------------------------------------------------
    # PAGE STYLING
    # --------------------------------------------------

    st.markdown("""
    <style>

    .kb-header {
        margin-bottom: 8px;
    }

    .kb-eyebrow {
        color: #2563eb;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    .kb-title {
        color: #172554;
        font-size: 32px;
        font-weight: 750;
        margin-bottom: 6px;
    }

    .kb-subtitle {
        color: #64748b;
        font-size: 15px;
        margin-bottom: 25px;
    }

    .kb-section-title {
        color: #172554;
        font-size: 21px;
        font-weight: 700;
        margin-top: 12px;
        margin-bottom: 14px;
    }

    .kb-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 13px;
        padding: 18px;
        min-height: 105px;
        margin-bottom: 12px;
    }

    .kb-card-label {
        color: #64748b;
        font-size: 12px;
        font-weight: 600;
        margin-bottom: 10px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    .kb-card-value {
        color: #172554;
        font-size: 17px;
        font-weight: 700;
        overflow-wrap: anywhere;
    }

    .kb-info-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 13px;
        padding: 20px;
        margin-bottom: 14px;
    }

    .kb-info-label {
        color: #64748b;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        margin-bottom: 7px;
    }

    .kb-info-value {
        color: #1e293b;
        font-size: 15px;
        line-height: 1.6;
        overflow-wrap: anywhere;
    }

    .kb-status {
        display: inline-block;
        padding: 5px 11px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
    }

    .kb-status-pending {
        background: #fff7ed;
        color: #c2410c;
    }

    .kb-status-resolved {
        background: #dcfce7;
        color: #166534;
    }

    .kb-status-approved {
        background: #dbeafe;
        color: #1d4ed8;
    }

    .kb-status-not-approved {
        background: #f1f5f9;
        color: #475569;
    }

    .kb-divider {
        border-top: 1px solid #e2e8f0;
        margin: 25px 0;
    }

    div[data-testid="stForm"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 13px;
        padding: 20px;
    }

    div.stButton > button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 42px;
    }

    </style>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # PAGE HEADER
    # --------------------------------------------------

    st.markdown("""
    <div class="kb-header">
        <div class="kb-eyebrow">Knowledge Management</div>
        <div class="kb-title">📚 Knowledge Base</div>
        <div class="kb-subtitle">
            Review resolved bugs, approve tested fixes, and expand
            the historical knowledge base.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # LOAD BUG REPORTS
    # --------------------------------------------------

    reports = get_all_bug_reports_with_diagnosis()

    if not reports:
        st.info("No bug reports are available yet.")
        return

    eligible_reports = [
        report for report in reports
        if report.get("diagnosis_status") == "Completed"
    ]

    if not eligible_reports:
        st.info(
            "No completed bug diagnoses are available. "
            "Submit and analyze a bug before managing its resolution."
        )
        return

    options = {
        f"Bug #{report['id']} — {report['title']}": report["id"]
        for report in eligible_reports
    }

    # --------------------------------------------------
    # BUG SELECTION
    # --------------------------------------------------

    st.markdown(
        '<div class="kb-section-title">Select Bug Report</div>',
        unsafe_allow_html=True
    )

    selected = st.selectbox(
        "Choose a completed bug report",
        list(options.keys()),
        label_visibility="collapsed"
    )

    bug_id = options[selected]
    bug = get_bug_report_by_id(bug_id)

    if not bug:
        st.error("Unable to load the selected bug report.")
        return

    # --------------------------------------------------
    # STATUS VALUES
    # --------------------------------------------------

    resolution_status = bug.get("resolution_status") or "Pending"
    kb_approved = bug.get("kb_approved") == 1

    if resolution_status == "Resolved":
        resolution_badge = (
            '<span class="kb-status kb-status-resolved">'
            'Resolved</span>'
        )
    else:
        resolution_badge = (
            '<span class="kb-status kb-status-pending">'
            + safe_text(resolution_status)
            + '</span>'
        )

    if kb_approved:
        approval_badge = (
            '<span class="kb-status kb-status-approved">'
            'Approved</span>'
        )
    else:
        approval_badge = (
            '<span class="kb-status kb-status-not-approved">'
            'Not Approved</span>'
        )

    # --------------------------------------------------
    # BUG OVERVIEW
    # --------------------------------------------------

    st.markdown('<div class="kb-divider"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="kb-section-title">Bug Overview</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
        <div class="kb-card">
            <div class="kb-card-label">Bug ID</div>
            <div class="kb-card-value">#{bug_id}</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="kb-card">
            <div class="kb-card-label">Severity</div>
            <div class="kb-card-value">
                {safe_text(bug.get("severity"))}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="kb-card">
            <div class="kb-card-label">Priority</div>
            <div class="kb-card-value">
                {safe_text(bug.get("priority"))}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --------------------------------------------------
    # BUG DETAILS
    # --------------------------------------------------

    st.markdown(
        '<div class="kb-section-title">Bug Details</div>',
        unsafe_allow_html=True
    )

    st.markdown(f"""
    <div class="kb-info-card">
        <div class="kb-info-label">Bug Title</div>
        <div class="kb-info-value">
            <strong>{safe_text(bug.get("title"))}</strong>
        </div>
        <br>
        <div class="kb-info-label">Description</div>
        <div class="kb-info-value">
            {safe_text(bug.get("description"))}
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        <div class="kb-info-card">
            <div class="kb-info-label">Resolution Status</div>
            {resolution_badge}
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="kb-info-card">
            <div class="kb-info-label">Knowledge Base Approval</div>
            {approval_badge}
        </div>
        """, unsafe_allow_html=True)

    # --------------------------------------------------
    # VERIFY RESOLUTION
    # --------------------------------------------------

    st.markdown('<div class="kb-divider"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="kb-section-title">Verify Bug Resolution</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Enter the actual fix that was tested successfully. "
        "Only genuine resolved fixes should be approved."
    )

    with st.form("verified_resolution_form"):

        confirmed_fix = st.text_area(
            "Tested and verified resolution",
            value=bug.get("confirmed_fix") or "",
            placeholder=(
                "Describe the root cause and the fix that resolved "
                "the issue. Include relevant configuration or code "
                "changes where appropriate."
            ),
            height=150
        )

        save_resolution = st.form_submit_button(
            "💾 Save Verified Resolution",
            type="primary",
            use_container_width=True
        )

    if save_resolution:

        if not confirmed_fix.strip():
            st.error("Please enter the tested resolution.")

        else:
            update_bug_resolution(
                bug_id,
                confirmed_fix.strip()
            )

            st.success(
                "Resolution saved successfully. "
                "The bug is now marked as Resolved."
            )
            st.rerun()

    # Refresh the record after saving
    bug = get_bug_report_by_id(bug_id)

    if not bug:
        st.error("Unable to refresh the selected bug report.")
        return

    # --------------------------------------------------
    # APPROVAL SECTION
    # --------------------------------------------------

    st.markdown('<div class="kb-divider"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="kb-section-title">Knowledge Base Approval</div>',
        unsafe_allow_html=True
    )

    if (
        bug.get("resolution_status") == "Resolved"
        and (bug.get("confirmed_fix") or "").strip()
    ):

        if bug.get("kb_approved") != 1:

            st.info(
                "This bug has a saved resolution. "
                "Review the fix before approving it for the knowledge base."
            )

            if st.button(
                "✓ Approve for Knowledge Base",
                type="primary",
                use_container_width=True
            ):

                approved = approve_bug_for_knowledge_base(bug_id)

                if approved:
                    st.success(
                        "Bug approved for knowledge-base inclusion."
                    )
                    st.rerun()

                else:
                    st.error(
                        "Approval failed. Check the resolution details."
                    )

        else:
            st.success(
                "This bug has already been approved for the knowledge base."
            )

    else:
        st.warning(
            "Save a tested resolution before approving this bug."
        )

    # --------------------------------------------------
    # CHROMADB INSERTION
    # --------------------------------------------------

    bug = get_bug_report_by_id(bug_id)

    st.markdown('<div class="kb-divider"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="kb-section-title">Add to Historical Knowledge Base</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Approved bug resolutions can be added to the knowledge base "
        "to support future semantic retrieval."
    )

    if bug and bug.get("kb_approved") == 1:

        st.success("Approval confirmed. This bug is eligible for insertion.")

        if st.button(
            "🧠 Add Approved Bug to ChromaDB",
            type="primary",
            use_container_width=True
        ):

            try:
                success, message = add_resolved_bug_to_knowledge_base(bug)

                if success:
                    st.success(message)
                else:
                    st.warning(message)

            except Exception as error:
                st.error(
                    f"Knowledge base insertion failed: {error}"
                )

    else:
        st.info(
            "The bug must be approved before it can be added to ChromaDB."
        )
