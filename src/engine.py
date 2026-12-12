"""Main ReliefKB reasoning pipeline."""

from src.allocator import allocate_stock
from src.classifier import classify_households
from src.data import HOUSEHOLDS, ITEMS
from src.eligibility import evaluate_eligibility
from src.explainer import build_explanation


def run_relief_kb(shelter_stock=3, cash_stock=2, households=None):
    """Run classify -> eligibility -> stock allocation -> explanation pipeline."""
    source = households if households is not None else HOUSEHOLDS
    records = classify_households(source)

    for rec in records:
        rec["decisions"] = evaluate_eligibility(rec)

    remaining_stock = allocate_stock(records, shelter_stock, cash_stock)

    for rec in records:
        rec["explanation"] = build_explanation(rec)

    totals = {"approved": 0, "refused": 0, "pending": 0, "waitlisted": 0}
    for rec in records:
        for item in ITEMS:
            st = rec["decisions"][item]["status"]
            if st == "APPROVED":
                totals["approved"] += 1
            elif st == "REFUSED":
                totals["refused"] += 1
            elif st == "PENDING_DATA":
                totals["pending"] += 1
            elif st == "WAITLISTED_STOCK":
                totals["waitlisted"] += 1

    return {
        "stock_input": {"shelter": int(shelter_stock), "cash": int(cash_stock)},
        "stock_remaining": remaining_stock,
        "totals": totals,
        "records": records,
    }


if __name__ == "__main__":
    output = run_relief_kb()
    for rec in output["records"]:
        h = rec["household"]
        print(f"{h['id']} ({h['head']}): {rec['explanation']['summary']}")
        for item in ITEMS:
            d = rec["decisions"][item]
            print(f"  - {item}: {d['status']} [{', '.join(d['rules'])}] -> {d['reason']}")
