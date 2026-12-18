
import pytest
from unittest.mock import patch

from agents.orchestrator import (
    safe_agent_call,
    _valid_result,
    run_diagnosis
)


# =========================================================
# SAFE AGENT CALL TESTS
# =========================================================

class TestSafeAgentCall:

    def test_successful_agent_call(self):
        def sample_agent(data):
            return {"status": "success"}

        result = safe_agent_call(
            "Sample Agent",
            sample_agent,
            {}
        )

        assert result == {"status": "success"}

    def test_agent_exception_is_handled(self):
        def failing_agent(data):
            raise ValueError("Agent failed")

        result = safe_agent_call(
            "Sample Agent",
            failing_agent,
            {}
        )

        assert result == {"error": "Agent failed"}

    def test_unexpected_result_type_is_handled(self):
        def invalid_agent(data):
            return "invalid result"

        result = safe_agent_call(
            "Sample Agent",
            invalid_agent,
            {}
        )

        assert "error" in result
        assert "unexpected result type" in result["error"]

    def test_none_result_is_handled(self):
        def invalid_agent(data):
            return None

        result = safe_agent_call(
            "Sample Agent",
            invalid_agent,
            {}
        )

        assert "error" in result

    def test_list_result_is_handled(self):
        def invalid_agent(data):
            return [1, 2, 3]

        result = safe_agent_call(
            "Sample Agent",
            invalid_agent,
            {}
        )

        assert "error" in result


# =========================================================
# VALID RESULT TESTS
# =========================================================

class TestValidResult:

    def test_valid_dictionary(self):
        assert _valid_result({"status": "success"}) is True

    def test_empty_dictionary_is_valid(self):
        assert _valid_result({}) is True

    def test_error_dictionary_is_invalid(self):
        assert _valid_result({"error": "Failed"}) is False

    def test_none_is_invalid(self):
        assert _valid_result(None) is False

    def test_list_is_invalid(self):
        assert _valid_result([]) is False

    def test_string_is_invalid(self):
        assert _valid_result("success") is False


# =========================================================
# ORCHESTRATOR SUCCESSFUL EXECUTION TESTS
# =========================================================

