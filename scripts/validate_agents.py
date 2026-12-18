
import csv
import os

from agents.triage_agent import analyze_bug
from agents.log_analysis_agent import analyze_logs
from agents.orchestrator import run_diagnosis


# -----------------------------------
# 1. Labelled validation test dataset
# -----------------------------------

test_cases = [
    {
        "name": "Payment Gateway",
        "bug": {
            "title": "Payment gateway failure",
            "description": "Payment processing failed during checkout.",
            "log_text": "ERROR: Payment processing failed."
        },
        "category": "Payment Gateway",
        "severity": "High",
        "priority": "High",
        "log_type": "Payment Gateway Error"
    },
    {
        "name": "Database Connection",
        "bug": {
            "title": "Database connection failed",
            "description": "Database connection refused.",
            "log_text": "ERROR: Database connection refused."
        },
        "category": "Database",
        "severity": "High",
        "priority": "High",
        "log_type": "Database Error"
    },
    {
        "name": "Authentication",
        "bug": {
            "title": "Login failed",
            "description": "Invalid credentials during login.",
            "log_text": "ERROR: Authentication failed."
        },
        "category": "Authentication",
        "severity": "High",
        "priority": "High",
        "log_type": "Authentication Error"
    },
    {
        "name": "File Handling",
        "bug": {
            "title": "File upload failed",
            "description": "File upload failed due to permission denied.",
            "log_text": "ERROR: File upload failed."
        },
        "category": "File Handling",
        "severity": "High",
        "priority": "High",
        "log_type": "File Handling Error"
    },
    {
        "name": "Performance",
        "bug": {
            "title": "Application is slow",
            "description": "High response time during requests.",
            "log_text": "ERROR: Request timeout."
        },
        "category": "Performance",
        "severity": "Medium",
        "priority": "Medium",
        "log_type": "Performance Error"
    },
    {
        "name": "User Interface",
        "bug": {
            "title": "Button not working",
            "description": "The submit button is not working.",
            "log_text": "ERROR: Button not working."
        },
        "category": "User Interface",
        "severity": "High",
        "priority": "High",
        "log_type": "General Application Error"
    },
    {
        "name": "External Service",
        "bug": {
            "title": "External API failed",
            "description": "Third party service is unavailable.",
            "log_text": "ERROR: External API failed."
        },
        "category": "External Service",
        "severity": "High",
        "priority": "High",
        "log_type": "General Application Error"
    },
    {
        "name": "Application Error",
        "bug": {
            "title": "Application crash",
            "description": "Application crash due to unhandled exception.",
            "log_text": "RuntimeError: Application crash"
        },
        "category": "Application Error",
        "severity": "High",
        "priority": "High",
        "log_type": "General Application Error"
    },
    {
        "name": "General Bug",
        "bug": {
            "title": "Unexpected behavior",
            "description": "Some unexpected behavior was observed.",
            "log_text": ""
        },
        "category": "General",
        "severity": "Low",
        "priority": "Low",
        "log_type": "No Logs Provided"
    },
    {
        "name": "Critical System Failure",
        "bug": {
            "title": "System unavailable",
            "description": "Complete system failure and data loss.",
            "log_text": "CRITICAL: Complete system failure."
        },
        "category": "General",
        "severity": "Critical",
        "priority": "Urgent",
        "log_type": "General Application Error"
    }
    ,
    {
        "name": "Python ValueError",
        "bug": {
            "title": "Invalid user input",
            "description": "Application crashes while processing user input.",
            "log_text": '''Traceback (most recent call last):
  File "app.py", line 25, in login
    raise ValueError("Invalid user")
ValueError: Invalid user'''
        },
        "category": "Application Error",
        "severity": "High",
        "priority": "High",
        "log_type": "General Application Error"
    },
    {
        "name": "Java Null Pointer",
        "bug": {
            "title": "Java application crash",
            "description": "Login service crashes due to null user object.",
            "log_text": "java.lang.NullPointerException: User object is null"
        },
        "category": "Application Error",
        "severity": "High",
        "priority": "High",
        "log_type": "General Application Error"
    },
    {
        "name": "JavaScript Runtime Error",
        "bug": {
            "title": "Runtime error in application",
            "description": "Application throws an unexpected runtime error.",
            "log_text": "ERROR: TypeError: Cannot read properties of undefined"
        },
        "category": "Application Error",
        "severity": "High",
        "priority": "High",
        "log_type": "General Application Error"
    },
    {
        "name": "HTTP 500",
        "bug": {
            "title": "Internal server error",
            "description": "Server returns HTTP 500.",
            "log_text": "ERROR: HTTP/1.1 500 Internal Server Error"
        },
        "category": "Application Error",
        "severity": "High",
        "priority": "High",
        "log_type": "Server Error"
    },
    {
        "name": "HTTP 404",
        "bug": {
            "title": "Resource not found",
            "description": "Requested resource was not found.",
            "log_text": "ERROR: HTTP 404 Not Found"
        },
        "category": "General",
        "severity": "Low",
        "priority": "Low",
        "log_type": "Resource Not Found Error"
    },
    {
        "name": "Database Timeout",
        "bug": {
            "title": "Database timeout",
            "description": "Database query timeout.",
            "log_text": "ERROR: Database timeout after 30 seconds."
        },
        "category": "Database",
        "severity": "Medium",
        "priority": "Medium",
        "log_type": "Database Error"
    },
    {
        "name": "File Permission Error",
        "bug": {
            "title": "File permission denied",
            "description": "File upload failed because permission was denied.",
            "log_text": "ERROR: File upload failed. Permission denied."
        },
        "category": "File Handling",
        "severity": "High",
        "priority": "High",
        "log_type": "File Handling Error"
    },
    {
        "name": "Payment Declined",
        "bug": {
            "title": "Payment declined",
            "description": "Payment provider declined the transaction.",
            "log_text": "ERROR: Payment declined."
        },
        "category": "Payment Gateway",
        "severity": "High",
        "priority": "High",
        "log_type": "Payment Gateway Error"
    },
    {
        "name": "Connection Refused",
        "bug": {
            "title": "External API connection failed",
            "description": "Third party service connection was refused.",
            "log_text": "ConnectionError: Connection refused"
        },
        "category": "External Service",
        "severity": "High",
        "priority": "High",
        "log_type": "Connection Error"
    },
    {
        "name": "Description Only",
        "bug": {
            "title": "Application loading is slow",
            "description": "The application takes a long time to load.",
            "log_text": ""
        },
        "category": "Performance",
        "severity": "Medium",
        "priority": "Medium",
        "log_type": "No Logs Provided"
    }

]


