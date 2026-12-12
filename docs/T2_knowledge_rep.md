# T2. Choice of Knowledge Representation

## T2.1 Chosen Hybrid Representation

ReliefKB uses a **Hybrid Knowledge Representation** combining:
1. **OWL 2 Description Logic (`SROIQ(D)` / Turtle Ontology)** for the domain vocabulary (TBox), household classifications (`VulnerableHousehold`, `RegisteredHousehold`, base eligibility classes), Open-World missing-data semantics, and CNIC uniqueness constraints (`owl:InverseFunctionalProperty`).
2. **Defeasible Rules with Specificity & Priority Ordering (Non-Monotonic Layer)** implemented in modular Python to handle Policy 4 exceptions ("typically ineligible, except..."), the Policy 5 vs. Policy 6 humanitarian override, runtime stock allocation (Policy 9), and traceable rule-by-rule explanations.

This directly aligns with the problem structure: *"No single formalism fits all the rules."*

---

## T2.2 Rationale Table

| Requirement | How Chosen Representation Handles It | What It Cannot Handle Alone (and Mitigation) |
|---|---|---|
| **Classifying households** | OWL TBox equivalence axioms (`≡`) and subclass axioms (`⊑`) automatically classify households into `VulnerableHousehold`, `RegisteredHousehold`, `RecentAidRecipient`, etc. | Cannot compute multi-factor tie-breaker *scores* cleanly in pure OWL; handled by the Python priority scorer. |
| **Eligibility rules** | Base eligibility (Policies 1, 2, 3, 7) maps cleanly to DL concept intersections and Horn-style rules (`HouseDamage = Full => ShelterBaseEligible`). | Static OWL TBox cannot dynamically revoke eligibility when runtime stock hits zero; handled by the procedural allocator. |
| **Exceptions (Policy 4)** | Defeasible rules separate *default* rules (`aidInLast30Days => ~Eligible`) from *more specific* exception rules (`aidInLast30Days AND (childUnder5 OR disabled) => Override`). Specificity Principle ensures the exception wins. | Pure OWL/FOL is monotonic and would derive a contradiction (`Eligible ⊓ ¬Eligible`); therefore exceptions live in the defeasible rule layer. |
| **Conflicting policies (Policy 5 vs. 6)** | Modeled like a Nixon Diamond between registration validity and infant food protection, resolved by assigning **strict superiority** (`Policy 6 > Policy 5`) for `FoodPackage` only. | Classical DL has no built-in rule priority ordering (`r1 > r2`), requiring the explicit priority relation in the rule engine. |
| **Missing data (`H5`)** | Under OWL's **Open-World Assumption (OWA)**, omitted attributes (`houseDamage`, `incomeLost` on `H5`) are *Unknown*, not *False*. Python uses three-valued logic (`True`, `False`, `Unknown`) to approve known items and mark unknown-dependent items as `PENDING_DATA`. | Standard closed-world databases/Prolog would treat missing fields as `False` and wrongly refuse `H5`; OWA + three-valued state avoids this, though human field follow-up is still required. |
| **Duplicate records (`H1`, `H9`)** | OWL rejects the Unique Names Assumption (no UNA) and declares `cnicCode` as `owl:InverseFunctionalProperty`, detecting that `H1` and `H9` share `"C-101"`. The Python classifier groups by CNIC and flags `H9` as `DUPLICATE_BLOCKED`. | Cannot automatically tell whether `Rashid` vs. `Rasheed` is a typo by the same person or identity theft without field verification; system blocks double payment and flags for manual audit. |
| **Explanations** | Every rule evaluation records `(rule_id, status, reason)` into an ordered trace list, yielding plain-English justifications for approvals, overrides, pending states, and refusals. | Raw Tableau refutation proofs in DL are too technical for affected households; the explanation generator translates rule traces into readable sentences. |

---

## T2.3 Rejected Alternatives (At Least Two)

