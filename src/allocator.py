"""Priority ordering (Rule 8) and runtime stock allocation (Rule 9)."""

from src.data import LIMITED_ITEMS


def allocate_stock(records, shelter_stock, cash_stock):
    """Sort by vulnerability priority and allocate scarce shelter and cash stock."""
    remaining = {
        "shelter": max(0, int(shelter_stock)),
        "cash": max(0, int(cash_stock)),
    }

    ordered = sorted(
        enumerate(records),
        key=lambda pair: (
            1 if pair[1]["duplicate_of"] else 0,
            0 if pair[1]["vulnerable"] else 1,
            -pair[1].get("priority_tier", 0),
            -pair[1]["priority_score"],
            pair[0],
        ),
    )

    for rank, (_, rec) in enumerate(ordered, start=1):
        rec["priority_rank"] = rank
        decisions = rec["decisions"]
        for item, dec in decisions.items():
            if dec["status"] != "ELIGIBLE":
                continue
            if item not in LIMITED_ITEMS:
                dec["status"] = "APPROVED"
                continue
            if remaining[item] > 0:
                remaining[item] -= 1
                dec["status"] = "APPROVED"
                dec["rules"].append("R9")
            else:
                dec["status"] = "WAITLISTED_STOCK"
                dec["rules"].append("R9-LIMIT")
                dec["reason"] += f" Refused/waitlisted due to {item} stock limit reached."

    return remaining
