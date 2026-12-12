"""Human-readable explanation builder for every household decision."""

from src.data import ITEMS


def build_explanation(record):
    """Build a concise plain-English summary and per-item explanation."""
    h = record["household"]
    if record["duplicate_of"]:
        summary = (
            f"Blocked as duplicate registration: shares CNIC {h['cnic']} "
            f"with {record['duplicate_of']}."
        )
    else:
        vuln = (
            f"Vulnerable ({', '.join(record['vulnerability_reasons'])})"
            if record["vulnerable"]
            else "Non-vulnerable"
        )
        summary = f"Priority #{record['priority_rank']} · {vuln}."
        if record["missing_fields"]:
            readable = [f.replace("_", " ") for f in record["missing_fields"]]
            summary += f" Missing field(s): {', '.join(readable)}."
        if not record["valid_cnic"] and h.get("has_infant"):
            summary += " Unregistered CNIC: humanitarian food override active."

    approved = [i for i in ITEMS if record["decisions"][i]["status"] == "APPROVED"]
    refused = [i for i in ITEMS if record["decisions"][i]["status"] == "REFUSED"]
    pending = [i for i in ITEMS if record["decisions"][i]["status"] == "PENDING_DATA"]
    waitlisted = [i for i in ITEMS if record["decisions"][i]["status"] == "WAITLISTED_STOCK"]

    return {
        "summary": summary,
        "counts": {
            "approved": len(approved),
            "refused": len(refused),
            "pending": len(pending),
            "waitlisted": len(waitlisted),
        },
    }
