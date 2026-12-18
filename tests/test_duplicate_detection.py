
import pytest

from agents import duplicate_detection_agent as agent


# =========================================================
# TEST DATA
# =========================================================

def make_bug_report(**overrides):
    report = {
        "title": "Database connection timeout",
        "description": "Application fails when connecting to database.",
        "steps_to_reproduce": "Open the application and submit a request.",
        "log_text": "DatabaseError: connection timed out"
    }
    report.update(overrides)
    return report


def make_match(
    distance=0.30,
    bug_id=101,
    document=None,
    severity="High",
    status="Open"
):
    if document is None:
        document = (
            "Title: Database Connection Failure\n"
            "Component: Database Module\n"
            "Exception: DatabaseError\n"
            "Resolution: Restart the database connection"
        )

    return {
        "bug_id": bug_id,
        "document": document,
        "distance": distance,
        "severity": severity,
        "status": status
    }


# =========================================================
# EXTRACT FIELD TESTS
# =========================================================

class TestExtractField:

    def test_extract_existing_field(self):
        document = "Title: Login Failure"

        result = agent.extract_field(document, "Title")

        assert result == "Login Failure"

    def test_extract_field_case_insensitive(self):
        document = "title: Payment Failure"

        result = agent.extract_field(document, "Title")

        assert result == "Payment Failure"

    def test_extract_field_with_extra_spaces(self):
        document = "Title:    Database Timeout   "

        result = agent.extract_field(document, "Title")

        assert result == "Database Timeout"

    def test_extract_field_not_present(self):
        document = "Title: Login Failure"

        result = agent.extract_field(document, "Component")

        assert result == "Not available"

    def test_extract_field_from_none(self):
        result = agent.extract_field(None, "Title")

        assert result == "Not available"

    def test_extract_field_from_empty_document(self):
        result = agent.extract_field("", "Title")

        assert result == "Not available"

    def test_extract_field_with_special_characters(self):
        document = "Error Type: NullPointerException"

        result = agent.extract_field(document, "Error Type")

        assert result == "NullPointerException"

    def test_extract_field_only_matches_line_start(self):
        document = "Description: Title: Login Failure"

        result = agent.extract_field(document, "Title")

        assert result == "Not available"


# =========================================================
# INPUT VALIDATION TESTS
# =========================================================

class TestDuplicateDetectionInput:

    def test_non_dictionary_input_returns_new(self, monkeypatch):
        def fake_retrieval(*args, **kwargs):
            return []

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            fake_retrieval
        )

        result = agent.detect_duplicate_bugs("invalid input")

        assert result["status"] == "New"
        assert result["matches"] == []

    def test_empty_dictionary_returns_new(self, monkeypatch):
        def fake_retrieval(*args, **kwargs):
            pytest.fail("Retrieval should not be called")

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            fake_retrieval
        )

        result = agent.detect_duplicate_bugs({})

        assert result["status"] == "New"
        assert result["matches"] == []
        assert "Insufficient" in result["reasoning"]

    def test_empty_bug_fields_returns_new(self, monkeypatch):
        report = {
            "title": "",
            "description": "",
            "steps_to_reproduce": "",
            "log_text": ""
        }

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: pytest.fail(
                "Retrieval should not be called"
            )
        )

        result = agent.detect_duplicate_bugs(report)

        assert result["status"] == "New"

    def test_whitespace_only_bug_details_returns_new(self, monkeypatch):
        report = {
            "title": " ",
            "description": " ",
            "steps_to_reproduce": " ",
            "log_text": " "
        }

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: pytest.fail(
                "Retrieval should not be called"
            )
        )

        result = agent.detect_duplicate_bugs(report)

        assert result["status"] == "New"

    def test_none_input_returns_new(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: pytest.fail(
                "Retrieval should not be called"
            )
        )

        result = agent.detect_duplicate_bugs(None)

        assert result["status"] == "New"


# =========================================================
# THRESHOLD VALIDATION TESTS
# =========================================================

