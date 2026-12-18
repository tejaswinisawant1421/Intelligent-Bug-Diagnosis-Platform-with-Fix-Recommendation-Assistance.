
from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest

import database.db as db
import app.submission as submission
import app.dashboard as dashboard
import app.analytics as analytics


APP_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "main.py"
)


def setup_app_mocks(monkeypatch):

    # Prevent access to the real database.
    monkeypatch.setattr(
        db,
        "initialize_database",
        lambda: None
    )

    monkeypatch.setattr(
        db,
        "get_all_bug_reports_with_diagnosis",
        lambda: []
    )

    # Replace individual pages with simple test markers.
    monkeypatch.setattr(
        submission,
        "show_submission_form",
        lambda: st.write("SUBMISSION PAGE TEST")
    )

    monkeypatch.setattr(
        dashboard,
        "show_dashboard",
        lambda: st.write("DASHBOARD PAGE TEST")
    )

    monkeypatch.setattr(
        analytics,
        "show_analytics",
        lambda reports: st.write("ANALYTICS PAGE TEST")
    )


def create_app(monkeypatch):

    setup_app_mocks(monkeypatch)

    return AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()


def test_application_loads_without_errors(monkeypatch):

    app = create_app(monkeypatch)

    assert len(app.exception) == 0

    assert any(
        "Intelligent Bug Diagnosis Platform" in element.value
        for element in app.markdown
    )


def test_home_page_loads_by_default(monkeypatch):

    app = create_app(monkeypatch)

    assert len(app.exception) == 0

    assert any(
        "Welcome to BugSense AI" in element.value
        for element in app.markdown
    )

    assert len(app.metric) == 3


def test_submission_navigation(monkeypatch):

    app = create_app(monkeypatch)

    app.sidebar.radio[0].set_value("📝 Submit Bug").run()

    assert len(app.exception) == 0

    assert any(
        "SUBMISSION PAGE TEST" in element.value
        for element in app.markdown
    )


def test_dashboard_navigation(monkeypatch):

    app = create_app(monkeypatch)

    app.sidebar.radio[0].set_value("📊 Dashboard").run()

    assert len(app.exception) == 0

    assert any(
        "DASHBOARD PAGE TEST" in element.value
        for element in app.markdown
    )


def test_analytics_navigation(monkeypatch):

    app = create_app(monkeypatch)

    app.sidebar.radio[0].set_value("📈 Defect Analytics").run()

    assert len(app.exception) == 0

    assert any(
        "ANALYTICS PAGE TEST" in element.value
        for element in app.markdown
    )
