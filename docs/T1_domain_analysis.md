# T1. Domain Analysis and Requirements

## T1.1 Competency Questions (At Least One Per Stakeholder)

1. **District Relief Cell:** Which household records share an identical CNIC code (`C-101`) so duplicate payments can be blocked before dispatch?
2. **District Relief Cell:** Given runtime stock limits (`S` shelter kits, `C` cash grants), which households receive scarce items first and which are placed on waitlists/refused due to stock exhaustion?
3. **Affected Households:** Why was a household refused a specific relief item (e.g., `H7` refused cash grant despite crop loss, or `H3` refused shelter/hygiene/cash due to missing CNIC)?
4. **Affected Households:** Which households that received aid within the last 30 days still qualify under an exception (`H4`, `H8`)?
5. **NGOs Delivering Aid:** Which vulnerable households live in a declared flood zone and qualify for immediate food and shelter dispatch?
6. **NGOs Delivering Aid:** Which unregistered households (`hasValidCNIC = false`) must still receive a food package because an infant is present (`H3`)?
7. **Auditors / Donors:** For every approved grant or kit, which exact policy rules fired (and which overrides applied) to justify the allocation?
8. **Auditors / Donors:** How does the system verify registration traceability without exposing raw personal health or CNIC details unnecessarily in public summaries?
9. **Field Data Collectors:** Which household records have `Unknown` fields (`H5`: house damage, income lost) and require follow-up tablet verification without blocking urgent infant food aid?

---

## T1.2 Policy Ambiguities, Gaps, and Conflicts

| # | Issue Type | Policy Item(s) | Description | Proposed Resolution | Stakeholder Justification |
|---|---|---|---|---|---|
| 1 | **Direct Conflict** | Policy 5 vs. Policy 6 | Policy 5 forbids registering any household without a valid CNIC for *any* item, while Policy 6 forbids refusing *food* to any household with an infant (e.g., `H3` Shazia). | Give **Policy 6 strict humanitarian priority** over Policy 5 for **Food Packages only** (`H3` gets Food with an unregistered-CNIC audit flag; Shelter, Hygiene, and Cash remain blocked until CNIC is verified). | Satisfies **NGOs** (humanitarian principle) and **Affected Households** (infant survival) while preserving **District Relief Cell** & **Auditor** controls on high-value items (cash/shelter). |
| 2 | **Undefined Concept** | Policy 8 | "Vulnerable households are served first" gives no formal criteria for who counts as vulnerable. | Define `VulnerableHousehold` formally (see T1.3) using observable household composition attributes (infant, child < 5, disabled member, or elderly >= 65) and rank priority ties by severity/number of vulnerability factors. | Gives **NGOs** and **District Relief Cell** an objective, fast, and auditable priority queue instead of subjective manual triage. |
| 3 | **Data Gap** | Missing Data (`H5`) | Policy says nothing about `Unknown` tablet entries (e.g., `H5` Bushra has `Unknown` house damage and `Unknown` income lost). | Adopt **Open-World / Three-Valued Evaluation** (`True`, `False`, `Unknown`): do not assume `Unknown` means `False`, **grant** items whose conditions *are* known (`Food` & `Hygiene` for `H5`), **defer/pend** items depending on `Unknown` fields (`Shelter` & `Cash`), and flag the record for **Field Data Collectors** to re-verify. | Keeps **Field Data Collectors** from stalling urgent aid over incomplete tablet forms while protecting **Auditors** from unverified shelter/cash grants. |
| 4 | **Identity & Integrity Gap** | Policy 4 & 5 (`H1`, `H9`) | Policy assumes one record per household, but `H1` (`Rashid`, `C-101`) and `H9` (`Rasheed`, `C-101`) share the same CNIC, size, and damage profile. | Enforce **CNIC uniqueness** (`owl:InverseFunctionalProperty` / duplicate key check): keep the primary record (`H1`), mark `H9` as a **Duplicate Registration** blocked from receiving a second grant, and log an audit link between `H1` and `H9`. | Directly meets **District Relief Cell** requirement (*no double payments*) and **Auditors'** fraud-prevention standards. |
| 5 | **Scope Ambiguity** | Policy 4 (`H4`, `H8`) | Policy 4 blocks aid if *any* aid was received in the last 30 days, with exceptions for disabled members or children under 5—unclear whether the exception allows *the same item again* (e.g., `H4` got a Shelter kit 20 days ago; `H8` got Food 5 days ago) or *other items*. | **Resolution:** Because Policy 4 explicitly states *"except households with a disabled member or a child under 5"*, the cooldown block is lifted for those households (`H4` and `H8` remain eligible across items), **while flagging** prior aid in the explanation so field teams avoid redundant shelter kit duplication when stock is tight. | Balances **Affected Households'** urgent needs (e.g., an infant/child under 5 needs food every week, not once every 30 days) with **Auditor** visibility into recent aid history. |
| 6 | **Priority & Tie-Breaking Gap** | Policy 8 & 9 | Limited stock (`[S]` shelter kits, `[C]` cash grants) requires deterministic ordering when multiple vulnerable households compete for scarce stock. | Sort eligible households by: (1) **Vulnerability Tier** (count of vulnerability flags + infant/disabled priority), (2) **Need severity** (Full > Partial damage), (3) **Registration order / ID**. | Ensures **Fairness vs. Limited Stock** is deterministic, fast (< 48h SLA), and repeatable for **Auditors**. |

