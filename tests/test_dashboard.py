
import pytest

from app import dashboard


# =========================================================
# GENERAL HELPERS
# =========================================================

class TestSafeValue:

    def test_none_returns_fallback(self):
        assert dashboard.safe_value(None) == "Not available"

    def test_empty_string_returns_fallback(self):
        assert dashboard.safe_value("") == "Not available"

    def test_whitespace_returns_fallback(self):
        assert dashboard.safe_value("   ") == "Not available"

    def test_valid_value_is_preserved(self):
        assert dashboard.safe_value("Database Error") == "Database Error"

    def test_custom_fallback_is_used(self):
        assert dashboard.safe_value(None, "Unknown") == "Unknown"

    def test_zero_is_preserved(self):
        assert dashboard.safe_value(0) == 0


class TestGetSeverity:

    @pytest.mark.parametrize(
        "severity, expected",
        [
            ("Critical", "Critical"),
            ("High", "High"),
            ("Medium", "Medium"),
            ("Low", "Low"),
            ("critical", "Critical"),
            ("HIGH", "High"),
            (" medium ", "Medium"),
            ("low", "Low"),
        ],
    )
    def test_valid_severity_values(self, severity, expected):
        report = (1, "Test Bug", severity, "High", "2026-12-18")

        assert dashboard.get_severity(report) == expected

    @pytest.mark.parametrize(
        "severity",
        [
            None,
            "",
            "Unknown",
            "Urgent",
            "Normal",
            "Not Available",
        ],
    )
    def test_invalid_severity_returns_unknown(self, severity):
        report = (1, "Test Bug", severity, "High", "2026-12-18")

        assert dashboard.get_severity(report) == "Unknown"

    def test_missing_severity_index_returns_unknown(self):
        assert dashboard.get_severity((1, "Test Bug")) == "Unknown"

    def test_none_report_returns_unknown(self):
        assert dashboard.get_severity(None) == "Unknown"

    def test_string_report_returns_unknown(self):
        assert dashboard.get_severity("invalid") == "Unknown"


class TestNormalizeStatus:

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("Completed", "completed"),
            (" RESOLVED ", "resolved"),
            ("PENDING", "pending"),
            ("in_progress", "in progress"),
            ("in-progress", "in progress"),
            ("  diagnosis   completed  ", "diagnosis completed"),
            (None, "unknown"),
            ("", "unknown"),
        ],
    )
    def test_status_normalization(self, value, expected):
        assert dashboard.normalize_status(value) == expected


# =========================================================
# CONFIDENCE DISPLAY
# =========================================================

class TestShowConfidence:

    def test_none_confidence_does_nothing(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: calls.append(args),
        )

        monkeypatch.setattr(
            dashboard.st,
            "progress",
            lambda *args, **kwargs: calls.append(args),
        )

        dashboard.show_confidence(None)

        assert calls == []

    def test_fractional_confidence_is_converted_to_percentage(
        self,
        monkeypatch,
    ):
        progress_calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "progress",
            lambda value, **kwargs: progress_calls.append(value),
        )

        dashboard.show_confidence(0.85)

        assert progress_calls == pytest.approx([0.85])

    def test_percentage_confidence_is_preserved(self, monkeypatch):
        progress_calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "progress",
            lambda value, **kwargs: progress_calls.append(value),
        )

        dashboard.show_confidence(75)

        assert progress_calls == pytest.approx([0.75])

    @pytest.mark.parametrize(
        "value, expected",
        [
            (-10, 0),
            (150, 1),
            (0, 0),
            (100, 1),
        ],
    )
    def test_confidence_is_clamped(
        self,
        monkeypatch,
        value,
        expected,
    ):
        progress_calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "progress",
            lambda result, **kwargs: progress_calls.append(result),
        )

        dashboard.show_confidence(value)

        assert progress_calls == pytest.approx([expected])

    def test_invalid_confidence_displays_caption(self, monkeypatch):
        captions = []

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda message: captions.append(message),
        )

        dashboard.show_confidence("invalid", "Test Confidence")

        assert captions == ["Test Confidence: invalid"]

    def test_custom_confidence_label_is_displayed(self, monkeypatch):
        markdown_calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda message, **kwargs: markdown_calls.append(message),
        )

        monkeypatch.setattr(
            dashboard.st,
            "progress",
            lambda *args, **kwargs: None,
        )

        dashboard.show_confidence(0.9, "Root Cause Confidence")

        assert "**Root Cause Confidence**" in markdown_calls


# =========================================================
# STATUS DISPLAY
# =========================================================

class TestShowSectionStatus:

    @pytest.mark.parametrize(
        "status",
        ["Completed", "Resolved", "Approved"],
    )
    def test_success_statuses(self, monkeypatch, status):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "success",
            lambda value: calls.append(("success", value)),
        )

        dashboard.show_section_status(status)

        assert calls == [("success", status)]

    @pytest.mark.parametrize(
        "status",
        ["Pending", "Failed", "Error"],
    )
    def test_warning_statuses(self, monkeypatch, status):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(("warning", value)),
        )

        dashboard.show_section_status(status)

        assert calls == [("warning", status)]

    def test_unknown_status_uses_info(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "info",
            lambda value: calls.append(value),
        )

        dashboard.show_section_status("Processing")

        assert calls == ["Processing"]

    def test_none_status_becomes_unknown(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "info",
            lambda value: calls.append(value),
        )

        dashboard.show_section_status(None)

        assert calls == ["Unknown"]


