
import pandas as pd
import pytest

from app.analytics import (
    prepare_analytics_data,
    create_distribution_table,
    apply_analytics_styles,
    show_analytics,
)


# =========================================================
# SAMPLE DATA
# =========================================================

@pytest.fixture
def sample_reports():
    return [
        {
            "id": 1,
            "title": "Database Connection Failure",
            "created_at": "2026-12-15 10:30:00",
            "severity": "Medium",
            "priority": "High",
            "diagnosis_status": "Completed",
            "diagnosis_results": {
                "triage": {
                    "suggested_severity": "High",
                    "suggested_priority": "Critical",
                    "affected_component": "Database Module",
                    "category": "Database",
                },
                "log_analysis": {
                    "exception_type": "DatabaseError",
                    "error_type": "Connection Timeout",
                },
                "root_cause": {
                    "possible_root_cause": "Database connection timeout",
                },
                "remediation": {
                    "recommended_fix": "Increase connection timeout",
                },
            },
        },
        {
            "id": 2,
            "title": "Login Authentication Failure",
            "created_at": "2026-12-16 11:00:00",
            "severity": "Critical",
            "priority": "High",
            "diagnosis_status": "Completed",
            "diagnosis_results": {
                "triage": {
                    "suggested_severity": "Critical",
                    "suggested_priority": "High",
                    "affected_component": "Authentication Module",
                    "category": "Authentication",
                },
                "log_analysis": {
                    "exception_type": "AuthenticationError",
                    "error_type": "Invalid Credentials",
                },
                "root_cause": {
                    "possible_root_cause": "Credential validation failure",
                },
                "remediation": {
                    "recommended_fix": "Correct credential validation logic",
                },
            },
        },
    ]


# =========================================================
# PREPARE ANALYTICS DATA
# =========================================================

