
import pytest

from agents.remediation_agent import (
    recommend_fix,
    extract_field,
    is_actionable_resolution,
)


# ---------------------------------------------------------
# Mock historical retrieval
# ---------------------------------------------------------

@pytest.fixture
def mock_retrieval(monkeypatch):
    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        lambda query, top_k=3: []
    )


# ---------------------------------------------------------
# 1. Field extraction tests
# ---------------------------------------------------------

def test_extract_title():
    document = "Title: Login Failure\nResolution: Reset credentials"

    assert extract_field(document, "Title") == "Login Failure"


def test_extract_resolution_case_insensitive():
    document = "resolution: Restart the service"

    assert extract_field(document, "Resolution") == "Restart the service"


def test_extract_component():
    document = "Component: Database Module"

    assert extract_field(document, "Component") == "Database Module"


def test_extract_missing_field():
    assert extract_field("Title: Sample Bug", "Resolution") == "Not available"


def test_extract_field_empty_document():
    assert extract_field("", "Title") == "Not available"


# ---------------------------------------------------------
# 2. Actionable resolution tests
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "resolution",
    [
        "",
        "DUPLICATE",
        "WONTFIX",
        "WORKSFORME",
        "MOVED",
        "INVALID",
        "NOT AVAILABLE",
        "  duplicate  ",
    ]
)
def test_non_actionable_resolutions(resolution):
    assert is_actionable_resolution(resolution) is False


@pytest.mark.parametrize(
    "resolution",
    [
        "Restart the database",
        "Update authentication configuration",
        "Fix the API validation logic",
        "Apply the latest patch"
    ]
)
def test_actionable_resolutions(resolution):
    assert is_actionable_resolution(resolution) is True


def test_none_resolution_is_not_actionable():
    assert is_actionable_resolution(None) is False


# ---------------------------------------------------------
# 3. Problem classification tests
# ---------------------------------------------------------

def test_json_parsing_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "Invalid JSON response",
        "log_analysis": {
            "error_type": "JSON Parsing Error",
            "exception_type": "JSONDecodeError"
        }
    })

    assert result["problem"] == "JSON Parsing Failure"
    assert "JSON" in result["recommended_fix"]


def test_database_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    assert result["problem"] == "Database Connectivity or Query Failure"


def test_payment_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "Payment transaction failed",
        "triage": {"category": "Payment Gateway"}
    })

    assert result["problem"] == "Payment Gateway or Transaction Failure"


def test_authentication_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "Authentication failed",
        "triage": {"category": "Authentication"}
    })

    assert result["problem"] == "Authentication or Authorization Failure"


def test_file_handling_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "File upload failed",
        "triage": {"category": "File Handling"}
    })

    assert result["problem"] == "File Processing or Validation Failure"


def test_performance_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "Application response timeout",
        "log_analysis": {
            "error_type": "Performance Error"
        }
    })

    assert result["problem"] == "Performance or Operation Timeout"


def test_server_error_recommendation(mock_retrieval):
    result = recommend_fix({
        "title": "Internal server error 500"
    })

    assert result["problem"] == "Backend Server Error"


def test_unclassified_application_issue(mock_retrieval):
    result = recommend_fix({
        "title": "Unexpected application behavior",
        "description": "The application behaves incorrectly"
    })

    assert result["problem"] == "Unclassified Application Issue"


def test_json_signature_priority_over_database(mock_retrieval):
    result = recommend_fix({
        "title": "Database returned malformed JSON",
        "triage": {"category": "Database"},
        "log_analysis": {
            "error_type": "JSON Parsing Error"
        }
    })

    assert result["problem"] == "JSON Parsing Failure"


# ---------------------------------------------------------
# 4. Structured input tests
# ---------------------------------------------------------

def test_error_type_from_diagnosis_context(mock_retrieval):
    result = recommend_fix({
        "title": "Payment issue",
        "diagnosis_context": {
            "error_type": "Payment Gateway Error"
        }
    })

    assert result["problem"] == "Payment Gateway or Transaction Failure"


