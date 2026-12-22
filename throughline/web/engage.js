// Phase 4.5: consulting engagements, the one-page briefing, recommendation records, corrections and incidents.
// Loaded before app.js; everything here runs only after app.js has defined its helpers (h, svg, api, table...).
// Nothing here calculates a KPI: every figure arrives from the server already verified.
"use strict";

const SERIES = ["s1", "s2", "s3"];  // fixed order: a series keeps its color whatever else is shown
const CHECK_LABEL = { problem: "Attention required", missing: "Not enough history", no_action: "No action", withheld: "Withheld", held: "Held" };
const CHECK_TONE = { problem: "fail", missing: "skip", no_action: "pass", withheld: "skip", held: "skip" };
const DIRECTION_TONE = { "Favorable change (one month)": "pass", "Adverse movement (one month)": "fail",
  "No qualifying change": "idle", "Unknown": "skip", "Not assessed": "idle" };
const TARGET_TONE = { "Met": "pass", "Not met": "fail", "Not established": "idle", "Unknown": "skip" };

function usd(v) { return v === null || v === undefined ? "Unknown" : `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 })}`; }
function measured(v, unit) {
  if (v === null || v === undefined) return "Unknown";
  return unit === "USD" ? usd(v) : unit === "%" ? `${v}%` : `${Number(v).toLocaleString()}${unit ? ` ${unit}` : ""}`;
}
const shortMonth = label => label.replace(/ 20\d\d$/, "");

// ---- charts drawn from a report's saved chart data ------------------------------------------------
function specChart(spec) {
  const units = [...new Set(spec.series.map(s => s.unit))];
  const plots = spec.kind === "panels" ? units.map(u => spec.series.filter(s => s.unit === u)) : [spec.series];
  const color = s => SERIES[spec.series.filter(x => spec.kind !== "panels" || x.unit === s.unit).indexOf(s)];
  const draw = spec.kind === "stacked" ? stackedPlot : spec.kind === "change_bars" || spec.kind === "bars" ? barPlot
    : (series) => series.length === 1 && series[0].unit === "USD" ? columnPlot(spec, series[0]) : linePlot(spec, series, color);
  const legend = series => series.length < 2 ? null : h("div", { class: "legend" }, series.map(s =>
    h("span", {}, h("i", { class: `${color(s)}${s.style === "dashed" ? " dashed" : ""}` }), s.name)));
  return h("figure", { class: "chart spec" },
    h("figcaption", {}, h("b", {}, spec.title)),
    ...plots.flatMap(series => [plots.length > 1 ? h("p", { class: "panel-title" }, `${series[0].name}${series[0].unit === "USD" ? ", US dollars" : ", %"}`) : null,
      draw === stackedPlot || draw === barPlot ? draw(spec) : draw(series), legend(series)]),
    spec.note ? h("p", { class: "note" }, spec.note) : null,
    h("details", { class: "chart-table" }, h("summary", {}, "Show the numbers"),
      table([spec.kind === "bars" || spec.kind === "change_bars" ? "Item" : "Month", ...spec.series.map(s => s.name)], spec.labels.map((l, i) => [l, ...spec.series.map(s => measured(s.values[i], s.unit))]))));
}

function plotFrame(label, H = 190) {
  const W = 520, tip = h("div", { class: "tip", hidden: true });
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": label });
  return { W, H, tip, root, box: () => h("div", { class: "chart" }, root, tip) };
}

function columnPlot(spec, s) {
  const f = plotFrame(`${s.name} by month`), top = 22, bottom = 24, left = 4;
  const max = Math.max(...s.values.map(v => v ?? 0), 1), step = (f.W - left) / s.values.length, bw = Math.min(46, step * 0.62);
  f.root.append(svg("line", { class: "axis", x1: 0, x2: f.W, y1: f.H - bottom, y2: f.H - bottom }));
  s.values.forEach((v, i) => {
    const x = left + i * step + (step - bw) / 2, y = f.H - bottom - (v ?? 0) / max * (f.H - top - bottom);
    const bar = svg("rect", { class: "s1", x, y, width: bw, height: Math.max(1, f.H - bottom - y), rx: 4 });
    tipFor(f.root, f.tip, f.W, bar, `${spec.labels[i]}: ${measured(v, s.unit)}`, x + bw / 2, y);
    f.root.append(bar, svg("text", { x: x + bw / 2, y: f.H - 8, "text-anchor": "middle" }, shortMonth(spec.labels[i])));
    if (i === 0 || i === s.values.length - 1) f.root.append(svg("text", { class: "value", x: x + bw / 2, y: y - 6, "text-anchor": "middle" }, measured(v, s.unit)));
  });
  return f.box();
}

function linePlot(spec, series, color) {
  const f = plotFrame(`${series.map(s => s.name).join(", ")} by month`), top = 20, bottom = 24, left = 34, right = 50;
  const max = Math.max(10, ...series.flatMap(s => s.values.map(v => v ?? 0)));
  const ceil = Math.ceil(max / 20) * 20, n = spec.labels.length;
  const X = i => left + i * (f.W - left - right) / Math.max(1, n - 1), Y = v => f.H - bottom - v / ceil * (f.H - top - bottom);
  for (let g = 0; g <= ceil; g += 20) f.root.append(svg("line", { class: "axis", x1: left, x2: f.W - right, y1: Y(g), y2: Y(g) }),
    svg("text", { x: left - 6, y: Y(g) + 4, "text-anchor": "end" }, `${g}%`));
  spec.labels.forEach((l, i) => f.root.append(svg("text", { x: X(i), y: f.H - 8, "text-anchor": "middle" }, shortMonth(l))));
  const ends = [];
  series.forEach(s => {
    const parts = []; let pen = "M";
    s.values.forEach((v, i) => { if (v === null || v === undefined) { pen = "M"; return; } parts.push(`${pen}${X(i)},${Y(v)}`); pen = "L"; });
    f.root.append(svg("path", { class: `line ${color(s)}${s.style === "dashed" ? " dashed" : ""}`, d: parts.join("") }));
    s.values.forEach((v, i) => {
      if (v === null || v === undefined) return;
      const dot = svg("circle", { class: `dot ${color(s)}`, cx: X(i), cy: Y(v), r: 4 });
      const hit = svg("circle", { class: "hit", cx: X(i), cy: Y(v), r: 12 });
      tipFor(f.root, f.tip, f.W, hit, `${s.name}, ${spec.labels[i]}: ${measured(v, s.unit)}`, X(i), Y(v));
      f.root.append(dot, hit);
    });
    const last = s.values[s.values.length - 1];
    if (last !== null && last !== undefined) ends.push({ y: Y(last), text: measured(last, s.unit) });
  });
  ends.sort((a, b) => a.y - b.y).forEach((e, i) => {
    if (i && e.y - ends[i - 1].y < 13) e.y = ends[i - 1].y + 13;
    f.root.append(svg("text", { class: "value", x: f.W - right + 8, y: e.y + 4 }, e.text));
  });
  return f.box();
}

function stackedPlot(spec) {
  const f = plotFrame(spec.title), top = 8, bottom = 24, step = f.W / spec.labels.length, bw = Math.min(54, step * 0.7);
  spec.labels.forEach((l, i) => {
    let y = f.H - bottom; const x = i * step + (step - bw) / 2;
    spec.series.forEach((s, k) => {
      const v = s.values[i]; if (v === null || v === undefined) return;
      const height = v / 100 * (f.H - top - bottom); y -= height;
      const bar = svg("rect", { class: SERIES[k], x, y, width: bw, height: Math.max(0.5, height - 2) });
      tipFor(f.root, f.tip, f.W, bar, `${s.name}, ${l}: ${v}%`, x + bw / 2, y);
      f.root.append(bar);
      if (height > 18) f.root.append(svg("text", { class: `inbar ${SERIES[k]}`, x: x + bw / 2, y: y + height / 2 + 3, "text-anchor": "middle" }, `${Math.round(v)}%`));
    });
    f.root.append(svg("text", { x: x + bw / 2, y: f.H - 8, "text-anchor": "middle" }, shortMonth(l)));
  });
  return f.box();
}

