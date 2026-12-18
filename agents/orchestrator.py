
from agents.triage_agent import analyze_bug
from agents.log_analysis_agent import analyze_logs
from agents.root_cause_agent import analyze_root_cause
from agents.remediation_agent import recommend_fix
from agents.duplicate_detection_agent import detect_duplicate_bugs


def safe_agent_call(agent_name, function, *args):
    try:
        result = function(*args)

        if isinstance(result, dict):
            return result

        return {
            "error": f"{agent_name} returned an unexpected result type."
        }

    except Exception as error:
        print(f"{agent_name} failed: {error}")
        return {"error": str(error)}


def _valid_result(result):
    return isinstance(result, dict) and "error" not in result


def run_diagnosis(bug_report):
    if not isinstance(bug_report, dict):
        bug_report = {}

    results = {}

    # 1. Triage
    triage = safe_agent_call(
        "Triage Agent",
        analyze_bug,
        bug_report
    )
    results["triage"] = triage

    # 2. Log analysis
    log_text = str(bug_report.get("log_text") or "")

    log_result = safe_agent_call(
        "Log Analysis Agent",
        analyze_logs,
        log_text
    )
    results["log_analysis"] = log_result

    # Only valid outputs are used as diagnostic context.
    valid_triage = triage if _valid_result(triage) else {}
    valid_logs = log_result if _valid_result(log_result) else {}

    diagnosis_context = {
        "severity": valid_triage.get("suggested_severity"),
        "priority": valid_triage.get("suggested_priority"),
        "category": valid_triage.get("category"),
        "affected_component": valid_triage.get("affected_component"),
        "triage_confidence": valid_triage.get("confidence_score"),
        "exception_type": valid_logs.get("exception_type"),
        "error_type": valid_logs.get("error_type"),
        "error_message": valid_logs.get("error_message"),
        "failure_point": valid_logs.get("failure_point"),
        "affected_code_path": valid_logs.get("affected_code_path")
    }

    shared_context = {
        **bug_report,
        "triage": valid_triage,
        "log_analysis": valid_logs,
        "diagnosis_context": diagnosis_context
    }

    # 3. Root cause
    root_result = safe_agent_call(
        "Root Cause Agent",
        analyze_root_cause,
        shared_context
    )
    results["root_cause"] = root_result

    valid_root = root_result if _valid_result(root_result) else {}

    shared_context["root_cause"] = valid_root

    diagnosis_context["root_cause"] = (
        valid_root.get("possible_root_cause")
    )
    diagnosis_context["root_cause_confidence"] = (
        valid_root.get("confidence_score", 0)
    )

    results["common_context"] = diagnosis_context

    # 4. Remediation
    remediation = safe_agent_call(
        "Remediation Agent",
        recommend_fix,
        shared_context
    )
    results["remediation"] = remediation

    # 5. Duplicate detection
    duplicates = safe_agent_call(
        "Duplicate Detection Agent",
        detect_duplicate_bugs,
        shared_context
    )
    results["duplicates"] = duplicates

    # Preserve the established result keys for application compatibility.
    return results
