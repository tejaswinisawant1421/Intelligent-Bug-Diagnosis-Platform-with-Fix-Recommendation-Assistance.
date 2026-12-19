
import os
import sqlite3
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQLITE_DB = PROJECT_ROOT / "database" / "bug_reports.db"

# Load Supabase credentials
load_dotenv(PROJECT_ROOT / ".env")
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

if not SQLITE_DB.exists():
    raise FileNotFoundError(f"SQLite database not found: {SQLITE_DB}")

COLUMNS = (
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
    "kb_approved",
)

def main():
    print("Reading local SQLite database...")

    with sqlite3.connect(SQLITE_DB) as local:
        local.row_factory = sqlite3.Row

        rows = local.execute(
            f"SELECT {', '.join(COLUMNS)} FROM bug_reports ORDER BY id"
        ).fetchall()

    print(f"Local records found: {len(rows)}")

    if not rows:
        print("No records to migrate.")
        return

    placeholders = ", ".join(["%s"] * len(COLUMNS))
    column_sql = ", ".join(COLUMNS)

    insert_sql = f"""
        INSERT INTO public.bug_reports ({column_sql})
        VALUES ({placeholders})
        ON CONFLICT (id) DO NOTHING
    """

    records = [
        tuple(row[column] for column in COLUMNS)
        for row in rows
    ]

    print("Connecting to Supabase...")

    with psycopg.connect(DATABASE_URL, connect_timeout=20) as cloud:
        with cloud.cursor() as cursor:
            # Check that the expected cloud table exists.
            cursor.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'bug_reports'
            """)

            cloud_columns = {row[0] for row in cursor.fetchall()}
            missing = set(COLUMNS) - cloud_columns

            if missing:
                raise RuntimeError(
                    f"Supabase table is missing columns: {sorted(missing)}"
                )

            # Insert records without overwriting existing cloud records.
            cursor.executemany(insert_sql, records)
            inserted = cursor.rowcount

            # Synchronize the identity sequence with the largest ID.
            cursor.execute("""
                SELECT setval(
                    pg_get_serial_sequence(
                        'public.bug_reports', 'id'
                    ),
                    COALESCE(MAX(id), 1),
                    MAX(id) IS NOT NULL
                )
                FROM public.bug_reports
            """)

            cursor.execute("""
                SELECT COUNT(*), MIN(id), MAX(id)
                FROM public.bug_reports
            """)

            total, minimum_id, maximum_id = cursor.fetchone()

    print("\nMigration completed.")
    print("New records inserted:", inserted)
    print("Records already present and skipped:", len(records) - inserted)
    print("Total records in Supabase:", total)
    print("Smallest bug ID:", minimum_id)
    print("Largest bug ID:", maximum_id)

    if total < len(rows):
        raise RuntimeError(
            "Verification failed: cloud record count is lower than local count."
        )

    print("\nSupabase migration verification successful!")

if __name__ == "__main__":
    main()
