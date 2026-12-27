// Five-tab executive advisor experience (Overview, Operations, Risk & Compliance, Recommendations, Progress).
// Loaded before app.js; every figure arrives verified from the local server (/api/advisor/workspace & /api/policies/controls).
// Pure DOM + SVG attributes — zero external libraries and zero inline style attributes (CSP style-src 'self' compliant).
"use strict";

const ADV_STATE = {
  cadence: "monthly",
  rcMode: "plain",
  rcCat: "all",
  recCat: "all",
  selectedRiskId: null,
  progressIdx: 0,
  showControls: false,
  showMatrix: false,
  showMapHelp: false,
  showOpsHelp: false,
  reportTab: null,
  qaBox: null,
};

const ADV_COO_QS = [
  "Where are we losing time?",
  "Are we delivering more than we agreed to?",
  "Are any operational changes creating compliance risks?",
  "Are our improvements working?",
];

const ADV_CCO_QS = [
  "What are our biggest risks?",
  "Which controls require attention?",
  "Are we operating within our agreed risk limits?",
  "What has changed across reporting cutoffs?",
];

function advPillClass(tone) {
  return { orange: "adv-pill adv-orange", yellow: "adv-pill adv-yellow", green: "adv-pill adv-green",
    blue: "adv-pill adv-blue", red: "adv-pill adv-red" }[tone] || "adv-pill adv-blue";
}

function advToneLabel(tone, fallback) {
  const sym = { orange: "▲", yellow: "●", green: "✓", blue: "✓", red: "▲" }[tone] || "●";
  return `${sym} ${fallback}`;
}

function advMapSvg(items, selectedId, onPick) {
  const W = 310, H = 224, padL = 32, padR = 10, padT = 10, padB = 26;
  const cw = (W - padL - padR) / 5, ch = (H - padT - padB) / 5;
  const gridFills = [
    ["#BBF7D0", "#BBF7D0", "#BBF7D0", "#FEF08A", "#FEF08A"],
    ["#BBF7D0", "#BBF7D0", "#FEF08A", "#FEF08A", "#FDBA74"],
    ["#BBF7D0", "#FEF08A", "#FEF08A", "#FDBA74", "#FDBA74"],
    ["#BBF7D0", "#FEF08A", "#FDBA74", "#FDBA74", "#FCA5A5"],
    ["#FEF08A", "#FEF08A", "#FDBA74", "#FDBA74", "#FCA5A5"],
  ];
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "adv-map-svg", role: "img",
    "aria-label": "5 by 5 risk map showing likelihood versus business impact" });
  root.append(svg("title", {}, "Risk map"));
  for (let lik = 1; lik <= 5; lik++) {
    for (let imp = 1; imp <= 5; imp++) {
      root.append(svg("rect", {
        x: (padL + (imp - 1) * cw).toFixed(1), y: (padT + (5 - lik) * ch).toFixed(1),
        width: (cw - 2).toFixed(1), height: (ch - 2).toFixed(1), rx: "5",
        fill: gridFills[lik - 1][imp - 1],
      }));
    }
  }
  root.append(
    svg("text", { x: (padL + (W - padL - padR) / 2).toFixed(1), y: H - 6, "text-anchor": "middle", class: "adv-axis-lbl" },
      "Business impact (Lower → Higher)"),
    svg("text", { x: 11, y: (padT + (H - padT - padB) / 2).toFixed(1), "text-anchor": "middle", class: "adv-axis-lbl",
      transform: `rotate(-90 11 ${(padT + (H - padT - padB) / 2).toFixed(1)})` }, "Likelihood")
  );
  items.forEach((it, idx) => {
    const cx = padL + (it.imp - 0.5) * cw - 1 + (idx % 2 ? 4 : -4);
    const cy = padT + (5.5 - it.lik) * ch - 1;
    const isSel = it.id === selectedId;
    const g = svg("g", { class: "adv-pin", role: "button", tabindex: "0",
      "aria-label": `Select item ${it.num}: ${it.title} (${it.status})` });
    if (isSel) {
      g.append(svg("circle", { cx: cx.toFixed(1), cy: cy.toFixed(1), r: "15", fill: "none", stroke: "#006b64", "stroke-width": "2.5" }));
    }
    g.append(
      svg("circle", { cx: cx.toFixed(1), cy: cy.toFixed(1), r: "11", fill: "#112f40", stroke: "#ffffff", "stroke-width": "2" }),
      svg("text", { x: cx.toFixed(1), y: (cy + 4).toFixed(1), "text-anchor": "middle", fill: "#ffffff", class: "adv-pin-txt" }, it.num)
    );
    g.addEventListener("click", () => onPick(it.id));
    g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(it.id); } });
    root.append(g);
  });
  return root;
}

