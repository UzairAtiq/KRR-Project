"""Generate the ReliefKB Assignment 4 PDF report in the project root folder."""

import base64
import html
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data import HOUSEHOLDS
from src.engine import run_relief_kb


def _data_uri(path: Path, mime: str) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _svg_inline(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _build_household_facts_rows() -> str:
    rows = []
    for h in HOUSEHOLDS:
        cnic = h["cnic"] if h["cnic"] else "<em>None</em>"
        dmg = h["house_damage"] if h["house_damage"] is not None else "<em>Unknown</em>"
        inc = h["income_lost"] if h["income_lost"] is not None else "<em>Unknown</em>"
        zone = "Yes" if h["in_flood_zone"] else "No"
        aid = f"Yes ({h['prior_aid_type']}, {h['prior_aid_days_ago']}d ago)" if h["aid_last_30_days"] else "No"
        gov = "Yes" if h["is_govt_employee"] else "No"
        rows.append(
            f"<tr>"
            f"<td><strong>{h['id']}</strong> ({h['head']})</td>"
            f"<td>{cnic}</td>"
            f"<td>{html.escape(h['members_desc'])}</td>"
            f"<td>{dmg}</td>"
            f"<td>{zone}</td>"
            f"<td>{aid}</td>"
            f"<td>{inc}</td>"
            f"<td>{gov}</td>"
            f"</tr>"
        )
    return "\n".join(rows)


def _code_appendix(rel_path: str) -> str:
    content = (ROOT / rel_path).read_text(encoding="utf-8")
    return f'<div class="code-box code-appendix">{html.escape(content)}</div>'


def _build_results_rows() -> str:
    res = run_relief_kb(shelter_stock=3, cash_stock=2)
    ordered = sorted(
        res["records"],
        key=lambda r: (1 if r["duplicate_of"] else 0, r["priority_rank"] or 999),
    )
    rows = []
    for rec in ordered:
        h = rec["household"]
        rank = "DUP" if rec["duplicate_of"] else f"#{rec['priority_rank']}"
        vuln = ", ".join(rec["vulnerability_reasons"]) if rec["vulnerable"] else "Standard"
        d = rec["decisions"]
        badges = []
        for item in ("food", "shelter", "hygiene", "cash"):
            st = d[item]["status"]
            short = {
                "APPROVED": "YES",
                "REFUSED": "NO",
                "PENDING_DATA": "HOLD",
                "WAITLISTED_STOCK": "STOCK",
            }[st]
            badges.append(f'<span class="pill pill-{st}">{item.title()}: {short}</span>')
        note = rec["explanation"]["summary"].replace("_", " ")
        rows.append(
            f"<tr>"
            f"<td><strong>{h['id']}</strong><br><span class='muted'>{h['head']}</span></td>"
            f"<td class='center'><strong>{rank}</strong></td>"
            f"<td>{vuln}</td>"
            f"<td>{' '.join(badges)}</td>"
            f"<td>{note}</td>"
            f"</tr>"
        )
    return "\n".join(rows)


def build_html() -> str:
    logo_uri = _data_uri(ROOT / "docs" / "assets" / "bahria_logo.jpg", "image/jpeg")
    d1 = _svg_inline(ROOT / "docs" / "diagrams" / "01_ontology_hierarchy.svg")
    d2 = _svg_inline(ROOT / "docs" / "diagrams" / "02_defeasible_conflicts.svg")
    d3 = _svg_inline(ROOT / "docs" / "diagrams" / "03_reasoning_pipeline.svg")
    d4 = _svg_inline(ROOT / "docs" / "diagrams" / "04_stakeholder_tensions.svg")
    d5 = _svg_inline(ROOT / "docs" / "diagrams" / "05_edge_cases_matrix.svg")
    results_rows = _build_results_rows()
    facts_rows = _build_household_facts_rows()
    app_classifier = _code_appendix("src/classifier.py")
    app_eligibility = _code_appendix("src/eligibility.py")
    app_allocator = _code_appendix("src/allocator.py")
    app_engine = _code_appendix("src/engine.py")
    app_ttl = _code_appendix("ontology/relief_kb.ttl")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>ReliefKB - Assignment 4 Report</title>
  <style>
    @page {{
      size: A4;
      margin: 14mm 15mm 16mm 15mm;
    }}
    @page :first {{
      margin: 12mm 16mm 12mm 16mm;
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      font-family: "Segoe UI", "Fira Sans", Arial, sans-serif;
      color: #0F172A;
      line-height: 1.5;
      font-size: 10.5pt;
      margin: 0;
      padding: 0;
    }}

    /* Cover Page */
    .cover {{
      page-break-after: always;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      min-height: 266mm;
      justify-content: space-evenly;
      padding: 6mm 0;
    }}
    .cover-logo {{
      width: auto;
      height: 62mm;
      max-width: 65%;
      object-fit: contain;
      display: block;
      margin: 0 auto;
    }}
    .cover-title-block {{
      width: 100%;
      margin: 4mm 0 2mm;
    }}
    .cover-course {{
      font-size: 13pt;
      font-weight: 700;
      color: #2563EB;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      margin-bottom: 2mm;
    }}
    .cover-main-title {{
      font-size: 20pt;
      font-weight: 800;
      color: #0F172A;
      margin: 0 0 2mm;
    }}
    .cover-sub {{
      font-size: 11pt;
      color: #475569;
      margin: 0;
    }}
    .members-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 4mm 0;
      border: 2px solid #0F172A;
    }}
    .members-table th {{
      background: #0F172A;
      color: #FFFFFF;
      font-size: 10.5pt;
      font-weight: 700;
      padding: 7px 12px;
      text-align: left;
      border: 1.5px solid #0F172A;
    }}
    .members-table td {{
      height: 11mm;
      padding: 6px 12px;
      border: 1.5px solid #0F172A;
      text-align: left;
      font-weight: 600;
      color: #0F172A;
      background: #FFFFFF;
    }}
    .cover-meta {{
      width: 100%;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-top: 2mm;
    }}
    .meta-box {{
      border: 2px solid #0F172A;
      border-radius: 10px;
      padding: 8px 10px;
      background: #F8FAFC;
      box-shadow: 3px 3px 0 #0F172A;
    }}
    .meta-label {{
      font-size: 8.5pt;
      font-weight: 700;
      text-transform: uppercase;
      color: #475569;
      display: block;
    }}
    .meta-val {{
      font-size: 11.5pt;
      font-weight: 800;
      color: #0F172A;
    }}

    /* Report Body */
    h1 {{
      font-size: 16pt;
      font-weight: 800;
      color: #0F172A;
      border-left: 6px solid #E11D48;
      padding-left: 10px;
      margin: 18px 0 10px;
      page-break-after: avoid;
    }}
    h2 {{
      font-size: 12.5pt;
      font-weight: 700;
      color: #1E3A8A;
      margin: 14px 0 6px;
      page-break-after: avoid;
    }}
    p {{
      margin: 0 0 8px;
    }}
    ul, ol {{
      margin: 4px 0 10px 20px;
      padding: 0;
    }}
    li {{
      margin-bottom: 4px;
    }}

    .callout {{
      border: 2px solid #0F172A;
      border-radius: 10px;
      background: #F8FAFC;
      box-shadow: 3px 3px 0 #0F172A;
      padding: 10px 14px;
      margin: 10px 0 14px;
      page-break-inside: avoid;
    }}
    .callout-blue {{
      background: #EFF6FF;
      border-color: #1E40AF;
    }}
    .callout-rose {{
      background: #FFF1F2;
      border-color: #BE123C;
    }}

    table.data-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 8px 0 14px;
      font-size: 9.2pt;
    }}
    table.data-table th {{
      background: #0F172A;
      color: #FFFFFF;
      font-weight: 700;
      text-align: left;
      padding: 7px 8px;
      border: 1.5px solid #0F172A;
    }}
    table.data-table td {{
      padding: 6px 8px;
      border: 1.5px solid #CBD5E1;
      vertical-align: top;
    }}
    table.data-table tr:nth-child(even) td {{
      background: #F8FAFC;
    }}
    table.data-table tr {{
      page-break-inside: avoid;
    }}

    .diagram-block {{
      margin: 12px 0 16px;
      page-break-inside: avoid;
      text-align: center;
    }}
    .diagram-block svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .diagram-caption {{
      font-size: 9pt;
      font-weight: 700;
      color: #475569;
      margin-top: 5px;
    }}

    .code-box {{
      font-family: "Consolas", "Fira Code", monospace;
      font-size: 8.8pt;
      background: #F1F5F9;
      border: 1.5px solid #0F172A;
      border-radius: 8px;
      padding: 9px 12px;
      white-space: pre-wrap;
      margin: 6px 0 12px;
      page-break-inside: avoid;
    }}
    .code-appendix {{
      font-size: 7.4pt;
      line-height: 1.32;
      padding: 8px 10px;
      page-break-inside: auto;
      word-break: break-word;
    }}

    .pill {{
      display: inline-block;
      font-size: 7.8pt;
      font-weight: 700;
      padding: 2px 6px;
      border-radius: 999px;
      border: 1px solid #0F172A;
      margin: 1px 2px 1px 0;
      white-space: nowrap;
    }}
    .pill-APPROVED {{ background: #D1FAE5; color: #065F46; }}
    .pill-REFUSED {{ background: #FEE2E2; color: #991B1B; }}
    .pill-PENDING_DATA {{ background: #FEF3C7; color: #92400E; }}
    .pill-WAITLISTED_STOCK {{ background: #EDE9FE; color: #5B21B6; }}
    .muted {{ color: #64748B; font-size: 8.5pt; }}
    .center {{ text-align: center; }}
    .page-break {{ page-break-before: always; }}
  </style>
</head>
<body>

  <!-- COVER PAGE -->
  <section class="cover">
    <img class="cover-logo" src="{logo_uri}" alt="Bahria University Logo">

    <div class="cover-title-block">
      <div class="cover-course">Knowledge Representation &amp; Reasoning</div>
      <h1 class="cover-main-title" style="border:none;padding:0;text-align:center;">
        Assignment #4: Complex Computing Problem (ReliefKB)
      </h1>
      <p class="cover-sub">Submitted To: Dr. Samabia Tehsin</p>
    </div>

    <table class="members-table" aria-label="Group Members">
      <thead>
        <tr>
          <th style="width: 58%;">Group Members (Name)</th>
          <th style="width: 42%;">Enrollment Number</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>1. Uzair Attiq</td><td>01-136242-029</td></tr>
        <tr><td>2. Sanaullah Turab</td><td>01-136242-026</td></tr>
        <tr><td>3. Khubaib Muhammad</td><td>01-136232-023</td></tr>
        <tr><td>4. Fatima Irfan</td><td>01-135242-009</td></tr>
      </tbody>
    </table>

    <div class="cover-meta">
      <div class="meta-box">
        <span class="meta-label">Class</span>
        <span class="meta-val">BS-AI</span>
      </div>
      <div class="meta-box">
        <span class="meta-label">Section</span>
        <span class="meta-val">5A</span>
      </div>
      <div class="meta-box">
        <span class="meta-label">Department</span>
        <span class="meta-val">Computer Science</span>
      </div>
    </div>
  </section>

  <!-- SECTION 1: PROBLEM FORMULATION -->
  <h1>1. Problem Formulation &amp; Stakeholders</h1>
  <p>
    After severe monsoon flooding, the district relief cell has 48 hours to decide which registered households
    should receive four emergency items: a <strong>Food Package</strong>, a <strong>Shelter Kit</strong>, a
    <strong>Hygiene Kit</strong>, or a <strong>Cash Grant</strong>. Field teams collect household data on tablets,
    often with missing fields or duplicate entries, while the written relief policy contains both vague terms and
    direct rule conflicts.
  </p>

  <div class="callout callout-blue">
    <strong>System Goal (ReliefKB):</strong>
    <ul>
      <li><strong>Classify</strong> each household into clear vulnerability and registration groups.</li>
      <li><strong>Decide eligibility</strong> for all four relief items using the nine policy rules.</li>
      <li><strong>Assign priority</strong> so vulnerable households are served first when supplies run low.</li>
      <li><strong>Explain every decision</strong> in plain English, including holds, overrides, and refusals.</li>
    </ul>
  </div>

  <h2>Inputs and Outputs</h2>
  <ul>
    <li><strong>Inputs:</strong> Household records collected in the field (head name, CNIC status, family members, house damage, flood zone status, aid received in the last 30 days, income loss, government employment) plus runtime stock counts for shelter kits and cash grants.</li>
    <li><strong>Outputs:</strong> Priority rank, vulnerability label, per-item status (<em>Approved</em>, <em>Refused</em>, <em>Pending Verification</em>, or <em>Waitlisted due to Stock</em>), and a clear human-readable explanation tied to specific rules.</li>
  </ul>

  <div class="diagram-block">
    {d4}
    <div class="diagram-caption">Figure 1: Stakeholders, Needs, and Core Policy Tensions</div>
  </div>

  <!-- SECTION 2: T1 DOMAIN ANALYSIS -->
  <div class="page-break"></div>
  <h1>2. Task 1: Domain Analysis and Requirements</h1>

  <h2>T1.1 Competency Questions (At Least One Per Stakeholder)</h2>
  <ol>
    <li><strong>District Relief Cell:</strong> Which household records share the same CNIC number so duplicate payments can be stopped?</li>
    <li><strong>District Relief Cell:</strong> When shelter kits or cash grants are limited, which eligible households receive them first?</li>
    <li><strong>Affected Households:</strong> Why was a household refused an item (for example, missing CNIC or government employment)?</li>
    <li><strong>Affected Households:</strong> Which households that received aid in the last 30 days still qualify because of a child under 5 or a disabled member?</li>
    <li><strong>NGOs Delivering Aid:</strong> Which vulnerable households live inside a declared flood zone and need immediate food and shelter?</li>
    <li><strong>NGOs Delivering Aid:</strong> Which unregistered households must still receive food because they have an infant?</li>
    <li><strong>Auditors and Donors:</strong> Which exact policy rules and overrides support each approved or refused aid decision?</li>
    <li><strong>Auditors and Donors:</strong> How does the system preserve registration traceability without exposing raw personal health or CNIC details unnecessarily in public summaries?</li>
    <li><strong>Field Data Collectors:</strong> Which records contain unknown fields that need follow-up verification without delaying urgent infant aid?</li>
  </ol>

  <h2>T1.2 Policy Ambiguities, Gaps, and Conflicts</h2>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width:14%;">Issue</th>
        <th style="width:14%;">Policy Rule</th>
        <th style="width:36%;">Problem Found</th>
        <th style="width:36%;">Resolution &amp; Stakeholder Reason</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Direct Conflict</strong></td>
        <td>Rule 5 vs. Rule 6</td>
        <td>Rule 5 blocks households without a valid CNIC from every item, while Rule 6 says no household with an infant may ever be refused food (case H3).</td>
        <td>Give <strong>Rule 6 strict priority over Rule 5 for Food only</strong>. Protects infant survival (NGOs) while keeping CNIC control on cash and shelter (Relief Cell &amp; Auditors).</td>
      </tr>
      <tr>
        <td><strong>Undefined Term</strong></td>
        <td>Rule 8</td>
        <td>Policy says vulnerable households are served first, but never defines who counts as vulnerable.</td>
        <td>Define vulnerability clearly using infants, children under 5, disabled members, and elderly members (65+). Gives NGOs a fair, fast priority queue.</td>
      </tr>
      <tr>
        <td><strong>Missing Data Gap</strong></td>
        <td>Field Forms (H5)</td>
        <td>Policy does not say how to handle unknown tablet fields such as Bushra's unknown house damage and income loss.</td>
        <td>Use <strong>three-valued evaluation</strong> (Yes, No, Unknown): approve food and hygiene right away, hold shelter and cash as <em>Pending</em>, and alert field collectors.</td>
      </tr>
      <tr>
        <td><strong>Duplicate Record</strong></td>
        <td>Rules 4 &amp; 5 (H1, H9)</td>
        <td>Rashid (H1) and Rasheed (H9) share the exact same CNIC (C-101) and family profile.</td>
        <td>Enforce one active record per CNIC: process H1 normally and block H9 as a duplicate to prevent double payments (Relief Cell &amp; Auditors).</td>
      </tr>
      <tr>
        <td><strong>Exception Scope</strong></td>
        <td>Rule 4 (H4, H8)</td>
        <td>Unclear whether the 30-day exception allows the same item again (shelter for H4, food for H8).</td>
        <td>Lift the 30-day block as written so infants and disabled members are not starved, while adding an audit warning showing the prior aid date.</td>
      </tr>
      <tr>
        <td><strong>Stock Tie-Breaking</strong></td>
        <td>Rules 8 &amp; 9</td>
        <td>When shelter or cash stock is smaller than the number of eligible families, an ordering rule is needed.</td>
        <td>Rank by <strong>vulnerability tier first</strong> (Tier 2: infant/disabled highest &gt; Tier 1: young child/elderly &gt; Tier 0: standard), then break within-tier ties by priority score (+3 disabled/infant, +2 child&lt;5 or elderly, +1 unregistered infant or size &ge; 6), then registration ID.</td>
      </tr>
    </tbody>
  </table>

  <h2>T1.3 Precise Definition of "Vulnerable Household"</h2>
  <p>
    A household is classified as <strong>Vulnerable</strong> if and only if it includes at least one of the following:
    <strong>(a)</strong> an infant under 1 year, <strong>(b)</strong> a child under 5 years,
    <strong>(c)</strong> a member with a disability, or <strong>(d)</strong> an elderly member aged 65 or older (such as Ghulam, H6, aged 75 and 80).
  </p>
  <p>
    <strong>Priority Tier &amp; Tie-Breaking Formula:</strong> Every vulnerable household is placed in
    <strong>Tier 2</strong> (infant or disabled member) ahead of <strong>Tier 1</strong> (child under 5 or elderly &ge; 65),
    followed by <strong>Tier 0</strong> (non-vulnerable) and duplicates last. Within the same tier, ties are broken by
    score (+3 disabled/infant, +2 child&lt;5 or elderly, +1 unregistered infant or household size &ge; 6) and then registration order.
  </p>
  <p>
    <strong>Who might disagree with this definition?</strong>
  </p>
  <ul>
    <li><strong>Non-vulnerable families with total home loss (e.g., H7 Kashif):</strong> May argue that losing an entire home and crop income makes a family equally urgent even without young children or elderly members.</li>
    <li><strong>NGOs supporting single-parent families:</strong> Might want female-headed households or families with older school-age children included explicitly.</li>
    <li><strong>Field data collectors:</strong> May prefer simple yes/no tablet checkboxes so vulnerability scoring never slows down rapid disaster entry.</li>
  </ul>

  <!-- SECTION 3: T2 KNOWLEDGE REPRESENTATION -->
  <div class="page-break"></div>
  <h1>3. Task 2: Choice of Knowledge Representation</h1>
  <p>
    As noted in the assignment, no single formal method fits every rule cleanly. ReliefKB therefore combines
    two complementary methods taught in class:
  </p>
  <ul>
    <li><strong>OWL Ontology (Description Logic):</strong> Defines household types, relief items, unique CNIC constraints, and Open-World handling for missing fields.</li>
    <li><strong>Defeasible Rules with Priority Ordering:</strong> Handles "typically" rules, exceptions (Rule 4), conflict overrides (Rule 5 vs. 6), runtime stock limits (Rule 9), and clear explanations.</li>
  </ul>

  <div class="diagram-block">
    {d1}
    <div class="diagram-caption">Figure 2: ReliefKB Ontology &amp; Concept Hierarchy</div>
  </div>

  <h2>T2.2 Knowledge Representation Rationale Table</h2>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width:20%;">Requirement</th>
        <th style="width:42%;">How Our Representation Handles It</th>
        <th style="width:38%;">What It Cannot Handle Alone (and Fix)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Classifying households</strong></td>
        <td>Ontology class rules group families into Vulnerable, Registered, Unregistered, and Recent Aid classes automatically.</td>
        <td>Pure ontology logic does not compute numeric tie-breaker ranks; the priority layer assigns tie scores.</td>
      </tr>
      <tr>
        <td><strong>Eligibility rules</strong></td>
        <td>Base rules map flood zone, full damage, child under 5, and crop/livestock loss directly to each aid item.</td>
        <td>Static ontology axioms cannot subtract runtime stock counters; the allocator checks stock during execution.</td>
      </tr>
      <tr>
        <td><strong>Exceptions (Rule 4)</strong></td>
        <td>Defeasible rules separate the general 30-day block from the more specific child/disabled exception rule.</td>
        <td>Standard classical logic breaks with a contradiction on exceptions, so exceptions live in the defeasible rule layer.</td>
      </tr>
      <tr>
        <td><strong>Conflicting policies</strong></td>
        <td>Models Rule 5 vs. Rule 6 like a Nixon Diamond and gives Rule 6 strict superiority for food packages.</td>
        <td>Standard Description Logic has no rule priority ordering, so priority is enforced explicitly by the rule engine.</td>
      </tr>
      <tr>
        <td><strong>Missing data (H5)</strong></td>
        <td>Uses the Open-World Assumption: unknown fields stay <em>Unknown</em> rather than being treated as <em>False</em>.</td>
        <td>Requires field collectors to verify held items (shelter and cash) later on updated tablet records.</td>
      </tr>
      <tr>
        <td><strong>Duplicate records</strong></td>
        <td>Marks CNIC as a unique identifier property so shared CNICs (H1 and H9) are flagged immediately.</td>
        <td>Cannot tell a spelling typo from identity fraud without human review; blocks second payment safely.</td>
      </tr>
      <tr>
        <td><strong>Explanations</strong></td>
        <td>Logs every rule ID and decision note into a trace so affected families and auditors get plain-English reasons.</td>
        <td>Raw logical proofs are hard for families to read, so the explanation layer translates traces into simple sentences.</td>
      </tr>
    </tbody>
  </table>

  <h2>T2.3 Rejected Alternatives</h2>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width:20%;">Alternative</th>
        <th style="width:48%;">Comparison (Cost, Readability, Exceptions, Tools)</th>
        <th style="width:32%;">Why Rejected</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Pure First-Order Logic (FOL)</strong></td>
        <td>Very expressive, but reasoning is semi-decidable (may not stop), hard for non-technical users to read, and heavy theorem provers do not fit a 48-hour web tool.</td>
        <td>Monotonic logic breaks completely on Rule 4 exceptions and Rule 5 vs. 6 conflicts (causes contradiction).</td>
      </tr>
      <tr>
        <td><strong>Pure Fuzzy Logic (FLC)</strong></td>
        <td>Fast for continuous sliders, but output numbers after defuzzification hide which specific rule approved or refused an item.</td>
        <td>Policy rules (valid CNIC, infant present, government job) are crisp yes/no rules that auditors must trace clearly.</td>
      </tr>
      <tr>
        <td><strong>Plain Semantic Network</strong></td>
        <td>Easy to draw visually, but lacks formal negation, quantifier rules, and built-in consistency checks.</td>
        <td>Cannot check contradictions or handle missing fields rigorously without an ontology logic layer.</td>
      </tr>
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2>T2.4 Formal Axioms, Policy Rules, and Sample Queries</h2>
  <p><strong>Formal Ontology Axioms (Description Logic):</strong></p>
  <div class="code-box">VulnerableHousehold ≡ Household ⊓ (InfantHousehold ⊔ YoungChildHousehold ⊔ DisabledMemberHousehold ⊔ ElderlyHousehold)
RegisteredHousehold ≡ Household ⊓ (hasValidCNIC = true)
ShelterBaseEligible ≡ Household ⊓ (houseDamage = "Full")
FoodBaseEligible    ≡ Household ⊓ (inFloodZone = true)
HygieneBaseEligible ≡ Household ⊓ (hasChildUnder5 = true)
Unique CNIC Constraint: cnicCode is an InverseFunctionalProperty (at most one active household per CNIC)</div>

  <p><strong>Defeasible Policy Rules &amp; Priorities:</strong></p>
  <div class="code-box">R1: houseDamage = Full                 => Shelter Base Eligible
R2: inFloodZone = true                 => Food Base Eligible
R3: hasChildUnder5 = true              => Hygiene Base Eligible
R4a (Default): aidInLast30Days = true  => Refused (30-day cooldown)
R4b (Exception, R4b > R4a): aidInLast30Days = true AND (disabled OR childUnder5) => Cooldown Waived
R5 (Gate): validCNIC = false           => Refused all items
R6 (Humanitarian, R6 > R5): infant = true => Food Approved (overrides R5 for Food only)
R7a: incomeLost in {{Crops, Livestock}} => Cash Base Eligible
R7b (Strict, R7b > R7a): govtEmployee = true => Cash Refused</div>

  <p><strong>Encoded Test Households (H1–H10 Facts; full OWL Turtle ABox in Appendix A):</strong></p>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width:14%;">ID (Head)</th>
        <th style="width:9%;">CNIC</th>
        <th style="width:20%;">Members</th>
        <th style="width:10%;">Damage</th>
        <th style="width:8%;">Flood?</th>
        <th style="width:18%;">Aid Last 30d</th>
        <th style="width:11%;">Income Lost</th>
        <th style="width:10%;">Govt Emp?</th>
      </tr>
    </thead>
    <tbody>
      {facts_rows}
    </tbody>
  </table>

  <p><strong>Sample Competency Queries (SPARQL):</strong></p>
  <div class="code-box"># Query A: Find duplicate CNIC registrations (District Relief Cell)
SELECT ?h1 ?name1 ?h2 ?name2 ?cnic WHERE {{
  ?h1 rkb:cnicCode ?cnic ; rkb:headName ?name1 .
  ?h2 rkb:cnicCode ?cnic ; rkb:headName ?name2 .
  FILTER (STR(?h1) &lt; STR(?h2))
}}

# Query B: Find vulnerable households in flood zones (NGOs)
SELECT ?h ?name WHERE {{
  ?h a rkb:Household ; rkb:headName ?name ; rkb:inFloodZone true .
  {{ ?h rkb:hasInfant true }} UNION {{ ?h rkb:hasChildUnder5 true }}
  UNION {{ ?h rkb:hasDisabledMember true }} UNION {{ ?h rkb:hasElderlyMember true }}
}}</div>

  <!-- SECTION 4: T3 REASONING APPROACH -->
  <div class="page-break"></div>
  <h1>4. Task 3: Choice of Reasoning Approach</h1>
  <p>
    ReliefKB uses a <strong>four-stage reasoning pipeline</strong> combining ontology classification, defeasible
    specificity overrides, three-valued Open-World evaluation for missing data, and priority-ordered stock allocation.
  </p>

  <div class="diagram-block">
    {d3}
    <div class="diagram-caption">Figure 3: ReliefKB Four-Stage Reasoning Pipeline</div>
  </div>

  <h2>T3.2 Correctness, Completeness, Termination, and Cost</h2>
  <ul>
    <li><strong>Correctness:</strong> Every decision follows explicit superiority links (Rule 6 &gt; Rule 5, Rule 4b &gt; Rule 4a, Rule 7b &gt; Rule 7a), so conflicting rules never produce contradictory results.</li>
    <li><strong>Completeness:</strong> Every household receives a clear outcome for all four items, even when fields are missing or supplies run out.</li>
    <li><strong>Termination:</strong> Guaranteed to finish. The rules run in one fixed top-to-bottom order with no infinite loops.</li>
    <li><strong>Efficiency / Cost:</strong> Classifying and checking rules takes linear time per household, sorting by priority takes <em>O(N log N)</em>, and stock allocation takes linear time—finishing in milliseconds, well inside the 48-hour limit.</li>
  </ul>

  <div class="callout callout-blue">
    <strong>Correctness &amp; Termination Proof Sketch:</strong>
    <ul>
      <li><strong>Termination (Proof):</strong> Let <em>N</em> be the finite set of household records (here <em>N</em> = 10) and <em>R</em> = 9 be the fixed set of policy rules. The rules form a strictly acyclic stratification with no recursion or backward chaining (CNIC scan &rarr; classification &rarr; R5/R6 &rarr; R4a/R4b &rarr; base rules R1–R3/R7a &rarr; R7b &rarr; sort &rarr; R9 allocation). Stage 1 scans <em>N</em> records once (<em>O(N)</em>); Stage 2 evaluates each household in constant time (<em>O(N &middot; R)</em>); Stage 3 sorts a finite list (<em>O(N log N)</em>); Stage 4 makes one pass to allocate stock (<em>O(N)</em>). Every loop iterates over a finite collection, so termination is guaranteed.</li>
      <li><strong>Correctness &amp; Non-Contradiction (Proof):</strong> Every potentially conflicting rule pair is totally ordered by an explicit superiority link: <code>R6 &gt; R5</code> (for Food only), <code>R4b &gt; R4a</code> (for cooldown waiver), and <code>R7b &gt; R7a</code> (for government employees). Whenever both rules in a pair fire for the same household and item, only the superior rule determines the final status—no pair can leave both <em>Eligible</em> and <em>&not;Eligible</em> active. For Rule 9, stock is decremented by 1 only when <code>remaining[item] &gt; 0</code>, preserving the invariant <code>0 &le; allocated &le; initial_stock</code>.</li>
      <li><strong>Completeness:</strong> Each non-duplicate household-item evaluation returns one exhaustive outcome from <code>{{APPROVED, REFUSED, PENDING_DATA, WAITLISTED_STOCK}}</code>, ensuring no household is silently dropped even when data is missing or stock is exhausted.</li>
    </ul>
  </div>

  <div class="diagram-block">
    {d2}
    <div class="diagram-caption">Figure 4: Defeasible Exceptions (H4, H8) &amp; Nixon Diamond Conflict (H3)</div>
  </div>

  <h2>T3.3 Edge Case Reasoning Traces</h2>
  <ul>
    <li><strong>Policy 4 Exceptions (H4 Tariq &amp; H8 Saima):</strong> Both received aid within 30 days, which triggers the default Rule 4a block. However, Tariq has a disabled member and Saima has a child aged 4. Because the specific exception (Rule 4b) overrides the general block (Rule 4a), cooldown is waived and both remain eligible (with an audit note recording their prior aid).</li>
    <li><strong>Policy 5 vs. 6 Conflict (H3 Shazia):</strong> Shazia has no valid CNIC (Rule 5 refuses all aid) but has an infant (Rule 6 forbids refusing food). Giving Rule 6 strict priority over Rule 5 for food grants her a <strong>Food Package</strong> immediately while keeping Shelter, Hygiene, and Cash refused until her CNIC is registered.</li>
    <li><strong>Missing Data (H5 Bushra):</strong> Bushra's house damage and income loss are unknown. Under Open-World evaluation, unknown is not treated as false: she immediately receives <strong>Food</strong> and <strong>Hygiene</strong> (since her 8-month infant's facts are known), while <strong>Shelter</strong> and <strong>Cash</strong> are placed on <em>Pending Verification</em> for field follow-up.</li>
    <li><strong>Duplicate Registration (H1 Rashid &amp; H9 Rasheed):</strong> Both records carry CNIC <code>C-101</code> with matching household size and damage. The first record (H1) is processed normally, while H9 is blocked as a duplicate to prevent a second payment and flagged for audit.</li>
  </ul>

  <div class="callout callout-rose">
    <strong>Defense Note — Rule 4 Exception Scope (H4 Second Shelter Kit &amp; H8 Second Food Package):</strong>
    Policy 4 imposes a 30-day cooldown <em>&ldquo;except households with a disabled member or a child under 5&rdquo;</em>
    without limiting that exception to <em>different</em> aid items.
    <ul>
      <li><strong>H8 (Saima, Food 5 days ago):</strong> Food is a consumable staple; a family of 6 with a 4-year-old cannot be denied food for 30 days. Re-issuing food under R4b&gt;R4a is necessary and defensible.</li>
      <li><strong>H4 (Tariq, Shelter kit 20 days ago):</strong> Shelter kits are normally durable, so re-issuing one raises a legitimate audit question. ReliefKB follows the literal policy exception (R4b&gt;R4a) so a disabled household is never wrongly blocked, while <strong>attaching a mandatory audit flag</strong> recording the prior shelter kit (20d ago) for quick field verification (e.g., storm damage to the prior tarp).</li>
    </ul>
  </div>

  <h2>T3.4 Comparison With a Rejected Reasoning Method</h2>
  <p>
    If ReliefKB used <strong>classical closed-world reasoning</strong> instead of defeasible + open-world reasoning:
    (1) H3 (Shazia) would cause a logical contradiction where food is both allowed and forbidden, crashing consistency;
    (2) a skeptical reasoner without rule priorities would produce "no verdict" for H3, leaving an infant unfed; and
    (3) H5 (Bushra) would have unknown house damage treated as "not damaged," wrongly refusing her shelter permanently instead of holding it for verification.
  </p>

  <!-- SECTION 5: ALGORITHM & TEST OUTPUTS -->
  <div class="page-break"></div>
  <h1>5. Algorithm Design and Sample Test Outputs</h1>

  <h2>Plain-English Reasoning Algorithm</h2>
  <ol>
    <li><strong>Scan CNICs &amp; Classify:</strong> Scan all household records once. Keep the first record for each valid CNIC and mark any later repeat as a Duplicate. Tag each family as Vulnerable if it has an infant, child under 5, disabled member, or elderly member (65+), and record any unknown fields.</li>
    <li><strong>Evaluate Base Rules &amp; Overrides:</strong> For each non-duplicate family, check Rules 1–7. Apply Rule 4b over 4a when a child under 5 or disabled member is present, apply Rule 6 over 5 for food when an infant is present, and hold items whose required data is unknown.</li>
    <li><strong>Sort by Priority (Rule 8):</strong> Order valid households with Vulnerable families first (ranked by urgency factors), followed by non-vulnerable families, and duplicates last.</li>
    <li><strong>Allocate Stock (Rule 9) &amp; Explain:</strong> Walk the sorted list in order. Whenever Shelter or Cash stock is above zero, approve the item and subtract one from stock; otherwise mark it Waitlisted due to Stock. Attach a clear reason and rule list to every decision.</li>
  </ol>

  <div class="diagram-block">
    {d5}
    <div class="diagram-caption">Figure 5: Special Edge Cases Resolved Across Test Households</div>
  </div>

  <h2>Sample Test Case Outputs (H1–H10, Shelter Stock = 3, Cash Stock = 2)</h2>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width:13%;">Household</th>
        <th style="width:8%;" class="center">Priority</th>
        <th style="width:17%;">Classification</th>
        <th style="width:32%;">Item Decisions</th>
        <th style="width:30%;">Explanation Summary</th>
      </tr>
    </thead>
    <tbody>
      {results_rows}
    </tbody>
  </table>

  <div class="callout callout-rose">
    <strong>Implementation, Repository &amp; Verification:</strong> All rules and test cases are implemented in Python
    (<code>src/</code>), formally modeled in OWL Turtle (<code>ontology/relief_kb.ttl</code>), paired with an
    interactive 2D web dashboard (<code>ui/</code>), and verified by automated assertion tests covering all ten
    households, priority tier ordering, and stock limits.<br>
    <strong>GitHub Repository:</strong> <a href="https://github.com/UzairAtiq/KRR-Project">https://github.com/UzairAtiq/KRR-Project</a>
    (core engine source and OWL Turtle file also attached below in <strong>Appendix A</strong>).
  </div>

  <!-- APPENDIX A: SOURCE CODE & ONTOLOGY -->
  <div class="page-break"></div>
  <h1>Appendix A: Source Code &amp; OWL Ontology</h1>
  <p>
    Complete listings of the core ReliefKB Python modules and the formal OWL 2 DL ontology in Turtle format
    (full repository including web UI, tests, and SPARQL queries:
    <a href="https://github.com/UzairAtiq/KRR-Project">https://github.com/UzairAtiq/KRR-Project</a>).
  </p>

  <h2>A.1 Classification &amp; Priority Scoring (<code>src/classifier.py</code>)</h2>
  {app_classifier}

  <h2>A.2 Defeasible Eligibility Rules (<code>src/eligibility.py</code>)</h2>
  {app_eligibility}

  <h2>A.3 Priority Sorting &amp; Stock Allocation (<code>src/allocator.py</code>)</h2>
  {app_allocator}

  <h2>A.4 Pipeline Runner (<code>src/engine.py</code>)</h2>
  {app_engine}

  <h2>A.5 OWL 2 DL Ontology &amp; H1–H10 ABox (<code>ontology/relief_kb.ttl</code>)</h2>
  {app_ttl}

</body>
</html>
"""


def main():
    html_path = ROOT / "docs" / "report_preview.html"
    pdf_path = ROOT / "ReliefKB_Assignment4_Report.pdf"
    html_path.write_text(build_html(), encoding="utf-8")

    browser = None
    for candidate in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ):
        if Path(candidate).is_file():
            browser = candidate
            break
    if browser is None:
        browser = (
            shutil.which("google-chrome")
            or shutil.which("chromium")
            or shutil.which("msedge")
            or shutil.which("chrome")
        )
    if not browser:
        raise RuntimeError("Neither Microsoft Edge nor Google Chrome was found to render PDF.")

    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True)
    html_path.unlink(missing_ok=True)
    print(f"Generated PDF: {pdf_path}")


if __name__ == "__main__":
    main()