def test_root_cause_from_root_analysis(mock_retrieval):
    result = recommend_fix({
        "title": "Database issue",
        "triage": {"category": "Database"},
        "root_cause": {
            "possible_root_cause": "Database connectivity failure",
            "confidence_score": 0.75
        }
    })

    assert result["root_cause_hypothesis"] == "Database connectivity failure"
    assert result["root_cause_confidence"] == 0.75


def test_root_cause_from_diagnosis_context(mock_retrieval):
    result = recommend_fix({
        "title": "Database issue",
        "diagnosis_context": {
            "root_cause": "Connection pool exhaustion",
            "root_cause_confidence": 0.65
        }
    })

    assert result["root_cause_hypothesis"] == "Connection pool exhaustion"
    assert result["root_cause_confidence"] == 0.65


def test_root_analysis_takes_priority_over_context(mock_retrieval):
    result = recommend_fix({
        "title": "Database issue",
        "root_cause": {
            "possible_root_cause": "Root analysis finding",
            "confidence_score": 0.80
        },
        "diagnosis_context": {
            "root_cause": "Context finding",
            "root_cause_confidence": 0.60
        }
    })

    assert result["root_cause_hypothesis"] == "Root analysis finding"
    assert result["root_cause_confidence"] == 0.80


def test_invalid_nested_inputs_are_handled(mock_retrieval):
    result = recommend_fix({
        "title": "Unknown issue",
        "triage": "invalid",
        "log_analysis": ["invalid"],
        "diagnosis_context": "invalid",
        "root_cause": "invalid"
    })

    assert result["problem"] == "Unclassified Application Issue"


# ---------------------------------------------------------
# 5. Invalid input tests
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "bug",
    [None, "", 123, [], "invalid input"]
)
def test_invalid_bug_report(mock_retrieval, bug):
    result = recommend_fix(bug)

    assert isinstance(result, dict)
    assert result["problem"] == "Unclassified Application Issue"


def test_empty_bug_report(mock_retrieval):
    result = recommend_fix({})

    assert result["problem"] == "Unclassified Application Issue"


# ---------------------------------------------------------
# 6. Historical retrieval tests
# ---------------------------------------------------------

def test_historical_evidence_extraction(monkeypatch):
    historical_bugs = [
        {
            "bug_id": 101,
            "source": "Historical Database",
            "document": (
                "Title: Database Connection Failure\n"
                "Component: Database Module\n"
                "Resolution: Restart database service"
            ),
            "severity": "High",
            "status": "Resolved",
            "distance": 0.25678
        }
    ]

    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        lambda query, top_k=3: historical_bugs
    )

    result = recommend_fix({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    evidence = result["historical_evidence"]

    assert len(evidence) == 1
    assert evidence[0]["bug_id"] == 101
    assert evidence[0]["title"] == "Database Connection Failure"
    assert evidence[0]["component"] == "Database Module"
    assert evidence[0]["resolution"] == "Restart database service"
    assert evidence[0]["severity"] == "High"
    assert evidence[0]["status"] == "Resolved"
    assert evidence[0]["distance"] == 0.2568


def test_actionable_historical_fix_is_collected(monkeypatch):
    historical_bugs = [
        {
            "bug_id": 201,
            "document": (
                "Title: Login Failure\n"
                "Component: Authentication Module\n"
                "Resolution: Update authentication configuration"
            )
        }
    ]

    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        lambda query, top_k=3: historical_bugs
    )

    result = recommend_fix({
        "title": "Authentication failed",
        "triage": {"category": "Authentication"}
    })

    assert len(result["historical_fixes"]) == 1
    assert result["historical_fixes"][0]["bug_id"] == 201
    assert result["historical_fixes"][0]["historical_resolution"] == (
        "Update authentication configuration"
    )


def test_non_actionable_historical_fix_is_excluded(monkeypatch):
    historical_bugs = [
        {
            "bug_id": 202,
            "document": (
                "Title: Duplicate Login Bug\n"
                "Resolution: DUPLICATE"
            )
        }
    ]

    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        lambda query, top_k=3: historical_bugs
    )

    result = recommend_fix({
        "title": "Authentication failed",
        "triage": {"category": "Authentication"}
    })

    assert len(result["historical_evidence"]) == 1
    assert result["historical_fixes"] == []


