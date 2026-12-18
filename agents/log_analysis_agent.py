
import re


def analyze_logs(log_text):
    if not isinstance(log_text, str) or not log_text.strip():
        return {
            "error_detected": False,
            "error_type": "No Logs Provided",
            "exception_type": "Unknown",
            "error_message": "No log information provided",
            "failure_point": {},
            "affected_code_path": [],
            "status_codes": [],
            "error_lines": [],
            "confidence_score": 0.0,
            "suggestion": "Please provide application logs for analysis."
        }

    lines = log_text.splitlines()
    lower = log_text.lower()

    error_keywords = (
        "error", "exception", "traceback", "failed",
        "failure", "critical", "fatal", "caused by"
    )

    error_lines = [
        line.strip() for line in lines
        if any(word in line.lower() for word in error_keywords)
    ]

    status_codes = sorted(set(re.findall(
        r"\b(?:HTTP/\d(?:\.\d)?\s+)?([45]\d{2})\b",
        log_text,
        re.IGNORECASE
    )))

    exception_type = "Unknown"
    error_message = "No specific error message found"

    # Recognize qualified Python exception names and multiline messages.
    exception_pattern = re.compile(
        r"([A-Za-z_][\w.]*(?:Error|Exception|Failure))\s*:\s*(.*)",
        re.IGNORECASE
    )

    for index, line in enumerate(lines):
        match = exception_pattern.search(line.strip())
        if match:
            exception_type = match.group(1).split(".")[-1]
            message = match.group(2).strip()

            if not message:
                for following in lines[index + 1:index + 3]:
                    if following.strip():
                        message = following.strip()
                        break

            error_message = message or line.strip()
            break

    if exception_type == "Unknown":
        match = re.search(
            r"\b([A-Za-z_][\w.]*Error)\b",
            log_text
        )
        if match:
            exception_type = match.group(1).split(".")[-1]

    # Detect source locations.
    affected_code_path = []

    for line in lines:
        line = line.strip()

        py = re.search(
            r'File "([^"]+)", line (\d+), in ([\w<>.]+)', line
        )
        java = re.search(
            r'at ([\w.$]+)\(([^:()]+):(\d+)\)', line
        )
        node = re.search(
            r'at (?:(.*?) \()?(.+?):(\d+):(\d+)\)?$', line
        )

        if py:
            affected_code_path.append({
                "file": py.group(1),
                "line": int(py.group(2)),
                "method": py.group(3),
                "class": "Unknown"
            })
        elif java:
            method = java.group(1).rsplit(".", 1)
            affected_code_path.append({
                "file": java.group(2),
                "line": int(java.group(3)),
                "class": method[0] if len(method) > 1 else "Unknown",
                "method": method[-1]
            })
        elif node:
            affected_code_path.append({
                "file": node.group(2),
                "line": int(node.group(3)),
                "column": int(node.group(4)),
                "method": node.group(1) or "Unknown",
                "class": "Unknown"
            })

    failure_point = (
        affected_code_path[0] if affected_code_path else {}
    )

    # Specific signatures must be evaluated before broad categories.
    if (
        "jsondecodeerror" in lower
        or "json.decoder" in lower
        or "invalid json" in lower
        or "malformed json" in lower
        or "expecting property name" in lower
        or "expecting ',' delimiter" in lower
        or "unterminated string" in lower
        or "invalid control character" in lower
    ):
        error_type = "JSON Parsing Error"
        suggestion = (
            "Inspect the reported JSON line and column, correct the "
            "syntax, and validate the document with a JSON parser."
        )

    elif any(x in lower for x in [
        "payment gateway", "payment processing",
        "payment provider", "transaction failed", "payment declined"
    ]):
        error_type = "Payment Gateway Error"
        suggestion = (
            "Check payment service availability, API authentication, "
            "transaction status, and network connectivity."
        )

    elif any(x in lower for x in [
        "database", "sqlalchemy", "mysql", "postgresql",
        "mongodb", "sqlite", "sql error", "operationalerror"
    ]):
        error_type = "Database Error"
        suggestion = (
            "Check database availability, connection settings, "
            "credentials, network access, and query errors."
        )

    elif any(x in lower for x in [
        "authentication", "unauthorized", "invalid password",
        "login failed", "access denied", "token expired"
    ]):
        error_type = "Authentication Error"
        suggestion = (
            "Inspect credential validation, token expiration, "
            "authentication configuration, and user permissions."
        )

    elif any(x in lower for x in [
        "file upload", "file not found", "file download",
        "permission denied"
    ]):
        error_type = "File Handling Error"
        suggestion = (
            "Check file paths, permissions, file format, "
            "size limits, and storage availability."
        )

    elif any(x in lower for x in [
        "timeout", "slow response", "high response time", "latency"
    ]):
        error_type = "Performance Error"
        suggestion = (
            "Measure response times and inspect resource usage, "
            "slow operations, and service dependencies."
        )

    elif "404" in lower or "not found" in lower:
        error_type = "Resource Not Found Error"
        suggestion = "Check the requested resource path and endpoint."

    elif "500" in lower or "internal server error" in lower:
        error_type = "Server Error"
        suggestion = "Inspect backend exceptions and server logs."

    elif exception_type != "Unknown" or error_lines or status_codes:
        error_type = "General Application Error"
        suggestion = (
            "Inspect the exception, relevant stack trace, and "
            "surrounding application logs."
        )

    else:
        error_type = "No Error Detected"
        suggestion = "No clear error signature was detected."

    error_detected = bool(
        error_lines or status_codes or exception_type != "Unknown"
    )

    confidence = 0.45
    if exception_type != "Unknown":
        confidence += 0.20
    if error_lines:
        confidence += 0.10
    if status_codes:
        confidence += 0.05
    if failure_point:
        confidence += 0.10
    if error_type not in ("General Application Error", "No Error Detected"):
        confidence += 0.10

    return {
        "error_detected": error_detected,
        "error_type": error_type,
        "exception_type": exception_type,
        "error_message": error_message,
        "failure_point": failure_point,
        "affected_code_path": affected_code_path,
        "status_codes": status_codes,
        "error_lines": error_lines,
        "confidence_score": round(min(confidence, 0.95), 2),
        "suggestion": suggestion
    }