function advBarSvg(pct, tone) {
  const fills = { primary: "#006b64", muted: "#64748b", warn: "#ca8a04", orange: "#c2410c", green: "#1d6b3a" };
  const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
  const root = svg("svg", { viewBox: "0 0 200 12", class: "adv-bar-svg", "aria-hidden": "true" });
  root.append(svg("rect", { x: "0", y: "0", width: "200", height: "12", rx: "6", fill: "#e6eef0" }));
  if (clamped > 0) {
    root.append(svg("rect", { x: "0", y: "0", width: String(Math.max(6, Math.round(clamped * 2))), height: "12", rx: "6", fill: fills[tone] || "#006b64" }));
  }
  return root;
}

function advSparkSvg(values) {
  if (!values || values.length < 2) return null;
  const W = 180, H = 44, p = 6;
  const min = Math.min(...values), max = Math.max(...values), span = Math.max(max - min, 1);
  const pts = values.map((v, i) => `${(p + (i / (values.length - 1)) * (W - 2 * p)).toFixed(1)},${(p + (1 - (v - min) / span) * (H - 2 * p)).toFixed(1)}`).join(" ");
  const last = pts.split(" ").pop().split(",");
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "adv-spark", "aria-hidden": "true" });
  root.append(
    svg("polyline", { fill: "none", stroke: "#006b64", "stroke-width": "2.4", "stroke-linecap": "round", "stroke-linejoin": "round", points: pts }),
    svg("circle", { cx: last[0], cy: last[1], r: "4", fill: "#c2410c", stroke: "#ffffff", "stroke-width": "1.5" })
  );
  return root;
}

function advJumpTab(tabId, opts = {}) {
  if (opts.riskId) ADV_STATE.selectedRiskId = opts.riskId;
  if (opts.rcCat) ADV_STATE.rcCat = opts.rcCat;
  if (opts.recCat) ADV_STATE.recCat = opts.recCat;
  if (opts.progressIdx !== undefined) ADV_STATE.progressIdx = opts.progressIdx;
  state.tab = tabId;
  render();
  document.getElementById(`tab-${tabId}`)?.focus();
}

function advHeaderStrip(bundle, engList, onReload) {
  const respList = (bundle.responsibilities || []).map(r => r.toUpperCase());
  const roleNote = respList.length
    ? `Your approved responsibilities: ${respList.join(" + ")} (enforced on server · one account).`
    : "Viewing authorized workspace records.";
  const engPicker = engList.length > 1
    ? h("label", { class: "adv-eng-pick" }, "Client engagement",
        h("select", { onchange: e => { state.engagement = e.target.value; ADV_STATE.selectedRiskId = null; onReload(); } },
          engList.map(e => h("option", { value: e.id, selected: e.id === bundle.engagement.id }, `${e.client_name} · ${e.title}`))))
    : h("span", { class: "muted" }, `${bundle.engagement.client_name} · ${bundle.engagement.title}`);

  const matrix = ADV_STATE.showMatrix ? h("div", { class: "card adv-matrix-card" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("h3", {}, "Starting views by responsibility"),
        h("p", { class: "muted" }, "Suggested starting focus. Actual data access is always enforced by your organization's permissions.")),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showMatrix = false; onReload(); } }, "Close")),
    table(["Area", "CEO", "COO", "CCO", "CFO"], bundle.role_matrix.map(r => [r.area, r.ceo, r.coo, r.cco, r.cfo]), { left: true }),
    h("p", { class: "note" }, "★ Primary focus · ✓ Relevant view · ◐ Selected information")) : null;

  return h("div", { class: "adv-strip-wrap" },
    h("div", { class: "adv-role-bar" },
      h("div", { class: "adv-role-meta" }, engPicker, h("span", { class: "muted" }, roleNote)),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showMatrix = !ADV_STATE.showMatrix; onReload(); } },
        ADV_STATE.showMatrix ? "Hide role focus" : "Role focus matrix")),
    matrix);
}

