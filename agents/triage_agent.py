
import re


def _text(value):
    return str(value or "").strip()


def analyze_bug(bug_report):
    if not isinstance(bug_report, dict):
        bug_report = {}

    title = _text(bug_report.get("title"))
    description = _text(bug_report.get("description"))
    log_text = _text(bug_report.get("log_text"))

    text = f"{title}\n{description}\n{log_text}".lower()

    signatures = [
        ("Configuration / JSON Parsing", [
            "jsondecodeerror", "json.decoder", "json parsing error",
            "invalid json", "malformed json", "expecting property name",
            "expecting ',' delimiter", "unterminated string",
            "invalid control character"
        ]),
        ("Database", [
            "database connection refused", "database connection timeout",
            "database connection failed", "database unavailable",
            "failed to connect to database", "database error",
            "sqlalchemyerror", "operationalerror"
        ]),
        ("Payment Gateway", [
            "payment gateway", "payment processing failed",
            "transaction declined", "payment provider error"
        ]),
        ("Authentication", [
            "authentication failed", "invalid credentials",
            "unauthorized", "token expired", "access denied"
        ]),
        ("File Handling", [
            "file upload failed", "file processing error",
            "file not found", "permission denied"
        ]),
    ]

    category = None
    matched_keywords = []

    for name, markers in signatures:
        matches = [m for m in markers if m in text]
        if matches:
            category = name
            matched_keywords = matches
            break

    if category is None:
        categories = {
            "Payment Gateway": ["payment", "transaction", "gateway"],
            "Database": ["database", "sql", "mysql", "postgresql", "mongodb"],
            "Authentication": ["login", "authentication", "password", "token"],
            "File Handling": ["file", "upload", "download", "attachment"],
            "Performance": ["slow", "latency", "response time", "timeout"],
            "User Interface": ["button", "layout", "display", "screen", "ui"],
            "External Service": ["external api", "third party", "web service"],
            "Application Error": ["exception", "crash", "runtime error", "500"]
        }

        scores = {
            name: sum(text.count(word) for word in words)
            for name, words in categories.items()
        }

        best = max(scores, key=scores.get)

        if scores[best]:
            category = best
            matched_keywords = [
                word for word in categories[best] if word in text
            ]
        else:
            category = "General"

    components = {
        "Configuration / JSON Parsing": "Configuration Module",
        "Payment Gateway": "Payment Gateway Module",
        "Database": "Database Module",
        "Authentication": "Authentication Module",
        "File Handling": "File Handling Module",
        "Performance": "Performance Module",
        "User Interface": "User Interface Module",
        "External Service": "External Service Module",
        "Application Error": "Application Module",
        "General": "Unknown Component"
    }

    critical = [
        "data loss", "security breach", "system unavailable",
        "complete system failure", "critical failure"
    ]

    high = [
        "system crash", "application crash", "database unavailable",
        "connection refused", "payment failed", "service unavailable",
        "authentication failed", "unauthorized access", "500 internal server error"
    ]

    medium = [
        "timeout", "slow", "delay", "intermittent error",
        "incorrect display", "jsondecodeerror", "invalid json",
        "malformed json"
    ]

    if any(word in text for word in critical):
        severity = "Critical"
        severity_evidence = [w for w in critical if w in text]
    elif any(word in text for word in high):
        severity = "High"
        severity_evidence = [w for w in high if w in text]
    elif any(word in text for word in medium):
        severity = "Medium"
        severity_evidence = [w for w in medium if w in text]
    else:
        severity = "Low"
        severity_evidence = []

    priority = {
        "Critical": "Urgent",
        "High": "High",
        "Medium": "Medium",
        "Low": "Low"
    }[severity]

    confidence = 0.60
    if matched_keywords:
        confidence += 0.15
    if title:
        confidence += 0.05
    if description:
        confidence += 0.05
    if log_text:
        confidence += 0.10
    if category == "General":
        confidence = min(confidence, 0.60)

    reasoning = (
        f"{category} selected using diagnostic indicators: "
        f"{', '.join(matched_keywords) if matched_keywords else 'no specific signature found'}. "
        f"{severity} severity selected using: "
        f"{', '.join(severity_evidence) if severity_evidence else 'no explicit impact indicators'}. "
        f"{priority} priority assigned using the severity mapping."
    )

    return {
        "category": category,
        "suggested_severity": severity,
        "suggested_priority": priority,
        "affected_component": components[category],
        "confidence_score": round(min(confidence, 0.95), 2),
        "reasoning": reasoning
    }
