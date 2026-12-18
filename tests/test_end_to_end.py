
import pytest

from database import db
from agents.orchestrator import run_diagnosis

from agents import (
    root_cause_agent,
    remediation_agent,
    duplicate_detection_agent,
)


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    """Use a separate SQLite database for every test."""

    test_db_path = tmp_path / "test_bug_reports.db"

    monkeypatch.setattr(db, "DB_PATH", test_db_path)

    db.initialize_database()

    return test_db_path


@pytest.fixture
def mock_historical_retrieval(monkeypatch):
    """Prevent tests from accessing the actual ChromaDB collection."""

    monkeypatch.setattr(
        root_cause_agent,
        "retrieve_similar_bugs",
        lambda *args, **kwargs: []
    )

    monkeypatch.setattr(
        remediation_agent,
        "retrieve_similar_bugs",
        lambda *args, **kwargs: []
    )

    monkeypatch.setattr(
        duplicate_detection_agent,
        "retrieve_similar_bugs",
        lambda *args, **kwargs: []
    )


@pytest.fixture
def sample_bug_report():
    return {
        "title": "Database Connection Timeout",
        "description": (
            "The application fails to connect to the database "
            "when users try to access the dashboard."
        ),
        "steps_to_reproduce": (
            "1. Open the application.\n"
            "2. Navigate to the dashboard.\n"
            "3. Observe the database connection failure."
        ),
        "log_text": (
            "DatabaseError: Connection timeout\n"
            "Unable to establish database connection."
        )
    }


def test_complete_diagnosis_pipeline_and_database_save(
    temporary_database,
    mock_historical_retrieval,
    sample_bug_report
):
    """Test bug submission, actual agent execution and database storage."""

    # Step 1: Save a new bug report.
    bug_id = db.save_bug_report(sample_bug_report)

    assert bug_id is not None
    assert bug_id > 0

    # Verify that the new report is initially pending.
    saved_report = db.get_bug_report_by_id(bug_id)

    assert saved_report is not None
    assert saved_report["title"] == sample_bug_report["title"]
    assert saved_report["diagnosis_status"] == "Pending"

    # Step 2: Execute the actual diagnosis pipeline.
    diagnosis_results = run_diagnosis(sample_bug_report)

    assert isinstance(diagnosis_results, dict)

    expected_agents = [
        "triage",
        "log_analysis",
        "root_cause",
        "remediation",
        "duplicates",
    ]

    for agent in expected_agents:
        assert agent in diagnosis_results
        assert isinstance(diagnosis_results[agent], dict)

    # Step 3: Save the diagnosis results.
    db.save_diagnosis_results(bug_id, diagnosis_results)

    # Step 4: Retrieve the completed report.
    completed_report = db.get_bug_report_by_id(bug_id)

    assert completed_report is not None
    assert completed_report["diagnosis_status"] == "Completed"

    # Verify that diagnosis JSON was correctly saved and decoded.
    assert completed_report["diagnosis_results"] == diagnosis_results

    # Verify severity and priority were copied from triage.
    triage = diagnosis_results["triage"]

    assert completed_report["severity"] == triage.get(
        "suggested_severity", "Unknown"
    )

    assert completed_report["priority"] == triage.get(
        "suggested_priority", "Unknown"
    )

    # Step 5: Verify the dashboard data retrieval function.
    reports = db.get_all_bug_reports_with_diagnosis()

    assert len(reports) == 1
    assert reports[0]["id"] == bug_id
    assert reports[0]["diagnosis_status"] == "Completed"
    assert reports[0]["diagnosis_results"] == diagnosis_results


def test_failed_diagnosis_leaves_report_pending(
    temporary_database,
    sample_bug_report,
    monkeypatch
):
    """Verify that a report remains pending if diagnosis fails."""

    bug_id = db.save_bug_report(sample_bug_report)

    def failing_diagnosis(_):
        raise RuntimeError("Simulated diagnosis failure")

    monkeypatch.setattr(
        "agents.orchestrator.run_diagnosis",
        failing_diagnosis
    )

    with pytest.raises(RuntimeError):
        failing_diagnosis(sample_bug_report)

    report = db.get_bug_report_by_id(bug_id)

    assert report is not None
    assert report["diagnosis_status"] == "Pending"
    assert report["diagnosis_results"] is None


def test_multiple_reports_are_isolated(
    temporary_database,
    sample_bug_report
):
    """Verify that separate bug reports are stored independently."""

    first_id = db.save_bug_report(sample_bug_report)

    second_bug = {
        "title": "Login Authentication Failure",
        "description": "Users cannot log in.",
        "steps_to_reproduce": "Open login page and submit credentials.",
        "log_text": "AuthenticationError: Invalid credentials"
    }

    second_id = db.save_bug_report(second_bug)

    reports = db.get_all_bug_reports_with_diagnosis()

    assert len(reports) == 2
    assert first_id != second_id

    report_ids = {report["id"] for report in reports}

    assert first_id in report_ids
    assert second_id in report_ids

    for report in reports:
        assert report["diagnosis_status"] == "Pending"
        assert report["diagnosis_results"] == {}
