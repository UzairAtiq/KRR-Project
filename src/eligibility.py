"""Defeasible eligibility rules with specificity and humanitarian overrides."""

from src.data import ITEMS


def evaluate_eligibility(classified_record):
    """Evaluate all 4 relief items for one classified household."""
    h = classified_record["household"]
    duplicate_of = classified_record["duplicate_of"]
    valid_cnic = classified_record["valid_cnic"]

    if duplicate_of:
        decisions = {
            item: {
                "status": "REFUSED",
                "rules": ["DUP-CNIC"],
                "reason": f"Duplicate CNIC {h['cnic']} already registered under {duplicate_of}.",
            }
            for item in ITEMS
        }
        return decisions

    cooldown_active = bool(h.get("aid_last_30_days"))
    cooldown_exception = bool(h.get("has_disabled") or h.get("has_child_under_5"))
    cooldown_waived = cooldown_active and cooldown_exception

    decisions = {}
    for item in ITEMS:
        decisions[item] = _evaluate_item(
            h, item, valid_cnic, cooldown_active, cooldown_waived
        )
    return decisions


def _evaluate_item(h, item, valid_cnic, cooldown_active, cooldown_waived):
    rules = []

    if item == "food":
        in_zone = h.get("in_flood_zone")
        has_infant = h.get("has_infant")
        if has_infant:
            rules.append("R6" if valid_cnic else "R6>R5")
            note = "Infant present; food cannot be refused (humanitarian principle)"
            if not valid_cnic:
                note += " despite missing CNIC"
            if cooldown_waived:
                rules.append("R4b>R4a")
                note += f"; 30-day cooldown waived (prior {h['prior_aid_type']} {h['prior_aid_days_ago']}d ago)"
            return {"status": "ELIGIBLE", "rules": rules, "reason": note + "."}

        if not valid_cnic:
            return {"status": "REFUSED", "rules": ["R5"], "reason": "No valid CNIC for head of household."}
        if cooldown_active and not cooldown_waived:
            return {
                "status": "REFUSED",
                "rules": ["R4a"],
                "reason": f"Received {h['prior_aid_type']} {h['prior_aid_days_ago']} days ago without cooldown exception.",
            }
        if in_zone:
            rules.append("R2")
            reason = "Household lives in a declared flood zone."
            if cooldown_waived:
                rules.append("R4b>R4a")
                reason = f"Flood zone eligible; 30-day cooldown waived (prior {h['prior_aid_type']} {h['prior_aid_days_ago']}d ago)."
            return {"status": "ELIGIBLE", "rules": rules, "reason": reason}
        return {"status": "REFUSED", "rules": ["R2"], "reason": "Not in a declared flood zone and no infant present."}

    if not valid_cnic:
        return {"status": "REFUSED", "rules": ["R5"], "reason": "No valid CNIC for head of household."}
    if cooldown_active and not cooldown_waived:
        return {
            "status": "REFUSED",
            "rules": ["R4a"],
            "reason": f"Received {h['prior_aid_type']} {h['prior_aid_days_ago']} days ago without cooldown exception.",
        }

    if item == "shelter":
        dmg = h.get("house_damage")
        if dmg is None:
            return {"status": "PENDING_DATA", "rules": ["OWA-R1"], "reason": "House damage is unknown; field verification required."}
        if dmg == "Full":
            rules.append("R1")
            reason = "House is fully damaged."
            if cooldown_waived:
                rules.append("R4b>R4a")
                reason += f" Cooldown waived (prior {h['prior_aid_type']} {h['prior_aid_days_ago']}d ago)."
            return {"status": "ELIGIBLE", "rules": rules, "reason": reason}
        return {"status": "REFUSED", "rules": ["R1"], "reason": f"House damage is '{dmg}', not Full."}

    if item == "hygiene":
        if h.get("has_child_under_5"):
            rules.append("R3")
            reason = "Household has a child under 5."
            if cooldown_waived:
                rules.append("R4b>R4a")
                reason += f" Cooldown waived (prior {h['prior_aid_type']} {h['prior_aid_days_ago']}d ago)."
            return {"status": "ELIGIBLE", "rules": rules, "reason": reason}
        return {"status": "REFUSED", "rules": ["R3"], "reason": "No child under 5 in household."}

    if item == "cash":
        if h.get("is_govt_employee"):
            return {"status": "REFUSED", "rules": ["R7b"], "reason": "Government employees are not eligible for cash grants."}
        inc = h.get("income_lost")
        if inc is None:
            return {"status": "PENDING_DATA", "rules": ["OWA-R7"], "reason": "Income loss is unknown; field verification required."}
        if inc in ("Crops", "Livestock"):
            rules.append("R7a")
            reason = f"Lost main income source ({inc}) and not a government employee."
            if cooldown_waived:
                rules.append("R4b>R4a")
                reason += f" Cooldown waived (prior {h['prior_aid_type']} {h['prior_aid_days_ago']}d ago)."
            return {"status": "ELIGIBLE", "rules": rules, "reason": reason}
        return {"status": "REFUSED", "rules": ["R7a"], "reason": f"No qualifying crop or livestock income loss (income lost: {inc})."}

    raise ValueError(f"Unknown relief item: {item}")
