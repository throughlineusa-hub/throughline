// Five-tab executive advisor experience (Overview, Operations, Risk & Compliance, Recommendations, Progress).
// Styled in Nova's light indigo-navy dashboard language; every figure arrives verified from the local server.
// Pure DOM + SVG attributes — zero external libraries and zero inline style attributes (CSP style-src 'self' compliant).
"use strict";

const ADV_STATE = {
  cadence: "monthly",
  rcMode: "plain",
  rcCat: "all",
  recCat: "all",
  ovVisual: "spline",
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

function advWatermarkSvg(kind) {
  const paths = {
    dollar: "M12 2v20M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6",
    clock: "M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2",
    shield: "M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3z",
  };
  return svg("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": "1.6",
    class: "adv-kpi-wm", "aria-hidden": "true" }, svg("path", { d: paths[kind] || paths.shield }));
}

function advSplineSvg(seriesRows, baselineVal) {
  const valid = (seriesRows || []).filter(r => r && r.gross_margin_pct !== null && r.gross_margin_pct !== undefined);
  if (valid.length < 2) return null;
  const vals = valid.map(r => Number(r.gross_margin_pct));
  const labels = valid.map(r => String(r.period || "").slice(5, 7) ? String(r.period).slice(0, 7) : String(r.period || ""));
  const base = baselineVal !== null && baselineVal !== undefined ? Number(baselineVal) : vals.slice(0, -1).reduce((a, b) => a + b, 0) / Math.max(vals.length - 1, 1);
  const W = 540, H = 205, pL = 26, pR = 26, pT = 24, pB = 34;
  const all = [...vals, base];
  const spread = Math.max(Math.max(...all) - Math.min(...all), 4);
  const minV = Math.min(...all) - spread * 0.25;
  const maxV = Math.max(...all) + spread * 0.25;
  const span = Math.max(maxV - minV, 1);
  const xOf = i => pL + (i / Math.max(vals.length - 1, 1)) * (W - pL - pR);
  const yOf = v => pT + (1 - (v - minV) / span) * (H - pT - pB);

  const pts = vals.map((v, i) => [xOf(i), yOf(v)]);
  let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    const c1x = p1[0] + (p2[0] - p0[0]) / 6, c1y = p1[1] + (p2[1] - p0[1]) / 6;
    const c2x = p2[0] - (p3[0] - p1[0]) / 6, c2y = p2[1] - (p3[1] - p1[1]) / 6;
    d += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
  }

  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "adv-spline-svg", role: "img",
    "aria-label": "Verified monthly gross margin trend versus prior baseline" });
  root.append(svg("title", {}, "Verified gross margin trend versus baseline"));
  const defs = svg("defs", {});
  const grad = svg("linearGradient", { id: "advNovaGrad", x1: "0%", y1: "0%", x2: "100%", y2: "0%" });
  grad.append(svg("stop", { offset: "0%", "stop-color": "#16227A" }), svg("stop", { offset: "100%", "stop-color": "#1D63DC" }));
  defs.append(grad);
  root.append(defs);

  for (let g = 0; g < 4; g++) {
    const y = (pT + (g / 3) * (H - pT - pB)).toFixed(1);
    root.append(svg("line", { x1: String(pL), y1: y, x2: String(W - pR), y2: y, stroke: "#E8EEF5", "stroke-width": "1" }));
  }
  const by = yOf(base).toFixed(1);
  root.append(svg("line", { x1: String(pL), y1: by, x2: String(W - pR), y2: by, stroke: "#85AEEB", "stroke-width": "1.8", "stroke-dasharray": "5 5" }));
  root.append(svg("path", { d, fill: "none", stroke: "url(#advNovaGrad)", "stroke-width": "2.8", "stroke-linecap": "round" }));

  vals.forEach((v, i) => {
    const isLast = i === vals.length - 1;
    const cx = xOf(i).toFixed(1), cy = yOf(v).toFixed(1);
    root.append(
      svg("circle", { cx, cy, r: isLast ? "5" : "3.5", fill: isLast ? "#1D63DC" : "#16227A", stroke: "#FFFFFF", "stroke-width": "2" }),
      svg("text", { x: cx, y: (yOf(v) - 9).toFixed(1), "text-anchor": "middle", class: "adv-spline-val" }, `${v.toFixed(1)}%`),
      svg("text", { x: cx, y: String(H - 10), "text-anchor": "middle", class: "adv-axis-lbl" }, labels[i])
    );
  });
  return root;
}