| Alternative | Expressiveness | Reasoning Cost | Readability | Handling of Exceptions | Tool Support | Why Rejected |
|---|---|---|---|---|---|---|
| **1. Pure First-Order Logic (FOL)** | Very high (arbitrary quantifiers & predicates). | **Semi-decidable** (reasoning may not terminate). | Low for non-technical stakeholders (nested quantifiers). | **Fails:** Classical FOL is monotonic; adding exceptions (`H4`, `H8`) or conflicts (`H3`) makes the KB inconsistent (`⊥`, entails everything). | Automated theorem provers (Prover9/Vampire) are hard to embed in a lightweight web/audit pipeline. | Cannot express "typically" or rule priorities without breaking consistency; undecidable in general. |
| **2. Pure Fuzzy Logic Controller (FLC / Mamdani)** | Good for continuous degrees (e.g., partial damage, mild vs. severe risk). | Low/fast for small rule tables. | Moderate (linguistic variables), but opaque after defuzzification. | **Poor:** Blending crisp legal rules (`valid CNIC`, `govt employee`) into fuzzy membership functions blurs auditability. | `scikit-fuzzy` / MATLAB, extra dependencies. | Policy items 1–7 are crisp boolean/categorical rules requiring exact rule traceability (`Auditors`), not centroid defuzzification. |
| **3. Pure Semantic Network (Unformalized Graph)** | Intuitive entities and edges (`is-a`, `eligible-for`). | Fast graph traversal. | High visually. | Ambiguous without formal semantics (shortest-path inheritance fails on redundant links, as shown in `DL-01`). | Graph libraries only; no consistency checker. | Lacks formal negation, disjunction, quantifier scope, and automated contradiction detection. |

---

## T2.4 Formal Encoding Summary

### Vocabulary (Signatures)
* **Concepts:** `Household`, `RegisteredHousehold`, `UnregisteredHousehold`, `VulnerableHousehold`, `InfantHousehold`, `YoungChildHousehold`, `DisabledMemberHousehold`, `ElderlyHousehold`, `RecentAidRecipient`
* **Properties:** `headName`, `cnicCode` (InverseFunctional), `hasValidCNIC`, `memberCount`, `hasInfant`, `hasChildUnder5`, `hasDisabledMember`, `hasElderlyMember`, `houseDamage`, `inFloodZone`, `aidInLast30Days`, `priorAidType`, `priorAidDaysAgo`, `incomeLost`, `isGovtEmployee`

### Policy Rules (Formalized)
* **R1 (Shelter Base):** `Household(h) ∧ houseDamage(h, "Full") ⇒_def EligibleBase(h, Shelter)`
* **R2 (Food Base):** `Household(h) ∧ inFloodZone(h, true) ⇒_def EligibleBase(h, Food)`
* **R3 (Hygiene Base):** `Household(h) ∧ hasChildUnder5(h, true) ⇒_def EligibleBase(h, Hygiene)`
* **R4a (Cooldown Default):** `Household(h) ∧ aidInLast30Days(h, true) ⇒_def ¬Eligible(h, item)`
* **R4b (Cooldown Exception, `R4b > R4a`):** `Household(h) ∧ aidInLast30Days(h, true) ∧ (hasDisabledMember(h, true) ∨ hasChildUnder5(h, true)) ⇒_def CooldownWaived(h)`
* **R5 (Registration Gate):** `Household(h) ∧ hasValidCNIC(h, false) ⇒_strict ¬Eligible(h, item)`
* **R6 (Infant Food Protection, `R6 > R5` for Food):** `Household(h) ∧ hasInfant(h, true) ⇒_strict Eligible(h, Food)` *(overrides R5 for Food)*
* **R7a (Cash Grant Base):** `Household(h) ∧ incomeLost(h, x) ∧ x ∈ {"Crops", "Livestock"} ⇒_def EligibleBase(h, Cash)`
* **R7b (Govt Employee Exclusion, `R7b > R7a`):** `Household(h) ∧ isGovtEmployee(h, true) ⇒_strict ¬Eligible(h, Cash)`
* **R8 (Priority):** `VulnerableHousehold(h) ⇒ PriorityServeFirst(h)`
* **R9 (Stock Gate):** Runtime check `stock[Shelter] > 0` and `stock[Cash] > 0` in priority order.

### Encoded Test Households (`H1`–`H10`)
All 10 households are formally encoded in [`ontology/relief_kb.ttl`](../ontology/relief_kb.ttl) (ABox) and [`src/data.py`](../src/data.py) (structured dataset), preserving `Unknown` values on `H5` and duplicate CNIC `"C-101"` on `H1` and `H9`.
