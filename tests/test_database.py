
import json
import sqlite3

import pytest

from database import db


# =========================================================
# FIXTURE: USE A TEMPORARY DATABASE FOR EVERY TEST
# =========================================================

@pytest.fixture
def test_db(tmp_path, monkeypatch):
    temporary_db = tmp_path / "test_bug_reports.db"

    monkeypatch.setattr(db, "DB_PATH", temporary_db)

    db.initialize_database()

    return temporary_db


@pytest.fixture
def sample_bug():
    return {
        "title": "Login Authentication Failure",
        "description": "Users cannot log in with valid credentials.",
        "steps_to_reproduce": "Open login page and enter valid credentials.",
        "expected_result": "User should log in successfully.",
        "actual_result": "Login request returns an error.",
        "severity": "High",
        "priority": "High",
        "log_text": "AuthenticationError: Invalid token",
        "attachment_name": "login_error.png"
    }


# =========================================================
# 1. DATABASE INITIALIZATION TESTS
# =========================================================

class TestDatabaseInitialization:

    def test_database_file_is_created(self, test_db):
        assert test_db.exists()

    def test_bug_reports_table_is_created(self, test_db):
        connection = db.get_connection()

        cursor = connection.cursor()
        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'bug_reports'
        """)

        result = cursor.fetchone()
        connection.close()

        assert result is not None

    def test_required_columns_exist(self, test_db):
        connection = db.get_connection()

        cursor = connection.cursor()
        cursor.execute("PRAGMA table_info(bug_reports)")

        columns = [row["name"] for row in cursor.fetchall()]
        connection.close()

        expected_columns = [
            "id",
            "title",
            "description",
            "steps_to_reproduce",
            "expected_result",
            "actual_result",
            "severity",
            "priority",
            "log_text",
            "attachment_name",
            "created_at",
            "diagnosis_results",
            "diagnosis_status",
            "resolution_status",
            "confirmed_fix",
            "kb_approved"
        ]

        for column in expected_columns:
            assert column in columns

    def test_database_initialization_is_idempotent(self, test_db):
        db.initialize_database()
        db.initialize_database()

        connection = db.get_connection()
        cursor = connection.cursor()

        cursor.execute("PRAGMA table_info(bug_reports)")
        columns = [row["name"] for row in cursor.fetchall()]

        connection.close()

        assert columns.count("diagnosis_results") == 1
        assert columns.count("diagnosis_status") == 1
        assert columns.count("resolution_status") == 1

    def test_legacy_database_gets_new_columns(self, tmp_path, monkeypatch):
        legacy_db = tmp_path / "legacy.db"

        monkeypatch.setattr(db, "DB_PATH", legacy_db)

        connection = sqlite3.connect(legacy_db)

        connection.execute("""
            CREATE TABLE bug_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)

        connection.commit()
        connection.close()

        db.initialize_database()

        connection = db.get_connection()
        cursor = connection.cursor()

        cursor.execute("PRAGMA table_info(bug_reports)")
        columns = [row["name"] for row in cursor.fetchall()]

        connection.close()

        assert "diagnosis_results" in columns
        assert "diagnosis_status" in columns
        assert "resolution_status" in columns
        assert "confirmed_fix" in columns
        assert "kb_approved" in columns


# =========================================================
# 2. DATABASE CONNECTION TESTS
# =========================================================

class TestDatabaseConnection:

    def test_connection_returns_sqlite_connection(self, test_db):
        connection = db.get_connection()

        assert isinstance(connection, sqlite3.Connection)

        connection.close()

    def test_connection_uses_row_factory(self, test_db):
        connection = db.get_connection()

        assert connection.row_factory == sqlite3.Row

        connection.close()


# =========================================================
# 3. BUG REPORT SUBMISSION TESTS
# =========================================================