function barPlot(spec) {
  const s = spec.series[0], rowH = 30, left = 210, right = 60;
  const f = plotFrame(spec.title, spec.labels.length * rowH + 8), span = f.W - left - right;
  const low = Math.min(0, ...s.values), high = Math.max(0, ...s.values, low === 0 ? 1 : 0), X = v => left + (v - low) / (high - low) * span;
  f.root.append(svg("line", { class: "axis", x1: X(0), x2: X(0), y1: 0, y2: f.H }));
  s.values.forEach((v, i) => {
    const y = 6 + i * rowH, bar = svg("rect", { class: "s1", x: Math.min(X(0), X(v)), y, width: Math.max(1, Math.abs(X(v) - X(0))), height: 16, rx: 3 });
    const text = `${v > 0 && spec.kind === "change_bars" ? "+" : ""}${v}`;
    tipFor(f.root, f.tip, f.W, bar, `${spec.labels[i]}: ${text} ${s.unit}`, X(v), y);
    f.root.append(bar, svg("text", { x: 0, y: y + 12 }, spec.labels[i]),
      svg("text", { class: "value", x: Math.max(X(0), X(v)) + 6, y: y + 12 }, text));
  });
  return f.box();
}

// ---- Engagements tab ---------------------------------------------------------------------------------
async function engagementsView(panel) {
  const data = await api("/api/engagements");
  if (!data.engagements.length) return put(panel, h("section", { class: "card" }, h("h2", {}, "No engagements assigned"),
    h("p", { class: "muted" }, "You have no open engagement. Access ends when an engagement finishes or the partner revokes it.")));
  if (!data.engagements.some(e => e.id === state.engagement)) state.engagement = data.engagements[0].id;
  const body = h("div");
  put(panel, h("div", { class: "eyebrow" }, `${data.firm} · Fictional consulting engagements`),
    h("div", { class: "chips" }, data.engagements.map(e => h("button", { type: "button", class: "chip", "aria-pressed": String(e.id === state.engagement),
      onclick: () => { state.engagement = e.id; state.report = null; refreshTab(); } },
      e.client_name, h("small", {}, `${e.id} · ${e.title} · ${e.status}`)))), body);
  const views = [["overview", "Overview"], ["scope", "Scope and goals"], ["reports", "Reports and briefing"], ["outcomes", "Outcome check"]];
  if (!views.some(([v]) => v === state.engagementView)) state.engagementView = "overview";
  const inner = h("div");
  put(body, h("div", { class: "segmented" }, views.map(([id, label]) => h("button", { type: "button",
    "aria-pressed": String(state.engagementView === id), onclick: () => { state.engagementView = id; refreshTab(); } }, label))), inner);
  put(inner, h("p", { class: "loading" }, "Loading…"));
  if (state.engagementView === "reports") return reportsView(inner, state.engagement);
  if (state.engagementView === "outcomes") return outcomeView(inner);
  if (state.engagementView === "scope") return scopeView(inner);
  return engagementOverview(inner);
}

async function engagementOverview(panel) {
  const d = await api("/api/engagements/detail" + q({ engagement: state.engagement }));
  const send = (path, body, done) => async e => {
    if (e) e.preventDefault();
    try { const r = await api(path, { method: "POST", body: typeof body === "function" ? body(e) : body }); toast(typeof done === "function" ? done(r) : done); refreshTab(); }
    catch (err) { toast(err.message); }
  };
  put(panel,
    h("section", { class: "card" },
      h("div", { class: "run-heading" }, h("div", {}, h("h2", {}, `${d.client_name}: ${d.title}`),
        h("p", { class: "muted" }, `${d.id} · ${d.status === "active" ? "Active" : `Finished ${when(d.finished_at)}`} · Method: ${d.method_title}`)),
        d.can.run ? h("button", { class: "primary", type: "button", onclick: async e => {
          const b = e.currentTarget; b.disabled = true; b.textContent = "Checking and backtesting…";
          try { const r = await api("/api/engagements/run", { method: "POST", body: { engagement: d.id } }); toast(r.message); refreshTab(); }
          catch (err) { toast(err.message); b.disabled = false; b.textContent = "Load and check exports"; }
        } }, "Load and check exports") : null),
      d.client_definition ? h("div", { class: "callout review" }, h("b", {}, "Definitions differ. "), d.client_definition) : null,
      d.waiting.length ? h("p", { class: "note" }, `Waiting in the intake folder: ${d.waiting.join(", ")}.`) : null,
      d.held.length ? h("p", { class: "note" }, `Held, with reasons in the quarantine folder: ${d.held.join(", ")}.`) : null),
    h("section", { class: "card" }, h("h2", {}, "Datasets and findings"),
      d.datasets.length ? table(["Data through", "Months", "Jobs", "Finding", "Fingerprint"], d.datasets.map(s => {
        const c = d.checks.find(x => x.cutoff === s.cutoff);
        return [s.through, s.months, s.jobs, c ? h("span", {}, h("span", { class: `pill ${CHECK_TONE[c.kind]}` }, CHECK_LABEL[c.kind] || c.kind), ` ${c.title}`) : "—", s.digest.slice(0, 12)];
      }), { left: true, numeric: [1, 2] }) : h("p", { class: "muted" }, "No accepted deliveries yet. Load the exports waiting in the intake folder."),
      h("p", { class: "note" }, "The P&L and the job list must agree on revenue, staff time and subcontractors for every month before anything is used.")),
    h("section", { class: "card" }, h("h2", {}, "What the client is aiming for"),
      d.targets.length ? table(["Measure", "Target", "Stated by", "Recorded"], d.targets.map(t => [
        (d.measures.find(m => m.key === t.measure) || {}).label || t.measure, `${t.comparison === "at_least" ? "At least" : "At most"} ${measured(t.value, t.unit)}`,
        t.source, when(t.at)]), { left: true }) : h("p", { class: "muted" }, "No target recorded. Target status shows Not established until the client states one."),
      d.can.prepare && d.status === "active" ? h("details", {}, h("summary", {}, "Record a target the client stated"),
        h("form", { class: "inline", onsubmit: send("/api/targets", e => ({ engagement: d.id, scope: d.id, measure: e.target.measure.value,
          comparison: e.target.comparison.value, value: Number(e.target.value.value), source: e.target.source.value }), "Target recorded. It applies to reports generated from now on.") },
          h("select", { name: "measure", "aria-label": "Measure" }, d.measures.map(m => h("option", { value: m.key, selected: m.key === "gross_margin_pct" }, m.label))),
          h("select", { name: "comparison", "aria-label": "Comparison" }, h("option", { value: "at_least" }, "at least"), h("option", { value: "at_most" }, "at most")),
          h("input", { name: "value", type: "number", step: "0.01", required: true, "aria-label": "Target value", class: "minutes" }),
          h("input", { name: "source", required: true, maxlength: 300, placeholder: "Who stated it and when", "aria-label": "Who stated it and when" }),
          h("button", { class: "secondary", type: "submit" }, "Record"))) : null),
    d.consultants ? accessCard(d, send) : null,
    d.runs.length ? h("details", { class: "card" }, h("summary", {}, "Run history"), table(["When", "Result", "Backtests", "Time"], d.runs.map(r => [
      when(r.started_at), r.message, r.backtests.map(b => b === "pass" ? "✓" : "✗").join(" ") || "—", r.duration_ms === null ? "—" : seconds(r.duration_ms)]), { left: true })) : null);
}

