
import pytest
from contextlib import nullcontext
from unittest.mock import MagicMock

import app.submission as submission


# =========================================================
# TEST HELPERS
# =========================================================

def create_mock_streamlit(
    submitted=False,
    title="",
    description="",
    steps="",
    log_text="",
    uploaded_file=None
):
    """Create a lightweight mock of the Streamlit interface."""

    ui = MagicMock()

    ui.form.return_value = nullcontext()
    ui.spinner.return_value = nullcontext()
    ui.expander.return_value = nullcontext()

    ui.columns.return_value = [
        nullcontext(),
        nullcontext()
    ]

    ui.tabs.return_value = [
        nullcontext(),
        nullcontext(),
        nullcontext(),
        nullcontext(),
        nullcontext()
    ]

    ui.form_submit_button.return_value = submitted

    def text_input_side_effect(label, **kwargs):
        if label == "Bug Title":
            return title
        return ""

    def text_area_side_effect(label, **kwargs):
        values = {
            "Bug Description": description,
            "Steps to Reproduce (Optional)": steps,
            "Paste Error Logs or Stack Trace (Optional)": log_text
        }
        return values.get(label, "")

    ui.text_input.side_effect = text_input_side_effect
    ui.text_area.side_effect = text_area_side_effect
    ui.file_uploader.return_value = uploaded_file

    return ui


class MockUploadedFile:

    def __init__(
        self,
        content=b"Sample error log",
        size=None
    ):
        self.content = content
        self.size = size if size is not None else len(content)

    def getvalue(self):
        return self.content


# =========================================================
# COMMON HELPER TESTS
# =========================================================

class TestSafeValue:

    def test_returns_original_value(self):
        assert submission.safe_value("Database Error") == "Database Error"

    def test_none_returns_fallback(self):
        assert submission.safe_value(None) == "Not available"

    def test_empty_string_returns_fallback(self):
        assert submission.safe_value("") == "Not available"

    def test_whitespace_returns_fallback(self):
        assert submission.safe_value("   ") == "Not available"

    def test_custom_fallback(self):
        assert submission.safe_value(None, "Unknown") == "Unknown"

    def test_numeric_zero_is_preserved(self):
        assert submission.safe_value(0) == 0