class TestSaveBugReport:

    def test_save_bug_report_returns_integer_id(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        assert isinstance(bug_id, int)
        assert bug_id > 0

    def test_saved_bug_report_contains_correct_data(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        report = db.get_bug_report_by_id(bug_id)

        assert report["title"] == sample_bug["title"]
        assert report["description"] == sample_bug["description"]
        assert report["severity"] == sample_bug["severity"]
        assert report["priority"] == sample_bug["priority"]
        assert report["log_text"] == sample_bug["log_text"]

    def test_saved_bug_has_pending_diagnosis_status(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        report = db.get_bug_report_by_id(bug_id)

        assert report["diagnosis_status"] == "Pending"

    def test_saved_bug_has_pending_resolution_status(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        report = db.get_bug_report_by_id(bug_id)

        assert report["resolution_status"] == "Pending"

    def test_saved_bug_has_default_knowledge_base_approval(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        report = db.get_bug_report_by_id(bug_id)

        assert report["kb_approved"] == 0

    def test_missing_bug_fields_use_defaults(self, test_db):
        bug_id = db.save_bug_report({})

        report = db.get_bug_report_by_id(bug_id)

        assert report["title"] == "Untitled Bug"
        assert report["description"] == ""
        assert report["severity"] == "Unknown"
        assert report["priority"] == "Unknown"
        assert report["log_text"] == ""
        assert report["attachment_name"] is None

    def test_multiple_bug_reports_receive_unique_ids(self, test_db):
        first_id = db.save_bug_report({"title": "Bug One"})
        second_id = db.save_bug_report({"title": "Bug Two"})

        assert first_id != second_id
        assert second_id > first_id


# =========================================================
# 4. DIAGNOSIS RESULT TESTS
# =========================================================

class TestSaveDiagnosisResults:

    def test_diagnosis_results_are_saved(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        diagnosis = {
            "triage": {
                "category": "Authentication",
                "suggested_severity": "High",
                "suggested_priority": "High"
            },
            "root_cause": {
                "root_cause": "Invalid authentication token"
            }
        }

        db.save_diagnosis_results(bug_id, diagnosis)

        report = db.get_bug_report_by_id(bug_id)

        assert report["diagnosis_results"] == diagnosis

    def test_diagnosis_status_becomes_completed(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.save_diagnosis_results(bug_id, {"triage": {}})

        report = db.get_bug_report_by_id(bug_id)

        assert report["diagnosis_status"] == "Completed"

    def test_diagnosis_updates_severity_and_priority(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        diagnosis = {
            "triage": {
                "suggested_severity": "Critical",
                "suggested_priority": "Urgent"
            }
        }

        db.save_diagnosis_results(bug_id, diagnosis)

        report = db.get_bug_report_by_id(bug_id)

        assert report["severity"] == "Critical"
        assert report["priority"] == "Urgent"

    def test_missing_triage_uses_unknown_defaults(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.save_diagnosis_results(
            bug_id,
            {"root_cause": {"root_cause": "Unknown"}}
        )

        report = db.get_bug_report_by_id(bug_id)

        assert report["severity"] == "Unknown"
        assert report["priority"] == "Unknown"

    def test_non_json_objects_are_serialized_using_default_str(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        diagnosis = {
            "triage": {},
            "extra": {"custom_value": object()}
        }

        db.save_diagnosis_results(bug_id, diagnosis)

        report = db.get_bug_report_by_id(bug_id)

        assert report["diagnosis_results"]["triage"] == {}
        assert "extra" in report["diagnosis_results"]

    def test_diagnosis_update_for_nonexistent_id_does_not_raise(
        self, test_db
    ):
        db.save_diagnosis_results(9999, {"triage": {}})


# =========================================================
# 5. BUG REPORT RETRIEVAL TESTS
# =========================================================

class TestBugReportRetrieval:

    def test_get_bug_report_by_id_returns_report(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        report = db.get_bug_report_by_id(bug_id)

        assert report is not None
        assert report["id"] == bug_id

    def test_get_bug_report_by_id_returns_none_for_missing_id(
        self, test_db
    ):
        report = db.get_bug_report_by_id(9999)

        assert report is None

    def test_get_all_bug_reports_returns_list_of_rows(
        self, test_db, sample_bug
    ):
        db.save_bug_report(sample_bug)

        reports = db.get_all_bug_reports()

        assert len(reports) == 1
        assert reports[0]["title"] == sample_bug["title"]

    def test_all_bug_reports_are_ordered_newest_first(self, test_db):
        first_id = db.save_bug_report({"title": "First Bug"})
        second_id = db.save_bug_report({"title": "Second Bug"})

        reports = db.get_all_bug_reports()

        assert reports[0]["id"] == second_id
        assert reports[1]["id"] == first_id

    def test_get_all_bug_reports_returns_empty_list(self, test_db):
        reports = db.get_all_bug_reports()

        assert reports == []

    def test_get_all_bug_reports_with_diagnosis_returns_dicts(
        self, test_db, sample_bug
    ):
        db.save_bug_report(sample_bug)

        reports = db.get_all_bug_reports_with_diagnosis()

        assert isinstance(reports, list)
        assert isinstance(reports[0], dict)

    def test_reports_without_diagnosis_return_empty_dict(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        reports = db.get_all_bug_reports_with_diagnosis()

        assert reports[0]["id"] == bug_id
        assert reports[0]["diagnosis_results"] == {}

    def test_reports_with_diagnosis_return_decoded_json(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        diagnosis = {
            "triage": {
                "category": "Database",
                "suggested_severity": "Medium"
            }
        }

        db.save_diagnosis_results(bug_id, diagnosis)

        reports = db.get_all_bug_reports_with_diagnosis()

        assert reports[0]["diagnosis_results"] == diagnosis

    def test_invalid_diagnosis_json_returns_empty_dict(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        connection = db.get_connection()
        connection.execute(
            """
            UPDATE bug_reports
            SET diagnosis_results = ?
            WHERE id = ?
            """,
            ("invalid json", bug_id)
        )
        connection.commit()
        connection.close()

        reports = db.get_all_bug_reports_with_diagnosis()

        assert reports[0]["diagnosis_results"] == {}


# =========================================================
# 6. BUG RESOLUTION TESTS
# =========================================================

class TestBugResolution:

    def test_update_bug_resolution_sets_resolved_status(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.update_bug_resolution(
            bug_id,
            "Correct the authentication configuration."
        )

        report = db.get_bug_report_by_id(bug_id)

        assert report["resolution_status"] == "Resolved"

    def test_update_bug_resolution_saves_confirmed_fix(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        confirmed_fix = "Correct the authentication configuration."

        db.update_bug_resolution(bug_id, confirmed_fix)

        report = db.get_bug_report_by_id(bug_id)

        assert report["confirmed_fix"] == confirmed_fix

    def test_resolving_bug_resets_kb_approval(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        connection = db.get_connection()
        connection.execute(
            "UPDATE bug_reports SET kb_approved = 1 WHERE id = ?",
            (bug_id,)
        )
        connection.commit()
        connection.close()

        db.update_bug_resolution(bug_id, "Updated confirmed fix")

        report = db.get_bug_report_by_id(bug_id)

        assert report["kb_approved"] == 0

    def test_update_resolution_for_nonexistent_id_does_not_raise(
        self, test_db
    ):
        db.update_bug_resolution(9999, "Some fix")


# =========================================================
# 7. KNOWLEDGE BASE APPROVAL TESTS
# =========================================================

class TestKnowledgeBaseApproval:

    def test_resolved_bug_with_confirmed_fix_can_be_approved(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.update_bug_resolution(
            bug_id,
            "Correct the authentication configuration."
        )

        result = db.approve_bug_for_knowledge_base(bug_id)

        assert result is True

    def test_approval_updates_kb_approved_flag(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.update_bug_resolution(bug_id, "Apply the confirmed fix.")

        db.approve_bug_for_knowledge_base(bug_id)

        report = db.get_bug_report_by_id(bug_id)

        assert report["kb_approved"] == 1

    def test_pending_bug_cannot_be_approved(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        result = db.approve_bug_for_knowledge_base(bug_id)

        assert result is False

    def test_resolved_bug_with_empty_fix_cannot_be_approved(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.update_bug_resolution(bug_id, "   ")

        result = db.approve_bug_for_knowledge_base(bug_id)

        assert result is False

    def test_nonexistent_bug_cannot_be_approved(self, test_db):
        result = db.approve_bug_for_knowledge_base(9999)

        assert result is False

    def test_approval_does_not_change_resolution_status(
        self, test_db, sample_bug
    ):
        bug_id = db.save_bug_report(sample_bug)

        db.update_bug_resolution(bug_id, "Fix the authentication issue.")
        db.approve_bug_for_knowledge_base(bug_id)

        report = db.get_bug_report_by_id(bug_id)

        assert report["resolution_status"] == "Resolved"