// ---- Main Entry Point Called From app.js For The 5 Primary Tabs ----
async function advisorTabView(panel, tabName) {
  const listed = await api("/api/engagements");
  if (!listed.engagements.length) {
    return put(panel, h("section", { class: "card" },
      h("h2", {}, "No engagements assigned"),
      h("p", { class: "muted" }, "You have no open engagement right now. Ask your organization's partner to grant access.")));
  }
  if (!listed.engagements.some(e => e.id === state.engagement)) state.engagement = listed.engagements[0].id;
  const bundle = await api("/api/advisor/workspace" + q({ engagement: state.engagement, cadence: ADV_STATE.cadence }));
  const reload = () => advisorTabView(panel, tabName);
  const strip = advHeaderStrip(bundle, listed.engagements, reload);

  if (tabName === "overview") return advRenderOverview(panel, strip, bundle, reload);
  if (tabName === "operations") return advRenderOperations(panel, strip, bundle, reload);
  if (tabName === "risk") return advRenderRisk(panel, strip, bundle, reload);
  if (tabName === "recommendations") return advRenderRecommendations(panel, strip, bundle, reload);
  if (tabName === "progress") return advRenderProgress(panel, strip, bundle, reload);
}

// ---- TAB 1: OVERVIEW ----
function advRenderOverview(panel, strip, b, reload) {
  const items = b.overview.items;
  if (!items.some(x => x.id === ADV_STATE.selectedRiskId)) ADV_STATE.selectedRiskId = items[0].id;
  const sel = items.find(x => x.id === ADV_STATE.selectedRiskId) || items[0];
  const counts = b.overview.counts;
  const detailBox = h("div", { class: "adv-extra-box", hidden: true });

  const tiles = h("div", { class: "adv-tiles" },
    [
      [counts.needs_attention, "Needs attention", "orange", items.find(i => i.tone === "orange") || items[0]],
      [counts.watch, "Keep an eye on", "yellow", items.find(i => i.tone === "yellow") || items[1] || items[0]],
      [counts.low, "Low risk", "blue", items.find(i => i.tone === "blue") || items[items.length - 1]],
    ].map(([n, lbl, tone, target]) => h("button", { type: "button", class: "card adv-tile",
      onclick: () => { ADV_STATE.selectedRiskId = target.id; reload(); } },
      h("div", { class: "adv-tile-top" }, h("span", { class: `adv-dot adv-dot-${tone}`, "aria-hidden": "true" }), h("strong", {}, String(n))),
      h("div", { class: "adv-tile-lbl" }, lbl),
      h("small", { class: "muted" }, target.title))));

  const mapCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("h2", {}, "Risk map"),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showMapHelp = !ADV_STATE.showMapHelp; reload(); } },
        ADV_STATE.showMapHelp ? "Hide guide" : "Explain this")),
    ADV_STATE.showMapHelp ? h("p", { class: "note" },
      "Items higher up are more likely; items further right have bigger business impact. You do not need to read the chart — pick any numbered item below or click a guided question.") : null,
    advMapSvg(items, sel.id, id => { ADV_STATE.selectedRiskId = id; reload(); }),
    h("div", { class: "adv-legend-list" }, items.map(it =>
      h("button", { type: "button", class: `adv-leg-btn${it.id === sel.id ? " active" : ""}`,
        onclick: () => { ADV_STATE.selectedRiskId = it.id; reload(); } },
        h("span", {}, h("span", { class: "adv-num-badge" }, it.num), it.title),
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status))))));

  const briefingCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "eyebrow" }, `Selected item #${sel.num}`), h("h2", {}, sel.title)),
      h("span", { class: advPillClass(sel.tone) }, advToneLabel(sel.tone, sel.status))),
    h("div", { class: "adv-highlight-box" },
      h("div", {},
        h("div", { class: "adv-kicker" }, "What changed"),
        h("div", { class: "adv-big-val" }, sel.changed),
        h("p", { class: "muted" }, sel.plain_found)),
      advSparkSvg(sel.series)),
    h("div", {},
      h("div", { class: "adv-kicker" }, "Our recommendation"),
      h("p", { class: "adv-rec-lead" }, sel.recommendation)),
    h("div", { class: "adv-actions" },
      h("button", { type: "button", class: "primary", onclick: () => advJumpTab("recommendations", { recCat: "all" }) }, "See recommended steps"),
      h("button", { type: "button", class: "secondary", onclick: () => {
        detailBox.hidden = false;
        put(detailBox, h("strong", {}, "How we know (verified evidence)"), h("p", {}, sel.detail_found));
      } }, "How we know"),
      h("button", { type: "button", class: "secondary", onclick: () => {
        detailBox.hidden = false;
        put(detailBox, h("strong", {}, "Why this matters"), h("p", {}, sel.why_matters));
      } }, "Why does this matter?")),
    detailBox);

  const exploreCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "What would you like to explore?"),
    h("div", { class: "adv-q-grid" },
      [
        ["Where are we losing time? →", "operations", {}],
        ["What risks are increasing? →", "risk", { rcCat: "all" }],
        ["Where can we improve? →", "recommendations", { recCat: "now" }],
        ["Are our changes working? →", "progress", { progressIdx: 0 }],
      ].map(([label, dest, opts]) => h("button", { type: "button", class: "adv-q-btn", onclick: () => advJumpTab(dest, opts) }, label))));

  put(panel, strip, tiles, h("div", { class: "grid two" }, mapCard, briefingCard), exploreCard);
}