class TestThresholdValidation:

    def test_default_thresholds(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: []
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["duplicate_threshold"] == 0.50
        assert result["related_threshold"] == 0.70

    def test_custom_thresholds(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: []
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report(),
            duplicate_threshold=0.40,
            related_threshold=0.80
        )

        assert result["duplicate_threshold"] == 0.40
        assert result["related_threshold"] == 0.80

    def test_string_thresholds_are_converted(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: []
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report(),
            duplicate_threshold="0.40",
            related_threshold="0.80"
        )

        assert result["duplicate_threshold"] == 0.40
        assert result["related_threshold"] == 0.80

    def test_invalid_threshold_values_use_defaults(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: []
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report(),
            duplicate_threshold="invalid",
            related_threshold="invalid"
        )

        assert result["duplicate_threshold"] == 0.50
        assert result["related_threshold"] == 0.70

    def test_negative_duplicate_threshold_raises_error(self):
        with pytest.raises(ValueError):
            agent.detect_duplicate_bugs(
                make_bug_report(),
                duplicate_threshold=-0.10,
                related_threshold=0.70
            )

    def test_related_threshold_below_duplicate_raises_error(self):
        with pytest.raises(ValueError):
            agent.detect_duplicate_bugs(
                make_bug_report(),
                duplicate_threshold=0.60,
                related_threshold=0.50
            )


# =========================================================
# RETRIEVAL TESTS
# =========================================================

class TestHistoricalRetrieval:

    def test_retrieval_called_with_top_k_ten(self, monkeypatch):
        calls = {}

        def fake_retrieval(query, top_k):
            calls["query"] = query
            calls["top_k"] = top_k
            return []

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            fake_retrieval
        )

        report = make_bug_report()
        agent.detect_duplicate_bugs(report)

        expected_query = "\n".join([
            report["title"],
            report["description"],
            report["steps_to_reproduce"],
            report["log_text"]
        ])

        assert calls["query"] == expected_query
        assert calls["top_k"] == 10

    def test_retrieval_exception_returns_unable_to_compare(self, monkeypatch):
        def failing_retrieval(*args, **kwargs):
            raise RuntimeError("Database unavailable")

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            failing_retrieval
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Unable to Compare"
        assert result["matches"] == []
        assert "unavailable" in result["reasoning"]

    def test_none_retrieval_result_returns_new(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: None
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "New"
        assert result["matches"] == []

    def test_empty_retrieval_result_returns_new(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: []
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "New"
        assert result["matches"] == []


# =========================================================
# DUPLICATE DETECTION TESTS
# =========================================================

class TestDuplicateClassification:

    def test_detects_potential_duplicate(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.30)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Potential Duplicate"
        assert len(result["matches"]) == 1

    def test_detects_duplicate_at_threshold_boundary(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.50)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Potential Duplicate"

    def test_detects_related_bug(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.60)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Related"
        assert len(result["matches"]) == 1

    def test_detects_related_at_threshold_boundary(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.70)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Related"

    def test_distance_above_related_threshold_returns_new(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.80)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "New"
        assert result["matches"] == []

    def test_duplicate_takes_priority_over_related(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.60, bug_id=101),
                make_match(distance=0.30, bug_id=102)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Potential Duplicate"
        assert all(
            match["distance"] <= 0.50
            for match in result["matches"]
        )

    def test_custom_threshold_changes_classification(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.45)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report(),
            duplicate_threshold=0.40,
            related_threshold=0.70
        )

        assert result["status"] == "Related"


# =========================================================
# MATCH VALIDATION AND SORTING TESTS
# =========================================================

class TestMatchProcessing:

    def test_invalid_match_records_are_skipped(self, monkeypatch):
        retrieved = [
            None,
            "invalid record",
            {},
            make_match(distance=0.30)
        ]

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: retrieved
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["status"] == "Potential Duplicate"
        assert len(result["matches"]) == 1

    def test_invalid_distance_is_skipped(self, monkeypatch):
        retrieved = [
            make_match(distance="invalid"),
            make_match(distance=0.30)
        ]

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: retrieved
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert len(result["matches"]) == 1

    def test_negative_distance_is_skipped(self, monkeypatch):
        retrieved = [
            make_match(distance=-0.10),
            make_match(distance=0.30)
        ]

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: retrieved
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert len(result["matches"]) == 1
        assert result["matches"][0]["distance"] == 0.30

    def test_duplicate_matches_are_sorted_by_distance(self, monkeypatch):
        retrieved = [
            make_match(distance=0.40, bug_id=1),
            make_match(distance=0.10, bug_id=2),
            make_match(distance=0.30, bug_id=3)
        ]

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: retrieved
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        distances = [
            match["distance"]
            for match in result["matches"]
        ]

        assert distances == [0.10, 0.30, 0.40]

    def test_related_matches_are_sorted_by_distance(self, monkeypatch):
        retrieved = [
            make_match(distance=0.65, bug_id=1),
            make_match(distance=0.55, bug_id=2),
            make_match(distance=0.60, bug_id=3)
        ]

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: retrieved
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        distances = [
            match["distance"]
            for match in result["matches"]
        ]

        assert distances == [0.55, 0.60, 0.65]

    def test_only_five_matches_are_returned(self, monkeypatch):
        retrieved = [
            make_match(distance=0.10 + (i * 0.05), bug_id=i)
            for i in range(8)
        ]

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: retrieved
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert len(result["matches"]) == 5

    def test_match_contains_expected_fields(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.25)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        match = result["matches"][0]

        expected_fields = [
            "bug_id",
            "title",
            "component",
            "exception",
            "resolution",
            "severity",
            "status",
            "distance",
            "similarity_score"
        ]

        for field in expected_fields:
            assert field in match

    def test_similarity_score_is_calculated_correctly(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.25)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        match = result["matches"][0]

        assert match["similarity_score"] == 75.0

    def test_distance_is_rounded_to_four_decimal_places(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(distance=0.123456)
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        assert result["matches"][0]["distance"] == 0.1235

    def test_match_document_fields_are_extracted(self, monkeypatch):
        document = (
            "Title: Authentication Error\n"
            "Component: Login Module\n"
            "Exception: ValueError\n"
            "Resolution: Correct token validation"
        )

        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(
                    distance=0.20,
                    document=document
                )
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        match = result["matches"][0]

        assert match["title"] == "Authentication Error"
        assert match["component"] == "Login Module"
        assert match["exception"] == "ValueError"
        assert match["resolution"] == "Correct token validation"

    def test_missing_document_fields_use_fallback(self, monkeypatch):
        monkeypatch.setattr(
            agent,
            "retrieve_similar_bugs",
            lambda *args, **kwargs: [
                make_match(
                    distance=0.20,
                    document="Description: Some issue"
                )
            ]
        )

        result = agent.detect_duplicate_bugs(
            make_bug_report()
        )

        match = result["matches"][0]

        assert match["title"] == "Not available"
        assert match["component"] == "Not available"
        assert match["exception"] == "Not available"
        assert match["resolution"] == "Not available"