class TestRunDiagnosis:

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_all_agents_are_called(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {"category": "Database"}
        mock_logs.return_value = {"error_type": "DatabaseError"}
        mock_root.return_value = {"possible_root_cause": "Connection failure"}
        mock_remediation.return_value = {"recommended_fix": "Check connection"}
        mock_duplicates.return_value = {"status": "New"}

        result = run_diagnosis({
            "title": "Database timeout",
            "description": "Database connection failed",
            "log_text": "DatabaseError"
        })

        mock_triage.assert_called_once()
        mock_logs.assert_called_once()
        mock_root.assert_called_once()
        mock_remediation.assert_called_once()
        mock_duplicates.assert_called_once()

        assert "triage" in result
        assert "log_analysis" in result
        assert "root_cause" in result
        assert "remediation" in result
        assert "duplicates" in result
        assert "common_context" in result

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_output_contains_all_expected_keys(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {"category": "Authentication"}
        mock_logs.return_value = {"error_type": "AuthError"}
        mock_root.return_value = {"possible_root_cause": "Invalid credentials"}
        mock_remediation.return_value = {"recommended_fix": "Check credentials"}
        mock_duplicates.return_value = {"status": "New"}

        result = run_diagnosis({"title": "Login failure"})

        expected_keys = {
            "triage",
            "log_analysis",
            "root_cause",
            "remediation",
            "duplicates",
            "common_context"
        }

        assert set(result.keys()) == expected_keys

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_triage_receives_original_bug_report(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        bug_report = {
            "title": "Payment failure",
            "description": "Payment request failed"
        }

        mock_triage.return_value = {"category": "Payment"}
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        run_diagnosis(bug_report)

        mock_triage.assert_called_once_with(bug_report)

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_log_analysis_receives_log_text(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        run_diagnosis({
            "title": "API failure",
            "log_text": "HTTP 500 Internal Server Error"
        })

        mock_logs.assert_called_once_with(
            "HTTP 500 Internal Server Error"
        )


# =========================================================
# SHARED DIAGNOSTIC CONTEXT TESTS
# =========================================================

class TestDiagnosisContext:

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_triage_and_logs_are_shared_with_root_agent(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        triage_data = {
            "suggested_severity": "High",
            "suggested_priority": "P1",
            "category": "Database",
            "affected_component": "Database Module",
            "confidence_score": 0.90
        }

        log_data = {
            "exception_type": "DatabaseError",
            "error_type": "Database Connection Error",
            "error_message": "Connection timeout",
            "failure_point": "Database connection",
            "affected_code_path": "database/connection.py"
        }

        mock_triage.return_value = triage_data
        mock_logs.return_value = log_data
        mock_root.return_value = {
            "possible_root_cause": "Connection pool exhausted",
            "confidence_score": 0.80
        }
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        run_diagnosis({"title": "Database timeout"})

        root_input = mock_root.call_args[0][0]

        assert root_input["triage"] == triage_data
        assert root_input["log_analysis"] == log_data

        assert root_input["diagnosis_context"]["severity"] == "High"
        assert root_input["diagnosis_context"]["priority"] == "P1"
        assert root_input["diagnosis_context"]["category"] == "Database"
        assert root_input["diagnosis_context"]["exception_type"] == "DatabaseError"
        assert root_input["diagnosis_context"]["error_message"] == "Connection timeout"

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_root_cause_is_shared_with_remediation(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        root_data = {
            "possible_root_cause": "Database connection pool exhausted",
            "confidence_score": 0.85
        }

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.return_value = root_data
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        run_diagnosis({"title": "Database timeout"})

        remediation_input = mock_remediation.call_args[0][0]

        assert remediation_input["root_cause"] == root_data
        assert (
            remediation_input["diagnosis_context"]["root_cause"]
            == "Database connection pool exhausted"
        )
        assert (
            remediation_input["diagnosis_context"]["root_cause_confidence"]
            == 0.85
        )

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_common_context_is_returned(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {"category": "Payment"}
        mock_logs.return_value = {"error_type": "PaymentError"}
        mock_root.return_value = {
            "possible_root_cause": "Payment gateway unavailable",
            "confidence_score": 0.75
        }
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        result = run_diagnosis({"title": "Payment failure"})

        context = result["common_context"]

        assert context["category"] == "Payment"
        assert context["error_type"] == "PaymentError"
        assert context["root_cause"] == "Payment gateway unavailable"
        assert context["root_cause_confidence"] == 0.75


# =========================================================
# FAILURE HANDLING TESTS
# =========================================================

class TestOrchestratorFailureHandling:

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_triage_failure_does_not_stop_pipeline(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.side_effect = Exception("Triage unavailable")
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        result = run_diagnosis({"title": "Login failure"})

        assert "error" in result["triage"]
        mock_logs.assert_called_once()
        mock_root.assert_called_once()
        mock_remediation.assert_called_once()
        mock_duplicates.assert_called_once()

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_log_failure_does_not_stop_pipeline(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {"category": "Database"}
        mock_logs.side_effect = Exception("Log analysis failed")
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        result = run_diagnosis({"title": "Database failure"})

        assert "error" in result["log_analysis"]
        mock_root.assert_called_once()
        mock_remediation.assert_called_once()
        mock_duplicates.assert_called_once()

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_root_cause_failure_does_not_stop_pipeline(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.side_effect = Exception("Root cause failed")
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        result = run_diagnosis({"title": "Server error"})

        assert "error" in result["root_cause"]
        mock_remediation.assert_called_once()
        mock_duplicates.assert_called_once()

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_remediation_failure_does_not_stop_pipeline(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.side_effect = Exception("Remediation failed")
        mock_duplicates.return_value = {}

        result = run_diagnosis({"title": "API error"})

        assert "error" in result["remediation"]
        mock_duplicates.assert_called_once()

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_duplicate_failure_does_not_crash_pipeline(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.side_effect = Exception("Duplicate detection failed")

        result = run_diagnosis({"title": "API error"})

        assert "error" in result["duplicates"]
        assert "common_context" in result

    @pytest.mark.parametrize(
        "invalid_input",
        [None, [], 123, "invalid input"]
    )
    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_invalid_input_is_handled(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates,
        invalid_input
    ):

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        result = run_diagnosis(invalid_input)

        assert isinstance(result, dict)
        assert "triage" in result
        assert "duplicates" in result

        mock_triage.assert_called_once_with({})

    @patch("agents.orchestrator.detect_duplicate_bugs")
    @patch("agents.orchestrator.recommend_fix")
    @patch("agents.orchestrator.analyze_root_cause")
    @patch("agents.orchestrator.analyze_logs")
    @patch("agents.orchestrator.analyze_bug")
    def test_missing_log_text_uses_empty_string(
        self,
        mock_triage,
        mock_logs,
        mock_root,
        mock_remediation,
        mock_duplicates
    ):

        mock_triage.return_value = {}
        mock_logs.return_value = {}
        mock_root.return_value = {}
        mock_remediation.return_value = {}
        mock_duplicates.return_value = {}

        run_diagnosis({"title": "Missing log"})

        mock_logs.assert_called_once_with("")