function accessCard(d, send) {
  const reason = h("input", { "aria-label": "Reason for the change", placeholder: "Reason (kept in the audit trail)", maxlength: 300, class: "reason" });
  const change = (c, action) => send("/api/engagements/access", () => ({ engagement: d.id, user: c.id, action, reason: reason.value }),
    action === "grant" ? `${c.username} can now open this engagement.` : `${c.username}'s access has ended and their sessions were signed out.`);
  return h("section", { class: "card" }, h("h2", {}, "Consultant access"),
    h("p", { class: "muted" }, "Consultants reach only the engagements granted here. Finishing the engagement ends every consultant's access; the firm keeps the approved results."),
    d.can.manage ? h("div", { class: "inline" }, reason) : null,
    table(["Consultant", "Access", "Action"], d.consultants.map(c => [c.username, h("span", { class: `pill ${c.access ? "pass" : "idle"}` }, c.access ? "Granted" : "No access"),
      d.can.manage ? h("button", { type: "button", class: "secondary", onclick: change(c, c.access ? "revoke" : "grant") }, c.access ? "Revoke access" : "Grant access") : "—"]), { left: true }),
    d.access_history.length ? h("details", {}, h("summary", {}, `Access history (${d.access_history.length})`),
      table(["When", "Consultant", "Change", "By", "Reason"], d.access_history.map(a => [when(a.at), a.consultant, a.action === "grant" ? "Granted" : "Revoked", a.by || "setup", a.reason || "—"]), { left: true })) : null,
    d.can.manage ? h("button", { type: "button", class: "secondary", onclick: e => {
      if (reason.value.trim().length < 3) return toast("Give a reason first.");
      send("/api/engagements/finish", { engagement: d.id, reason: reason.value }, "Engagement finished. Consultant access has ended.")(e); } }, "Finish engagement") : null);
}

// ---- scope and goals: the kickoff page, the package tracker and the goal view ------------------------------
const REQUEST_TONE = { "Included in the package": "pass", "Correction of our own work": "running", "Not sorted yet": "waiting", "Extra: not agreed yet": "fail" };
const ANSWER_LABEL = { agreed_separately: "Agreed separately, in writing", swapped: "Swapped for a deliverable", declined: "Not going ahead", absorbed: "Done at no charge" };

const hoursNumber = n => n === null ? "Not recorded" : Number(n.toFixed(2));
const hoursText = n => `${hoursNumber(n)} hour${n === 1 ? "" : "s"}`;
const coveredText = m => !m ? "" : m.covered_by.length ? `Covered by: ${m.covered_by.join(", ")}.` : m.text ? "No package covers this." : "Not on the package list. If clients keep asking for it, the packages may be missing something.";

// Two or three packages next to each other. Marks are words as well as signs, so they read without color.
function packageTable(p, chosen, pick) {
  return h("div", {}, h("div", { class: "package-table" }, table(["What you get", ...p.packages.map(x => x.name)], [
    ["Best for", ...p.packages.map(x => h("span", {}, x.for, x.id === chosen ? h("span", { class: "pill pass" }, "Client's choice") : null))],
    ...p.lines.map(l => [h("span", {}, l.text, h("small", { class: "muted" }, ` ${l.basis.join(", ")}`)),
      ...p.packages.map(x => l.in.includes(x.id) ? h("span", { class: "included" }, "✓ Included") : h("span", { class: "left-out" }, l.never ? "✕ Not offered" : "✕ Left out"))]),
    ...(pick ? [["", ...p.packages.map(x => h("button", { type: "button", class: "secondary", onclick: () => pick(x) }, x.id === chosen ? "Fill in again" : "Client chose this"))]] : [])], { left: true })),
    h("details", {}, h("summary", {}, "What these packages are based on"), h("ul", {}, p.evidence.map(e => h("li", {}, h("b", {}, `${e.label}${e.interviews ? `, ${e.interviews} interview${e.interviews === 1 ? "" : "s"}` : ""}: `), e.says))),
      h("p", { class: "note" }, `Packages version ${p.version}. ${p.note}`)));
}

async function packagesView(panel) {
  const d = await api("/api/packages"), rows = d.engagements.filter(e => e.scope), sum = k => rows.reduce((n, e) => n + (e.scope.counts[k] || 0), 0);
  const stat = (label, value, small) => h("div", {}, h("span", {}, label), h("strong", {}, value), h("small", {}, small));
  put(panel, h("section", { class: "card" }, h("div", { class: "eyebrow" }, "Fictional"), h("h2", {}, "Packages side by side"), packageTable(d.packages)),
    h("section", { class: "card tracker" }, h("h2", {}, "What extra requests cost the firm"),
      rows.length ? [h("div", { class: "stats" }, stat("Extra requests", sum("extra"), `in ${rows.length} engagement${rows.length === 1 ? "" : "s"}`), stat("Hours spent on them", Number(sum("hours").toFixed(2)), `not recorded for ${sum("hours_unknown")} request${sum("hours_unknown") === 1 ? "" : "s"}`),
          stat("Not covered by an agreement", Number(sum("hours_without_agreement").toFixed(2)), "hours at no charge, not going ahead or not agreed yet"), stat("In another package", sum("in_larger_package"), `${sum("in_no_package")} in no package`)),
        table(["Engagement", "Package", "Extra requests", "Hours", "Hours not covered by an agreement", "Requests without hours"], rows.map(e => { const c = e.scope.counts;
          return [`${e.id} · ${e.client_name}`, e.scope.package, c.extra, hoursNumber(c.hours), hoursNumber(c.hours_without_agreement), c.hours_unknown]; }), { left: true })]
        : h("p", { class: "muted" }, "No signed kickoff page yet."),
      h("p", { class: "note" }, "Hours belong to a request, never to a person. Not recorded does not mean zero. ThroughLine holds no hourly rate, so it shows hours, not money.")));
}

async function scopeView(panel, found) {
  const d = found || await api("/api/engagements/scope" + q({ engagement: state.engagement }));
  const send = (path, body, done) => async e => {
    if (e && e.preventDefault) e.preventDefault();
    try { const r = await api("/api/engagements/scope/" + path, { method: "POST", body: { engagement: d.engagement, ...body(e && e.target) } }); toast(done); await scopeView(panel, r); }
    catch (err) { toast(err.message); }
  };
  const latest = d.pages[d.pages.length - 1], chosen = latest && latest.body.choice ? latest.body.choice.package : null;
  const editor = d.can.edit ? h("details", { class: "card no-print", open: !latest }, h("summary", {}, latest ? "Change the kickoff page (adds a version, needs both sign-offs again)" : "Write the kickoff page")) : null;
  if (editor) editor.append(kickoffForm(d, latest, send));
  const pick = editor ? p => { editor.querySelector("form").replaceWith(kickoffForm(d, latest, send, p)); editor.open = true; editor.scrollIntoView(); toast(`${p.name} filled in. Check it, then save.`); } : null;
  put(panel,
    d.tracker ? scopeTracker(d, send) : h("section", { class: "card" }, h("h2", {}, "Package tracker"),
      h("p", { class: "muted" }, latest ? "Tracking starts when both sides have signed the kickoff page." : "Start with the kickoff page. Tracking begins when both sides have signed it.")),
    d.goals.length ? goalView(d) : null,
    latest ? kickoffPage(d, latest, send) : null,
    h("details", { class: "card no-print", open: !chosen }, h("summary", {}, "Compare packages"), packageTable(d.packages, chosen, pick)),
    editor,
    d.pages.length > 1 ? h("details", { class: "card no-print" }, h("summary", {}, `Earlier versions (${d.pages.length - 1})`),
      table(["Version", "Package", "Written", "Signed by both"], d.pages.slice(0, -1).reverse().map(p => [p.version, p.body.package, `${p.actor}, ${when(p.at)}`, p.agreed ? "Yes" : "No"]), { left: true })) : null,
    h("p", { class: "note no-print" }, d.limits));
}

