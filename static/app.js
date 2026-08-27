const form = document.getElementById("fact-form");
const scenarioSelect = document.getElementById("scenario-select");
const resultsEl = document.getElementById("results");
const emptyStateEl = document.getElementById("empty-state");
const modeButtons = document.querySelectorAll(".mode-btn");
const categoricalFields = document.getElementById("categorical-fields");
const rawFields = document.getElementById("raw-fields");

let scenarios = [];
let currentMode = "categorical";

// ---- mode switch (categorical vs raw sensor readings) ----
modeButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    modeButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentMode = btn.dataset.mode;
    categoricalFields.classList.toggle("hidden", currentMode !== "categorical");
    rawFields.classList.toggle("hidden", currentMode !== "raw");
  });
});

// ---- load scenarios for the quick-load dropdown ----
async function loadScenarios() {
  const res = await fetch("/scenarios");
  const data = await res.json();
  scenarios = data.scenarios;
  scenarios.forEach((s, i) => {
    const opt = document.createElement("option");
    opt.value = i;
    opt.textContent = s.name;
    scenarioSelect.appendChild(opt);
  });
}

scenarioSelect.addEventListener("change", () => {
  if (scenarioSelect.value === "") return;
  const scenario = scenarios[Number(scenarioSelect.value)];
  fillFormFromFacts(scenario.facts);
});

function fillFormFromFacts(facts) {
  form.reset();
  const rawKeys = ["moisture_pct", "temperature_c", "humidity_pct"];
  const usesRaw = rawKeys.some((k) => k in facts);
  currentMode = usesRaw ? "raw" : "categorical";
  modeButtons.forEach((b) => b.classList.toggle("active", b.dataset.mode === currentMode));
  categoricalFields.classList.toggle("hidden", currentMode !== "categorical");
  rawFields.classList.toggle("hidden", currentMode !== "raw");

  Object.entries(facts).forEach(([key, value]) => {
    const el = document.getElementById(key);
    if (el) el.value = value;
  });
}

// ---- knowledge base drawer ----
const rulesToggle = document.getElementById("rules-toggle");
const rulesDrawer = document.getElementById("rules-drawer");
const rulesClose = document.getElementById("rules-close");
const drawerOverlay = document.getElementById("drawer-overlay");
const rulesList = document.getElementById("rules-list");
let rulesLoaded = false;

async function openDrawer() {
  rulesDrawer.classList.remove("hidden");
  drawerOverlay.classList.remove("hidden");
  if (!rulesLoaded) {
    const res = await fetch("/rules");
    const data = await res.json();
    renderRules(data.rules);
    rulesLoaded = true;
  }
}
function closeDrawer() {
  rulesDrawer.classList.add("hidden");
  drawerOverlay.classList.add("hidden");
}
rulesToggle.addEventListener("click", openDrawer);
rulesClose.addEventListener("click", closeDrawer);
drawerOverlay.addEventListener("click", closeDrawer);

function renderRules(rules) {
  const byTier = {};
  rules.forEach((r) => {
    const tier = r.tier ?? "?";
    (byTier[tier] = byTier[tier] || []).push(r);
  });

  const tierLabels = {
    1: "Tier 1 — Derive drought_risk",
    2: "Tier 2 — Derive irrigation_urgency",
    3: "Tier 3 — Derive irrigation_action",
    4: "Tier 4 — Override / safety (highest priority)",
    5: "Tier 5 — Explanation / logging support",
  };

  rulesList.innerHTML = "";
  Object.keys(byTier).sort().forEach((tier) => {
    const group = document.createElement("div");
    group.className = "tier-group";
    const heading = document.createElement("h3");
    heading.textContent = tierLabels[tier] || `Tier ${tier}`;
    group.appendChild(heading);

    byTier[tier].forEach((r) => {
      const card = document.createElement("div");
      card.className = "rule-card";
      card.innerHTML = `<span class="rule-id">${r.id}</span>${r.description}`;
      group.appendChild(card);
    });
    rulesList.appendChild(group);
  });
}

// ---- form submission -> /diagnose ----
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const facts = {};
  const formData = new FormData(form);
  for (const [key, value] of formData.entries()) {
    if (value === "" || value === null) continue;
    const numericKeys = ["days_since_last_irrigation", "moisture_pct", "temperature_c", "humidity_pct"];
    facts[key] = numericKeys.includes(key) ? Number(value) : value;
  }

  if (Object.keys(facts).length === 0) {
    alert("Enter at least one fact, or load a demo scenario.");
    return;
  }

  const res = await fetch("/diagnose", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ facts }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    alert(err.error || "Request failed.");
    return;
  }

  const data = await res.json();
  renderResults(data);
});

document.getElementById("reset-btn").addEventListener("click", () => {
  form.reset();
  scenarioSelect.value = "";
  resultsEl.classList.add("hidden");
  emptyStateEl.classList.remove("hidden");
});

function badgeClass(value) {
  return `badge-${String(value).toLowerCase()}`;
}

function renderResults(data) {
  emptyStateEl.classList.add("hidden");
  resultsEl.classList.remove("hidden");

  const facts = data.final_facts;

  setStat("stat-drought", facts.drought_risk);
  setStat("stat-urgency", facts.irrigation_urgency);
  setStat("stat-action", facts.irrigation_action);

  const alertsEl = document.getElementById("alerts");
  const logAlerts = facts.log_alert;
  if (Array.isArray(logAlerts) && logAlerts.length > 0) {
    alertsEl.classList.remove("hidden");
    alertsEl.innerHTML = logAlerts.map((a) => `<div class="alert-item">&#9888; ${a}</div>`).join("");
  } else {
    alertsEl.classList.add("hidden");
    alertsEl.innerHTML = "";
  }

  document.getElementById("narrative").textContent = data.explanation;

  const chainEl = document.getElementById("chain");
  chainEl.innerHTML = "";
  data.trace
    .filter((t) => t.productive)
    .forEach((t) => {
      const li = document.createElement("li");
      li.className = `chain-item ${t.status}`;
      const conclusionText =
        t.status === "overridden"
          ? `overrides ${t.conclusion.fact} from "${t.previous_value}" to "${t.conclusion.value}"`
          : `${t.conclusion.fact} = ${t.conclusion.value}`;
      li.innerHTML = `
        <div class="chain-rule">${t.rule_id} (tier ${t.tier}) fired</div>
        <div class="chain-text">${t.condition_text} &rarr; ${conclusionText}</div>
      `;
      chainEl.appendChild(li);
    });

  const tbody = document.querySelector("#trace-table tbody");
  tbody.innerHTML = "";
  data.trace.forEach((t) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${t.rule_id}</td>
      <td>${t.tier}</td>
      <td><span class="status-pill status-${t.status}">${t.status}</span></td>
      <td>${t.description}</td>
    `;
    tbody.appendChild(tr);
  });

  resultsEl.scrollIntoView({ behavior: "smooth", block: "start" });
}

function setStat(elId, value) {
  const el = document.getElementById(elId);
  el.textContent = value ?? "unknown";
  el.className = "stat-value badge" + (elId === "stat-action" ? " badge-lg" : "");
  if (value) el.classList.add(badgeClass(value));
}

loadScenarios();
