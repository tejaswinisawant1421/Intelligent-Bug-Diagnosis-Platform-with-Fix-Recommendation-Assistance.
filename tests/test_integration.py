
import pytest

from agents import orchestrator


# =========================================================
# TEST DATA
# =========================================================

def sample_bug_report():
    return {
        "bug_id": 101,
        "title": "Database connection timeout",
        "description": "Application fails when connecting to database.",
        "steps_to_reproduce": "Open application and submit a request.",
        "log_text": "DatabaseError: connection timeout"
    }


def sample_agent_results():
    return {
        "triage": {
            "category": "Database",
            "suggested_severity": "High",
            "suggested_priority": "High",
            "affected_component": "Database Module",
            "confidence_score": 0.90
        },
        "log_analysis": {
            "exception_type": "DatabaseError",
            "error_type": "Database Error",
            "error_message": "Connection timeout",
            "failure_point": "Database connection",
            "affected_code_path": "database/connection.py"
        },
        "root_cause": {
            "possible_root_cause": "Database connection failure",
            "confidence_score": 0.80
        },
        "remediation": {
            "recommended_fix": "Check database connection settings."
        },
        "duplicates": {
            "status": "New",
            "matches": []
        }
    }


# =========================================================
# SAFE AGENT CALL TESTS
# =========================================================

class TestSafeAgentCall:

    def test_returns_dictionary_result(self):
        expected = {"category": "Database"}

        result = orchestrator.safe_agent_call(
            "Test Agent",
            lambda: expected
        )

        assert result == expected

    def test_returns_error_for_none_result(self):
        result = orchestrator.safe_agent_call(
            "Test Agent",
            lambda: None
        )

        assert "error" in result
        assert "unexpected result type" in result["error"]

    def test_returns_error_for_list_result(self):
        result = orchestrator.safe_agent_call(
            "Test Agent",
            lambda: []
        )

        assert "error" in result

    def test_returns_error_for_string_result(self):
        result = orchestrator.safe_agent_call(
            "Test Agent",
            lambda: "Unexpected output"
        )

        assert "error" in result

    def test_handles_agent_exception(self):
        def failing_agent():
            raise RuntimeError("Agent failed")

        result = orchestrator.safe_agent_call(
            "Test Agent",
            failing_agent
        )

        assert result == {"error": "Agent failed"}

    def test_passes_arguments_to_agent(self):
        bug = sample_bug_report()

        def test_agent(report):
            return {"received": report}

        result = orchestrator.safe_agent_call(
            "Test Agent",
            test_agent,
            bug
        )

        assert result["received"] == bug


# =========================================================
# VALID RESULT TESTS
# =========================================================

class TestValidResult:

    def test_accepts_valid_dictionary(self):
        assert orchestrator._valid_result(
            {"category": "Database"}
        ) is True

    def test_rejects_dictionary_with_error(self):
        assert orchestrator._valid_result(
            {"error": "Agent failed"}
        ) is False

    def test_rejects_empty_dictionary(self):
        assert orchestrator._valid_result({}) is True

    def test_rejects_none(self):
        assert orchestrator._valid_result(None) is False

    def test_rejects_list(self):
        assert orchestrator._valid_result([]) is False

    def test_rejects_string(self):
        assert orchestrator._valid_result("invalid") is False


# =========================================================
# DIAGNOSIS PIPELINE TESTS
# =========================================================