# -----------------------------------
# 2. Run validation
# -----------------------------------

results = []

category_correct = 0
severity_correct = 0
priority_correct = 0
log_correct = 0

print("\nBUG DIAGNOSIS ACCURACY VALIDATION")
print("================================")

for index, case in enumerate(test_cases, start=1):

    bug = case["bug"]

    triage = analyze_bug(bug)
    logs = analyze_logs(bug.get("log_text", ""))

    # Also run complete multi-agent workflow
    diagnosis = run_diagnosis(bug)

    category_ok = triage["category"] == case["category"]
    severity_ok = triage["suggested_severity"] == case["severity"]
    priority_ok = triage["suggested_priority"] == case["priority"]
    log_ok = logs["error_type"] == case["log_type"]

    category_correct += category_ok
    severity_correct += severity_ok
    priority_correct += priority_ok
    log_correct += log_ok

    print(f"\nTest {index}: {case['name']}")
    print("Category:", triage["category"],
          "| Expected:", case["category"],
          "|", "PASS" if category_ok else "FAIL")

    print("Severity:", triage["suggested_severity"],
          "| Expected:", case["severity"],
          "|", "PASS" if severity_ok else "FAIL")

    print("Priority:", triage["suggested_priority"],
          "| Expected:", case["priority"],
          "|", "PASS" if priority_ok else "FAIL")

    print("Log Type:", logs["error_type"],
          "| Expected:", case["log_type"],
          "|", "PASS" if log_ok else "FAIL")

    results.append({
        "test_name": case["name"],
        "expected_category": case["category"],
        "actual_category": triage["category"],
        "category_result": "PASS" if category_ok else "FAIL",
        "expected_severity": case["severity"],
        "actual_severity": triage["suggested_severity"],
        "severity_result": "PASS" if severity_ok else "FAIL",
        "expected_priority": case["priority"],
        "actual_priority": triage["suggested_priority"],
        "priority_result": "PASS" if priority_ok else "FAIL",
        "expected_log_type": case["log_type"],
        "actual_log_type": logs["error_type"],
        "log_result": "PASS" if log_ok else "FAIL"
    })


# -----------------------------------
# 3. Calculate accuracy
# -----------------------------------

total = len(test_cases)

category_accuracy = category_correct / total * 100
severity_accuracy = severity_correct / total * 100
priority_accuracy = priority_correct / total * 100
log_accuracy = log_correct / total * 100

print("\n\nFINAL VALIDATION SUMMARY")
print("========================")
print(f"Total test cases: {total}")

print(f"Category Accuracy: {category_accuracy:.2f}%")
print(f"Severity Accuracy: {severity_accuracy:.2f}%")
print(f"Priority Accuracy: {priority_accuracy:.2f}%")
print(f"Log Classification Accuracy: {log_accuracy:.2f}%")


# -----------------------------------
# 4. Save results to CSV
# -----------------------------------

os.makedirs("docs", exist_ok=True)

output_file = "docs/agent_validation_results.csv"

with open(output_file, "w", newline="", encoding="utf-8") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=results[0].keys()
    )

    writer.writeheader()
    writer.writerows(results)

print("\nDetailed results saved to:", output_file)