function advMapSvg(items, selectedId, onPick) {
  const W = 320, H = 224, padL = 32, padR = 10, padT = 10, padB = 26;
  const cw = (W - padL - padR) / 5, ch = (H - padT - padB) / 5;
  const gridFills = [
    ["#DCFCE7", "#DCFCE7", "#DCFCE7", "#FEF3C7", "#FEF3C7"],
    ["#DCFCE7", "#DCFCE7", "#FEF3C7", "#FEF3C7", "#FFEDD5"],
    ["#DCFCE7", "#FEF3C7", "#FEF3C7", "#FFEDD5", "#FFEDD5"],
    ["#DCFCE7", "#FEF3C7", "#FFEDD5", "#FFEDD5", "#FEE2E2"],
    ["#FEF3C7", "#FEF3C7", "#FFEDD5", "#FFEDD5", "#FEE2E2"],
  ];
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "adv-map-svg", role: "img",
    "aria-label": "5 by 5 risk map showing likelihood versus business impact" });
  root.append(svg("title", {}, "Risk map"));
  for (let lik = 1; lik <= 5; lik++) {
    for (let imp = 1; imp <= 5; imp++) {
      root.append(svg("rect", {
        x: (padL + (imp - 1) * cw).toFixed(1), y: (padT + (5 - lik) * ch).toFixed(1),
        width: (cw - 3).toFixed(1), height: (ch - 3).toFixed(1), rx: "6",
        fill: gridFills[lik - 1][imp - 1], stroke: "#ffffff", "stroke-width": "1",
      }));
    }
  }
  root.append(
    svg("text", { x: (padL + (W - padL - padR) / 2).toFixed(1), y: H - 6, "text-anchor": "middle", class: "adv-axis-lbl" },
      "BUSINESS IMPACT (LOWER → HIGHER)"),
    svg("text", { x: 11, y: (padT + (H - padT - padB) / 2).toFixed(1), "text-anchor": "middle", class: "adv-axis-lbl",
      transform: `rotate(-90 11 ${(padT + (H - padT - padB) / 2).toFixed(1)})` }, "LIKELIHOOD")
  );
  items.forEach((it, idx) => {
    const cx = padL + (it.imp - 0.5) * cw - 1.5 + (idx % 2 ? 4 : -4);
    const cy = padT + (5.5 - it.lik) * ch - 1.5;
    const isSel = it.id === selectedId;
    const g = svg("g", { class: "adv-pin", role: "button", tabindex: "0",
      "aria-label": `Select item ${it.num}: ${it.title} (${it.status})` });
    if (isSel) {
      g.append(svg("circle", { cx: cx.toFixed(1), cy: cy.toFixed(1), r: "15.5", fill: "none", stroke: "#1D63DC", "stroke-width": "2.5" }));
    }
    g.append(
      svg("circle", { cx: cx.toFixed(1), cy: cy.toFixed(1), r: "11.5", fill: "#16227A", stroke: "#ffffff", "stroke-width": "2" }),
      svg("text", { x: cx.toFixed(1), y: (cy + 4).toFixed(1), "text-anchor": "middle", fill: "#ffffff", class: "adv-pin-txt" }, it.num)
    );
    g.addEventListener("click", () => onPick(it.id));
    g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(it.id); } });
    root.append(g);
  });
  return root;
}