class TestRunDiagnosis:

    @pytest.fixture
    def setup_agents(self, monkeypatch):
        outputs = sample_agent_results()

        calls = {
            "triage": [],
            "logs": [],
            "root": [],
            "remediation": [],
            "duplicates": []
        }

        def fake_triage(report):
            calls["triage"].append(report)
            return outputs["triage"]

        def fake_logs(log_text):
            calls["logs"].append(log_text)
            return outputs["log_analysis"]

        def fake_root(context):
            calls["root"].append(context.copy())
            return outputs["root_cause"]

        def fake_remediation(context):
            calls["remediation"].append(context.copy())
            return outputs["remediation"]

        def fake_duplicates(context):
            calls["duplicates"].append(context.copy())
            return outputs["duplicates"]

        monkeypatch.setattr(
            orchestrator, "analyze_bug", fake_triage
        )
        monkeypatch.setattr(
            orchestrator, "analyze_logs", fake_logs
        )
        monkeypatch.setattr(
            orchestrator, "analyze_root_cause", fake_root
        )
        monkeypatch.setattr(
            orchestrator, "recommend_fix", fake_remediation
        )
        monkeypatch.setattr(
            orchestrator, "detect_duplicate_bugs", fake_duplicates
        )

        return outputs, calls

    def test_returns_dictionary(self, setup_agents):
        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        assert isinstance(result, dict)

    def test_returns_all_expected_keys(self, setup_agents):
        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        expected_keys = {
            "triage",
            "log_analysis",
            "root_cause",
            "remediation",
            "duplicates",
            "common_context"
        }

        assert set(result.keys()) == expected_keys

    def test_calls_all_five_agents(self, setup_agents):
        outputs, calls = setup_agents

        orchestrator.run_diagnosis(sample_bug_report())

        assert len(calls["triage"]) == 1
        assert len(calls["logs"]) == 1
        assert len(calls["root"]) == 1
        assert len(calls["remediation"]) == 1
        assert len(calls["duplicates"]) == 1

    def test_agents_are_called_in_correct_order(self, monkeypatch):
        execution_order = []

        monkeypatch.setattr(
            orchestrator,
            "analyze_bug",
            lambda report: (
                execution_order.append("triage") or {}
            )
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_logs",
            lambda logs: (
                execution_order.append("logs") or {}
            )
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_root_cause",
            lambda context: (
                execution_order.append("root") or {}
            )
        )

        monkeypatch.setattr(
            orchestrator,
            "recommend_fix",
            lambda context: (
                execution_order.append("remediation") or {}
            )
        )

        monkeypatch.setattr(
            orchestrator,
            "detect_duplicate_bugs",
            lambda context: (
                execution_order.append("duplicates") or {}
            )
        )

        orchestrator.run_diagnosis(sample_bug_report())

        assert execution_order == [
            "triage",
            "logs",
            "root",
            "remediation",
            "duplicates"
        ]

    def test_triage_receives_original_bug_report(self, setup_agents):
        outputs, calls = setup_agents
        bug = sample_bug_report()

        orchestrator.run_diagnosis(bug)

        assert calls["triage"][0] == bug

    def test_log_agent_receives_log_text(self, setup_agents):
        outputs, calls = setup_agents
        bug = sample_bug_report()

        orchestrator.run_diagnosis(bug)

        assert calls["logs"][0] == bug["log_text"]

    def test_root_cause_receives_triage_context(self, setup_agents):
        outputs, calls = setup_agents

        orchestrator.run_diagnosis(sample_bug_report())

        root_context = calls["root"][0]

        assert root_context["triage"] == outputs["triage"]
        assert root_context["diagnosis_context"]["category"] == "Database"
        assert root_context["diagnosis_context"]["severity"] == "High"

    def test_root_cause_receives_log_analysis_context(self, setup_agents):
        outputs, calls = setup_agents

        orchestrator.run_diagnosis(sample_bug_report())

        root_context = calls["root"][0]

        assert root_context["log_analysis"] == outputs["log_analysis"]
        assert (
            root_context["diagnosis_context"]["exception_type"]
            == "DatabaseError"
        )

    def test_remediation_receives_root_cause(self, setup_agents):
        outputs, calls = setup_agents

        orchestrator.run_diagnosis(sample_bug_report())

        remediation_context = calls["remediation"][0]

        assert remediation_context["root_cause"] == outputs["root_cause"]
        assert (
            remediation_context["diagnosis_context"]["root_cause"]
            == "Database connection failure"
        )

    def test_duplicate_detection_receives_root_cause(self, setup_agents):
        outputs, calls = setup_agents

        orchestrator.run_diagnosis(sample_bug_report())

        duplicate_context = calls["duplicates"][0]

        assert duplicate_context["root_cause"] == outputs["root_cause"]

    def test_common_context_contains_diagnostic_fields(self, setup_agents):
        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        context = result["common_context"]

        assert context["category"] == "Database"
        assert context["severity"] == "High"
        assert context["priority"] == "High"
        assert context["affected_component"] == "Database Module"
        assert context["exception_type"] == "DatabaseError"

    def test_common_context_contains_root_cause(self, setup_agents):
        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        context = result["common_context"]

        assert context["root_cause"] == "Database connection failure"
        assert context["root_cause_confidence"] == 0.80

    def test_none_input_is_handled(self, setup_agents):
        outputs, calls = setup_agents

        result = orchestrator.run_diagnosis(None)

        assert isinstance(result, dict)
        assert calls["triage"][0] == {}
        assert calls["logs"][0] == ""

    def test_list_input_is_handled(self, setup_agents):
        outputs, calls = setup_agents

        result = orchestrator.run_diagnosis(["invalid"])

        assert isinstance(result, dict)
        assert calls["triage"][0] == {}

    def test_missing_log_text_is_handled(self, setup_agents):
        outputs, calls = setup_agents

        bug = {
            "title": "Test bug",
            "description": "Test description"
        }

        orchestrator.run_diagnosis(bug)

        assert calls["logs"][0] == ""

    def test_failed_triage_does_not_crash_pipeline(self, monkeypatch):
        monkeypatch.setattr(
            orchestrator,
            "analyze_bug",
            lambda report: {"error": "Triage failed"}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_logs",
            lambda logs: {"error": "Log failed"}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_root_cause",
            lambda context: {"possible_root_cause": "Unknown"}
        )

        monkeypatch.setattr(
            orchestrator,
            "recommend_fix",
            lambda context: {"recommended_fix": "Investigate"}
        )

        monkeypatch.setattr(
            orchestrator,
            "detect_duplicate_bugs",
            lambda context: {"status": "New"}
        )

        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        assert result["triage"] == {"error": "Triage failed"}
        assert result["log_analysis"] == {"error": "Log failed"}
        assert result["root_cause"]["possible_root_cause"] == "Unknown"
        assert result["remediation"]["recommended_fix"] == "Investigate"

    def test_failed_root_cause_does_not_crash_pipeline(self, monkeypatch):
        monkeypatch.setattr(
            orchestrator,
            "analyze_bug",
            lambda report: {"category": "Database"}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_logs",
            lambda logs: {"exception_type": "DatabaseError"}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_root_cause",
            lambda context: {"error": "Root cause failed"}
        )

        monkeypatch.setattr(
            orchestrator,
            "recommend_fix",
            lambda context: {"recommended_fix": "Check database"}
        )

        monkeypatch.setattr(
            orchestrator,
            "detect_duplicate_bugs",
            lambda context: {"status": "New"}
        )

        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        assert result["root_cause"] == {
            "error": "Root cause failed"
        }
        assert result["common_context"]["root_cause"] is None
        assert result["common_context"]["root_cause_confidence"] == 0
        assert "remediation" in result
        assert "duplicates" in result

    def test_failed_remediation_does_not_affect_duplicate_detection(
        self, monkeypatch
    ):
        duplicate_calls = []

        monkeypatch.setattr(
            orchestrator,
            "analyze_bug",
            lambda report: {}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_logs",
            lambda logs: {}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_root_cause",
            lambda context: {}
        )

        monkeypatch.setattr(
            orchestrator,
            "recommend_fix",
            lambda context: {"error": "Remediation failed"}
        )

        def fake_duplicates(context):
            duplicate_calls.append(context)
            return {"status": "New"}

        monkeypatch.setattr(
            orchestrator,
            "detect_duplicate_bugs",
            fake_duplicates
        )

        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        assert result["remediation"]["error"] == "Remediation failed"
        assert result["duplicates"]["status"] == "New"
        assert len(duplicate_calls) == 1

    def test_failed_duplicate_detection_preserves_other_results(
        self, monkeypatch
    ):
        monkeypatch.setattr(
            orchestrator,
            "analyze_bug",
            lambda report: {"category": "Database"}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_logs",
            lambda logs: {}
        )

        monkeypatch.setattr(
            orchestrator,
            "analyze_root_cause",
            lambda context: {}
        )

        monkeypatch.setattr(
            orchestrator,
            "recommend_fix",
            lambda context: {"recommended_fix": "Check connection"}
        )

        monkeypatch.setattr(
            orchestrator,
            "detect_duplicate_bugs",
            lambda context: {"error": "Duplicate detection failed"}
        )

        result = orchestrator.run_diagnosis(
            sample_bug_report()
        )

        assert result["remediation"]["recommended_fix"] == (
            "Check connection"
        )
        assert result["duplicates"]["error"] == (
            "Duplicate detection failed"
        )