// ---- TAB 2: OPERATIONS (COO WORKSPACE) ----
function advRenderOperations(panel, strip, b, reload) {
  const ops = b.operations;
  const sf = ops.shared_finding;
  const qaOut = h("div", { class: "adv-extra-box", hidden: true });

  const workloadCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "eyebrow" }, "Operations · Process categories"), h("h2", {}, "Where is your time & capacity going?")),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showOpsHelp = !ADV_STATE.showOpsHelp; reload(); } },
        ADV_STATE.showOpsHelp ? "Hide guide" : "Explain this")),
    ADV_STATE.showOpsHelp ? h("p", { class: "note" }, ops.workload_note) : null,
    h("div", { class: "adv-bars-list" }, ops.workload_bars.map(bar =>
      h("div", { class: "adv-bar-row" },
        h("div", { class: "adv-row-between" },
          h("span", { class: "adv-bar-lbl" }, bar.label),
          h("strong", {}, bar.value === null ? "Not recorded" : `${bar.value} ${bar.unit}`)),
        advBarSvg(bar.pct, bar.tone)))),
    h("p", { class: "note" }, ops.workload_note));

  const risksCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Operational risks"),
    h("div", { class: "adv-item-list" }, b.overview.items.map(it =>
      h("div", { class: "adv-list-row" },
        h("div", {}, h("strong", {}, it.title), h("div", { class: "muted" }, it.changed)),
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status))))),
    h("div", { class: "adv-actions" },
      h("button", { type: "button", class: "secondary", onclick: () => advJumpTab("risk", { riskId: "missing-approvals" }) }, "View risk map"),
      h("button", { type: "button", class: "primary", onclick: () => advJumpTab("risk", { riskId: "missing-approvals" }) }, "View compliance impact →")));

  const improveCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Recommended improvements"),
    h("ul", { class: "adv-bullets" },
      h("li", {}, "Review package boundaries before assigning additional work."),
      h("li", {}, "Standardize client export checklists to reduce manual prep."),
      h("li", {}, "Record a written decision before starting extra requests.")),
    h("div", { class: "adv-actions" },
      h("button", { type: "button", class: "secondary", onclick: () => advJumpTab("recommendations", { recCat: "now" }) }, "Explore recommendations →"),
      h("button", { type: "button", class: "secondary", onclick: () => { state.engagementView = "scope"; advJumpTab("engagements"); } }, "Open Scope & kickoff tracker")));

  const sharedCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "eyebrow" }, "Shared finding · Operations lens"), h("h3", {}, sf.headline)),
      h("button", { type: "button", class: "primary", onclick: () => advJumpTab("risk", { riskId: "missing-approvals" }) }, "View compliance impact →")),
    h("div", { class: "adv-quad" },
      [["Primary concern", sf.coo.primary_concern], ["Relevant evidence", sf.coo.evidence],
       ["Recommended action", sf.coo.action], ["Progress measure", sf.coo.progress_measure]]
        .map(([k, v]) => h("div", { class: "adv-mini-box" }, h("div", { class: "adv-kicker" }, k), h("strong", {}, v)))));

  const qaAnswers = {
    0: `Verified scope records show ${ops.counts.extra || 0} extra request(s) and ${ops.counts.hours_without_agreement ?? "unrecorded"} hours without written agreement.`,
    1: sf.coo.evidence + ". Open the Scope & kickoff tracker to log or classify each request.",
    2: "Starting extra work before written client confirmation creates contractual exposure for Compliance. Use 'View compliance impact' to see the shared CCO view.",
    3: `Progress currently tracks ${b.progress.rows.length} verified goal/outcome measure(s). Click Progress to inspect each decision record.`,
  };
  const qaCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Guided questions for Operations"),
    h("div", { class: "adv-actions" }, ADV_COO_QS.map((qText, i) =>
      h("button", { type: "button", class: "secondary", onclick: () => {
        qaOut.hidden = false;
        put(qaOut, h("strong", {}, qText), h("p", {}, qaAnswers[i]));
      } }, qText))),
    qaOut);

  put(panel, strip, workloadCard, h("div", { class: "grid two" }, risksCard, improveCard), sharedCard, qaCard);
}