class TestShowAgentError:

    def test_returns_true_for_agent_error(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        result = submission.show_agent_error(
            {"error": "Retrieval failed"},
            "Root Cause Agent"
        )

        assert result is True
        ui.warning.assert_called_once()

    def test_returns_false_without_error(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        result = submission.show_agent_error(
            {"category": "Database"},
            "Triage Agent"
        )

        assert result is False
        ui.warning.assert_not_called()

    def test_returns_false_for_non_dict(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        assert submission.show_agent_error(
            "Invalid result",
            "Triage Agent"
        ) is False


class TestShowConfidence:

    def test_displays_confidence_when_available(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        submission.show_confidence("Confidence", 0.85)

        ui.metric.assert_called_once_with("Confidence", 0.85)

    def test_does_not_display_none_confidence(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        submission.show_confidence("Confidence", None)

        ui.metric.assert_not_called()

    def test_displays_zero_confidence(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        submission.show_confidence("Confidence", 0)

        ui.metric.assert_called_once_with("Confidence", 0)


class TestNormalizeStatus:

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("Duplicate", "duplicate"),
            ("POTENTIAL DUPLICATE", "potential duplicate"),
            ("Related", "related"),
            ("New", "new"),
            ("Unable to Compare", "unable to compare"),
            ("potential_duplicate", "potential duplicate"),
            ("unable-to-compare", "unable to compare"),
            ("  Resolved  ", "resolved"),
            ("", "unknown"),
            (None, "unknown"),
            ("  Multiple   Spaces  ", "multiple spaces")
        ]
    )
    def test_normalizes_status(self, value, expected):
        assert submission.normalize_status(value) == expected


# =========================================================
# HISTORICAL EVIDENCE TESTS
# =========================================================

class TestHistoricalEvidence:

    def test_empty_evidence(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        submission.show_historical_evidence([])

        ui.info.assert_called_once_with(
            "No supporting historical evidence available."
        )

    def test_invalid_evidence(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        submission.show_historical_evidence("invalid")

        ui.info.assert_called_once()

    def test_displays_valid_evidence(self, monkeypatch):
        ui = MagicMock()
        ui.expander.return_value = nullcontext()
        monkeypatch.setattr(submission, "st", ui)

        evidence = [
            {
                "bug_id": 12,
                "title": "Database timeout",
                "source": "Eclipse",
                "component": "Database",
                "resolution": "Increase connection timeout",
                "severity": "High",
                "status": "Resolved",
                "distance": 0.12345
            }
        ]

        submission.show_historical_evidence(evidence)

        ui.expander.assert_called_once_with(
            "Historical Record 1 Â· 12"
        )

        ui.write.assert_any_call(
            "**Title:**",
            "Database timeout"
        )

        ui.write.assert_any_call(
            "**ChromaDB Distance:**",
            0.1235
        )

    def test_skips_non_dictionary_records(self, monkeypatch):
        ui = MagicMock()
        monkeypatch.setattr(submission, "st", ui)

        submission.show_historical_evidence(
            ["invalid", None, 123]
        )

        ui.expander.assert_not_called()


    @pytest.mark.parametrize(
        "distance",
        ["invalid", None]
    )
    def test_handles_invalid_or_missing_distance(
        self,
        monkeypatch,
        distance
    ):
        ui = MagicMock()
        ui.expander.return_value = nullcontext()
        monkeypatch.setattr(submission, "st", ui)

        evidence = [
            {
                "bug_id": 1,
                "title": "Database Error",
                "distance": distance
            }
        ]

        submission.show_historical_evidence(evidence)

        if distance == "invalid":
            ui.write.assert_any_call(
                "**ChromaDB Distance:**",
                "invalid"
            )
        else:
            assert not any(
                call.args
                and call.args[0] == "**ChromaDB Distance:**"
                for call in ui.write.call_args_list
            )


# =========================================================
# AGENT RESULT DISPLAY TESTS
# =========================================================

class TestAgentResultDisplays:

    def setup_method(self):
        self.ui = MagicMock()
        self.ui.columns.return_value = [
            nullcontext(),
            nullcontext()
        ]
        self.ui.expander.return_value = nullcontext()

    def test_triage_displays_valid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_triage_results({
            "category": "Database",
            "suggested_severity": "High",
            "suggested_priority": "P1",
            "affected_component": "Database Module",
            "confidence_score": 0.9,
            "reasoning": "Database timeout detected"
        })

        self.ui.metric.assert_any_call("Category", "Database")
        self.ui.metric.assert_any_call("Severity", "High")
        self.ui.metric.assert_any_call("Priority", "P1")

    def test_triage_handles_agent_error(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_triage_results({
            "error": "Triage failed"
        })

        self.ui.warning.assert_called_once()
        self.ui.columns.assert_not_called()

    def test_triage_handles_invalid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_triage_results(None)

        self.ui.warning.assert_called_once_with(
            "Triage results are unavailable."
        )

    def test_log_analysis_displays_valid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_log_results({
            "error_detected": True,
            "error_type": "Database Error",
            "exception_type": "DatabaseError",
            "error_message": "Connection timeout",
            "confidence_score": 0.9,
            "failure_point": {},
            "affected_code_path": [],
            "status_codes": [500],
            "error_lines": ["DatabaseError"],
            "suggestion": "Check database connection"
        })

        self.ui.metric.assert_any_call("Error Detected", "Yes")
        self.ui.write.assert_any_call(
            "**Exception Type:**",
            "DatabaseError"
        )

    def test_log_analysis_handles_agent_error(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_log_results({
            "error": "Log analysis failed"
        })

        self.ui.warning.assert_called_once()

    def test_log_analysis_handles_invalid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_log_results(None)

        self.ui.warning.assert_called_once_with(
            "Log analysis results are unavailable."
        )


    def test_root_cause_displays_valid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        root_cause = {
            "possible_root_cause": "Database connection failure",
            "explanation": "The connection timed out.",
            "confidence_score": 0.8,
            "recommendation": "Check database configuration",
            "reasoning": "Historical evidence supports this cause",
            "supporting_evidence": []
        }

        submission.show_root_cause_results(root_cause)

        self.ui.info.assert_any_call(
        "Database connection failure"
    )

        self.ui.info.assert_any_call(
        "No supporting historical evidence available."
)


    def test_root_cause_handles_invalid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_root_cause_results(None)

        self.ui.warning.assert_called_once_with(
            "Root cause results are unavailable."
        )

    def test_remediation_displays_valid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_remediation_results({
            "problem": "Database connection timeout",
            "recommended_fix": "Increase connection timeout",
            "confidence_score": 0.85,
            "recommendation_source": "Historical evidence",
            "steps": [
                "Check database availability",
                "Review timeout configuration"
            ],
            "code_example": "timeout = 30",
            "reasoning": "Similar historical issues were resolved",
            "historical_fixes": [
                {
                    "bug_id": 10,
                    "historical_resolution": "Updated timeout"
                },
                "Manual fix"
            ],
            "historical_evidence": []
        })

        self.ui.success.assert_any_call(
            "Increase connection timeout"
        )

        self.ui.code.assert_called_once_with(
            "timeout = 30",
            language="python"
        )

    def test_remediation_handles_agent_error(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_remediation_results({
            "error": "Remediation failed"
        })

        self.ui.warning.assert_called_once()

    def test_remediation_handles_invalid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_remediation_results(None)

        self.ui.warning.assert_called_once_with(
            "Remediation results are unavailable."
        )

    @pytest.mark.parametrize(
        "status, expected_method",
        [
            ("duplicate", "warning"),
            ("potential duplicate", "warning"),
            ("possible duplicate", "warning"),
            ("related", "info"),
            ("new", "success"),
            ("unable to compare", "warning"),
            ("unknown", "warning")
        ]
    )
    def test_duplicate_status_display(
        self,
        monkeypatch,
        status,
        expected_method
    ):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_duplicate_results({
            "status": status,
            "reasoning": "Comparison completed",
            "matches": []
        })

        getattr(self.ui, expected_method).assert_called()

    def test_duplicate_displays_matches(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_duplicate_results({
            "status": "duplicate",
            "reasoning": "Very similar report found",
            "matches": [
                {
                    "bug_id": 15,
                    "title": "Database timeout",
                    "component": "Database",
                    "exception": "DatabaseError",
                    "resolution": "Increase timeout",
                    "severity": "High",
                    "status": "Resolved",
                    "distance": 0.12345
                }
            ]
        })

        self.ui.expander.assert_called_once_with(
            "Historical Match 1 Â· 15"
        )

        self.ui.write.assert_any_call(
            "**ChromaDB Distance:**",
            0.1235
        )

    def test_duplicate_handles_invalid_matches(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_duplicate_results({
            "status": "new",
            "reasoning": "No matches",
            "matches": "invalid"
        })

        self.ui.info.assert_any_call(
            "No similar historical bug reports found."
        )

    def test_duplicate_handles_agent_error(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_duplicate_results({
            "error": "Duplicate detection failed"
        })

        self.ui.warning.assert_called_once()

    def test_duplicate_handles_invalid_result(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

        submission.show_duplicate_results(None)

        self.ui.warning.assert_called_once_with(
            "Duplicate detection results are unavailable."
        )


# =========================================================
# SUBMISSION FORM TESTS
# =========================================================

class TestSubmissionForm:

    def setup_method(self):
        self.ui = create_mock_streamlit()

    def patch_ui(self, monkeypatch):
        monkeypatch.setattr(submission, "st", self.ui)

    def test_form_returns_when_not_submitted(self, monkeypatch):
        self.patch_ui(monkeypatch)

        save_report = MagicMock()
        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        submission.show_submission_form()

        save_report.assert_not_called()

    def test_empty_submission_is_rejected(self, monkeypatch):
        self.ui.form_submit_button.return_value = True
        self.patch_ui(monkeypatch)

        save_report = MagicMock()
        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        submission.show_submission_form()

        self.ui.warning.assert_called_once_with(
            "Please provide at least a bug title, description, "
            "or error log."
        )

        save_report.assert_not_called()

    def test_file_larger_than_two_mb_is_rejected(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            uploaded_file=MockUploadedFile(
                content=b"large",
                size=2 * 1024 * 1024 + 1
            )
        )
        self.patch_ui(monkeypatch)

        save_report = MagicMock()
        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        submission.show_submission_form()

        self.ui.error.assert_called_once_with(
            "File size must be less than 2 MB."
        )

        save_report.assert_not_called()

    def test_exactly_two_mb_is_not_rejected_by_size_check(
        self,
        monkeypatch
    ):
        uploaded_file = MockUploadedFile(
            content=b"valid log",
            size=2 * 1024 * 1024
        )

        self.ui = create_mock_streamlit(
            submitted=True,
            uploaded_file=uploaded_file
        )
        self.patch_ui(monkeypatch)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            MagicMock(return_value=1)
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            MagicMock(return_value={"triage": {}})
        )

        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            MagicMock()
        )

        submission.show_submission_form()

        self.ui.error.assert_not_called()

    def test_uploaded_file_read_error_is_handled(self, monkeypatch):
        class BrokenFile:

            size = 10

            def getvalue(self):
                raise OSError("Cannot read file")

        self.ui = create_mock_streamlit(
            submitted=True,
            uploaded_file=BrokenFile()
        )
        self.patch_ui(monkeypatch)

        save_report = MagicMock()
        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        submission.show_submission_form()

        self.ui.error.assert_called_once()
        assert "Unable to read uploaded file" in (
            self.ui.error.call_args[0][0]
        )

        save_report.assert_not_called()

    def test_successful_submission_and_diagnosis(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            title="Database Timeout",
            description="Database connection fails",
            steps="Open dashboard",
            log_text="DatabaseError: timeout"
        )
        self.patch_ui(monkeypatch)

        save_report = MagicMock(return_value=42)

        diagnosis = {
            "triage": {
                "category": "Database"
            },
            "log_analysis": {},
            "root_cause": {},
            "remediation": {},
            "duplicates": {}
        }

        run_diagnosis = MagicMock(return_value=diagnosis)
        save_results = MagicMock()

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            run_diagnosis
        )

        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            save_results
        )

        submission.show_submission_form()

        expected_report = {
            "title": "Database Timeout",
            "description": "Database connection fails",
            "steps_to_reproduce": "Open dashboard",
            "log_text": "DatabaseError: timeout"
        }

        save_report.assert_called_once_with(expected_report)
        run_diagnosis.assert_called_once_with(expected_report)

        save_results.assert_called_once_with(
            42,
            diagnosis
        )

        self.ui.success.assert_any_call(
            "Bug report saved successfully! Bug ID: 42"
        )

        self.ui.success.assert_any_call(
            "Bug diagnosis completed and saved successfully!"
        )

    def test_uploaded_file_content_is_added_to_log(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            title="File Upload Bug",
            uploaded_file=MockUploadedFile(
                b"Traceback: DatabaseError"
            )
        )
        self.patch_ui(monkeypatch)

        save_report = MagicMock(return_value=5)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            MagicMock(return_value={})
        )

        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            MagicMock()
        )

        submission.show_submission_form()

        saved_bug = save_report.call_args[0][0]

        assert saved_bug["title"] == "File Upload Bug"
        assert "Traceback: DatabaseError" in saved_bug["log_text"]

    def test_blank_title_uses_default_title(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            description="Application crashes"
        )
        self.patch_ui(monkeypatch)

        save_report = MagicMock(return_value=7)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            save_report
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            MagicMock(return_value={})
        )

        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            MagicMock()
        )

        submission.show_submission_form()

        saved_bug = save_report.call_args[0][0]

        assert saved_bug["title"] == (
            "Bug Report from Log Submission"
        )

    def test_save_bug_report_failure_is_handled(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            title="Database Error"
        )
        self.patch_ui(monkeypatch)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            MagicMock(
                side_effect=RuntimeError("Database unavailable")
            )
        )

        run_diagnosis = MagicMock()
        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            run_diagnosis
        )

        submission.show_submission_form()

        self.ui.error.assert_called_once()
        assert "Database unavailable" in (
            self.ui.error.call_args[0][0]
        )

        run_diagnosis.assert_not_called()

    def test_non_dictionary_diagnosis_is_rejected(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            title="Invalid Diagnosis"
        )
        self.patch_ui(monkeypatch)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            MagicMock(return_value=9)
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            MagicMock(return_value="invalid result")
        )

        save_results = MagicMock()
        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            save_results
        )

        submission.show_submission_form()

        self.ui.error.assert_called_once()

        assert "did not return a valid result" in (
            self.ui.error.call_args[0][0]
        )

        save_results.assert_not_called()

    def test_diagnosis_exception_is_handled(self, monkeypatch):
        self.ui = create_mock_streamlit(
            submitted=True,
            title="Diagnosis Failure"
        )
        self.patch_ui(monkeypatch)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            MagicMock(return_value=10)
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            MagicMock(
                side_effect=RuntimeError("Agent execution failed")
            )
        )

        save_results = MagicMock()
        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            save_results
        )

        submission.show_submission_form()

        self.ui.error.assert_called_once()

        assert "Agent execution failed" in (
            self.ui.error.call_args[0][0]
        )

        save_results.assert_not_called()

    def test_save_diagnosis_results_failure_is_handled(
        self,
        monkeypatch
    ):
        self.ui = create_mock_streamlit(
            submitted=True,
            title="Database Error"
        )
        self.patch_ui(monkeypatch)

        monkeypatch.setattr(
            submission,
            "save_bug_report",
            MagicMock(return_value=11)
        )

        monkeypatch.setattr(
            submission,
            "run_diagnosis",
            MagicMock(return_value={"triage": {}})
        )

        monkeypatch.setattr(
            submission,
            "save_diagnosis_results",
            MagicMock(
                side_effect=RuntimeError("Diagnosis save failed")
            )
        )

        submission.show_submission_form()

        self.ui.error.assert_called_once()

        assert "Diagnosis save failed" in (
            self.ui.error.call_args[0][0]
        )