function advBarSvg(pct, tone) {
  const fills = { primary: "#16227A", muted: "#1D63DC", warn: "#D97706", orange: "#EA580C", green: "#059669" };
  const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
  const root = svg("svg", { viewBox: "0 0 200 10", class: "adv-bar-svg", "aria-hidden": "true" });
  root.append(svg("rect", { x: "0", y: "0", width: "200", height: "10", rx: "5", fill: "#E8EEF5" }));
  if (clamped > 0) {
    root.append(svg("rect", { x: "0", y: "0", width: String(Math.max(8, Math.round(clamped * 2))), height: "10", rx: "5", fill: fills[tone] || "#16227A" }));
  }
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
    ? `Server-verified responsibilities: ${respList.join(" + ")} (one account).`
    : "Viewing authorized workspace records.";
  const engPicker = engList.length > 1
    ? h("label", { class: "adv-eng-pick" }, h("span", { class: "adv-kicker" }, "Client Engagement"),
        h("select", { onchange: e => { state.engagement = e.target.value; ADV_STATE.selectedRiskId = null; onReload(); } },
          engList.map(e => h("option", { value: e.id, selected: e.id === bundle.engagement.id }, `${e.client_name} · ${e.title}`))))
    : h("span", { class: "adv-eng-title" }, `${bundle.engagement.client_name} · ${bundle.engagement.title}`);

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
      [counts.needs_attention, "Needs attention", "orange", items.find(i => i.tone === "orange") || items[0], "dollar"],
      [counts.watch, "Keep an eye on", "yellow", items.find(i => i.tone === "yellow") || items[1] || items[0], "clock"],
      [counts.low, "Low risk", "blue", items.find(i => i.tone === "blue") || items[items.length - 1], "shield"],
    ].map(([n, lbl, tone, target, wm]) => h("button", { type: "button", class: `adv-tile adv-kpi-tone-${tone}${sel.id === target.id ? " active" : ""}`,
      onclick: () => { ADV_STATE.selectedRiskId = target.id; reload(); } },
      h("div", { class: "adv-row-between" },
        h("span", { class: "adv-kicker" }, lbl),
        h("span", { class: advPillClass(tone) }, advToneLabel(tone, target.tier || lbl))),
      h("strong", { class: "adv-kpi-num" }, String(n)),
      h("small", { class: "muted" }, `${target.title} · ${target.changed}`),
      advWatermarkSvg(wm))));

  const splineEl = advSplineSvg(b.operations.margin_series, items[0].sigma ? items[0].sigma.mean : null);
  const showSpline = ADV_STATE.ovVisual === "spline" && splineEl;

  const visualCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {},
        h("h2", {}, showSpline ? "Verified Gross Margin Trajectory" : "Business Risk Map"),
        h("div", { class: "adv-kicker" }, showSpline ? "MONTHLY VERIFIED SERIES VS. PRIOR BASELINE (DASHED)" : "CLICK ANY NUMBERED PIN TO INSPECT")),
      h("div", { class: "adv-actions" },
        splineEl ? h("div", { class: "segmented", role: "group", "aria-label": "Overview chart mode" },
          [["spline", "Trend curve"], ["map", "Risk map"]].map(([m, lbl]) =>
            h("button", { type: "button", "aria-pressed": String(ADV_STATE.ovVisual === m),
              onclick: () => { ADV_STATE.ovVisual = m; reload(); } }, lbl))) : null,
        !showSpline ? h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showMapHelp = !ADV_STATE.showMapHelp; reload(); } },
          ADV_STATE.showMapHelp ? "Hide guide" : "Explain this") : null)),
    !showSpline && ADV_STATE.showMapHelp ? h("p", { class: "note" },
      "Items higher up are more likely; items further right have bigger business impact. Pick any numbered marker or select a row in the findings table below.") : null,
    showSpline ? splineEl : advMapSvg(items, sel.id, id => { ADV_STATE.selectedRiskId = id; reload(); }),
    h("div", { class: "adv-legend-list" }, items.map(it =>
      h("button", { type: "button", class: `adv-leg-btn${it.id === sel.id ? " active" : ""}`,
        onclick: () => { ADV_STATE.selectedRiskId = it.id; reload(); } },
        h("span", {}, h("span", { class: "adv-num-badge" }, it.num), it.title),
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status))))));

  const pulseCard = h("section", { class: "adv-pulse-card" },
    h("div", { class: "adv-pulse-body" },
      h("div", { class: "adv-row-between" },
        h("div", {}, h("div", { class: "adv-kicker" }, `Priority pulse · #${sel.num}`), h("h2", {}, sel.title)),
        h("span", { class: advPillClass(sel.tone) }, advToneLabel(sel.tone, sel.status))),
      h("div", { class: "adv-pulse-item" },
        h("span", { class: `adv-dot adv-dot-${sel.tone}`, "aria-hidden": "true" }),
        h("div", {},
          h("div", { class: "adv-pulse-title" }, sel.changed),
          h("p", { class: "muted" }, sel.plain_found),
          h("div", { class: "adv-kicker adv-mt-xs" }, "What changed"))),
      h("div", { class: "adv-pulse-item" },
        h("span", { class: "adv-dot adv-dot-navy", "aria-hidden": "true" }),
        h("div", {},
          h("div", { class: "adv-pulse-title" }, "Reviewed Recommendation"),
          h("p", { class: "muted" }, sel.recommendation),
          h("div", { class: "adv-kicker adv-mt-xs" }, "Client retains decision"))),
      h("div", { class: "adv-actions" },
        h("button", { type: "button", class: "primary", onclick: () => advJumpTab("recommendations", { recCat: "all" }) }, "See recommended steps"),
        h("button", { type: "button", class: "secondary", onclick: () => {
          detailBox.hidden = false;
          put(detailBox, h("strong", {}, "Why this matters"), h("p", {}, sel.why_matters));
        } }, "Why does this matter?")),
      detailBox),
    h("div", { class: "adv-pulse-foot" },
      h("button", { type: "button", onclick: () => {
        detailBox.hidden = false;
        put(detailBox, h("strong", {}, "How we know (verified evidence)"), h("p", {}, sel.detail_found));
      } }, "HOW WE KNOW · VIEW VERIFIED EVIDENCE")));

  const streamCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("h3", {}, "Priority Findings Stream"), h("div", { class: "adv-kicker" }, "VERIFIED ENGAGEMENT RECORDS · SELECT ANY ITEM TO INSPECT")),
      h("button", { type: "button", class: "secondary", onclick: () => advJumpTab("progress", { progressIdx: 0 }) }, "Check Progress →")),
    table(["Area", "Category", "Verified Change", "Score", "Status", "Inspect"],
      items.map(it => [
        it.title, it.category.toUpperCase(), it.changed, `${it.score}/100`,
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status)),
        h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.selectedRiskId = it.id; reload(); } },
          it.id === sel.id ? "Viewing" : "Inspect"),
      ]), { left: true }));

  const exploreCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "What would you like to explore?"),
    h("div", { class: "adv-q-grid" },
      [
        ["Where are we losing time?", "operations", {}],
        ["What risks are increasing?", "risk", { rcCat: "all" }],
        ["Where can we improve?", "recommendations", { recCat: "now" }],
        ["Are our changes working?", "progress", { progressIdx: 0 }],
      ].map(([label, dest, opts]) => h("button", { type: "button", class: "adv-q-btn", onclick: () => advJumpTab(dest, opts) },
        h("span", {}, label), h("span", { "aria-hidden": "true" }, "→")))));

  put(panel, strip, tiles, h("div", { class: "adv-split" }, visualCard, pulseCard), streamCard, exploreCard);
}