// ---- TAB 3: RISK & COMPLIANCE (CCO WORKSPACE) ----
function advRenderRisk(panel, strip, b, reload) {
  const rc = b.risk_compliance;
  const detailed = ADV_STATE.rcMode === "detailed";
  const allItems = rc.items;
  const items = ADV_STATE.rcCat === "all" ? allItems : allItems.filter(x => x.category === ADV_STATE.rcCat);
  const shown = items.length ? items : allItems;
  if (!shown.some(x => x.id === ADV_STATE.selectedRiskId)) ADV_STATE.selectedRiskId = shown[0].id;
  const sel = shown.find(x => x.id === ADV_STATE.selectedRiskId) || shown[0];
  const qaOut = h("div", { class: "adv-extra-box", hidden: true });
  const repOut = h("div", { class: "adv-extra-box", hidden: !ADV_STATE.reportTab });

  const controlsRow = h("div", { class: "adv-row-between adv-wrap" },
    h("div", { class: "adv-actions" },
      [["all", "All risks"], ["financial", "Financial"], ["operational", "Operational"], ["compliance", "Compliance"]]
        .map(([k, lbl]) => h("button", { type: "button", class: `secondary${ADV_STATE.rcCat === k ? " adv-btn-on" : ""}`,
          onclick: () => { ADV_STATE.rcCat = k; reload(); } }, lbl))),
    h("div", { class: "adv-actions" },
      h("div", { class: "segmented", role: "group", "aria-label": "Cadence" },
        [["monthly", "Monthly"], ["quarterly", "Quarterly"]].map(([c, lbl]) =>
          h("button", { type: "button", "aria-pressed": String(ADV_STATE.cadence === c),
            onclick: () => { ADV_STATE.cadence = c; reload(); } }, lbl))),
      h("div", { class: "segmented", role: "group", "aria-label": "Explanation depth" },
        [["plain", "Plain English"], ["detailed", "Detailed analysis"]].map(([m, lbl]) =>
          h("button", { type: "button", "aria-pressed": String(ADV_STATE.rcMode === m),
            onclick: () => { ADV_STATE.rcMode = m; reload(); } }, lbl)))));

  const mapCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("h2", {}, "Risk map"),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showMapHelp = !ADV_STATE.showMapHelp; reload(); } },
        ADV_STATE.showMapHelp ? "Hide guide" : "Explain this map")),
    ADV_STATE.showMapHelp ? h("p", { class: "note" },
      "Plots verified engagement risks by likelihood (vertical) and business impact (horizontal). Both Plain English and Detailed analysis display the exact same underlying evidence.") : null,
    advMapSvg(shown, sel.id, id => { ADV_STATE.selectedRiskId = id; reload(); }),
    h("div", { class: "adv-legend-list" }, shown.map(it =>
      h("button", { type: "button", class: `adv-leg-btn${it.id === sel.id ? " active" : ""}`,
        onclick: () => { ADV_STATE.selectedRiskId = it.id; reload(); } },
        h("span", {}, h("span", { class: "adv-num-badge" }, it.num), it.title),
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status))))));

  const detailCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "eyebrow" }, `${sel.category} · ${ADV_STATE.cadence} governance`), h("h2", {}, sel.title)),
      h("span", { class: advPillClass(sel.tone) }, advToneLabel(sel.tone, `${sel.status} (${sel.score}/100)`))),
    h("div", { class: "adv-highlight-box" },
      h("div", {},
        h("div", { class: "adv-kicker" }, detailed ? "Detailed analysis & baseline calculation" : "What we found"),
        h("p", { class: "adv-rec-lead" }, detailed ? sel.detail_found : sel.plain_found))),
    sel.shared_with_ops ? h("div", { class: "adv-shared-inline" },
      h("div", {}, h("strong", {}, "Shared finding with Operations: "), rc.shared_finding.cco.evidence),
      h("button", { type: "button", class: "secondary", onclick: () => advJumpTab("operations") }, "View operational impact →")) : null,
    h("div", { class: "adv-actions" },
      h("button", { type: "button", class: "primary", onclick: () => advJumpTab("recommendations") }, "Review recommendations"),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.rcMode = detailed ? "plain" : "detailed"; reload(); } },
        detailed ? "Switch to Plain English" : "Show detailed analysis (σ & baseline)")));

  const ctrlCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("h3", {}, "Control points"), h("p", { class: "muted" }, "Enforced by deterministic Tier 1 rules before storage and report release.")),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showControls = !ADV_STATE.showControls; reload(); } },
        ADV_STATE.showControls ? "Hide all controls" : "Review all controls (11)")),
    h("div", { class: "adv-tiles" }, rc.controls_status.map(c =>
      h("div", { class: "adv-mini-box" },
        h("span", { class: advPillClass(c.ok ? "green" : "orange") }, c.ok ? "✓ Active" : "! Review"),
        h("div", { class: "adv-ctrl-lbl" }, c.label),
        h("small", { class: "muted" }, c.control)))),
    ADV_STATE.showControls ? h("div", { class: "adv-quad" }, rc.charter.commitments.map(cm =>
      h("div", { class: "adv-mini-box" },
        h("strong", {}, cm.control_id),
        h("div", { class: "muted" }, cm.commitment)))) : null,
    h("div", { class: "adv-actions" },
      [["monthly", "Monthly report"], ["quarterly", "Quarterly board report"], ["history", "Risk history"]].map(([k, lbl]) =>
        h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.reportTab = k; reload(); } }, lbl))),
    repOut);

  if (ADV_STATE.reportTab) {
    const repMsgs = {
      monthly: `Monthly interim check for ${b.engagement.client_name}: latest cutoff ${b.engagement.latest_cutoff || "none loaded"}; ${rc.approved_reports_count} approved report(s) of ${rc.reports_count} generated.`,
      quarterly: `Quarterly board rollup tracks ${b.engagement.cutoffs.length} verified cutoff(s) (${b.engagement.cutoffs.join(", ") || "none yet"}) alongside recorded leadership decisions and all 11 global control commitments.`,
      history: rc.reports.length
        ? "Saved report versions: " + rc.reports.map(r => `${r.id} v${r.version} (${r.cutoff}, ${r.state})`).join(" · ")
        : "No management reports have been generated for this engagement yet.",
    };
    put(repOut, h("strong", {}, ADV_STATE.reportTab.toUpperCase()), h("p", {}, repMsgs[ADV_STATE.reportTab]));
  }

  const ccoAns = {
    0: `${shown[0].title} (${shown[0].status}, score ${shown[0].score}/100) is the highest priority item on this engagement.`,
    1: rc.controls_status.filter(c => !c.ok).map(c => c.label).join("; ") || "All three operational control checks are currently clear.",
    2: "Live client risk limits remain 'Not established' until agreed with Compliance. Demo sigma checks use Fictional Demo Template v1 (±1σ / ±2σ).",
    3: `This engagement currently has ${b.engagement.cutoffs.length} verified cutoff(s): ${b.engagement.cutoffs.join(", ") || "none loaded yet"}.`,
  };
  const qaCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Guided questions for Risk & Compliance"),
    h("div", { class: "adv-actions" }, ADV_CCO_QS.map((qText, i) =>
      h("button", { type: "button", class: "secondary", onclick: () => {
        qaOut.hidden = false;
        put(qaOut, h("strong", {}, qText), h("p", {}, ccoAns[i]));
      } }, qText))),
    qaOut);

  put(panel, strip, controlsRow, h("div", { class: "grid two" }, mapCard, detailCard), ctrlCard, qaCard);
}

