
import pytest

from agents.root_cause_agent import (
    analyze_root_cause,
    extract_resolution,
)


# ---------------------------------------------------------
# Mock historical retrieval so tests do not depend on ChromaDB
# ---------------------------------------------------------

@pytest.fixture
def mock_retrieval(monkeypatch):
    def fake_retrieve(query, top_k=3):
        return []

    monkeypatch.setattr(
        "agents.root_cause_agent.retrieve_similar_bugs",
        fake_retrieve
    )


# ---------------------------------------------------------
# 1. Resolution extraction tests
# ---------------------------------------------------------

def test_extract_resolution():
    document = "Title: Login Error\nResolution: Reset user credentials"
    assert extract_resolution(document) == "Reset user credentials"


def test_extract_resolution_case_insensitive():
    document = "resolution: Restart the database"
    assert extract_resolution(document) == "Restart the database"


def test_extract_resolution_missing():
    assert extract_resolution("Title: Unknown Bug") == "Not available"


def test_extract_resolution_empty():
    assert extract_resolution("") == "Not available"


# ---------------------------------------------------------
# 2. Root cause classification tests
# ---------------------------------------------------------

def test_json_parsing_root_cause(mock_retrieval):
    bug = {
        "title": "Invalid JSON response",
        "log_analysis": {
            "error_type": "JSON Parsing Error",
            "exception_type": "JSONDecodeError"
        }
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Invalid JSON Syntax or Parsing Failure"
    )


def test_database_root_cause(mock_retrieval):
    bug = {
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Database Connectivity or Query Failure"
    )


def test_payment_root_cause(mock_retrieval):
    bug = {
        "title": "Payment transaction failed",
        "triage": {"category": "Payment Gateway"}
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Payment Gateway or Transaction Processing Failure"
    )


def test_authentication_root_cause(mock_retrieval):
    bug = {
        "title": "Authentication failure",
        "triage": {"category": "Authentication"}
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Authentication or Authorization Failure"
    )


def test_file_processing_root_cause(mock_retrieval):
    bug = {
        "title": "File upload failed",
        "triage": {"category": "File Handling"}
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "File Processing or Validation Failure"
    )


def test_performance_root_cause(mock_retrieval):
    bug = {
        "title": "Application response timeout",
        "log_analysis": {
            "error_type": "Performance Error"
        }
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Operation Timeout or Performance Bottleneck"
    )


def test_server_error_root_cause(mock_retrieval):
    bug = {
        "title": "Internal server error 500"
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Backend Application or Server Failure"
    )


def test_insufficient_evidence_root_cause(mock_retrieval):
    bug = {
        "title": "Unexpected application behavior",
        "description": "Something is not working correctly"
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Insufficient Evidence to Determine Root Cause"
    )


# ---------------------------------------------------------
# 3. Structured diagnostic input tests
# ---------------------------------------------------------

def test_error_type_from_diagnosis_context(mock_retrieval):
    bug = {
        "title": "Payment issue",
        "diagnosis_context": {
            "error_type": "Payment Gateway Error"
        }
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Payment Gateway or Transaction Processing Failure"
    )


def test_exception_type_from_diagnosis_context(mock_retrieval):
    bug = {
        "title": "Invalid response",
        "diagnosis_context": {
            "exception_type": "JSONDecodeError"
        }
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Invalid JSON Syntax or Parsing Failure"
    )


def test_json_signature_has_priority_over_database(mock_retrieval):
    bug = {
        "title": "Database returned malformed JSON",
        "triage": {"category": "Database"},
        "log_analysis": {
            "error_type": "JSON Parsing Error"
        }
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Invalid JSON Syntax or Parsing Failure"
    )


def test_invalid_nested_inputs_are_handled(mock_retrieval):
    bug = {
        "title": "Unknown issue",
        "triage": "invalid",
        "log_analysis": ["invalid"],
        "diagnosis_context": "invalid"
    }

    result = analyze_root_cause(bug)

    assert result["possible_root_cause"] == (
        "Insufficient Evidence to Determine Root Cause"
    )


# ---------------------------------------------------------
# 4. Input validation tests
# ---------------------------------------------------------

@pytest.mark.parametrize("bug", [None, "", 123, [], "invalid input"])
def test_invalid_bug_report(mock_retrieval, bug):
    result = analyze_root_cause(bug)

    assert isinstance(result, dict)
    assert result["possible_root_cause"] == (
        "Insufficient Evidence to Determine Root Cause"
    )