def test_invalid_historical_records_are_ignored(monkeypatch):
    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        lambda query, top_k=3: [
            None,
            "invalid record",
            {"document": "Title: Valid Historical Bug"}
        ]
    )

    result = recommend_fix({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert len(result["historical_evidence"]) == 1
    assert result["historical_evidence"][0]["title"] == (
        "Valid Historical Bug"
    )


def test_retrieval_exception_is_handled(monkeypatch):
    def failing_retrieval(query, top_k=3):
        raise RuntimeError("ChromaDB unavailable")

    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        failing_retrieval
    )

    result = recommend_fix({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert result["problem"] == "Database Connectivity or Query Failure"
    assert result["historical_evidence"] == []
    assert result["historical_fixes"] == []
    assert result["similar_historical_bugs"] == []


def test_non_list_retrieval_result_is_handled(monkeypatch):
    monkeypatch.setattr(
        "agents.remediation_agent.retrieve_similar_bugs",
        lambda query, top_k=3: "invalid result"
    )

    result = recommend_fix({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert result["historical_evidence"] == []
    assert result["historical_fixes"] == []


# ---------------------------------------------------------
# 7. Confidence score tests
# ---------------------------------------------------------

def test_confidence_score_range(mock_retrieval):
    result = recommend_fix({
        "title": "Database timeout",
        "log_text": "Database connection timeout",
        "triage": {"category": "Database"},
        "log_analysis": {
            "error_type": "Database Error",
            "exception_type": "OperationalError",
            "error_message": "Connection timed out"
        },
        "root_cause": {
            "possible_root_cause": "Database connectivity failure"
        }
    })

    assert 0 <= result["confidence_score"] <= 0.85


def test_structured_evidence_increases_confidence(mock_retrieval):
    basic = recommend_fix({
        "title": "Database issue",
        "triage": {"category": "Database"}
    })

    detailed = recommend_fix({
        "title": "Database issue",
        "log_text": "Connection timeout",
        "triage": {"category": "Database"},
        "log_analysis": {
            "error_type": "Database Error",
            "exception_type": "OperationalError"
        },
        "root_cause": {
            "possible_root_cause": "Database connection failure"
        }
    })

    assert detailed["confidence_score"] > basic["confidence_score"]


# ---------------------------------------------------------
# 8. Recommendation output tests
# ---------------------------------------------------------

def test_output_structure(mock_retrieval):
    result = recommend_fix({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    expected_keys = {
        "problem",
        "recommended_fix",
        "steps",
        "code_example",
        "root_cause_hypothesis",
        "root_cause_confidence",
        "confidence_score",
        "reasoning",
        "recommendation_source",
        "historical_evidence",
        "historical_fixes",
        "similar_historical_bugs"
    }

    assert set(result.keys()) == expected_keys


def test_recommendation_fields_are_populated(mock_retrieval):
    result = recommend_fix({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    assert result["recommended_fix"]
    assert result["steps"]
    assert isinstance(result["steps"], list)
    assert result["code_example"]
    assert result["reasoning"]
    assert result["recommendation_source"]


def test_similar_bug_fields_are_lists(mock_retrieval):
    result = recommend_fix({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert isinstance(result["historical_evidence"], list)
    assert isinstance(result["historical_fixes"], list)
    assert isinstance(result["similar_historical_bugs"], list)


def test_json_code_example_is_generated(mock_retrieval):
    result = recommend_fix({
        "title": "Malformed JSON",
        "log_analysis": {
            "error_type": "JSON Parsing Error"
        }
    })

    assert "json.load" in result["code_example"]
    assert "JSONDecodeError" in result["code_example"]


def test_database_steps_are_generated(mock_retrieval):
    result = recommend_fix({
        "title": "Database connection failure",
        "triage": {"category": "Database"}
    })

    assert len(result["steps"]) >= 5
    assert any("database" in step.lower() for step in result["steps"])
