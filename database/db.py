import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "bug_reports.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    connection = get_connection()
    cursor = connection.cursor()

    # Create bug reports table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bug_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            steps_to_reproduce TEXT,
            expected_result TEXT,
            actual_result TEXT,
            severity TEXT,
            priority TEXT,
            log_text TEXT,
            attachment_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Add diagnosis_results column to existing database
    cursor.execute("PRAGMA table_info(bug_reports)")
    columns = [row["name"] for row in cursor.fetchall()]

    if "diagnosis_results" not in columns:
        cursor.execute("""
            ALTER TABLE bug_reports
            ADD COLUMN diagnosis_results TEXT
        """)

    # Add diagnosis status column
    if "diagnosis_status" not in columns:
        cursor.execute("""
            ALTER TABLE bug_reports
            ADD COLUMN diagnosis_status TEXT DEFAULT 'Pending'
        """)
    # Add resolution tracking columns
    if "resolution_status" not in columns:
        cursor.execute("""
            ALTER TABLE bug_reports
            ADD COLUMN resolution_status TEXT DEFAULT 'Pending'
        """)

    if "confirmed_fix" not in columns:
        cursor.execute("""
            ALTER TABLE bug_reports
            ADD COLUMN confirmed_fix TEXT DEFAULT ''
        """)

    if "kb_approved" not in columns:
        cursor.execute("""
            ALTER TABLE bug_reports
            ADD COLUMN kb_approved INTEGER DEFAULT 0
        """)
    connection.commit()
    connection.close()
def save_bug_report(bug):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO bug_reports (
            title,
            description,
            steps_to_reproduce,
            expected_result,
            actual_result,
            severity,
            priority,
            log_text,
            attachment_name,
            diagnosis_status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        bug.get("title", "Untitled Bug"),
        bug.get("description", ""),
        bug.get("steps_to_reproduce", ""),
        bug.get("expected_result", ""),
        bug.get("actual_result", ""),
        bug.get("severity", "Unknown"),
        bug.get("priority", "Unknown"),
        bug.get("log_text", ""),
        bug.get("attachment_name"),
        "Pending"
    ))
    bug_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return bug_id
def save_diagnosis_results(bug_id, diagnosis_results):
    connection = get_connection()
    cursor = connection.cursor()
    # Extract triage predictions
    triage = diagnosis_results.get("triage", {})
    severity = triage.get(
        "suggested_severity", "Unknown"
    )
    priority = triage.get(
        "suggested_priority", "Unknown"
    )
    # Convert complete diagnosis into JSON
    diagnosis_json = json.dumps(
        diagnosis_results,
        default=str
    )
    cursor.execute("""
        UPDATE bug_reports
        SET diagnosis_results = ?,
            diagnosis_status = ?,
            severity = ?,
            priority = ?
        WHERE id = ?
    """, (
        diagnosis_json,
        "Completed",
        severity,
        priority,
        bug_id
    ))
    connection.commit()
    connection.close()
def get_all_bug_reports():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, title, severity, priority, created_at
        FROM bug_reports
        ORDER BY id DESC
    """)

    reports = cursor.fetchall()
    connection.close()

    return reports


def get_bug_report_by_id(bug_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM bug_reports
        WHERE id = ?
    """, (bug_id,))

    report = cursor.fetchone()
    connection.close()

    if report is None:
        return None

    report = dict(report)

    if report.get("diagnosis_results"):
        report["diagnosis_results"] = json.loads(
            report["diagnosis_results"]
        )

    return report

def get_all_bug_reports_with_diagnosis():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM bug_reports
        ORDER BY id DESC
    """)

    reports = cursor.fetchall()
    connection.close()

    processed_reports = []

    for report in reports:
        report = dict(report)

        diagnosis = report.get("diagnosis_results")

        if diagnosis:
            try:
                report["diagnosis_results"] = json.loads(diagnosis)
            except (json.JSONDecodeError, TypeError):
                report["diagnosis_results"] = {}

        else:
            report["diagnosis_results"] = {}

        processed_reports.append(report)

    return processed_reports
def update_bug_resolution(bug_id, confirmed_fix):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE bug_reports
        SET resolution_status = 'Resolved',
            confirmed_fix = ?,
            kb_approved = 0
        WHERE id = ?
    """, (confirmed_fix, bug_id))

    connection.commit()
    connection.close()


def approve_bug_for_knowledge_base(bug_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE bug_reports
        SET kb_approved = 1
        WHERE id = ?
          AND resolution_status = 'Resolved'
          AND confirmed_fix IS NOT NULL
          AND TRIM(confirmed_fix) != ''
    """ , (bug_id,))

    approved = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return approved