// ---- TAB 4: RECOMMENDATIONS ----
function advRenderRecommendations(panel, strip, b, reload) {
  const allRecs = b.recommendations;
  const shown = ADV_STATE.recCat === "all" ? allRecs : allRecs.filter(r => r.category === ADV_STATE.recCat);

  const filterBar = h("div", { class: "adv-row-between adv-wrap" },
    h("div", {}, h("h2", {}, "Recommendations"),
      h("p", { class: "muted" }, "Independently reviewed options backed by verified evidence. Your organization retains every decision.")),
    h("div", { class: "adv-actions" },
      [["all", `All (${allRecs.length})`], ["now", "Consider now"], ["later", "Plan for later"], ["monitor", "Continue monitoring"]]
        .map(([k, lbl]) => h("button", { type: "button", class: `secondary${ADV_STATE.recCat === k ? " adv-btn-on" : ""}`,
          onclick: () => { ADV_STATE.recCat = k; reload(); } }, lbl))));

  const cards = shown.length ? shown.map(rec => {
    const drawer = h("div", { class: "adv-extra-box", hidden: true });
    const tone = rec.category === "now" ? "orange" : rec.category === "later" ? "yellow" : "blue";
    return h("article", { class: "card adv-stack" },
      h("div", { class: "adv-row-between" },
        h("div", {}, h("div", { class: "eyebrow" }, `Relevant to: ${rec.relevant_to}`), h("h3", {}, rec.title)),
        h("span", { class: advPillClass(tone) }, rec.category_label)),
      h("div", { class: "grid two" },
        h("div", { class: "adv-mini-box" }, h("div", { class: "adv-kicker" }, "What we found"), h("p", {}, rec.what_we_found)),
        h("div", { class: "adv-mini-box" }, h("div", { class: "adv-kicker" }, "Why it matters"), h("p", {}, rec.why_it_matters))),
      h("div", {},
        h("div", { class: "adv-kicker" }, "What we recommend"),
        h("ol", { class: "adv-steps" }, rec.steps.map(s => h("li", {}, s)))),
      h("div", { class: "grid two" },
        h("div", { class: "adv-mini-box" }, h("strong", {}, "Expected benefit: "), rec.expected_benefit),
        h("div", { class: "adv-mini-box" }, h("strong", {}, "How we'll measure it: "), rec.how_to_measure)),
      h("div", { class: "adv-actions" },
        h("button", { type: "button", class: "primary", onclick: () => { state.engagementView = "reports"; advJumpTab("engagements"); } }, "Review options & record decision"),
        h("button", { type: "button", class: "secondary", onclick: () => {
          drawer.hidden = false;
          put(drawer, h("strong", {}, "Verified evidence"), h("p", {}, rec.evidence));
        } }, "See evidence"),
        h("button", { type: "button", class: "secondary", onclick: () => {
          drawer.hidden = false;
          put(drawer, h("strong", {}, "Discuss with analyst"),
            h("p", {}, `Status: ${rec.decision_status}. Your ThroughLine analyst reviews tradeoffs and records your decision owner and review date in Progress.`));
        } }, "Discuss with analyst")),
      drawer);
  }) : [h("section", { class: "card" }, h("p", { class: "muted" }, "No recommendations in this category yet."))];

  put(panel, strip, filterBar, ...cards);
}