# =========================================================
# HISTORICAL EVIDENCE
# =========================================================

class TestHistoricalEvidence:

    def test_empty_evidence_displays_caption(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda value: calls.append(value),
        )

        dashboard.show_historical_evidence([])

        assert len(calls) == 1
        assert "No supporting historical evidence" in calls[0]

    def test_invalid_evidence_displays_caption(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda value: calls.append(value),
        )

        dashboard.show_historical_evidence("invalid")

        assert len(calls) == 1

    def test_non_dictionary_item_is_written(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "write",
            lambda value: calls.append(value),
        )

        dashboard.show_historical_evidence(["Historical record"])

        assert calls == ["Historical record"]


# =========================================================
# AGENT ERROR HANDLING
# =========================================================

class TestAgentErrorHandling:

    def test_invalid_triage_result_displays_warning(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_triage_results(None)

        assert "Triage results are unavailable." in calls

    def test_triage_error_is_displayed(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_triage_results({
            "error": "Triage processing failed"
        })

        assert calls == ["Triage processing failed"]

    def test_invalid_log_result_displays_warning(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_log_results(None)

        assert "Log analysis results are unavailable." in calls

    def test_log_error_is_displayed(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_log_results({
            "error": "Log parsing failed"
        })

        assert calls == ["Log parsing failed"]

    def test_invalid_root_cause_displays_warning(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_root_cause_results(None)

        assert "Root cause results are unavailable." in calls

    def test_root_cause_error_is_displayed(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_root_cause_results({
            "error": "Root cause analysis failed"
        })

        assert calls == ["Root cause analysis failed"]

    def test_invalid_remediation_displays_warning(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_remediation_results(None)

        assert "Remediation results are unavailable." in calls

    def test_remediation_error_is_displayed(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_remediation_results({
            "error": "Fix recommendation failed"
        })

        assert calls == ["Fix recommendation failed"]

    def test_invalid_duplicate_result_displays_warning(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_duplicate_results(None)

        assert "Duplicate detection results are unavailable." in calls

    def test_duplicate_error_is_displayed(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        dashboard.show_duplicate_results({
            "error": "Duplicate detection failed"
        })

        assert calls == ["Duplicate detection failed"]


# =========================================================
# DUPLICATE STATUS DISPLAY
# =========================================================

class TestDuplicateStatus:

    @pytest.mark.parametrize(
        "status",
        [
            "Duplicate",
            "Potential Duplicate",
            "Possible Duplicate",
        ],
    )
    def test_duplicate_status_displays_warning(
        self,
        monkeypatch,
        status,
    ):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "warning",
            lambda value: calls.append(value),
        )

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "write",
            lambda *args, **kwargs: None,
        )

        dashboard.show_duplicate_results({
            "status": status,
            "matches": [],
        })

        assert "Potential Duplicate Found" in calls

    def test_new_status_displays_success(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "success",
            lambda value: calls.append(value),
        )

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "write",
            lambda *args, **kwargs: None,
        )

        dashboard.show_duplicate_results({
            "status": "New",
            "matches": [],
        })

        assert "No qualifying historical match identified." in calls

    def test_related_status_displays_info(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "info",
            lambda value: calls.append(value),
        )

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "write",
            lambda *args, **kwargs: None,
        )

        dashboard.show_duplicate_results({
            "status": "Related",
            "matches": [],
        })

        assert "Related Historical Bug Reports Found" in calls

    def test_invalid_matches_are_handled(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "caption",
            lambda value: calls.append(value),
        )

        monkeypatch.setattr(
            dashboard.st,
            "write",
            lambda *args, **kwargs: None,
        )

        dashboard.show_duplicate_results({
            "status": "New",
            "matches": "invalid",
        })

        assert any(
            "No candidate reports" in message
            for message in calls
        )


# =========================================================
# DASHBOARD PAGE
# =========================================================

class TestDashboardPage:

    def test_apply_dashboard_styles_calls_markdown(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: calls.append(args),
        )

        dashboard.apply_dashboard_styles()

        assert len(calls) == 1
        assert "<style>" in calls[0][0]

    def test_empty_dashboard_displays_information_message(
        self,
        monkeypatch,
    ):
        messages = []

        monkeypatch.setattr(
            dashboard,
            "apply_dashboard_styles",
            lambda: None,
        )

        monkeypatch.setattr(
            dashboard,
            "get_all_bug_reports",
            lambda: [],
        )

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "info",
            lambda message: messages.append(message),
        )

        dashboard.show_dashboard()

        assert messages == [
            "No bug reports have been submitted yet."
        ]

    def test_empty_dashboard_does_not_load_bug_details(
        self,
        monkeypatch,
    ):
        calls = []

        monkeypatch.setattr(
            dashboard,
            "apply_dashboard_styles",
            lambda: None,
        )

        monkeypatch.setattr(
            dashboard,
            "get_all_bug_reports",
            lambda: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard.st,
            "info",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            dashboard,
            "get_bug_report_by_id",
            lambda bug_id: calls.append(bug_id),
        )

        dashboard.show_dashboard()

        assert calls == []
