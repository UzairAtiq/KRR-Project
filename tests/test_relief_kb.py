"""Self-checks for ReliefKB classification, overrides, stock limits, and edge cases."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.engine import run_relief_kb


def run_tests():
    res = run_relief_kb(shelter_stock=3, cash_stock=2)
    by_id = {r["household"]["id"]: r for r in res["records"]}

    # Policy 4 exceptions (H4 disabled, H8 child < 5)
    assert by_id["H4"]["decisions"]["food"]["status"] == "APPROVED"
    assert "R4b>R4a" in by_id["H4"]["decisions"]["food"]["rules"]
    assert by_id["H8"]["decisions"]["hygiene"]["status"] == "APPROVED"
    assert "R4b>R4a" in by_id["H8"]["decisions"]["hygiene"]["rules"]

    # Policy 4 normal refusal (H2 no exception)
    assert by_id["H2"]["decisions"]["food"]["status"] == "REFUSED"
    assert by_id["H2"]["decisions"]["food"]["rules"] == ["R4a"]

    # Policy 5 vs Policy 6 conflict (H3 no CNIC + infant)
    assert by_id["H3"]["decisions"]["food"]["status"] == "APPROVED"
    assert "R6>R5" in by_id["H3"]["decisions"]["food"]["rules"]
    assert by_id["H3"]["decisions"]["shelter"]["status"] == "REFUSED"
    assert by_id["H3"]["decisions"]["cash"]["status"] == "REFUSED"

    # Missing data OWA handling (H5)
    assert by_id["H5"]["decisions"]["food"]["status"] == "APPROVED"
    assert by_id["H5"]["decisions"]["hygiene"]["status"] == "APPROVED"
    assert by_id["H5"]["decisions"]["shelter"]["status"] == "PENDING_DATA"
    assert by_id["H5"]["decisions"]["cash"]["status"] == "PENDING_DATA"

    # Duplicate CNIC (H1 primary vs H9 blocked)
    assert by_id["H1"]["duplicate_of"] is None
    assert by_id["H9"]["duplicate_of"] == "H1"
    for item in ("food", "shelter", "hygiene", "cash"):
        assert by_id["H9"]["decisions"][item]["status"] == "REFUSED"

    # Elderly vulnerability (H6) & govt employee exclusion (H7)
    assert by_id["H6"]["vulnerable"] is True
    assert by_id["H7"]["vulnerable"] is False
    assert by_id["H7"]["decisions"]["cash"]["status"] == "REFUSED"

    # Infant outside flood zone still gets food (H10)
    assert by_id["H10"]["decisions"]["food"]["status"] == "APPROVED"
    assert by_id["H10"]["decisions"]["hygiene"]["status"] == "APPROVED"

    # Priority tier ordering: infant/disabled (H3, H5, H4, H10) ahead of child<5/elderly (H1, H8, H6)
    ranks = {hid: by_id[hid]["priority_rank"] for hid in ("H3", "H5", "H4", "H10", "H1", "H8", "H6", "H2", "H7", "H9")}
    assert ranks["H3"] < ranks["H1"] and ranks["H5"] < ranks["H1"]
    assert ranks["H4"] < ranks["H1"] and ranks["H10"] < ranks["H1"]
    assert ranks["H10"] < ranks["H8"] and ranks["H8"] < ranks["H6"]
    assert ranks["H6"] < ranks["H2"] and ranks["H2"] < ranks["H7"]
    assert ranks["H7"] < ranks["H9"]

    # Runtime stock exhaustion check (Rule 9)
    tight = run_relief_kb(shelter_stock=1, cash_stock=1)
    shelter_approved = [
        r["household"]["id"]
        for r in tight["records"]
        if r["decisions"]["shelter"]["status"] == "APPROVED"
    ]
    shelter_waitlisted = [
        r["household"]["id"]
        for r in tight["records"]
        if r["decisions"]["shelter"]["status"] == "WAITLISTED_STOCK"
    ]
    assert len(shelter_approved) == 1
    assert len(shelter_waitlisted) >= 1
    assert tight["stock_remaining"]["shelter"] == 0
    assert tight["stock_remaining"]["cash"] == 0

    print("All ReliefKB assertions passed.")


if __name__ == "__main__":
    run_tests()