function scopeTracker(d, send) {
  const t = d.tracker, c = t.counts, stat = (label, value, small) => h("div", {}, h("span", {}, label), h("strong", {}, value), h("small", {}, small));
  const deliver = (x, event) => { const label = { delivered: "Record delivered", accepted: "Record client accepted", returned: "Record returned" }[event];
    return h("form", { class: "inline", onsubmit: send("deliver", f => ({ deliverable: x.id, event, note: f.note.value }), "Recorded.") },
      h("input", { name: "note", required: true, maxlength: 500, placeholder: event === "delivered" ? "What, to whom and when" : "Who answered and when", "aria-label": `${label}: note for ${x.id}` }),
      h("button", { type: "submit", class: "secondary" }, label)); };
  const next = x => x.left ? ["delivered"] : x.event === "delivered" ? ["accepted", "returned"] : ["returned"];
  const open = t.deliverables.filter(x => x.left);
  return h("section", { class: "card no-print tracker" }, h("div", { class: "eyebrow" }, `${t.package} · agreed kickoff page, version ${t.version}`), h("h2", {}, "Package tracker"),
    d.waiting ? h("div", { class: "callout review" }, d.waiting) : null,
    h("div", { class: "stats" }, stat("Bought", c.bought, c.bought === 1 ? "deliverable" : "deliverables"), stat("Delivered", c.delivered, `${c.accepted} accepted by the client`), stat("Left", c.left, "still to deliver"),
      stat("Extra requests", c.extra, `of ${c.requests} request${c.requests === 1 ? "" : "s"}${c.unsorted ? `, ${c.unsorted} not sorted` : ""}`),
      stat("Not agreed yet", c.not_agreed, "wait for a written answer")),
    table(["Deliverable", "Status", "Latest note"], t.deliverables.map(x => [`${x.id} · ${x.text}`, h("span", { class: `pill ${x.event === "accepted" ? "pass" : x.event === "delivered" ? "running" : x.event ? "fail" : "idle"}` }, x.status),
      x.history.length ? `${x.history[x.history.length - 1].note} Recorded by ${x.history[x.history.length - 1].actor}.` : "—"]), { left: true }),
    d.can.edit ? h("details", {}, h("summary", {}, "Record a delivery or the client's answer"), t.deliverables.map(x => h("div", { class: "rec" }, h("b", {}, `${x.id} · ${x.text}`), next(x).map(e => deliver(x, e))))) : null,
    h("h3", {}, `Client requests (${c.requests})`),
    c.extra ? h("p", {}, c.hours === null ? h("b", {}, "No hours recorded on extra requests yet.") : [h("b", {}, `${hoursText(c.hours)} spent on extra requests. `), c.hours_without_agreement === null ? "" : `${hoursText(c.hours_without_agreement)} not covered by an agreement.`, c.hours_unknown ? ` Hours are not recorded for ${c.hours_unknown}.` : ""],
      c.in_larger_package ? ` Another package covers ${c.in_larger_package} of ${c.extra} requests.` : "", h("span", { class: "muted" }, " Hours belong to the request, not to a person.")) : null,
    t.requests.length ? t.requests.map(r => requestCard(d, r, open, send)) : h("p", { class: "muted" }, "No requests recorded."),
    d.can.edit ? h("details", {}, h("summary", {}, "Record a request from the client"), h("form", { class: "record-form", onsubmit: send("request", f => ({ text: f.text.value, asked_by: f.who.value, asked_on: f.day.value }), "Request recorded. Now sort it.") },
      h("label", {}, "What did they ask for? ", h("textarea", { name: "text", rows: 2, required: true, maxlength: 500 })),
      h("label", {}, "Who asked? ", h("input", { name: "who", required: true, maxlength: 120 })), h("label", {}, "When? ", h("input", { name: "day", type: "date", required: true })),
      h("button", { type: "submit", class: "secondary" }, "Record request"))) : null);
}

function requestCard(d, r, open, send) {
  const last = r.sorts[r.sorts.length - 1], a = r.answer, lines = d.packages.lines;
  const linePicker = () => h("select", { name: "line", required: true, "aria-label": `Package line for ${r.id}` }, h("option", { value: "" }, "Which package line is it about?"),
    lines.map(l => h("option", { value: l.id, selected: Boolean(r.match) && r.match.line === l.id }, l.text)), h("option", { value: "not_listed", selected: Boolean(r.match) && r.match.line === "not_listed" }, "Not on the list"));
  return h("div", { class: "rec" }, h("div", { class: "run-heading" }, h("b", {}, `${r.id} · ${r.text}`), h("span", { class: `pill ${REQUEST_TONE[r.status] || "idle"}` }, r.status)),
    h("p", { class: "muted" }, `Asked by ${r.asked_by} on ${r.asked_on}.`),
    last ? h("p", {}, h("b", {}, "Why: "), last.reason) : null,
    a ? h("p", {}, h("b", {}, "Answer: "), a.note, a.deliverable ? ` It replaces ${a.deliverable}.` : "") : null,
    r.kind === "extra" && r.match ? h("p", {}, h("b", {}, r.match.text ? `${r.match.text}. ` : ""), coveredText(r.match)) : null,
    r.kind === "extra" ? h("p", {}, h("b", {}, "Hours so far: "), r.hours === null ? "not recorded" : Number(r.hours.toFixed(2)), r.hours_history.length && r.hours_history[r.hours_history.length - 1].note ? `. ${r.hours_history[r.hours_history.length - 1].note}` : "") : null,
    r.page_outdated ? h("div", { class: "callout review" }, "The kickoff page does not show this change yet. Add a version and have both sides sign it.") : null,
    d.can.edit && !a ? h("form", { class: "inline", onsubmit: send("sort", f => ({ request: r.id, kind: f.kind.value, reason: f.reason.value, line: f.line.value }), "Sorted.") },
      h("select", { name: "kind", "aria-label": `Sort ${r.id}` }, [["included", "Included"], ["correction", "Correction of our work"], ["extra", "Extra"]].map(([k, l]) => h("option", { value: k, selected: k === r.kind }, l))),
      linePicker(),
      h("input", { name: "reason", required: true, maxlength: 500, placeholder: "What on the page decides it?", "aria-label": `Reason for ${r.id}` }),
      h("button", { type: "submit", class: "secondary" }, r.kind ? "Sort again" : "Sort")) : null,
    d.can.edit && r.kind && !r.match && a ? h("form", { class: "inline", onsubmit: send("match", f => ({ request: r.id, line: f.line.value }), "Package line recorded.") }, linePicker(), h("button", { type: "submit", class: "secondary" }, "Record line")) : null,
    d.can.edit && r.kind === "extra" ? h("form", { class: "inline", onsubmit: send("hours", f => ({ request: r.id, hours: Number(f.hours.value), note: f.note.value || null }), "Hours recorded.") },
      h("label", {}, "Total hours so far ", h("input", { name: "hours", type: "number", min: 0, max: 200, step: 0.25, required: true, class: "minutes" })),
      h("input", { name: "note", maxlength: 300, placeholder: "What the time went to (no names)", "aria-label": `Hours note for ${r.id}` }), h("button", { type: "submit", class: "secondary" }, "Record hours")) : null,
    d.can.edit && !a && r.kind === "extra" ? h("form", { class: "record-form", onsubmit: send("answer", f => ({ request: r.id, answer: f.answer.value, note: f.note.value,
      deliverable: f.answer.value === "swapped" ? f.swap.value : null }), "Answer recorded.") },
      h("label", {}, "What was agreed? ", h("select", { name: "answer" }, Object.entries(ANSWER_LABEL).filter(([k]) => k !== "swapped" || open.length).map(([k, l]) => h("option", { value: k }, l)))),
      open.length ? h("label", {}, "Only for a swap: which deliverable does it replace? ", h("select", { name: "swap" }, open.map(x => h("option", { value: x.id }, `${x.id} · ${x.text}`)))) : null,
      h("label", {}, "Who agreed, when, and where is the written answer? ", h("input", { name: "note", required: true, maxlength: 500 })),
      h("button", { type: "submit", class: "secondary" }, "Record the answer")) : null);
}