// ---- TAB 5: PROGRESS ----
function advRenderProgress(panel, strip, b, reload) {
  const rows = b.progress.rows;
  if (!rows.length) {
    return put(panel, strip, h("section", { class: "card adv-stack" },
      h("h2", {}, "Progress — Are our changes working?"),
      h("p", { class: "muted" }, "No client-stated goals or accepted recommendations with expected outcomes are recorded on this engagement yet."),
      h("div", { class: "adv-actions" },
        h("button", { type: "button", class: "primary", onclick: () => { state.engagementView = "scope"; advJumpTab("engagements"); } }, "Set kickoff goals"),
        h("button", { type: "button", class: "secondary", onclick: () => { state.engagementView = "outcomes"; advJumpTab("engagements"); } }, "Open Outcome check"))));
  }
  if (ADV_STATE.progressIdx >= rows.length) ADV_STATE.progressIdx = 0;
  const sel = rows[ADV_STATE.progressIdx];

  const tbl = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("h2", {}, "Progress — Are our changes working?"), h("p", { class: "muted" }, b.progress.note))),
    table(["Business area", "Before", "Current", "Goal", "Status", "Inspect"],
      rows.map((r, i) => [
        r.area, r.before, r.current, r.goal,
        h("span", { class: advPillClass(r.tone) }, advToneLabel(r.tone, r.status)),
        h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.progressIdx = i; reload(); } },
          i === ADV_STATE.progressIdx ? "Viewing" : "Inspect"),
      ]), { left: true }));

  const detail = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "eyebrow" }, "7-Part Decision & Outcome Record"), h("h3", {}, `${sel.area} (${sel.before} → ${sel.current})`)),
      h("span", { class: advPillClass(sel.tone) }, advToneLabel(sel.tone, sel.status))),
    h("div", { class: "adv-quad" },
      [
        ["1. Where we started", sel.where_we_started],
        ["2. What we recommended", sel.what_we_recommended],
        ["3. What the organization decided", sel.what_decided],
        ["4. What was implemented", sel.what_implemented],
        ["5. What changed afterward", sel.what_changed],
        ["6. What remains uncertain", sel.what_uncertain],
      ].map(([k, v]) => h("div", { class: "adv-mini-box" }, h("div", { class: "adv-kicker" }, k), h("p", {}, v)))),
    h("p", { class: "note" }, `7. Next review: ${sel.next_review}. Completing an action is kept separate from improving an outcome.`));

  put(panel, strip, tbl, detail);
}
