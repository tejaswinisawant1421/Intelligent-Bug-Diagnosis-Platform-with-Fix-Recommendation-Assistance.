
import os
import json
import sqlite3
from pathlib import Path
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


# =========================================================
# DATABASE CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DB_PATH = PROJECT_ROOT / "database" / "bug_reports.db"
DEFAULT_DB_PATH = DB_PATH

load_dotenv(PROJECT_ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")


def _get_database_url():
    """
    Get Supabase connection string.

    Priority:
    1. Environment variable / local .env
    2. Streamlit Cloud Secrets
    """

    database_url = os.getenv("DATABASE_URL") or DATABASE_URL

    if database_url:
        return database_url

    try:
        import streamlit as st

        database_url = st.secrets.get("DATABASE_URL")

        if database_url:
            return database_url

    except Exception:
        pass

    return None


def _use_sqlite():
    """
    Use SQLite when tests replace DB_PATH.
    Use Supabase PostgreSQL during normal application execution.
    """
    return Path(DB_PATH) != Path(DEFAULT_DB_PATH)


def get_connection():
    """Return the appropriate database connection."""

    if _use_sqlite():
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row
        return connection

    database_url = _get_database_url()

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is missing. Configure it in "
            "Streamlit Cloud Secrets or the local .env file."
        )

    return psycopg.connect(
        database_url,
        connect_timeout=20
    )


@contextmanager
def _managed_connection():
    """Manage transactions and close connections safely."""

    connection = get_connection()

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# INITIALIZE DATABASE
# =========================================================

def initialize_database():

    # -----------------------------------------------------
    # SQLITE: USED BY AUTOMATED TESTS
    # -----------------------------------------------------

    if _use_sqlite():

        Path(DB_PATH).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with _managed_connection() as connection:

            cursor = connection.cursor()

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

            cursor.execute("PRAGMA table_info(bug_reports)")

            columns = {
                row["name"]
                for row in cursor.fetchall()
            }

            new_columns = {
                "diagnosis_results": "TEXT",
                "diagnosis_status": "TEXT DEFAULT 'Pending'",
                "resolution_status": "TEXT DEFAULT 'Pending'",
                "confirmed_fix": "TEXT DEFAULT ''",
                "kb_approved": "INTEGER DEFAULT 0"
            }

            for column, definition in new_columns.items():

                if column not in columns:

                    cursor.execute(
                        f"ALTER TABLE bug_reports "
                        f"ADD COLUMN {column} {definition}"
                    )

        return

    # -----------------------------------------------------
    # SUPABASE POSTGRESQL: PRODUCTION
    # -----------------------------------------------------

    required_columns = {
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
    }

    with _managed_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'bug_reports'
            """)

            existing_columns = {
                row[0]
                for row in cursor.fetchall()
            }

    if not existing_columns:
        raise RuntimeError(
            "Supabase table public.bug_reports was not found."
        )

    missing_columns = required_columns - existing_columns

    if missing_columns:
        raise RuntimeError(
            "Missing columns in Supabase bug_reports table: "
            + ", ".join(sorted(missing_columns))
        )

    print("Supabase database initialized successfully.")


# =========================================================
# SAVE BUG REPORT
# =========================================================

def save_bug_report(bug):

    values = (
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
    )

    with _managed_connection() as connection:

        cursor = connection.cursor()

        if _use_sqlite():

            cursor.execute("""
                INSERT INTO bug_reports (
                    title, description, steps_to_reproduce,
                    expected_result, actual_result, severity,
                    priority, log_text, attachment_name,
                    diagnosis_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, values)

            bug_id = cursor.lastrowid

        else:

            cursor.execute("""
                INSERT INTO public.bug_reports (
                    title, description, steps_to_reproduce,
                    expected_result, actual_result, severity,
                    priority, log_text, attachment_name,
                    diagnosis_status
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                RETURNING id
            """, values)

            bug_id = cursor.fetchone()[0]

    return bug_id


# =========================================================
# SAVE DIAGNOSIS RESULTS
# =========================================================