function goalView(d) {
  const at = (x, unit) => x ? measured(x.value, unit) : "Unknown";
  return h("section", { class: "card no-print" }, h("h2", {}, "Where the client is, and where they want to be"),
    d.goals.map(g => { const r = g.records; return h("div", { class: "rec" }, h("h3", {}, g.area),
      h("div", { class: "stats goal" }, h("div", {}, h("span", {}, "Where they are, in their words"), h("p", {}, g.now)), h("div", {}, h("span", {}, "Where they want to be"), h("p", {}, g.goal))),
      r ? h("div", { class: "stats" },
        h("div", {}, h("span", {}, `${r.label}, first month`), h("strong", {}, at(r.start, r.unit)), h("small", {}, r.start ? r.start.period : "no records")),
        h("div", {}, h("span", {}, "Latest"), h("strong", {}, at(r.now, r.unit)), h("small", {}, r.now ? r.now.period : "no records")),
        h("div", {}, h("span", {}, "Client's target"), h("strong", {}, r.target ? measured(r.target.value, r.unit) : "None stated"), h("small", {}, r.target ? `${r.target.comparison === "at_least" ? "at least" : "at most"} · ${r.target.source}` : "ask the client")),
        h("div", {}, h("span", {}, "Gap"), h("strong", {}, r.gap === null ? "—" : r.gap === 0 ? "None" : r.unit === "%" ? `${r.gap} points` : measured(r.gap, r.unit)), h("small", {}, h("span", { class: `pill ${TARGET_TONE[r.status]}` }, r.status))))
        : h("p", { class: "note" }, "Not measured. No figure from the records was chosen for this goal.")); }),
    h("p", { class: "note" }, "The words come from the client. The figures come from verified records. A smaller gap does not show what caused the change."));
}

function kickoffPage(d, p, send) {
  const b = p.body, signed = party => p.signoffs[party];
  const row = (label, value) => value ? h("p", {}, h("b", {}, `${label}: `), value) : null, list = xs => h("ul", {}, xs.map(x => h("li", {}, x)));
  const form = (party, label) => h("form", { class: "record-form no-print", onsubmit: send("sign", f => ({ version: p.version, party, name: f.who.value, words: f.words ? f.words.value : null, excluded: f.excluded ? f.excluded.value : null }), "Sign-off recorded.") },
    h("label", {}, party === "firm" ? "Partner signing for the firm " : "Who signed at the client? ", h("input", { name: "who", required: true, maxlength: 120 })),
    party === "client" ? h("label", {}, "In the client's own words, what will they receive? ", h("textarea", { name: "words", rows: 2, required: true, minlength: 15, maxlength: 600 })) : null,
    party === "client" ? h("label", {}, "In the client's own words, what is not included? ", h("textarea", { name: "excluded", rows: 2, required: true, minlength: 10, maxlength: 600 })) : null,
    h("button", { type: "submit", class: "secondary" }, label));
  const day = iso => iso ? new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { month: "long", day: "numeric", year: "numeric" }) : "Not set";
  const fact = (label, value) => h("div", {}, h("dt", {}, label), h("dd", {}, value));
  return h("article", { class: `card briefing kickoff${b.goals.length > 2 ? " long" : ""}`, "aria-labelledby": "kickoff-title" },
    h("div", { class: "print-only" }, h("span", { class: "logo" }, h("i", {}), "ThroughLine")),
    h("div", { class: "run-heading" }, h("div", {}, h("div", { class: "eyebrow" }, `Fictional · ${d.client_name} · version ${p.version}`), h("h2", { id: "kickoff-title" }, `Kickoff page: ${b.package}`)),
      h("span", { class: `pill ${p.agreed ? "pass" : "waiting"}` }, p.agreed ? "Signed by both" : "Waiting for sign-off")),
    h("dl", { class: "kickoff-facts" }, fact("Package", b.package), fact("Work starts", day(b.starts)), fact("Briefing due", day(b.due))),
    h("div", { class: "decision" }, h("b", {}, "Decision: "), b.decision, ` Decision owner: ${b.decision_owner}.`),
    h("h3", {}, "Goals"), list(b.goals.map(g => `${g.area}: from “${g.now}” to “${g.goal}”`)), row("Limits the client set", b.constraints),
    h("div", { class: "kickoff-lists" }, h("div", {}, h("h3", {}, "You will receive"), list(b.deliverables.map(x => `${x.id} · ${x.text}`))), h("div", {}, h("h3", {}, "Not included"), list(b.exclusions))),
    b.choice && (b.choice.brought_in.length || b.choice.added.length || b.choice.taken_out.length) ? h("p", {}, h("b", {}, "Changed from the standard package: "),
      [b.choice.brought_in.concat(b.choice.added).length ? `added ${b.choice.brought_in.concat(b.choice.added).join(", ")}` : null, b.choice.taken_out.length ? `left out ${b.choice.taken_out.join(", ")}` : null].filter(Boolean).join("; "), ".") : null,
    row("Complete when", b.acceptance), row("Follow-up", b.follow_up),
    h("h3", {}, "If you ask for something new"), h("ol", {}, h("li", {}, "We write it down and say if it is included, our own mistake to fix, or extra."),
      h("li", {}, "For an extra, we show whether another package covers it."), h("li", {}, "You answer in writing: add it, swap it or leave it. Extra work waits for your answer.")),
    h("div", { class: "kickoff-lists" }, ["firm", "client"].map(party => { const s = signed(party), label = party === "firm" ? "For the consulting firm" : "For the client";
      return h("div", {}, h("h3", {}, label), s ? [h("p", {}, `${s.name}, ${when(s.at)}`), s.words ? h("p", {}, party === "client" ? h("b", {}, "Will receive: ") : null, `“${s.words}”`) : null,
          party === "client" ? h("p", {}, h("b", {}, "Not included: "), p.excluded_words ? `“${p.excluded_words}”` : "not asked separately on this version") : null, h("p", { class: "note" }, `Recorded by ${s.actor}.`)]
        : [h("p", { class: "muted" }, "Not signed yet."), (party === "firm" ? d.can.sign_firm : d.can.edit) ? form(party, party === "firm" ? "Sign for the firm" : "Record the client's sign-off") : null]); })),
    h("button", { type: "button", class: "secondary no-print", onclick: () => window.print() }, "Print one page"));
}

function kickoffForm(d, latest, send, picked) {
  // Starting from a package, every line is either included or not included. The two boxes hold only what is added for this client.
  const old = latest && latest.body.choice, offered = d.packages.lines.filter(l => !l.never), never = d.packages.lines.filter(l => l.never);
  const pack = picked || (old ? d.packages.packages.find(p => p.id === old.package) : null);
  const inside = picked ? picked.includes : old ? old.lines : [], standard = new Set(d.packages.lines.map(l => l.text));
  const b = latest ? latest.body : { goals: [], deliverables: [], exclusions: [] }, lines = v => v.split("\n").map(x => x.trim()).filter(Boolean);
  const text = (name, label, value, required = true) => h("label", {}, `${label} `, h("input", { name, required, maxlength: 300, value: value || "" }));
  const goalRow = (g = {}) => h("fieldset", { class: "goal-row" }, h("input", { name: "area", placeholder: "Goal area", "aria-label": "Goal area", maxlength: 80, value: g.area || "" }),
    h("input", { name: "now", placeholder: "Where they are now", "aria-label": "Where they are now", maxlength: 300, value: g.now || "" }),
    h("input", { name: "goal", placeholder: "Where they want to be", "aria-label": "Where they want to be", maxlength: 300, value: g.goal || "" }),
    h("select", { name: "measure", "aria-label": "Figure from the records" }, h("option", { value: "" }, "No figure"), d.measures.map(m => h("option", { value: m.key, selected: m.key === g.measure }, m.label))));
  const rows = h("div", { class: "goal-rows" }, [...b.goals, {}].slice(0, 4).map(goalRow));
  const extra = list => (pack && old ? list.filter(x => !standard.has(x)) : pack ? [] : list).join("\n");
  return h("form", { class: "record-form", onsubmit: send("page", f => ({ fields: { decision: f.decision.value, decision_owner: f.owner.value,
      ...(pack ? { choice: { package: pack.id, lines: offered.filter(l => f.elements[`line-${l.id}`].checked).map(l => l.id) } } : { package: f.package.value }), constraints: f.constraints.value || null,
      starts: f.starts.value || null, due: f.due.value || null, acceptance: f.acceptance.value, follow_up: f.follow.value, deliverables: lines(f.deliverables.value), exclusions: lines(f.exclusions.value),
      goals: [...rows.children].map(x => Object.fromEntries(["area", "now", "goal", "measure"].map(k => [k, x.querySelector(`[name=${k}]`).value || null]))).filter(g => g.area || g.now || g.goal) } }), "Saved. It now needs both sign-offs.") },
    pack ? h("fieldset", { class: "package-lines" }, h("legend", {}, h("b", {}, `Package the client chose: ${pack.name}`)),
      offered.map(l => h("label", { class: "check" }, h("input", { type: "checkbox", name: `line-${l.id}`, checked: inside.includes(l.id) }), ` ${l.text}`)),
      h("p", { class: "note" }, `A line without a check goes under Not included. Always left out: ${never.map(l => l.text).join(", ")}.`)) : text("package", "Package (or choose one above)", b.package), text("decision", "What decision will this help with?", b.decision), text("owner", "Who decides at the client?", b.decision_owner),
    h("div", {}, h("b", {}, "Goals (up to four)"), rows), h("button", { type: "button", class: "secondary", onclick: () => { if (rows.children.length < 4) rows.append(goalRow()); } }, "Add a goal"),
    h("label", {}, pack ? "Added for this client, one per line " : "Deliverables, one per line ", h("textarea", { name: "deliverables", rows: pack ? 2 : 4, required: !pack }, extra(b.deliverables.map(x => x.text)))),
    h("label", {}, pack ? "Also not included for this client, one per line " : "Not included, one per line ", h("textarea", { name: "exclusions", rows: pack ? 2 : 3, required: !pack }, extra(b.exclusions))),
    text("constraints", "Limits the client set, if any", b.constraints, false), h("label", {}, "Work starts ", h("input", { name: "starts", type: "date", value: b.starts || "" })), h("label", {}, "Briefing due ", h("input", { name: "due", type: "date", value: b.due || "" })),
    text("acceptance", "It is complete when", b.acceptance), text("follow", "Follow-up", b.follow_up),
    h("button", { type: "submit", class: "primary" }, latest ? "Save as a new version" : "Save the kickoff page"));
}