// ---- TAB 2: OPERATIONS (COO WORKSPACE) ----
function advRenderOperations(panel, strip, b, reload) {
  const ops = b.operations;
  const sf = ops.shared_finding;
  const qaOut = h("div", { class: "adv-extra-box", hidden: true });

  const workloadCard = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "adv-kicker" }, "Operations · Process categories only"), h("h2", {}, "Where is your capacity going?")),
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

  const sharedPulse = h("section", { class: "adv-pulse-card" },
    h("div", { class: "adv-pulse-body" },
      h("div", { class: "adv-row-between" },
        h("div", {}, h("div", { class: "adv-kicker" }, "Shared finding · COO lens"), h("h3", {}, "Scope & Unplanned Work")),
        h("span", { class: advPillClass(sf.not_agreed ? "orange" : "green") }, `${sf.extra_requests} Extra`)),
      h("div", { class: "adv-pulse-item" },
        h("span", { class: "adv-dot adv-dot-orange", "aria-hidden": "true" }),
        h("div", {}, h("div", { class: "adv-pulse-title" }, sf.coo.primary_concern), h("p", { class: "muted" }, sf.coo.evidence))),
      h("div", { class: "adv-pulse-item" },
        h("span", { class: "adv-dot adv-dot-navy", "aria-hidden": "true" }),
        h("div", {}, h("div", { class: "adv-pulse-title" }, "Recommended Action"), h("p", { class: "muted" }, sf.coo.action))),
      h("div", { class: "adv-actions" },
        h("button", { type: "button", class: "secondary", onclick: () => { state.engagementView = "scope"; advJumpTab("engagements"); } }, "Open Scope & kickoff tracker"))),
    h("div", { class: "adv-pulse-foot" },
      h("button", { type: "button", onclick: () => advJumpTab("risk", { riskId: "missing-approvals" }) }, "VIEW COMPLIANCE IMPACT (CCO LENS) →")));

  const risksCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Operational risks"),
    h("div", { class: "adv-item-list" }, b.overview.items.map(it =>
      h("div", { class: "adv-list-row" },
        h("div", {}, h("strong", {}, it.title), h("div", { class: "muted" }, it.changed)),
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status))))),
    h("div", { class: "adv-actions" },
      h("button", { type: "button", class: "secondary", onclick: () => advJumpTab("risk", { riskId: "missing-approvals" }) }, "View risk map")));

  const improveCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Recommended improvements"),
    h("ul", { class: "adv-bullets" },
      h("li", {}, "Review package boundaries before assigning additional work."),
      h("li", {}, "Standardize client export checklists to reduce manual prep."),
      h("li", {}, "Record a written decision before starting extra requests.")),
    h("div", { class: "adv-actions" },
      h("button", { type: "button", class: "primary", onclick: () => advJumpTab("recommendations", { recCat: "now" }) }, "Explore recommendations →")));

  const qaAnswers = {
    0: `Verified scope records show ${ops.counts.extra || 0} extra request(s) and ${ops.counts.hours_without_agreement ?? "unrecorded"} hours without written agreement.`,
    1: sf.coo.evidence + ". Open the Scope & kickoff tracker to log or classify each request.",
    2: "Starting extra work before written client confirmation creates contractual exposure for Compliance. Use 'View compliance impact' to see the shared CCO view.",
    3: `Progress currently tracks ${b.progress.rows.length} verified goal/outcome measure(s). Click Progress to inspect each decision record.`,
  };
  const qaCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Guided questions for Operations"),
    h("div", { class: "adv-q-grid" }, ADV_COO_QS.map((qText, i) =>
      h("button", { type: "button", class: "adv-q-btn", onclick: () => {
        qaOut.hidden = false;
        put(qaOut, h("strong", {}, qText), h("p", {}, qaAnswers[i]));
      } }, h("span", {}, qText), h("span", { "aria-hidden": "true" }, "→")))),
    qaOut);

  put(panel, strip, h("div", { class: "adv-split" }, workloadCard, sharedPulse), h("div", { class: "grid two" }, risksCard, improveCard), qaCard);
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
      h("div", {}, h("h2", {}, `Risk Heat Map · ${sel.title}`), h("div", { class: "adv-kicker" }, `${ADV_STATE.cadence.toUpperCase()} GOVERNANCE · ${detailed ? "DETAILED σ ANALYSIS" : "PLAIN ENGLISH"}`)),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showMapHelp = !ADV_STATE.showMapHelp; reload(); } },
        ADV_STATE.showMapHelp ? "Hide guide" : "Explain this map")),
    ADV_STATE.showMapHelp ? h("p", { class: "note" },
      "Plots verified engagement risks by likelihood (vertical) and business impact (horizontal). Both Plain English and Detailed analysis display the exact same underlying evidence.") : null,
    h("div", { class: "grid two" },
      h("div", {}, advMapSvg(shown, sel.id, id => { ADV_STATE.selectedRiskId = id; reload(); })),
      h("div", { class: "adv-stack" },
        h("div", { class: "adv-row-between" },
          h("strong", {}, `#${sel.num} ${sel.title}`),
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
            detailed ? "Plain English" : "Detailed analysis (σ)")))),
    h("div", { class: "adv-legend-list" }, shown.map(it =>
      h("button", { type: "button", class: `adv-leg-btn${it.id === sel.id ? " active" : ""}`,
        onclick: () => { ADV_STATE.selectedRiskId = it.id; reload(); } },
        h("span", {}, h("span", { class: "adv-num-badge" }, it.num), it.title),
        h("span", { class: advPillClass(it.tone) }, advToneLabel(it.tone, it.status))))));

  const ctrlPulse = h("section", { class: "adv-pulse-card" },
    h("div", { class: "adv-pulse-body" },
      h("div", { class: "adv-row-between" },
        h("div", {}, h("div", { class: "adv-kicker" }, "TL-GOV-006 Deterministic Gates"), h("h3", {}, "Control Points Pulse")),
        h("span", { class: advPillClass("green") }, "11 Active")),
      rc.controls_status.map(c =>
        h("div", { class: "adv-pulse-item" },
          h("span", { class: `adv-dot ${c.ok ? "adv-dot-green" : "adv-dot-orange"}`, "aria-hidden": "true" }),
          h("div", {},
            h("div", { class: "adv-pulse-title" }, c.label),
            h("div", { class: "adv-kicker adv-mt-xs" }, c.control)))),
      h("div", { class: "adv-actions" },
        [["monthly", "Monthly"], ["quarterly", "Quarterly"], ["history", "History"]].map(([k, lbl]) =>
          h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.reportTab = k; reload(); } }, lbl))),
      repOut),
    h("div", { class: "adv-pulse-foot" },
      h("button", { type: "button", onclick: () => { ADV_STATE.showControls = !ADV_STATE.showControls; reload(); } },
        ADV_STATE.showControls ? "HIDE ALL 11 CONTROL POINTS" : "REVIEW ALL 11 CONTROL POINTS")));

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

  const charterDrawer = ADV_STATE.showControls ? h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "adv-kicker" }, "Control-Point Charter"), h("h3", {}, "11 Explicit 'We Will Not Engage' Boundaries")),
      h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.showControls = false; reload(); } }, "Close")),
    h("div", { class: "adv-quad" }, rc.charter.commitments.map(cm =>
      h("div", { class: "adv-mini-box" },
        h("strong", {}, cm.control_id),
        h("div", { class: "muted" }, cm.commitment))))) : null;

  const ccoAns = {
    0: `${shown[0].title} (${shown[0].status}, score ${shown[0].score}/100) is the highest priority item on this engagement.`,
    1: rc.controls_status.filter(c => !c.ok).map(c => c.label).join("; ") || "All three operational control checks are currently clear.",
    2: "Live client risk limits remain 'Not established' until agreed with Compliance. Demo sigma checks use Fictional Demo Template v1 (±1σ / ±2σ).",
    3: `This engagement currently has ${b.engagement.cutoffs.length} verified cutoff(s): ${b.engagement.cutoffs.join(", ") || "none loaded yet"}.`,
  };
  const qaCard = h("section", { class: "card adv-stack" },
    h("h3", {}, "Guided questions for Risk & Compliance"),
    h("div", { class: "adv-q-grid" }, ADV_CCO_QS.map((qText, i) =>
      h("button", { type: "button", class: "adv-q-btn", onclick: () => {
        qaOut.hidden = false;
        put(qaOut, h("strong", {}, qText), h("p", {}, ccoAns[i]));
      } }, h("span", {}, qText), h("span", { "aria-hidden": "true" }, "→")))),
    qaOut);

  put(panel, strip, controlsRow, h("div", { class: "adv-split" }, mapCard, ctrlPulse), charterDrawer, qaCard);
}

