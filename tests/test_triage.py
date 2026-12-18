
import pytest

from agents.triage_agent import analyze_bug


class TestTriageAgent:

    def test_database_bug_classification(self):
        bug = {
            "title": "Database connection failure",
            "description": "Database connection refused by server."
        }

        result = analyze_bug(bug)

        assert result["category"] == "Database"
        assert result["affected_component"] == "Database Module"

    def test_authentication_bug_classification(self):
        bug = {
            "title": "Login failure",
            "description": "Authentication failed due to invalid credentials."
        }

        result = analyze_bug(bug)

        assert result["category"] == "Authentication"
        assert result["affected_component"] == "Authentication Module"

    def test_payment_bug_classification(self):
        bug = {
            "title": "Payment failure",
            "description": "Payment processing failed."
        }

        result = analyze_bug(bug)

        assert result["category"] == "Payment Gateway"
        assert result["affected_component"] == "Payment Gateway Module"

    def test_json_parsing_bug_classification(self):
        bug = {
            "title": "Invalid JSON response",
            "description": "JSONDecodeError occurred while parsing response."
        }

        result = analyze_bug(bug)

        assert result["category"] == "Configuration / JSON Parsing"
        assert result["affected_component"] == "Configuration Module"

    def test_file_handling_bug_classification(self):
        bug = {
            "title": "File upload failure",
            "description": "File upload failed due to permission denied."
        }

        result = analyze_bug(bug)

        assert result["category"] == "File Handling"
        assert result["affected_component"] == "File Handling Module"

    def test_critical_severity(self):
        bug = {
            "title": "Critical system failure",
            "description": "Complete system failure causing data loss."
        }

        result = analyze_bug(bug)

        assert result["suggested_severity"] == "Critical"
        assert result["suggested_priority"] == "Urgent"

    def test_high_severity(self):
        bug = {
            "title": "Application crash",
            "description": "The application crash affects users."
        }

        result = analyze_bug(bug)

        assert result["suggested_severity"] == "High"
        assert result["suggested_priority"] == "High"

    def test_medium_severity(self):
        bug = {
            "title": "Slow application response",
            "description": "The application has a response time delay."
        }

        result = analyze_bug(bug)

        assert result["suggested_severity"] == "Medium"
        assert result["suggested_priority"] == "Medium"

    def test_low_severity(self):
        bug = {
            "title": "Minor text alignment issue",
            "description": "A small text alignment issue appears on the page."
        }

        result = analyze_bug(bug)

        assert result["suggested_severity"] == "Low"
        assert result["suggested_priority"] == "Low"

    def test_general_bug_classification(self):
        bug = {
            "title": "Unexpected behavior",
            "description": "An unusual issue occurred."
        }

        result = analyze_bug(bug)

        assert result["category"] == "General"
        assert result["affected_component"] == "Unknown Component"
        assert result["confidence_score"] == 0.60

    def test_empty_bug_report(self):
        result = analyze_bug({})

        assert result["category"] == "General"
        assert result["suggested_severity"] == "Low"
        assert result["suggested_priority"] == "Low"

    def test_invalid_input(self):
        result = analyze_bug("Invalid bug report")

        assert isinstance(result, dict)
        assert result["category"] == "General"

    def test_confidence_score_range(self):
        bug = {
            "title": "Database connection timeout",
            "description": "Database connection timeout occurred.",
            "log_text": "OperationalError: database connection timeout"
        }

        result = analyze_bug(bug)

        assert 0.0 <= result["confidence_score"] <= 0.95

    def test_output_structure(self):
        bug = {
            "title": "Authentication failure",
            "description": "Authentication failed."
        }

        result = analyze_bug(bug)

        expected_keys = {
            "category",
            "suggested_severity",
            "suggested_priority",
            "affected_component",
            "confidence_score",
            "reasoning"
        }

        assert set(result.keys()) == expected_keys

    def test_reasoning_is_generated(self):
        bug = {
            "title": "Database connection failure",
            "description": "Database connection refused."
        }

        result = analyze_bug(bug)

        assert isinstance(result["reasoning"], str)
        assert len(result["reasoning"]) > 0