async function outcomeView(panel) {
  const d = await api("/api/engagements/outcomes" + q({ engagement: state.engagement }));
  if (!d.checks.length) return put(panel, h("section", { class: "card" }, h("h2", {}, "Outcome check"), h("p", { class: "muted" }, d.empty)));
  put(panel, d.checks.map(c => h("section", { class: "card outcome" },
    h("div", { class: "eyebrow" }, `${c.recommendation} version ${c.version} · ${c.label}`),
    h("h2", {}, "Did we get the result we expected?"),
    h("p", {}, h("b", {}, "Recommendation: "), c.action), h("p", { class: "muted" }, `Decision owner: ${c.decision_owner}. Client response: ${c.response}.`),
    c.suggestions ? h("div", { class: "callout review" }, h("b", {}, "The client's suggestions. "), c.suggestions, " What was tried may differ from the recommendation.") : null,
    h("div", { class: "stats" },
      h("div", {}, h("span", {}, "Before"), h("strong", {}, measured(c.baseline.value, c.unit)), h("small", {}, c.baseline.period)),
      h("div", {}, h("span", {}, "Expected (hypothesis)"), h("strong", {}, measured(c.expected.value, c.unit)), h("small", {}, `${c.expected.text} by ${c.expected.period}`)),
      h("div", {}, h("span", {}, "Actual"), h("strong", {}, measured(c.actual.value, c.unit)), h("small", {}, c.actual.value === null ? c.actual.text : c.actual.period)),
      h("div", {}, h("span", {}, "Expected result"), h("strong", {}, h("span", { class: `pill big ${TARGET_TONE[c.result]}` }, c.result)), h("small", {}, "against what we expected")),
      h("div", {}, h("span", {}, "Client's target"), h("strong", {}, h("span", { class: `pill big ${TARGET_TONE[c.target.status]}` }, c.target.status)),
        h("small", {}, c.target.target ? `${c.target.target.comparison === "at_least" ? "at least" : "at most"} ${measured(c.target.target.value, c.target.target.unit)}` : "none stated"))),
    c.basis_outdated ? h("div", { class: "callout review" }, "The report behind this recommendation has since been corrected.") : null,
    h("div", { class: "callout" }, c.caveat),
    h("p", { class: "note" }, `Before: ${c.baseline.report} version ${c.baseline.version}, cutoff ${c.baseline.cutoff}. Actual: verified records at cutoff ${c.actual.cutoff || "not available"}.`))));
}

async function proveEngagement(engagement, finding, holder) {
  put(holder, h("p", { class: "loading" }, "Rebuilding from the verified records…"));
  try {
    const p = await api("/api/engagements/verify" + q({ engagement, cutoff: finding.evidence.cutoff, key: finding.evidence.key }));
    put(holder, h("div", { class: "callout no_action" }, h("b", {}, "Rebuilt and matched. "), p.calculation,
      table(["Month", "Revenue", "Staff time", "Subcontractors", "Gross profit", "Gross margin", "Client's own"], p.months.map(m =>
        [m.label, usd(m.revenue), usd(m.direct_labor), usd(m.subcontract), usd(m.gross_profit), measured(m.gross_margin_pct, "%"), measured(m.client_gross_margin_pct, "%")])),
      h("p", { class: "note" }, `Fingerprint ${p.digest.slice(0, 12)} · ${p.engine}`)));
  } catch (err) { put(holder, h("p", { class: "error", role: "alert" }, err.message)); }
}

// ---- the one-page briefing -----------------------------------------------------------------------------
async function showBriefing(side, d, back) {
  put(side, h("p", { class: "loading" }, "Preparing the briefing…"));
  const E = d.engagement ? { engagement: d.engagement } : {};
  let b;
  try { b = await api("/api/reports/briefing" + q({ id: d.id, version: String(d.version), ...E })); }
  catch (err) { return put(side, h("p", { class: "error", role: "alert" }, err.message)); }
  put(side, h("div", { class: "buttons-row no-print" }, h("button", { type: "button", class: "secondary", onclick: back }, "← Back to the report"),
      h("button", { type: "button", class: "primary", onclick: () => window.print() }, "Print one page")),
    h("article", { class: "card briefing", "aria-labelledby": "briefing-title" },
      h("div", { class: "run-heading" }, h("div", {}, h("div", { class: "eyebrow" }, `Fictional · ${b.for} · as of ${b.as_of}`),
        h("h2", { id: "briefing-title" }, b.title)), h("span", { class: `pill ${b.superseded_by ? "fail" : b.status === "Approved" ? "pass" : "waiting"}` }, b.status)),
      h("div", { class: "decision" }, h("b", {}, "Decision needed: "), b.decision),
      h("p", { class: "headline" }, b.headline),
      h("ul", { class: "brief-findings" }, b.findings.map(f => h("li", {}, h("b", {}, f.title), f.scope && !d.engagement ? ` (${f.scope})` : "",
        ". ", f.now && f.before ? `Now ${f.now}, compared with ${f.before}. ${f.change || ""}` : f.now ? `Now ${f.now}; there is no reliable comparison.` : "There is no reliable comparison.",
        f.proposed_setting ? h("span", { class: "muted" }, f.approved_since ? " Its setting was proposed when this was recorded and has since been approved." : " Uses a proposed setting awaiting approval.") : null))),
      b.definition_note ? h("div", { class: "callout review" }, h("b", {}, "Definitions differ. "), b.definition_note) : null,
      h("div", { class: `brief-charts n${b.charts.length}` }, b.charts.map(specChart)),
      b.signals.length ? h("p", { class: "note" }, b.signals.map(s => `${s.label}${d.engagement ? "" : ` at ${s.scope}`}: ${s.text}`).join(" ")) : null,
      b.recommendations.length ? h("section", {}, h("h3", {}, "Recommendations, independently reviewed"), b.recommendations.map(r => h("div", { class: "rec" },
        h("p", {}, h("b", {}, `${r.id} · ${r.kind}: `), r.action),
        h("p", { class: "muted" }, `Client decision owner: ${r.decision_owner}.${r.response ? ` Client response: ${r.response}.` : " Awaiting the client's response."}`),
        r.expected_benefit ? h("p", {}, h("b", {}, `${r.benefit_label}: `), r.expected_benefit, r.check ? ` ${r.check}` : "") : null,
        r.limitations ? h("p", {}, h("b", {}, "Limits: "), r.limitations) : null)))
        : h("p", { class: "muted" }, "No independently reviewed recommendation yet."),
      b.unknown.length ? h("section", {}, h("h3", {}, "What is not known"), h("ul", { class: "note" }, b.unknown.map(x => h("li", {}, x)))) : null,
      b.more_findings ? h("p", { class: "note" }, `${b.more_findings} more finding${b.more_findings === 1 ? " is" : "s are"} in the full report.`) : null,
      h("p", { class: "note" }, `What this cannot show: ${b.limits.join(" ")}`),
      h("p", { class: "note" }, `Report ${b.report.id} version ${b.report.version} · fingerprint ${b.report.digest.slice(0, 12)} · method ${b.method}`)));
  side.scrollIntoView({ block: "start" });
}