// ---- TAB 4: RECOMMENDATIONS ----
function advRenderRecommendations(panel, strip, b, reload) {
  const allRecs = b.recommendations;
  const shown = ADV_STATE.recCat === "all" ? allRecs : allRecs.filter(r => r.category === ADV_STATE.recCat);

  const filterBar = h("div", { class: "adv-row-between adv-wrap" },
    h("div", {}, h("h2", {}, "Reviewed Recommendations"),
      h("p", { class: "muted" }, "Independently reviewed options backed by verified evidence. Your organization retains every decision.")),
    h("div", { class: "adv-actions" },
      [["all", `All (${allRecs.length})`], ["now", "Consider now"], ["later", "Plan for later"], ["monitor", "Continue monitoring"]]
        .map(([k, lbl]) => h("button", { type: "button", class: `secondary${ADV_STATE.recCat === k ? " adv-btn-on" : ""}`,
          onclick: () => { ADV_STATE.recCat = k; reload(); } }, lbl))));

  const cards = shown.length ? shown.map(rec => {
    const drawer = h("div", { class: "adv-extra-box", hidden: true });
    const tone = rec.category === "now" ? "orange" : rec.category === "later" ? "yellow" : "blue";
    return h("article", { class: `card adv-stack adv-rec-card adv-kpi-tone-${tone}` },
      h("div", { class: "adv-row-between" },
        h("div", {}, h("div", { class: "adv-kicker" }, `Relevant to: ${rec.relevant_to}`), h("h3", {}, rec.title)),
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
      h("div", {}, h("h2", {}, "Decision Impact Stream"), h("p", { class: "muted" }, b.progress.note))),
    table(["Business area", "Before", "Current", "Goal", "Status", "Inspect"],
      rows.map((r, i) => [
        r.area, r.before, r.current, r.goal,
        h("span", { class: advPillClass(r.tone) }, advToneLabel(r.tone, r.status)),
        h("button", { type: "button", class: "secondary", onclick: () => { ADV_STATE.progressIdx = i; reload(); } },
          i === ADV_STATE.progressIdx ? "Viewing" : "Inspect"),
      ]), { left: true }));

  const detail = h("section", { class: "card adv-stack" },
    h("div", { class: "adv-row-between" },
      h("div", {}, h("div", { class: "adv-kicker" }, "7-Part Decision & Outcome Record"), h("h3", {}, `${sel.area} (${sel.before} → ${sel.current})`)),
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