def test_empty_bug_report(mock_retrieval):
    result = analyze_root_cause({})

    assert result["possible_root_cause"] == (
        "Insufficient Evidence to Determine Root Cause"
    )


# ---------------------------------------------------------
# 5. Historical retrieval tests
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
            "distance": 0.25
        }
    ]

    monkeypatch.setattr(
        "agents.root_cause_agent.retrieve_similar_bugs",
        lambda query, top_k=3: historical_bugs
    )

    result = analyze_root_cause({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    evidence = result["supporting_evidence"]

    assert len(evidence) == 1
    assert evidence[0]["bug_id"] == 101
    assert evidence[0]["title"] == "Database Connection Failure"
    assert evidence[0]["component"] == "Database Module"
    assert evidence[0]["resolution"] == "Restart database service"
    assert evidence[0]["severity"] == "High"
    assert evidence[0]["status"] == "Resolved"
    assert evidence[0]["distance"] == 0.25


def test_invalid_historical_records_are_ignored(monkeypatch):
    monkeypatch.setattr(
        "agents.root_cause_agent.retrieve_similar_bugs",
        lambda query, top_k=3: [
            None,
            "invalid record",
            {"document": "Title: Valid Record"}
        ]
    )

    result = analyze_root_cause({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert len(result["supporting_evidence"]) == 1
    assert result["supporting_evidence"][0]["title"] == "Valid Record"


def test_retrieval_exception_is_handled(monkeypatch):
    def failing_retrieval(query, top_k=3):
        raise RuntimeError("ChromaDB unavailable")

    monkeypatch.setattr(
        "agents.root_cause_agent.retrieve_similar_bugs",
        failing_retrieval
    )

    result = analyze_root_cause({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert result["possible_root_cause"] == (
        "Database Connectivity or Query Failure"
    )
    assert result["supporting_evidence"] == []
    assert result["similar_historical_bugs"] == []


def test_non_list_retrieval_result_is_handled(monkeypatch):
    monkeypatch.setattr(
        "agents.root_cause_agent.retrieve_similar_bugs",
        lambda query, top_k=3: "invalid result"
    )

    result = analyze_root_cause({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert result["supporting_evidence"] == []
    assert result["similar_historical_bugs"] == []


# ---------------------------------------------------------
# 6. Confidence score tests
# ---------------------------------------------------------

def test_confidence_score_range(mock_retrieval):
    result = analyze_root_cause({
        "title": "Database timeout",
        "log_text": "Database connection timeout",
        "triage": {"category": "Database"},
        "log_analysis": {
            "error_type": "Database Error",
            "exception_type": "OperationalError",
            "error_message": "Connection timed out"
        }
    })

    assert 0 <= result["confidence_score"] <= 0.80


def test_insufficient_evidence_confidence_limit(mock_retrieval):
    result = analyze_root_cause({
        "title": "Unknown issue",
        "log_text": "Some log text",
        "log_analysis": {
            "exception_type": "Unknown",
            "error_type": "Unknown"
        }
    })

    assert result["confidence_score"] <= 0.50


def test_structured_evidence_increases_confidence(mock_retrieval):
    basic = analyze_root_cause({
        "title": "Database issue",
        "triage": {"category": "Database"}
    })

    detailed = analyze_root_cause({
        "title": "Database issue",
        "log_text": "Database connection timeout",
        "triage": {"category": "Database"},
        "log_analysis": {
            "error_type": "Database Error",
            "exception_type": "OperationalError",
            "error_message": "Connection timeout"
        }
    })

    assert detailed["confidence_score"] > basic["confidence_score"]


# ---------------------------------------------------------
# 7. Output structure tests
# ---------------------------------------------------------

def test_output_structure(mock_retrieval):
    result = analyze_root_cause({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    expected_keys = {
        "possible_root_cause",
        "explanation",
        "confidence_score",
        "recommendation",
        "supporting_evidence",
        "similar_historical_bugs",
        "reasoning"
    }

    assert set(result.keys()) == expected_keys


def test_explanation_and_recommendation_are_generated(mock_retrieval):
    result = analyze_root_cause({
        "title": "Database connection timeout",
        "triage": {"category": "Database"}
    })

    assert result["explanation"]
    assert result["recommendation"]
    assert result["reasoning"]


def test_supporting_evidence_is_a_list(mock_retrieval):
    result = analyze_root_cause({
        "title": "Database timeout",
        "triage": {"category": "Database"}
    })

    assert isinstance(result["supporting_evidence"], list)
    assert isinstance(result["similar_historical_bugs"], list)
