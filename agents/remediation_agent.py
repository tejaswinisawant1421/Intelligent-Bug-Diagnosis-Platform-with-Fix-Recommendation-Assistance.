
import re
from rag.retrieval import retrieve_similar_bugs


def extract_field(document, field):
    match = re.search(
        rf"^{re.escape(field)}:\s*(.*)$",
        str(document or ""),
        re.IGNORECASE | re.MULTILINE
    )
    return match.group(1).strip() if match else "Not available"


def is_actionable_resolution(resolution):
    excluded = {
        "", "DUPLICATE", "WONTFIX", "WORKSFORME",
        "MOVED", "INVALID", "NOT AVAILABLE"
    }
    return str(resolution or "").strip().upper() not in excluded


def _retrieve(query):
    if not query.strip():
        return []
    try:
        result = retrieve_similar_bugs(query, top_k=3)
        return result if isinstance(result, list) else []
    except Exception as error:
        print(f"Remediation retrieval failed: {error}")
        return []


def recommend_fix(bug_report):
    if not isinstance(bug_report, dict):
        bug_report = {}

    title = str(bug_report.get("title") or "")
    description = str(bug_report.get("description") or "")
    log_text = str(bug_report.get("log_text") or "")

    triage = bug_report.get("triage") or {}
    logs = bug_report.get("log_analysis") or {}
    context = bug_report.get("diagnosis_context") or {}
    root = bug_report.get("root_cause") or {}

    if not isinstance(triage, dict):
        triage = {}
    if not isinstance(logs, dict):
        logs = {}
    if not isinstance(context, dict):
        context = {}
    if not isinstance(root, dict):
        root = {}

    category = str(triage.get("category") or "")
    error_type = str(logs.get("error_type") or context.get("error_type") or "")
    exception_type = str(logs.get("exception_type") or context.get("exception_type") or "")
    error_message = str(logs.get("error_message") or "")

    root_hypothesis = (
        root.get("possible_root_cause")
        or context.get("root_cause")
        or "Not available"
    )
    root_confidence = root.get(
        "confidence_score",
        context.get("root_cause_confidence", 0)
    )

    text = " ".join([
        title, description, log_text, category,
        error_type, exception_type, error_message,
        str(root_hypothesis)
    ]).lower()

    # Specific problem signatures first.
    if (
        "json" in error_type.lower()
        or "jsondecodeerror" in exception_type.lower()
        or "json.decoder" in text
        or "invalid json" in text
        or "malformed json" in text
        or "expecting property name" in text
        or "expecting ',' delimiter" in text
        or "unterminated string" in text
    ):
        problem = "JSON Parsing Failure"
        fix = (
            "Correct the malformed JSON and validate it before "
            "the application attempts to load or process it."
        )
        steps = [
            "Inspect the parser's reported line and column.",
            "Check for missing commas, colons, or quotation marks.",
            "Ensure JSON property names and strings use double quotes.",
            "Check matching braces and brackets.",
            "Validate the document using the application's JSON parser.",
            "Add input validation and clear error handling for invalid JSON.",
            "Retest using both valid and deliberately malformed JSON files."
        ]
        code = '''import json

try:
    with open("config.json", encoding="utf-8") as file:
        config = json.load(file)
except json.JSONDecodeError as error:
    print(f"Invalid JSON at line {error.lineno}, column {error.colno}")
    raise
'''

    elif "database" in error_type.lower() or category.lower() == "database":
        problem = "Database Connectivity or Query Failure"
        fix = (
            "Investigate database availability, connection configuration, "
            "network access, connection limits, and the failing query."
        )
        steps = [
            "Confirm the database service is running and healthy.",
            "Verify the configured host, port, database name, and driver.",
            "Check credentials using a secure secret-management mechanism.",
            "Inspect network routes, DNS, firewall, and TLS settings.",
            "Check connection-pool usage and database connection limits.",
            "Review database logs and the failing query.",
            "Test the connection and operation independently."
        ]
        code = '''# Example diagnostic pattern; adapt to your database driver.
try:
    connection = create_database_connection()
    connection.ping()
except DatabaseConnectionError as error:
    logger.exception("Database connection failed")
    raise
finally:
    if connection:
        connection.close()
'''

    elif "payment" in error_type.lower() or category.lower() == "payment gateway":
        problem = "Payment Gateway or Transaction Failure"
        fix = (
            "Verify gateway availability, authentication, transaction "
            "state, callback handling, and provider response."
        )
        steps = [
            "Check the payment provider's service status.",
            "Verify API credentials and environment configuration.",
            "Inspect the request and response using redacted logs.",
            "Check timeout and retry policies.",
            "Use idempotency controls before retrying transactions.",
            "Verify transaction status with the provider before resubmission.",
            "Test against the provider's sandbox environment."
        ]
        code = '''# Illustrative pattern; use the payment provider's SDK.
try:
    response = payment_client.create_payment(
        amount=amount,
        idempotency_key=unique_request_id
    )
except PaymentProviderError:
    logger.exception("Payment request failed")
    raise
'''

    elif "authentication" in error_type.lower() or category.lower() == "authentication":
        problem = "Authentication or Authorization Failure"
        fix = (
            "Check credential validation, token lifecycle, session "
            "configuration, and access-control policies."
        )
        steps = [
            "Inspect the authentication response and status code.",
            "Verify credential validation without logging passwords.",
            "Check token expiration, issuer, audience, and signature.",
            "Review session and cookie configuration.",
            "Verify user roles and resource permissions.",
            "Test valid, invalid, expired, and unauthorized sessions."
        ]
        code = '''# Illustrative validation flow.
if not token:
    raise AuthenticationError("Missing access token")

claims = validate_token_signature_and_claims(token)
authorize_user(claims, requested_resource)
'''

    elif "file" in error_type.lower() or category.lower() == "file handling":
        problem = "File Processing or Validation Failure"
        fix = (
            "Validate file type and content, verify file access, "
            "and inspect size and storage constraints."
        )
        steps = [
            "Check the file path and whether the file exists.",
            "Validate file format using content, not just its extension.",
            "Check file size limits and available storage.",
            "Verify read/write permissions for the application process.",
            "Inspect encoding and file corruption.",
            "Test with a known-good file and a malformed file."
        ]
        code = '''from pathlib import Path

path = Path(upload_path)

if not path.is_file():
    raise FileNotFoundError("Input file does not exist")

if path.stat().st_size > MAX_ALLOWED_BYTES:
    raise ValueError("File exceeds the configured size limit")
'''

    elif "performance" in error_type.lower() or "timeout" in text:
        problem = "Performance or Operation Timeout"
        fix = (
            "Measure the slow operation and identify whether the bottleneck "
            "is CPU, memory, database, network, or an external dependency."
        )
        steps = [
            "Record the operation's start time and duration.",
            "Inspect CPU, memory, and thread usage.",
            "Identify slow database queries and external requests.",
            "Review timeout settings at each service boundary.",
            "Profile the bottleneck before optimizing.",
            "Load-test the change and compare latency."
        ]
        code = '''import time

start = time.perf_counter()
try:
    perform_operation()
finally:
    elapsed = time.perf_counter() - start
    logger.info("Operation duration: %.3f seconds", elapsed)
'''

    elif "500" in text or "server error" in error_type.lower():
        problem = "Backend Server Error"
        fix = (
            "Inspect the server-side exception, request context, "
            "dependencies, and error-handling path."
        )
        steps = [
            "Correlate the failed request with server logs.",
            "Inspect the full exception and stack trace.",
            "Check dependent services and database calls.",
            "Validate request data and server-side assumptions.",
            "Add appropriate exception handling and tests.",
            "Retest the endpoint with normal and invalid requests."
        ]
        code = '''try:
    result = process_request(request)
except KnownApplicationError:
    logger.exception("Request processing failed")
    raise
'''

    else:
        problem = "Unclassified Application Issue"
        fix = (
            "Collect sufficient diagnostic information before choosing "
            "a code change. Reproduce the issue and isolate the failing component."
        )
        steps = [
            "Record exact reproduction steps.",
            "Capture complete logs and stack traces.",
            "Identify the affected component and request.",
            "Reproduce the failure in a controlled environment.",
            "Form and test a root-cause hypothesis.",
            "Add a regression test before applying the fix."
        ]
        code = "# Add a targeted fix after identifying the failing component."

    query = " ".join([
        title, description, log_text, category,
        error_type, exception_type, str(root_hypothesis)
    ])

    similar = _retrieve(query)
    evidence = []
    fixes = []

    for bug in similar:
        if not isinstance(bug, dict):
            continue

        document = str(bug.get("document") or "")
        resolution = extract_field(document, "Resolution")

        try:
            distance = float(bug.get("distance"))
        except (TypeError, ValueError):
            distance = None

        item = {
            "bug_id": bug.get("bug_id", "Not available"),
            "source": bug.get("source", "Not available"),
            "title": extract_field(document, "Title"),
            "component": extract_field(document, "Component"),
            "resolution": resolution,
            "severity": bug.get("severity", "Not available"),
            "status": bug.get("status", "Not available"),
            "distance": round(distance, 4) if distance is not None else None
        }
        evidence.append(item)

        if is_actionable_resolution(resolution):
            fixes.append({
                "bug_id": item["bug_id"],
                "historical_resolution": resolution
            })

    confidence = 0.55
    if error_type:
        confidence += 0.10
    if exception_type and exception_type != "Unknown":
        confidence += 0.05
    if log_text:
        confidence += 0.05
    if root_hypothesis != "Not available":
        confidence += 0.05

    return {
        "problem": problem,
        "recommended_fix": fix,
        "steps": steps,
        "code_example": code,
        "root_cause_hypothesis": root_hypothesis,
        "root_cause_confidence": root_confidence,
        "confidence_score": round(min(confidence, 0.85), 2),
        "reasoning": (
            "Troubleshooting guidance was selected using structured "
            "triage, log-analysis, and root-cause findings. Historical "
            "resolutions are shown as references and are not assumed "
            "to be verified fixes for this report."
        ),
        "recommendation_source": (
            "Problem-specific rule-based troubleshooting guidance "
            "with semantic retrieval of historical bug reports"
        ),
        "historical_evidence": evidence,
        "historical_fixes": fixes,
        "similar_historical_bugs": similar
    }
