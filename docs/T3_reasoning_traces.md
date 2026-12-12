# T3. Choice of Reasoning Approach

## T3.1 Reasoning Methods Used

ReliefKB executes a **four-stage hybrid reasoning pipeline**:
1. **OWL Classification & Consistency Checking (Tableau-based TBox/ABox reasoning):** Validates ontology consistency, detects duplicate `cnicCode` individuals via `owl:InverseFunctionalProperty`, and classifies each household into `VulnerableHousehold` and base categories.
2. **Defeasible Rule Evaluation with Specificity Ordering (`DL-01`):** Evaluates base rules (R1–R3, R7a), applies default exclusions (R4a, R5, R7b), and resolves exceptions/conflicts using strict superiority (`R4b > R4a`, `R6 > R5` for Food, `R7b > R7a`).
3. **Three-Valued Open-World Handling:** Preserves `Unknown` fields (`H5`) as indeterminate (`PENDING_DATA`) rather than coercing them to `False`.
4. **Priority-Ordered Greedy Stock Allocation:** Sorts eligible households by vulnerability priority (Rule 8) and allocates limited Shelter Kits and Cash Grants (Rule 9) deterministically, generating plain-English explanations at each step.

---

## T3.2 Rationale, Correctness, Completeness, Termination, and Cost

* **Correctness (Soundness):** Every approved or refused decision corresponds to a valid derivation chain over the resolved rule hierarchy. No inconsistent extensions are produced because superiority relations (`R6 > R5`, `R4b > R4a`, `R7b > R7a`) totally order every conflicting rule pair.
* **Completeness:** For any household record (including partial records with `Unknown` attributes), the pipeline assigns a definite four-valued outcome (`APPROVED`, `REFUSED`, `PENDING_DATA`, or `WAITLISTED_STOCK`) for each of the four aid items, plus a `DUPLICATE_BLOCKED` status for duplicate CNICs.
* **Termination:** Guaranteed. The ontology uses `SROIQ(D)` (decidable via Tableau with blocking), and the defeasible rule engine evaluates a fixed, acyclic stratification of 9 policy rules in a single pass per household (no cyclic chaining).
* **Computational Cost:**
  * Classification & rule evaluation: `O(N * R)` where `N` is households and `R` is constant (`9` rules) → **linear `O(N)`**.
  * Priority sorting: `O(N log N)`.
  * Stock allocation: `O(N)`.
  * Easily meets the **48-hour decision SLA** (runs in milliseconds for thousands of households).

---

## T3.3 Edge Case Reasoning Traces

### Case 1: Exceptions in Policy Item 4 (`H4` Tariq & `H8` Saima)
* **Facts (`H4`):** `CNIC = C-104`, `DisabledMember = true`, `HouseDamage = Full`, `FloodZone = true`, `AidInLast30Days = true (Shelter kit, 20 days ago)`, `IncomeLost = Livestock`, `GovtEmployee = false`.
* **Reasoning:**
  1. `R4a` (default) triggers a 30-day cooldown refusal because `H4` received aid 20 days ago.
  2. `R4b` (more specific exception: `hasDisabledMember = true`) overrides `R4a`, lifting the cooldown block.
  3. Base rules grant `Food`, `Shelter` (if stock > 0), and `Cash` (if stock > 0); `Hygiene` is refused (no child < 5). An audit note flags that `H4` received a shelter kit 20 days ago.
* **Facts (`H8`):** `CNIC = C-108`, `ChildUnder5 = true (aged 4)`, `HouseDamage = Full`, `FloodZone = true`, `AidInLast30Days = true (Food, 5 days ago)`, `IncomeLost = Crops`, `GovtEmployee = false`.
* **Reasoning:**
  1. `R4a` triggers cooldown (aid 5 days ago), but `R4b` (`hasChildUnder5 = true`) overrides `R4a`.
  2. `H8` is classified `VulnerableHousehold` (child under 5) and approved for `Food`, `Hygiene`, `Shelter` (stock permitting), and `Cash` (stock permitting), with an audit note about prior Food aid 5 days ago.

