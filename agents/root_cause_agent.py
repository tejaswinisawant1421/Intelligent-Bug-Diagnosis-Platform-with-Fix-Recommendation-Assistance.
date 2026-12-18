
import re
from rag.retrieval import retrieve_similar_bugs


def extract_resolution(document):
    match = re.search(
        r"^Resolution:\s*(.*)$",
        str(document or ""),
        re.IGNORECASE | re.MULTILINE
    )
    return match.group(1).strip() if match else "Not available"


def _safe_retrieve(query):
    if not query.strip():
        return []
    try:
        result = retrieve_similar_bugs(query, top_k=3)
        return result if isinstance(result, list) else []
    except Exception as error:
        print(f"Root cause historical retrieval failed: {error}")
        return []


def analyze_root_cause(bug_report):
    if not isinstance(bug_report, dict):
        bug_report = {}

    title = str(bug_report.get("title") or "")
    description = str(bug_report.get("description") or "")
    log_text = str(bug_report.get("log_text") or "")

    triage = bug_report.get("triage") or {}
    logs = bug_report.get("log_analysis") or {}
    context = bug_report.get("diagnosis_context") or {}

    if not isinstance(triage, dict):
        triage = {}
    if not isinstance(logs, dict):
        logs = {}
    if not isinstance(context, dict):
        context = {}

    category = str(triage.get("category") or "")
    error_type = str(logs.get("error_type") or context.get("error_type") or "")
    exception_type = str(
        logs.get("exception_type") or context.get("exception_type") or ""
    )
    error_message = str(logs.get("error_message") or "")

    text = " ".join([
        title, description, log_text, category,
        error_type, exception_type, error_message
    ]).lower()

    # Prioritize structured, specific findings.
    if (
        "json" in error_type.lower()
        or "jsondecodeerror" in exception_type.lower()
        or "json.decoder" in text
        or "malformed json" in text
        or "invalid json" in text
    ):
        cause = "Invalid JSON Syntax or Parsing Failure"
        explanation = (
            "The available diagnostic evidence indicates that the JSON "
            "document could not be parsed. Possible causes include invalid "
            "quotation marks, missing delimiters, malformed values, or "
            "incorrectly nested brackets. Confirm the exact location "
            "using the parser's line and column information."
        )

    elif "database" in error_type.lower() or category.lower() == "database":
        cause = "Database Connectivity or Query Failure"
        explanation = (
            "The findings indicate a database-related failure. Possible "
            "causes include an unavailable database service, incorrect "
            "connection configuration, network restrictions, exhausted "
            "connections, or an unsuccessful query."
        )

    elif "payment" in error_type.lower() or "payment" in category.lower():
        cause = "Payment Gateway or Transaction Processing Failure"
        explanation = (
            "The evidence indicates a payment integration or transaction "
            "failure. Verify gateway availability, request authentication, "
            "transaction state, and the provider response."
        )

    elif "authentication" in error_type.lower() or "authentication" in category.lower():
        cause = "Authentication or Authorization Failure"
        explanation = (
            "The available evidence indicates that authentication or "
            "authorization did not complete successfully. Check credentials, "
            "token validity, session state, and access permissions."
        )

    elif "file" in error_type.lower() or "file handling" in category.lower():
        cause = "File Processing or Validation Failure"
        explanation = (
            "The evidence indicates a file-processing issue. Check the "
            "file format, content, size, path, and access permissions."
        )

    elif "performance" in error_type.lower() or "timeout" in text:
        cause = "Operation Timeout or Performance Bottleneck"
        explanation = (
            "The operation did not complete within the expected time. "
            "Measure the affected operation and inspect resource usage, "
            "network latency, dependencies, and slow queries."
        )

    elif "500" in text or "server error" in error_type.lower():
        cause = "Backend Application or Server Failure"
        explanation = (
            "The server reported an internal failure. Inspect the server "
            "exception and the request path to identify the failing operation."
        )

    else:
        cause = "Insufficient Evidence to Determine Root Cause"
        explanation = (
            "The supplied report does not contain enough specific diagnostic "
            "evidence to identify a reliable root cause. Reproduce the issue "
            "and collect complete logs and stack traces."
        )

    query = " ".join([
        title, description, log_text,
        category, error_type, exception_type
    ])

    similar_bugs = _safe_retrieve(query)

    evidence = []
    for bug in similar_bugs:
        if not isinstance(bug, dict):
            continue

        document = str(bug.get("document") or "")
        title_match = re.search(
            r"^Title:\s*(.*)$", document, re.I | re.M
        )
        component_match = re.search(
            r"^Component:\s*(.*)$", document, re.I | re.M
        )

        evidence.append({
            "bug_id": bug.get("bug_id", "Unknown"),
            "source": bug.get("source", "Unknown"),
            "title": title_match.group(1).strip() if title_match else "Not available",
            "component": component_match.group(1).strip() if component_match else "Not available",
            "resolution": extract_resolution(document),
            "severity": bug.get("severity", "Not available"),
            "status": bug.get("status", "Not available"),
            "distance": bug.get("distance")
        })

    # Heuristic indicator, not a calibrated probability.
    confidence = 0.45
    if error_type and error_type not in ("General Application Error", "Unknown"):
        confidence += 0.15
    if exception_type != "Unknown" and exception_type:
        confidence += 0.10
    if error_message:
        confidence += 0.05
    if log_text:
        confidence += 0.05

    if cause.startswith("Insufficient"):
        confidence = min(confidence, 0.50)

    confidence = round(min(confidence, 0.80), 2)

    recommendation = (
        "Verify the hypothesis against the exact failing operation, "
        "inspect the relevant stack trace, and compare it with historical "
        "records. Do not treat retrieved records as proof of root cause."
    )

    return {
        "possible_root_cause": cause,
        "explanation": explanation,
        "confidence_score": confidence,
        "recommendation": recommendation,
        "supporting_evidence": evidence,
        "similar_historical_bugs": similar_bugs,
        "reasoning": (
            "The hypothesis prioritizes structured triage and log-analysis "
            "findings, followed by specific error signatures. Historical "
            "records are supporting references, not proof of causation."
        )
    }
