
import re
from rag.retrieval import retrieve_similar_bugs


def extract_field(document, field):
    match = re.search(
        rf"^{re.escape(field)}:\s*(.*)$",
        str(document or ""),
        re.IGNORECASE | re.MULTILINE
    )
    return match.group(1).strip() if match else "Not available"


def detect_duplicate_bugs(
    bug_report,
    duplicate_threshold=0.50,
    related_threshold=0.70
):
    if not isinstance(bug_report, dict):
        bug_report = {}

    try:
        duplicate_threshold = float(duplicate_threshold)
        related_threshold = float(related_threshold)
    except (TypeError, ValueError):
        duplicate_threshold, related_threshold = 0.50, 0.70

    if duplicate_threshold < 0 or related_threshold < duplicate_threshold:
        raise ValueError("Invalid duplicate/related distance thresholds.")

    query = "\n".join([
        str(bug_report.get("title") or ""),
        str(bug_report.get("description") or ""),
        str(bug_report.get("steps_to_reproduce") or ""),
        str(bug_report.get("log_text") or "")
    ]).strip()

    if not query:
        return {
            "status": "New",
            "reasoning": "Insufficient bug details for comparison.",
            "duplicate_threshold": duplicate_threshold,
            "related_threshold": related_threshold,
            "matches": []
        }

    try:
        retrieved = retrieve_similar_bugs(query, top_k=10)
    except Exception as error:
        print(f"Duplicate retrieval failed: {error}")
        return {
            "status": "Unable to Compare",
            "reasoning": "Historical retrieval was unavailable. No duplicate conclusion was made.",
            "duplicate_threshold": duplicate_threshold,
            "related_threshold": related_threshold,
            "matches": []
        }

    duplicate_matches = []
    related_matches = []

    for match in retrieved or []:
        if not isinstance(match, dict):
            continue

        try:
            distance = float(match.get("distance"))
        except (TypeError, ValueError):
            continue

        if distance < 0:
            continue

        document = str(match.get("document") or "")

        item = {
            "bug_id": match.get("bug_id", "Not available"),
            "title": extract_field(document, "Title"),
            "component": extract_field(document, "Component"),
            "exception": extract_field(document, "Exception"),
            "resolution": extract_field(document, "Resolution"),
            "severity": match.get("severity", "Not available"),
            "status": match.get("status", "Not available"),
            "distance": round(distance, 4),
            "similarity_score": round(max(0.0, 1.0 - distance) * 100, 2)
        }

        if distance <= duplicate_threshold:
            duplicate_matches.append(item)
        elif distance <= related_threshold:
            related_matches.append(item)

    duplicate_matches.sort(key=lambda item: item["distance"])
    related_matches.sort(key=lambda item: item["distance"])

    if duplicate_matches:
        status = "Potential Duplicate"
        final_matches = duplicate_matches
        reasoning = (
            "One or more historical reports are within the configured "
            "candidate distance threshold. Review their reproduction steps, "
            "component, and error details before confirming a duplicate."
        )
    elif related_matches:
        status = "Related"
        final_matches = related_matches
        reasoning = (
            "Related historical reports were found. Their similarity "
            "does not establish that they describe the same defect."
        )
    else:
        status = "New"
        final_matches = []
        reasoning = (
            "No retrieved reports met the configured distance thresholds. "
            "This does not guarantee that no duplicate exists."
        )

    return {
        "status": status,
        "reasoning": reasoning,
        "duplicate_threshold": duplicate_threshold,
        "related_threshold": related_threshold,
        "matches": final_matches[:5]
    }