// ---- recommendation records, corrections and assessments, shown inside a report ----------------------------
function assessmentsCard(d) {
  const rows = d.assessments.filter(a => a.direction.status !== "Not assessed" || a.target.status !== "Not established" || a.measure === "gross_margin_pct");
  return h("details", { open: Boolean(d.engagement) }, h("summary", {}, "Change since last month, and target status"),
    rows.length ? table(["Scope", "Measure", "Direction", "Target", "Why"], rows.map(a => [a.scope, a.label,
      h("span", { class: `pill ${DIRECTION_TONE[a.direction.status]}` }, a.direction.status), h("span", { class: `pill ${TARGET_TONE[a.target.status]}` }, a.target.status),
      h("span", { class: "note" }, `${a.direction.text} ${a.target.text}`)]), { left: true }) : h("p", { class: "muted" }, "No measure has an approved margin or a stated target."),
    h("p", { class: "note" }, "Two separate answers. Direction uses only founder-approved margins against the previous month; target status uses only targets the client stated. Neither explains why a measure moved."));
}

function recordsSection(d, repaint) {
  const E = d.engagement ? { engagement: d.engagement } : {};
  const base = { id: d.id, version: d.version, ...E };
  const act = (path, body, done) => async e => {
    if (e && e.preventDefault) e.preventDefault();
    try { repaint(await api(path, { method: "POST", body: { ...base, ...(typeof body === "function" ? body(e) : body) } })); toast(done); }
    catch (err) { toast(err.message); }
  };
  const measures = d.body.performance.filter(r => r.unit === "%" || r.unit === "USD").map(r => [r.measure, d.engagement ? r.label : `${r.label} · ${r.scope}`]);
  const unique = [...new Map(measures).entries()];
  const fields = f => {
    const out = { action: f.action.value, decision_owner: f.owner.value, limitations: f.limits.value };
    if (f.kind && f.kind.value === "information_request") return out;
    out.expected_benefit = f.benefit.value;
    if (f.expected.value !== "" && f.by.value) Object.assign(out, { measure: f.measure.value, comparison: f.comparison.value, expected_value: Number(f.expected.value), by_period: f.by.value });
    return out;
  };
  const editor = (r, label, onsubmit) => {
    const c = r ? r.current : {};
    return h("form", { class: "record-form", onsubmit },
      r ? null : h("label", {}, "About ", h("select", { name: "finding" }, h("option", { value: "" }, "The whole report"),
        d.body.findings.filter(f => f.classification !== "no_action_indicated").map(f => h("option", { value: f.id }, `${f.title}${d.engagement ? "" : ` · ${f.scope}`}`)))),
      r ? null : h("label", {}, "Type ", h("select", { name: "kind" }, h("option", { value: "recommendation" }, "Recommendation"), h("option", { value: "information_request" }, "Information request (evidence is insufficient)"))),
      h("label", {}, "What should the client do or provide? ", h("textarea", { name: "action", rows: 2, maxlength: 1000, required: true }, c.action || "")),
      h("label", {}, "Who at the client decides? ", h("input", { name: "owner", maxlength: 120, required: true, value: c.decision_owner || "" })),
      h("label", {}, "Expected benefit (a hypothesis) ", h("textarea", { name: "benefit", rows: 2, maxlength: 1000 }, c.expected_benefit || "")),
      h("fieldset", {}, h("legend", {}, "How we will check it"),
        h("select", { name: "measure", "aria-label": "Measure" }, unique.map(([k, l]) => h("option", { value: k, selected: k === (c.measure || "gross_margin_pct") }, l))),
        h("select", { name: "comparison", "aria-label": "Comparison" }, h("option", { value: "at_least" }, "at least"), h("option", { value: "at_most" }, "at most")),
        h("input", { name: "expected", type: "number", step: "0.01", "aria-label": "Expected value", class: "minutes", value: c.expected_value ?? "" }),
        h("input", { name: "by", type: "month", "aria-label": "Month to check", value: c.by_period || "" })),
      h("label", {}, "What could make this wrong? ", h("textarea", { name: "limits", rows: 2, maxlength: 1000, required: true }, c.limitations || "")),
      h("button", { type: "submit", class: "secondary" }, label));
  };
  const card = r => {
    const c = r.current;
    const me = d.can.username, canReview = d.can.review && c.author !== me && !(c.review && c.review.outcome === "reviewed");
    const canDecide = d.can.correct && c.review && c.review.outcome === "reviewed" && ["approved", "archived"].includes(d.state) && !d.superseded_by;
    const note = h("input", { "aria-label": `Note for ${r.id}`, placeholder: canDecide ? "Who answered and how" : "Note", maxlength: 500 });
    const suggestions = h("input", { "aria-label": `Client's suggestions for ${r.id}`, placeholder: "Client's suggestions", maxlength: 1000 });
    return h("div", { class: "rec" },
      h("div", { class: "run-heading" }, h("b", {}, `${r.id} · version ${c.version} · ${r.kind_label}`), h("span", { class: `pill ${(c.decision || "").startsWith("accepted") ? "pass" : c.review && c.review.outcome === "reviewed" ? "running" : "waiting"}` }, r.status)),
      h("p", {}, c.action), h("p", { class: "muted" }, `Decision owner at the client: ${c.decision_owner}`),
      c.expected_benefit ? h("p", {}, h("b", {}, `${r.benefit_label}: `), c.expected_benefit) : null,
      c.measure ? h("p", { class: "note" }, `Checked by ${(unique.find(([k]) => k === c.measure) || ["", c.measure])[1]}: ${c.comparison === "at_least" ? "at least" : "at most"} ${c.expected_value} in ${c.by_period}.`) : null,
      h("p", { class: "note" }, `Limits: ${c.limitations} Written by ${c.author}, ${when(c.at)}.${c.review ? ` ${c.review.outcome === "reviewed" ? "Reviewed" : "Changes requested"} by ${c.review.reviewer}${c.review.note ? `: ${c.review.note}` : "."}` : ""}`),
      c.suggestions ? h("p", {}, h("b", {}, "The client's suggestions: "), c.suggestions) : null,
      canReview || canDecide ? h("div", { class: "inline" }, note, canDecide ? suggestions : null,
        canReview ? ["reviewed", "changes_requested"].map(o => h("button", { type: "button", class: "secondary", onclick: act("/api/recommendations/review",
          () => ({ recommendation: r.id, record_version: c.version, outcome: o, note: note.value }), "Review recorded.") }, o === "reviewed" ? "Mark reviewed" : "Request changes")) : null,
        canDecide ? [["accepted", "accepted"], ["accepted_with_suggestions", "accepted with suggestions"], ["declined", "declined"], ["pending", "pending"]].map(([o, name]) => h("button", { type: "button", class: "secondary", onclick: act("/api/recommendations/decision",
          () => ({ recommendation: r.id, record_version: c.version, decision: o, note: note.value, suggestions: suggestions.value }), "Client response recorded.") }, `Client: ${name}`)) : null) : null,
      d.can.author ? h("details", {}, h("summary", {}, "Revise (adds a version, needs a new review)"),
        editor(r, "Save as a new version", act("/api/recommendations/revise", e => ({ recommendation: r.id, fields: fields(e.target) }), "New version saved."))) : null,
      r.versions.length > 1 ? h("details", {}, h("summary", {}, `Version history (${r.versions.length})`), table(["Version", "Report version", "Action", "Written", "Response"],
        r.versions.map(v => [v.version, v.report_version, v.action, `${v.author}, ${when(v.at)}`, v.decision ? v.decision.replaceAll("_", " ") : "—"]), { left: true })) : null);
  };
  return h("section", {}, h("h3", {}, `Recommendations (${d.records.length})`),
    h("p", { class: "note" }, "Each has a permanent ID and needs a review by someone other than its author before it reaches the briefing. The client decides."),
    d.records.map(card),
    d.can.author && !d.superseded_by && d.state !== "archived" ? h("details", { open: false }, h("summary", {}, "Write a recommendation or information request"),
      editor(null, "Save recommendation", act("/api/recommendations", e => ({ finding: e.target.finding.value || null, kind: e.target.kind.value, fields: fields(e.target) }), "Saved. It now needs an independent review."))) : null);
}