---

## T1.3 Precise Definition of "Vulnerable Household"

### Formal Definition
A household `h` is classified as **Vulnerable** (`VulnerableHousehold`) if and only if at least one of the following holds:
1. It contains an **infant** (age < 1 year), OR
2. It contains a **child under 5 years old**, OR
3. It contains a **disabled member**, OR
4. All members are **elderly** (age >= 65, e.g., `H6`: two members aged 75 and 80) or it includes an elderly dependent >= 65.

In Description Logic (`DL`):
```text
VulnerableHousehold ≡ Household ⊓ (
    ∃hasMember.Infant ⊔
    ∃hasMember.ChildUnder5 ⊔
    ∃hasMember.DisabledPerson ⊔
    ∃hasMember.ElderlyPerson
)
```

### Priority Tier & Score (for ordering among Vulnerable households)
To keep infant and disabled households strictly ahead of young-child/elderly households and break ties deterministically when shelter or cash stock is scarce (Policy 8 & 9):
* **Tier 2 (highest vulnerable):** `hasInfant = true` or `hasDisabledMember = true` (`H3`, `H5`, `H4`, `H10`)
* **Tier 1 (standard vulnerable):** `hasChildUnder5 = true` (non-infant) or `hasElderlyMember = true` (`H1`, `H8`, `H6`)
* **Tier 0 (non-vulnerable):** `H2`, `H7` (duplicates `H9` always last)
* Within the same tier, break ties by score (`+3` disabled/infant, `+2` child < 5 / elderly, `+1` unregistered infant or household size >= 6), then registration order.

### Who Might Disagree With This Definition?
* **Non-vulnerable flood victims with total home/income loss (e.g., `H7` Kashif, 5 members, full house damage, crops lost, or `H2` Nadeem):** Could argue that *economic devastation or total shelter loss* (sleeping outdoors) makes a family just as vulnerable as age/disability, even without children < 5 or elderly members.
* **Single-parent / female-headed households without infants (`H3` Shazia has an infant, so she is covered, but a widow with children aged 6–12 would not be):** NGOs might argue that female-headed households or households with school-age children / pregnant women should also be explicitly included.
* **District Relief Cell / Field Collectors:** Might argue that checking nuanced disability or age thresholds slows down rapid 48-hour tablet entry unless kept as simple yes/no checkboxes.
