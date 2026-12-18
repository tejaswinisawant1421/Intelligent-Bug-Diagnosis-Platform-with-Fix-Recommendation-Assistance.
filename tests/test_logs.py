
from agents.log_analysis_agent import analyze_logs


class TestLogAnalysisAgent:

    def test_no_logs_provided(self):
        result = analyze_logs("")

        assert result["error_detected"] is False
        assert result["error_type"] == "No Logs Provided"
        assert result["confidence_score"] == 0.0

    def test_none_input(self):
        result = analyze_logs(None)

        assert result["error_detected"] is False
        assert result["error_type"] == "No Logs Provided"

    def test_invalid_input_type(self):
        result = analyze_logs(12345)

        assert result["error_detected"] is False
        assert result["exception_type"] == "Unknown"

    def test_json_parsing_error(self):
        logs = """
        JSONDecodeError: Expecting property name enclosed in double quotes
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "JSON Parsing Error"
        assert result["exception_type"] == "JSONDecodeError"

    def test_database_error(self):
        logs = """
        ERROR: Database connection failed
        OperationalError: database connection refused
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "Database Error"
        assert result["exception_type"] == "OperationalError"

    def test_payment_gateway_error(self):
        logs = """
        ERROR: Payment gateway unavailable
        Payment processing failed
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "Payment Gateway Error"

    def test_authentication_error(self):
        logs = """
        ERROR: Authentication failed
        Unauthorized access detected
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "Authentication Error"

    def test_file_handling_error(self):
        logs = """
        ERROR: File upload failed
        Permission denied while accessing file
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "File Handling Error"

    def test_performance_error(self):
        logs = """
        ERROR: Request timeout
        High response time detected
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "Performance Error"

    def test_http_status_code_detection(self):
        logs = """
        INFO: Request started
        ERROR: HTTP/1.1 500 Internal Server Error
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert "500" in result["status_codes"]

    def test_multiple_status_codes(self):
        logs = """
        ERROR: HTTP 404 Not Found
        ERROR: HTTP 500 Internal Server Error
        ERROR: HTTP 404 Not Found
        """

        result = analyze_logs(logs)

        assert result["status_codes"] == ["404", "500"]

    def test_python_stack_trace_detection(self):
        logs = """
        Traceback (most recent call last):
          File "app/main.py", line 25, in process_request
            raise ValueError("Invalid input")
        ValueError: Invalid input
        """

        result = analyze_logs(logs)

        assert result["exception_type"] == "ValueError"
        assert len(result["affected_code_path"]) > 0
        assert result["failure_point"]["file"] == "app/main.py"
        assert result["failure_point"]["line"] == 25

    def test_java_stack_trace_detection(self):
        logs = """
        ERROR: Application failure
        at com.example.UserService.login(UserService.java:45)
        """

        result = analyze_logs(logs)

        assert len(result["affected_code_path"]) > 0
        assert result["affected_code_path"][0]["file"] == "UserService.java"
        assert result["affected_code_path"][0]["line"] == 45

    def test_node_stack_trace_detection(self):
        logs = """
        ERROR: Application failure
        at processRequest (server.js:20:15)
        """

        result = analyze_logs(logs)

        assert len(result["affected_code_path"]) > 0
        assert result["affected_code_path"][0]["file"] == "server.js"
        assert result["affected_code_path"][0]["line"] == 20
        assert result["affected_code_path"][0]["column"] == 15

    def test_multiline_exception_message(self):
        logs = """
        ValueError:
        Invalid user input
        """

        result = analyze_logs(logs)

        assert result["exception_type"] == "ValueError"
        assert result["error_message"] == "Invalid user input"

    def test_general_application_error(self):
        logs = """
        ERROR: Unexpected application exception occurred
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is True
        assert result["error_type"] == "General Application Error"

    def test_no_error_detected(self):
        logs = """
        INFO: Application started successfully
        INFO: User logged in
        INFO: Request completed
        """

        result = analyze_logs(logs)

        assert result["error_detected"] is False
        assert result["error_type"] == "No Error Detected"

    def test_confidence_score_range(self):
        logs = """
        Traceback (most recent call last):
          File "database.py", line 40, in connect
        OperationalError: database connection failed
        ERROR: Database connection failed
        HTTP 500 Internal Server Error
        """

        result = analyze_logs(logs)

        assert 0.0 <= result["confidence_score"] <= 0.95

    def test_output_structure(self):
        result = analyze_logs("ERROR: Something failed")

        expected_keys = {
            "error_detected",
            "error_type",
            "exception_type",
            "error_message",
            "failure_point",
            "affected_code_path",
            "status_codes",
            "error_lines",
            "confidence_score",
            "suggestion"
        }

        assert set(result.keys()) == expected_keys

    def test_suggestion_is_generated(self):
        logs = "ERROR: Database connection failed"

        result = analyze_logs(logs)

        assert isinstance(result["suggestion"], str)
        assert len(result["suggestion"]) > 0