function correctionsSection(d, afterCorrection) {
  const E = d.engagement ? { engagement: d.engagement } : {};
  const CATS = [["presentation", "Presentation (layout, spelling)"], ["narrative", "Narrative (wording)"], ["calculation", "Calculation"],
    ["source", "Source information"], ["scope", "Scope"], ["access", "Access (someone saw it who should not have)"]];
  const record = (c, event, label, question) => h("button", { type: "button", class: "secondary", onclick: async () => {
    const note = window.prompt(question);
    if (!note) return;
    try { await api("/api/corrections/event", { method: "POST", body: { ...E, correction: c.id, event, note } }); toast("Recorded."); afterCorrection(); }
    catch (err) { toast(err.message); }
  } }, label);
  const open = d.corrections.find(c => c.status.startsWith("open"));
  return h("section", {}, d.superseded_by ? h("div", { class: "callout review" }, h("b", {}, `Outdated. Version ${d.superseded_by} replaced this one. `), "Do not use this version for a decision.") : null,
    d.corrections.length ? h("div", {}, h("h3", {}, `Corrections (${d.corrections.length})`), table(["ID", "Category", "Material", "From", "New version", "Status", "Action"], d.corrections.map(c => [
      c.id, c.category_label, c.material ? "Yes" : "No", `v${c.from_version}`, c.new_version ? `v${c.new_version}` : "—", c.status,
      d.can.correct && c.status !== "withdrawn" && c.category !== "access" ? h("div", { class: "buttons-row" },
        c.material && !c.events.some(e => e.event === "client_informed") ? record(c, "client_informed", "Record client informed",
          "Who at the client was informed, how and when? ThroughLine sends nothing; this only records it.") : null,
        c.status.startsWith("open") ? record(c, "withdrawn", "Withdraw", "Why is this correction not needed?") : null) : "—"]), { left: true })) : null,
    d.can.correct && ["approved", "archived"].includes(d.state) && !d.superseded_by ? open ? h("button", { type: "button", class: "primary", onclick: async e => {
      e.currentTarget.disabled = true;
      try { const r = await api("/api/reports", { method: "POST", body: { ...E, cutoff: d.cutoff, correction: open.id } });
        toast(r.new_version ? `Corrected version ${r.version} drafted.` : "Nothing in the verified inputs changed, so there is no new version."); afterCorrection(r.new_version ? r.version : null); }
      catch (err) { toast(err.message); afterCorrection(); } } }, `Generate the corrected version for ${open.id}`)
      : h("details", {}, h("summary", {}, "Correct this approved report"),
        h("p", { class: "note" }, "An approved version never changes. A correction creates a new version; a material one also needs the client's admin informed by a person."),
        h("form", { class: "inline", onsubmit: async e => { e.preventDefault(); const f = e.target;
          try { const r = await api("/api/corrections", { method: "POST", body: { ...E, id: d.id, category: f.category.value, material: f.material.checked || ["calculation", "source", "scope", "access"].includes(f.category.value), reason: f.reason.value } });
            toast(r.incident ? `${r.correction.id} opened with disclosure incident ${r.incident.id}: ${r.incident.exposure.length} recorded views.` : `${r.correction.id} opened.`); afterCorrection(); }
          catch (err) { toast(err.message); } } },
          h("select", { name: "category", "aria-label": "Correction category" }, CATS.map(([v, l]) => h("option", { value: v }, l))),
          h("label", { class: "check" }, h("input", { type: "checkbox", name: "material" }), " Material"),
          h("input", { name: "reason", required: true, maxlength: 1000, placeholder: "What is wrong and why", "aria-label": "Reason" }),
          h("button", { type: "submit", class: "secondary" }, "Open correction"))) : null);
}

// ---- disclosure incidents and methods ------------------------------------------------------------------------
async function incidentsView(panel) {
  const d = await api("/api/incidents");
  put(panel, h("section", { class: "card" }, h("h2", {}, "Disclosure incidents"), h("p", { class: "muted" }, d.policy),
    d.incidents.length ? null : h("p", {}, "None recorded. Open an Access correction on a report if someone saw it who should not have.")),
    d.incidents.map(i => { const note = h("input", { placeholder: "What was done, by whom and when", maxlength: 1000, "aria-label": `Note for ${i.id}` });
      const done = new Set(i.events.map(e => e.event));
      const step = (event, label) => done.has(event) || done.has("closed") || !d.can_record ? null : h("button", { type: "button", class: "secondary", onclick: async () => {
        try { await api("/api/incidents/event", { method: "POST", body: { incident: i.id, event, note: note.value } }); toast("Recorded."); refreshTab(); }
        catch (err) { toast(err.message); } } }, label);
      return h("section", { class: "card" }, h("div", { class: "run-heading" }, h("h3", {}, `${i.id} · ${i.report_id || "report"}${i.engagement_id ? ` · ${i.engagement_id}` : ""}`),
          h("span", { class: `pill ${i.client_informed ? "pass" : "fail"}` }, i.client_informed ? (i.late ? `${i.status}, late` : i.status) : i.late ? "overdue: client not yet informed" : "client not yet informed")),
        h("p", {}, i.summary), h("p", { class: "note" }, `Opened ${when(i.opened_at)}. ${i.status}. Tell the client by the end of ${i.inform_by}.${i.late ? (i.client_informed ? " The client was told after that day." : " That day has passed.") : ""}`),
        table(["Who opened the report", "Role", "When", "Allowed when the incident opened"], i.exposure.map(x => [x.username || x.user || "unknown", x.role || "—", when(x.at), x.authorized_now ? "Yes" : "No"]), { left: true }),
        i.events.length ? h("ul", {}, i.events.map(e => h("li", {}, `${e.event.replace("_", " ")}: ${e.note} (${e.by}, ${when(e.at)})`))) : null,
        done.has("closed") || !d.can_record ? null : h("div", { class: "inline" }, note, step("contained", "Record contained"), step("client_informed", "Record client informed"), step("closed", "Close")));
    }));
}

async function methodsView(panel) {
  const d = await api("/api/methods");
  put(panel, h("section", { class: "card" }, h("h2", {}, "Methods"), h("p", { class: "muted" }, "Saved KPI definitions and analysis steps, reused across engagements. A method holds no client names, amounts or dates.")),
    d.methods.map(m => h("details", { class: "card" }, h("summary", {}, h("b", {}, m.title), h("span", { class: "muted" }, ` · ${m.id} ${m.version}`)),
      m.usable ? null : h("p", { class: "error" }, m.problems.join("; ")),
      h("p", {}, h("b", {}, "Question: "), m.question), h("p", {}, h("b", {}, "Decision it informs: "), m.decision),
      h("h3", {}, "Definitions"), h("ul", {}, m.kpis.map(k => h("li", {}, h("b", {}, `${k.label}: `), k.definition))),
      h("h3", {}, "Steps"), h("ol", {}, m.steps.map(s => h("li", {}, s.text))))));
}