### Case 2: Conflict Between Items 5 and 6 (`H3` Shazia)
* **Facts (`H3`):** `CNIC = none (invalid)`, `Members = 5 incl. infant`, `HouseDamage = Full`, `FloodZone = true`, `IncomeLost = Crops`, `GovtEmployee = false`.
* **Reasoning (Nixon Diamond Resolution):**
  1. `R5` blocks registration for *all* items (`Shelter`, `Food`, `Hygiene`, `Cash`) due to missing valid CNIC.
  2. `R6` mandates that *no household with an infant may be refused food*.
  3. Because `R6 > R5` specifically for `FoodPackage`, `H3` receives **Food: APPROVED (Humanitarian Override)** while **Shelter, Hygiene, and Cash are REFUSED (No valid CNIC)** until field verification registers a CNIC.
* **Why Chosen:** Prevents starving an infant over paperwork while preserving financial/asset accountability for Shelter, Hygiene, and Cash.

### Case 3: Missing Data (`H5` Bushra)
* **Facts (`H5`):** `CNIC = C-105`, `Members = 7 incl. infant 8 months`, `HouseDamage = Unknown`, `FloodZone = true`, `AidInLast30Days = false`, `IncomeLost = Unknown`, `GovtEmployee = false`.
* **Reasoning (Open-World / Three-Valued Logic):**
  1. `Food` (depends on `FloodZone = true` and `Infant = true`) → **APPROVED**.
  2. `Hygiene` (depends on `ChildUnder5 = true` since infant is 8 months) → **APPROVED**.
  3. `Shelter` (depends on `HouseDamage`, which is `Unknown`) → **PENDING_DATA** (neither granted nor permanently refused; flagged for field check).
  4. `Cash` (depends on `IncomeLost`, which is `Unknown`) → **PENDING_DATA** (flagged for field check).
* **Why Chosen:** Urgent infant food/hygiene aid is delivered immediately while incomplete fields trigger targeted collector follow-up instead of guessing `False` or wrongly giving scarce shelter/cash.

### Case 4: Duplicate Registration (`H1` Rashid & `H9` Rasheed)
* **Facts (`H1` & `H9`):** Both share `CNIC = C-101`, `Members = 6 incl. child aged 3`, `HouseDamage = Full`, `FloodZone = true`, `Aid = No`, `IncomeLost = Crops`, `GovtEmployee = false`.
* **Reasoning:**
  1. Duplicate detector groups records by `cnicCode`. `C-101` maps to `[H1, H9]`.
  2. `H1` (first registered record) proceeds normally through classification, eligibility, and priority stock allocation.
  3. `H9` is immediately flagged `DUPLICATE_BLOCKED` (linked to `H1`) and refused all items to prevent double payment, while alerting auditors/collectors to verify whether `Rashid`/`Rasheed` is a spelling duplicate.

---

## T3.4 Comparison With a Rejected Reasoning Choice

If we had used **Classical Monotonic Deduction (pure FOL / Closed-World Database)** instead of **Defeasible Reasoning + Open-World Three-Valued Logic**:
* **On `H3` (Policy 5 vs. 6):** Monotonic deduction derives both `Eligible(H3, Food)` (from Policy 6) and `¬Eligible(H3, Food)` (from Policy 5). The knowledge base becomes **logically inconsistent (`⊥`)**, and under the principle of explosion, the reasoner breaks or entails arbitrary nonsense.
* **On `H4`/`H8` (Policy 4):** Monotonic rules without specificity cannot retract `¬Eligible` once `aidInLast30Days = true` triggers, causing contradiction unless exceptions are manually baked into every single rule.
* **On `H5` (Missing Data):** A Closed-World Assumption (CWA) reasoner (like standard SQL or naive Prolog negation-as-failure) would treat `HouseDamage = Unknown` as `not Full`, **permanently refusing** `H5` a shelter kit instead of flagging the tablet record as `PENDING_DATA`.
* **On `H3` with Skeptical Non-Monotonic Reasoning (`DL-01` slide 26):** A *skeptical* reasoner without rule priorities would abstain ("no verdict") on `Food` for `H3` because two extensions exist (`Food` vs. `no Food`), leaving an infant without food. Assigning explicit priority `R6 > R5` avoids both explosion and dangerous indecision.