class TestPrepareAnalyticsData:

    def test_empty_reports_returns_empty_dataframe(self):
        result = prepare_analytics_data([])

        assert isinstance(result, pd.DataFrame)
        assert result.empty

    def test_dataframe_contains_expected_columns(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        expected_columns = [
            "Bug ID",
            "Title",
            "Submitted At",
            "Severity",
            "Priority",
            "Component",
            "Category",
            "Exception Type",
            "Error Type",
            "Root Cause",
            "Recommended Fix",
            "Diagnosis Status",
        ]

        assert list(result.columns) == expected_columns

    def test_all_reports_are_converted_into_rows(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert len(result) == 2

    def test_bug_id_is_preserved(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Bug ID"] == 1
        assert result.iloc[1]["Bug ID"] == 2

    def test_title_is_preserved(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Title"] == "Database Connection Failure"

    def test_missing_title_uses_untitled(self):
        result = prepare_analytics_data([
            {
                "id": 3,
                "title": "",
                "diagnosis_results": {},
            }
        ])

        assert result.iloc[0]["Title"] == "Untitled"

    def test_triage_severity_has_precedence(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Severity"] == "High"

    def test_report_severity_is_used_as_fallback(self):
        result = prepare_analytics_data([
            {
                "id": 4,
                "severity": "Critical",
                "diagnosis_results": {
                    "triage": {}
                },
            }
        ])

        assert result.iloc[0]["Severity"] == "Critical"

    def test_unknown_severity_when_no_value_exists(self):
        result = prepare_analytics_data([
            {
                "id": 5,
                "diagnosis_results": {},
            }
        ])

        assert result.iloc[0]["Severity"] == "Unknown"

    def test_triage_priority_has_precedence(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Priority"] == "Critical"

    def test_report_priority_is_used_as_fallback(self):
        result = prepare_analytics_data([
            {
                "id": 6,
                "priority": "High",
                "diagnosis_results": {},
            }
        ])

        assert result.iloc[0]["Priority"] == "High"

    def test_component_is_extracted(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Component"] == "Database Module"

    def test_category_is_extracted(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[1]["Category"] == "Authentication"

    def test_log_analysis_fields_are_extracted(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Exception Type"] == "DatabaseError"
        assert result.iloc[0]["Error Type"] == "Connection Timeout"

    def test_root_cause_is_extracted(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert (
            result.iloc[0]["Root Cause"]
            == "Database connection timeout"
        )

    def test_recommended_fix_is_extracted(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert (
            result.iloc[0]["Recommended Fix"]
            == "Increase connection timeout"
        )

    def test_diagnosis_status_is_extracted(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert result.iloc[0]["Diagnosis Status"] == "Completed"

    def test_missing_nested_fields_use_defaults(self):
        result = prepare_analytics_data([
            {
                "id": 7,
                "diagnosis_results": {},
            }
        ])

        row = result.iloc[0]

        assert row["Component"] == "Unknown"
        assert row["Category"] == "Unknown"
        assert row["Exception Type"] == "Unknown"
        assert row["Error Type"] == "Unknown"
        assert row["Root Cause"] == "Unknown"
        assert row["Recommended Fix"] == "Not available"
        assert row["Diagnosis Status"] == "Unknown"

    @pytest.mark.parametrize(
        "invalid_diagnosis",
        [
            None,
            [],
            "invalid",
            123,
        ],
    )
    def test_invalid_diagnosis_results_are_handled(
        self,
        invalid_diagnosis,
    ):
        result = prepare_analytics_data([
            {
                "id": 8,
                "diagnosis_results": invalid_diagnosis,
            }
        ])

        assert len(result) == 1
        assert result.iloc[0]["Component"] == "Unknown"
        assert result.iloc[0]["Severity"] == "Unknown"

    def test_invalid_nested_agent_results_are_handled(self):
        result = prepare_analytics_data([
            {
                "id": 9,
                "diagnosis_results": {
                    "triage": "invalid",
                    "log_analysis": [],
                    "root_cause": None,
                    "remediation": 123,
                },
            }
        ])

        row = result.iloc[0]

        assert row["Component"] == "Unknown"
        assert row["Category"] == "Unknown"
        assert row["Exception Type"] == "Unknown"
        assert row["Root Cause"] == "Unknown"
        assert row["Recommended Fix"] == "Not available"

    def test_submitted_at_is_preserved(self, sample_reports):
        result = prepare_analytics_data(sample_reports)

        assert (
            result.iloc[0]["Submitted At"]
            == "2026-12-15 10:30:00"
        )


# =========================================================
# DISTRIBUTION TABLE
# =========================================================

class TestCreateDistributionTable:

    def test_returns_dataframe(self, sample_reports):
        data = prepare_analytics_data(sample_reports)

        result = create_distribution_table(data, "Severity")

        assert isinstance(result, pd.DataFrame)

    def test_distribution_table_has_expected_columns(self, sample_reports):
        data = prepare_analytics_data(sample_reports)

        result = create_distribution_table(data, "Severity")

        assert list(result.columns) == [
            "Severity",
            "Number of Bugs",
            "Percentage",
        ]

    def test_distribution_counts_are_correct(self):
        data = pd.DataFrame({
            "Severity": ["High", "High", "Medium", "Critical"]
        })

        result = create_distribution_table(data, "Severity")

        counts = dict(zip(
            result["Severity"],
            result["Number of Bugs"],
        ))

        assert counts["High"] == 2
        assert counts["Medium"] == 1
        assert counts["Critical"] == 1

    def test_distribution_is_sorted_by_frequency(self):
        data = pd.DataFrame({
            "Severity": ["Low", "High", "High", "High", "Medium"]
        })

        result = create_distribution_table(data, "Severity")

        assert result.iloc[0]["Severity"] == "High"
        assert result.iloc[0]["Number of Bugs"] == 3

    def test_percentages_are_calculated_correctly(self):
        data = pd.DataFrame({
            "Severity": ["High", "High", "Medium", "Critical"]
        })

        result = create_distribution_table(data, "Severity")

        percentages = dict(zip(
            result["Severity"],
            result["Percentage"],
        ))

        assert percentages["High"] == "50.0%"
        assert percentages["Medium"] == "25.0%"
        assert percentages["Critical"] == "25.0%"

    def test_percentages_add_up_to_100(self):
        data = pd.DataFrame({
            "Component": [
                "Database",
                "Database",
                "Authentication",
                "Payment",
            ]
        })

        result = create_distribution_table(data, "Component")

        total = sum(
            float(value.replace("%", ""))
            for value in result["Percentage"]
        )

        assert total == pytest.approx(100.0)

    def test_missing_values_are_counted_as_unknown(self):
        data = pd.DataFrame({
            "Severity": ["High", None, "Medium", None]
        })

        result = create_distribution_table(data, "Severity")

        counts = dict(zip(
            result["Severity"],
            result["Number of Bugs"],
        ))

        assert counts["Unknown"] == 2

    def test_empty_dataframe_returns_empty_distribution(self):
        data = pd.DataFrame({
            "Severity": pd.Series(dtype="object")
        })

        result = create_distribution_table(data, "Severity")

        assert result.empty
        assert list(result.columns) == [
            "Severity",
            "Number of Bugs",
            "Percentage",
        ]

    def test_single_value_has_100_percent(self):
        data = pd.DataFrame({
            "Severity": ["High", "High", "High"]
        })

        result = create_distribution_table(data, "Severity")

        assert len(result) == 1
        assert result.iloc[0]["Number of Bugs"] == 3
        assert result.iloc[0]["Percentage"] == "100.0%"

    def test_numeric_values_are_converted_to_strings(self):
        data = pd.DataFrame({
            "Category": [1, 2, 1]
        })

        result = create_distribution_table(data, "Category")

        assert "1" in result["Category"].tolist()
        assert "2" in result["Category"].tolist()

    def test_missing_column_raises_key_error(self):
        data = pd.DataFrame({
            "Severity": ["High"]
        })

        with pytest.raises(KeyError):
            create_distribution_table(data, "Priority")


# =========================================================
# ANALYTICS PAGE BASIC BEHAVIOR
# =========================================================

class TestAnalyticsPage:

    def test_apply_analytics_styles_calls_markdown(self, monkeypatch):
        calls = []

        monkeypatch.setattr(
            "app.analytics.st.markdown",
            lambda *args, **kwargs: calls.append(args),
        )

        apply_analytics_styles()

        assert len(calls) == 1
        assert "<style>" in calls[0][0]

    def test_empty_reports_display_information_message(self, monkeypatch):
        messages = []

        monkeypatch.setattr(
            "app.analytics.apply_analytics_styles",
            lambda: None,
        )

        monkeypatch.setattr(
            "app.analytics.st.markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            "app.analytics.st.info",
            lambda message: messages.append(message),
        )

        show_analytics([])

        assert len(messages) == 1
        assert "No bug reports are available" in messages[0]

    def test_empty_reports_do_not_display_analytics_metrics(
        self,
        monkeypatch,
    ):
        metric_calls = []

        monkeypatch.setattr(
            "app.analytics.apply_analytics_styles",
            lambda: None,
        )

        monkeypatch.setattr(
            "app.analytics.st.markdown",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            "app.analytics.st.info",
            lambda *args, **kwargs: None,
        )

        monkeypatch.setattr(
            "app.analytics.st.metric",
            lambda *args, **kwargs: metric_calls.append(args),
        )

        show_analytics([])

        assert metric_calls == []
