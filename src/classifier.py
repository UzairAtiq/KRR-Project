"""Household classification: vulnerability, missing fields, and duplicate CNICs."""


def classify_households(households):
    """Classify each household and detect duplicate CNIC registrations."""
    seen_cnics = {}
    results = []

    for h in households:
        cnic = h.get("cnic")
        duplicate_of = None
        if cnic:
            if cnic in seen_cnics:
                duplicate_of = seen_cnics[cnic]
            else:
                seen_cnics[cnic] = h["id"]

        reasons = []
        tier = 0
        score = 0
        if h.get("has_disabled"):
            reasons.append("disabled member")
            tier = 2
            score += 3
        if h.get("has_infant"):
            reasons.append("infant")
            tier = 2
            score += 3
        if h.get("has_child_under_5") and not h.get("has_infant"):
            reasons.append("child under 5")
            tier = max(tier, 1)
            score += 2
        if h.get("has_elderly"):
            reasons.append("elderly members (>=65)")
            tier = max(tier, 1)
            score += 2
        if h.get("has_infant") and not cnic:
            score += 1
        if (h.get("member_count") or 0) >= 6:
            score += 1

        missing_fields = [
            field for field in ("house_damage", "income_lost") if h.get(field) is None
        ]

        results.append({
            "household": h,
            "vulnerable": len(reasons) > 0,
            "vulnerability_reasons": reasons,
            "priority_tier": tier,
            "priority_score": score,
            "missing_fields": missing_fields,
            "duplicate_of": duplicate_of,
            "valid_cnic": bool(cnic),
        })

    return results
