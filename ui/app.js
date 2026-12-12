const ITEMS = ["food", "shelter", "hygiene", "cash"];
const STATUS_LABELS = {
  APPROVED: "YES",
  REFUSED: "NO",
  PENDING_DATA: "HOLD",
  WAITLISTED_STOCK: "STOCK"
};

const state = {
  filter: "all",
  selectedId: "H3",
  payload: null
};

const shelterInput = document.getElementById("shelterStock");
const cashInput = document.getElementById("cashStock");
const resetBtn = document.getElementById("resetBtn");
const kpiStrip = document.getElementById("kpiStrip");
const cardsGrid = document.getElementById("cardsGrid");
const detailPanel = document.getElementById("detailPanel");

async function loadEvaluation() {
  const shelter = Math.max(0, Number(shelterInput.value || 0));
  const cash = Math.max(0, Number(cashInput.value || 0));
  const res = await fetch(`/api/evaluate?shelter=${shelter}&cash=${cash}`);
  if (!res.ok) return;
  state.payload = await res.json();
  renderAll();
}

function matchesFilter(rec) {
  const hasOverride = ITEMS.some((item) =>
    rec.decisions[item].rules.some((r) => r.includes(">"))
  );
  switch (state.filter) {
    case "vulnerable":
      return rec.vulnerable && !rec.duplicate_of;
    case "override":
      return hasOverride;
    case "missing":
      return rec.missing_fields.length > 0;
    case "duplicate":
      return Boolean(rec.duplicate_of || rec.household.cnic === "C-101");
    default:
      return true;
  }
}

function sortedRecords(records) {
  return [...records].sort((a, b) => {
    const ar = a.priority_rank || 999;
    const br = b.priority_rank || 999;
    return ar - br;
  });
}

function renderKpis() {
  const { totals, stock_remaining: rem } = state.payload;
  const kpis = [
    { key: "approved", label: "Approved", value: totals.approved, cls: "kpi-approved" },
    { key: "refused", label: "Refused", value: totals.refused, cls: "kpi-refused" },
    { key: "pending", label: "Pending Data", value: totals.pending, cls: "kpi-pending" },
    {
      key: "waitlisted",
      label: `Waitlisted (S:${rem.shelter} C:${rem.cash})`,
      value: totals.waitlisted,
      cls: "kpi-waitlisted"
    }
  ];

  kpiStrip.innerHTML = kpis
    .map(
      (k, idx) => `
      <div class="kpi-card ${k.cls}" style="animation-delay:${idx * 45}ms">
        <div>
          <div class="kpi-label">${k.label}</div>
          <div class="kpi-value">${k.value}</div>
        </div>
        <span class="kpi-badge" aria-hidden="true"></span>
      </div>`
    )
    .join("");
}

function renderCards() {
  const list = sortedRecords(state.payload.records).filter(matchesFilter);
  if (!list.some((r) => r.household.id === state.selectedId) && list.length > 0) {
    state.selectedId = list[0].household.id;
  }

  cardsGrid.innerHTML = list
    .map((rec, idx) => {
      const h = rec.household;
      const isSelected = h.id === state.selectedId;
      const rankClass = rec.duplicate_of
        ? "is-dup"
        : rec.vulnerable
          ? "is-vuln"
          : "";
      const rankText = rec.duplicate_of ? "DUP" : `#${rec.priority_rank}`;
      const tags = [];
      tags.push(h.cnic ? `CNIC ${h.cnic}` : "No CNIC");
      if (rec.vulnerable) {
        tags.push(...rec.vulnerability_reasons);
      } else {
        tags.push("Standard");
      }
      if (rec.missing_fields.length > 0) {
        tags.push("Missing Data");
      }

      const pills = ITEMS.map((item) => {
        const d = rec.decisions[item];
        return `
          <div class="item-pill status-${d.status}">
            <span>${item.toUpperCase()}</span>
            <span>${STATUS_LABELS[d.status]}</span>
          </div>`;
      }).join("");

      return `
        <button type="button" class="hh-card ${isSelected ? "is-selected" : ""}" data-id="${h.id}" style="animation-delay:${idx * 40}ms">
          <div class="hh-head">
            <div class="hh-title-group">
              <span class="hh-id">${h.id}</span>
              <span class="hh-name">${h.head}</span>
            </div>
            <span class="hh-rank ${rankClass}">${rankText}</span>
          </div>
          <div class="hh-tags">
            ${tags
              .map(
                (t) =>
                  `<span class="meta-pill ${t === "Missing Data" || t === "No CNIC" ? "is-alert" : ""}">${t}</span>`
              )
              .join("")}
          </div>
          <div class="items-row">${pills}</div>
        </button>`;
    })
    .join("");

  cardsGrid.querySelectorAll(".hh-card").forEach((card) => {
    card.addEventListener("click", () => {
      state.selectedId = card.dataset.id;
      renderCards();
      renderDetail();
    });
  });
}

function renderDetail() {
  const rec = state.payload.records.find((r) => r.household.id === state.selectedId);
  if (!rec) {
    detailPanel.innerHTML = `<div class="detail-empty">No matching household.</div>`;
    return;
  }
  const h = rec.household;
  const rows = ITEMS.map((item, idx) => {
    const d = rec.decisions[item];
    const rulesHtml = d.rules.map((r) => `<span class="rule-code">${r}</span>`).join("");
    return `
      <div class="trace-row" style="animation-delay:${idx * 45}ms">
        <div class="trace-top">
          <span class="trace-item">${item}</span>
          <div class="trace-badges">
            ${rulesHtml}
            <span class="status-chip status-${d.status}">${d.status}</span>
          </div>
        </div>
        <div class="trace-reason">${d.reason}</div>
      </div>`;
  }).join("");

  detailPanel.innerHTML = `
    <div class="detail-header">
      <div>
        <div class="detail-name">${h.id} · ${h.head}</div>
        <div class="detail-sub">${rec.explanation.summary}</div>
      </div>
      <span class="hh-rank ${rec.duplicate_of ? "is-dup" : rec.vulnerable ? "is-vuln" : ""}">
        ${rec.duplicate_of ? "BLOCKED" : `Rank #${rec.priority_rank}`}
      </span>
    </div>
    <div class="trace-list">${rows}</div>
  `;
}

function renderAll() {
  if (!state.payload) return;
  renderKpis();
  renderCards();
  renderDetail();
}

document.querySelectorAll(".step-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.target);
    const next = Math.max(0, Math.min(20, Number(input.value || 0) + Number(btn.dataset.delta)));
    input.value = next;
    loadEvaluation();
  });
});

[shelterInput, cashInput].forEach((input) => {
  input.addEventListener("change", loadEvaluation);
});

resetBtn.addEventListener("click", () => {
  shelterInput.value = 3;
  cashInput.value = 2;
  state.filter = "all";
  document.querySelectorAll(".filter-chip").forEach((c) => {
    c.classList.toggle("is-active", c.dataset.filter === "all");
  });
  loadEvaluation();
});

document.querySelectorAll(".filter-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    state.filter = chip.dataset.filter;
    document.querySelectorAll(".filter-chip").forEach((c) => {
      c.classList.toggle("is-active", c === chip);
    });
    renderCards();
    renderDetail();
  });
});

loadEvaluation();