def save_diagnosis_results(bug_id, diagnosis_results):

    triage = diagnosis_results.get("triage", {})

    severity = triage.get(
        "suggested_severity",
        "Unknown"
    )

    priority = triage.get(
        "suggested_priority",
        "Unknown"
    )

    diagnosis_json = json.dumps(
        diagnosis_results,
        default=str
    )

    with _managed_connection() as connection:

        cursor = connection.cursor()

        placeholder = "?" if _use_sqlite() else "%s"

        cursor.execute(f"""
            UPDATE {"bug_reports" if _use_sqlite() else "public.bug_reports"}
            SET diagnosis_results = {placeholder},
                diagnosis_status = {placeholder},
                severity = {placeholder},
                priority = {placeholder}
            WHERE id = {placeholder}
        """, (
            diagnosis_json,
            "Completed",
            severity,
            priority,
            bug_id
        ))


# =========================================================
# GET ALL BUG REPORTS
# =========================================================

def get_all_bug_reports():

    with _managed_connection() as connection:

        cursor = connection.cursor()

        table = (
            "bug_reports"
            if _use_sqlite()
            else "public.bug_reports"
        )

        cursor.execute(f"""
            SELECT id, title, severity, priority, created_at
            FROM {table}
            ORDER BY id DESC
        """)

        reports = cursor.fetchall()

    return reports


# =========================================================
# GET SINGLE BUG REPORT
# =========================================================

def get_bug_report_by_id(bug_id):

    with _managed_connection() as connection:

        if _use_sqlite():

            cursor = connection.cursor()

            cursor.execute("""
                SELECT *
                FROM bug_reports
                WHERE id = ?
            """, (bug_id,))

            report = cursor.fetchone()

        else:

            with connection.cursor(row_factory=dict_row) as cursor:

                cursor.execute("""
                    SELECT *
                    FROM public.bug_reports
                    WHERE id = %s
                """, (bug_id,))

                report = cursor.fetchone()

    if report is None:
        return None

    report = dict(report)

    diagnosis = report.get("diagnosis_results")

    if diagnosis is None or diagnosis == "":
        report["diagnosis_results"] = None

    else:
        try:
            report["diagnosis_results"] = json.loads(diagnosis)

        except (json.JSONDecodeError, TypeError):
            report["diagnosis_results"] = {}

    return report


# =========================================================
# GET ALL BUG REPORTS WITH DIAGNOSIS
# =========================================================

def get_all_bug_reports_with_diagnosis():

    with _managed_connection() as connection:

        if _use_sqlite():

            cursor = connection.cursor()

            cursor.execute("""
                SELECT *
                FROM bug_reports
                ORDER BY id DESC
            """)

            reports = cursor.fetchall()

        else:

            with connection.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute("""
                    SELECT *
                    FROM public.bug_reports
                    ORDER BY id DESC
                """)

                reports = cursor.fetchall()

    processed_reports = []

    for report in reports:

        report = dict(report)

        diagnosis = report.get("diagnosis_results")

        if diagnosis:

            try:
                report["diagnosis_results"] = json.loads(
                    diagnosis
                )

            except (json.JSONDecodeError, TypeError):
                report["diagnosis_results"] = {}

        else:
            report["diagnosis_results"] = {}

        processed_reports.append(report)

    return processed_reports


# =========================================================
# UPDATE BUG RESOLUTION
# =========================================================

def update_bug_resolution(bug_id, confirmed_fix):

    table = (
        "bug_reports"
        if _use_sqlite()
        else "public.bug_reports"
    )

    placeholder = "?" if _use_sqlite() else "%s"

    with _managed_connection() as connection:

        cursor = connection.cursor()

        cursor.execute(f"""
            UPDATE {table}
            SET resolution_status = 'Resolved',
                confirmed_fix = {placeholder},
                kb_approved = 0
            WHERE id = {placeholder}
        """, (
            confirmed_fix,
            bug_id
        ))


# =========================================================
# APPROVE BUG FOR KNOWLEDGE BASE
# =========================================================

def approve_bug_for_knowledge_base(bug_id):

    table = (
        "bug_reports"
        if _use_sqlite()
        else "public.bug_reports"
    )

    placeholder = "?" if _use_sqlite() else "%s"

    with _managed_connection() as connection:

        cursor = connection.cursor()

        cursor.execute(f"""
            UPDATE {table}
            SET kb_approved = 1
            WHERE id = {placeholder}
              AND resolution_status = 'Resolved'
              AND confirmed_fix IS NOT NULL
              AND TRIM(confirmed_fix) != ''
        """, (bug_id,))

        approved = cursor.rowcount > 0

    return approved
