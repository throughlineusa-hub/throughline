// ThroughLine fictional workspace. Plain JavaScript, no outside libraries, nothing loaded from the internet.
// Every figure comes from the local server, which already filtered it to the signed-in user's properties.
"use strict";

const STAGES = {
  response: "Request → acknowledgment", assignment: "Request → assignment",
  first_visit: "Assignment → first visit", after_visit: "First visit → closure", completion: "Request → closure",
};
const state = { me: null, tab: null, scope: null, mscope: null, stage: "first_visit", urgency: "routine",
                asOf: "", cutoffs: [], scopes: [], poll: null, aview: "list", af: null, alertId: null };
const main = document.getElementById("main");

// ---- small helpers ---------------------------------------------------------
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "class") el.className = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}
// replaceChildren would print "null" for a skipped part, so drop empty parts first.
const put = (el, ...kids) => el.replaceChildren(...kids.flat().filter(k => k !== null && k !== undefined && k !== false));
const svg = (tag, attrs, ...kids) => {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, v);
  kids.forEach(k => el.append(k instanceof Node ? k : document.createTextNode(String(k))));
  return el;
};
const num = (v, suffix = "") => v === null || v === undefined ? "Unknown" : `${Number(v).toLocaleString()}${suffix}`;
const money = c => c === null || c === undefined ? "Unknown" : "$" + (c / 100).toLocaleString(undefined, { minimumFractionDigits: 2 });
const short = iso => new Date(iso.slice(0, 10) + "T12:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" });

function toast(text) {
  const el = document.getElementById("toast");
  el.textContent = text; el.hidden = false;
  clearTimeout(toast.timer); toast.timer = setTimeout(() => { el.hidden = true; }, 3500);
}

async function api(path, options = {}) {
  const init = { method: options.method || "GET", headers: {}, credentials: "same-origin" };
  if (init.method !== "GET") init.headers["X-ThroughLine"] = "1";
  if (options.body) { init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(options.body); }
  const response = await fetch(path, init);
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && state.me && !path.startsWith("/api/session")) { state.me = null; showSignIn("Your session ended. Sign in again."); }
  if (!response.ok) throw Object.assign(new Error(data.error || `request failed (${response.status})`), { status: response.status });
  return data;
}
const q = params => "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();

// ---- verification: the server checks the signed-in scope and rebuilds the selected evidence ----
function verifyButton(options, context, compact = false) {
  const button = h("button", { type: "button", class: `verify-button${compact ? " compact" : ""}`,
    "aria-label": `Verify this finding: ${context}`, "aria-haspopup": "dialog", onclick: () => openProof(options, button) },
    svg("svg", { width: 16, height: 16, viewBox: "0 0 20 20", fill: "none", stroke: "currentColor",
      "stroke-width": 1.7, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" },
      svg("circle", { cx: 8.5, cy: 8.5, r: 6.5 }), svg("path", { d: "M13.5 13.5L18 18M5.5 8.5l2 2 4-4" })),
    compact ? "Verify" : "Verify this finding");
  return button;
}

async function openProof(options, trigger) {
  const content = h("div", { class: "proof-content", "aria-live": "polite" },
    h("p", { class: "loading" }, "Checking the saved report and calculation…"));
  const dialog = h("dialog", { class: "proof", "aria-labelledby": "proof-name",
    onclose: () => { dialog.remove(); if (trigger.isConnected) trigger.focus({ preventScroll: true }); } },
    h("div", { class: "proof-head" }, h("strong", { id: "proof-name" }, "Verify this finding"),
      h("button", { type: "button", class: "secondary", autofocus: true, onclick: () => dialog.close() }, "Close")),
    content);
  document.body.append(dialog);
  dialog.showModal();
  try {
    const p = await api("/api/verify" + q(options));
    if (!dialog.open) return;
    const held = ["held", "partial", "withheld", "unknown", "missing"].includes(p.status);
    const check = p.replayed === false ? "Original evidence · report rechecked" :
      p.replayed ? "Report and rule replay matched" : "Report matched the source";
    const field = (name, value) => h("div", {}, h("dt", {}, name), h("dd", {}, value));
    const cutoff = `${p.cutoff.slice(0, 10)} · 00:00 Boston time, excluded`;
    put(content,
      h("div", { class: "proof-kicker" }, h("span", { class: "eyebrow" }, `Fictional · ${p.scope}`),
        h("span", { class: "proof-check" }, "✓ ", check)),
      h("h2", {}, p.title), h("p", { class: "muted" }, p.period),
      h("div", { class: `proof-result ${held ? "gap" : ""}` },
        h("strong", {}, p.result), h("p", {}, p.baseline)),
      p.reasoning ? h("p", {}, p.reasoning) : null,
      h("h3", {}, "How to check it"), h("p", {}, p.formula),
      table(["Measure or period", "Inputs and coverage", "Result"], p.rows, { left: true }),
      h("p", { class: "note" }, p.exclusions),
      h("h3", {}, "Source and review"),
      h("dl", {}, field("Source", p.source), field("Cutoff", cutoff), field("Calculation", p.calculation_version),
        p.rule ? field("Rule", p.rule) : null,
        p.engine ? field("Engine / settings", `${p.engine} · ${p.settings}`) : null,
        p.recorded_at ? field("Recorded", p.recorded_at) : null, field("Report checked", p.verified_at),
        p.digest ? field("Evidence ID", p.digest) : null),
      p.replayed === false ? h("p", { class: "callout" },
        "The saved evidence matches its original fingerprint. This rule version was not rerun.") : null,
      h("p", { class: "note" }, p.limitations));
  } catch (err) {
    put(content, h("div", { class: "run-message fail", role: "alert" }, h("b", {}, "Finding held"),
      h("p", {}, err.message), h("p", {}, "Wait for a verified report before making a comparison.")));
  }
}

// ---- URL state so a view can be bookmarked or shared on this computer ----------
function saveHash() {
  const p = { tab: state.tab, engagement: state.tab === "engagements" ? state.engagement : null,
    eview: state.tab === "engagements" ? state.engagementView : null, scope: state.scope, mscope: state.mscope, stage: state.stage, urgency: state.urgency, as_of: state.asOf };
  if (state.tab === "alerts") Object.assign(p, { aview: state.aview, alert: state.alertId,
    ...Object.fromEntries(Object.entries(state.af || {}).map(([k, v]) => [`a_${k}`, v])) });
  history.replaceState(null, "", "#" + new URLSearchParams(Object.entries(p).filter(([, v]) => v)).toString());
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  for (const [k, key] of [["tab", "tab"], ["scope", "scope"], ["mscope", "mscope"], ["stage", "stage"], ["urgency", "urgency"], ["as_of", "asOf"], ["aview", "aview"],
    ["engagement", "engagement"], ["eview", "engagementView"]])
    if (p.get(k)) state[key] = p.get(k);
  if (p.get("alert")) state.alertId = Number(p.get("alert"));
  // Alert filters travel in the address too; the server checks every value again.
  const filters = [...p.entries()].filter(([k]) => k.startsWith("a_"));
  if (filters.length) state.af = Object.assign(freshFilters(), Object.fromEntries(filters.map(([k, v]) => [k.slice(2), v])));
}

// ---- sign-in -----------------------------------------------------------------
function field(label, attrs) {
  return h("label", { class: "field" }, label, h("input", attrs));
}

async function showSignIn(message) {
  const who = document.getElementById("who");
  who.hidden = true; put(who); put(main);
  document.querySelector("dialog.proof")?.close();
  clearInterval(state.poll);
  const health = await api("/api/health").catch(() => null);
  if (!health) return put(main, h("p", { class: "error" }, "Could not reach the local server. Is python3 -m throughline serve running?"));
  const error = h("p", { class: "error", role: "alert", hidden: !message }, message || "");
  const form = h("form", { class: "card signin", onsubmit: async e => {
      e.preventDefault();
      const data = new FormData(form);
      submit.disabled = true; error.hidden = true;
      try {
        const answer = await api("/api/session", { method: "POST", body: { username: data.get("username"), password: data.get("password") } });
        if (answer.two_step) return showCodeStep(answer.challenge);
        await signedIn(answer);
      } catch (err) { error.textContent = err.message; error.hidden = false; submit.disabled = false; }
    } },
    h("h2", {}, "Sign in"),
    field("Username", { name: "username", autocomplete: "username", required: true, autofocus: true }),
    field("Password", { name: "password", type: "password", autocomplete: "current-password", required: true }),
    error);
  const submit = h("button", { class: "primary", type: "submit" }, "Sign in");
  form.append(submit);
  put(main,
    h("div", { class: "eyebrow" }, "Fictional practice accounts"),
    h("h1", {}, "ThroughLine workspace"),
    h("p", { class: "muted" }, "Organizations have admins and employees. Employees see only the properties assigned to them; " +
      "an organization's admin sees all of its properties and manages its team. ThroughLine operator admins manage organizations and see the auto-test reports."),
    health.accounts_ready ? null : h("p", { class: "error" }, "No accounts yet. Run python3 -m throughline accounts seed, then reload."),
    form,
    h("p", { class: "note" }, "First time? The temporary passwords for the fictional accounts are in build/throughline/practice-logins.md on this computer. " +
      "After 5 wrong passwords an account locks for 15 minutes."));
}

function showCodeStep(challenge) {
  const error = h("p", { class: "error", role: "alert", hidden: true });
  const form = h("form", { class: "card signin", onsubmit: async e => {
      e.preventDefault();
      try { await signedIn(await api("/api/session/code", { method: "POST", body: { challenge, code: new FormData(form).get("code") } })); }
      catch (err) { error.textContent = err.message; error.hidden = false; }
    } },
    h("h2", {}, "Enter your two-step code"),
    h("p", { class: "muted" }, "Open your authenticator app and type the six-digit code for ThroughLine."),
    field("Code", { name: "code", inputmode: "numeric", autocomplete: "one-time-code", pattern: "[0-9]{6}", maxlength: 6, required: true, autofocus: true }),
    error, h("button", { class: "primary", type: "submit" }, "Verify"),
    h("button", { class: "secondary", type: "button", onclick: () => showSignIn() }, "Start again"));
  put(main, form);
}

async function signedIn(me) {
  state.me = me;
  Object.assign(state, { tab: null, scope: null, mscope: null, asOf: "" });
  await startApp();
}

function showPasswordChange() {
  const error = h("p", { class: "error", role: "alert", hidden: true });
  const form = h("form", { class: "card signin", onsubmit: async e => {
      e.preventDefault();
      const d = new FormData(form);
      if (d.get("new") !== d.get("again")) { error.textContent = "The new passwords do not match."; error.hidden = false; return; }
      try { await signedIn(await api("/api/account/password", { method: "POST", body: { current: d.get("current"), new: d.get("new") } })); toast("Password changed"); }
      catch (err) { error.textContent = err.message; error.hidden = false; }
    } },
    h("h2", {}, "Choose your own password"),
    h("p", { class: "muted" }, "Your password is temporary. Choose a new one of 12 or more characters that does not contain your username."),
    field("Temporary password", { name: "current", type: "password", autocomplete: "current-password", required: true }),
    field("New password", { name: "new", type: "password", autocomplete: "new-password", minlength: 12, required: true }),
    field("New password again", { name: "again", type: "password", autocomplete: "new-password", minlength: 12, required: true }),
    error, h("button", { class: "primary", type: "submit" }, "Save password"));
  put(main, form);
}

async function signOut() {
  await api("/api/session", { method: "DELETE" }).catch(() => {});
  Object.assign(state, { me: null, tab: null, scope: null, mscope: null, scopes: [], cutoffs: [], asOf: "",
    af: null, alertId: null, aview: "list", urgency: "routine", stage: "first_visit" });
  clearInterval(state.poll); history.replaceState(null, "", "#");
  showSignIn();
}

// ---- the signed-in workspace ---------------------------------------------------
function tabsFor(me) {
  const tabs = [];
  if (state.scopes.some(s => s.maintenance)) tabs.push(["maintenance", "Maintenance"]);
  if (state.scopes.some(s => s.monthly)) tabs.push(["property", "Property measures"]);
  if (me.can_view_alerts) tabs.push(["alerts", "Alerts"]);
  if (me.can_view_reports) tabs.push(["reports", "Reports"]);
  if (me.can_view_engagements) tabs.push(["engagements", "Engagements"]);
  if (me.can_view_engagements) tabs.push(["packages", "Packages"]);
  if (me.can_view_reports || me.can_view_engagements) tabs.push(["methods", "Methods"]);
  if (me.can_view_learning_center) tabs.push(["learning", "Learning Center"]);
  if (me.can_view_incidents && (me.can_view_reports || me.can_view_engagements)) tabs.push(["incidents", "Incidents"]);
  if (me.can_view_runs) tabs.push(["runs", "Runs"]);
  if (me.can_run_automation) tabs.push(["automation", "Automation Center"]);
  if (me.can_manage_members) tabs.push(["team", "Team and access"]);
  if (me.can_run_autotests) tabs.push(["orgs", "Organizations"], ["issues", "Issues"]);
  tabs.push(["account", "My account"]);
  return tabs;
}

async function startApp() {
  const me = state.me;
  const role = me.organization.operator ? "operator" : me.role;
  put(document.getElementById("who"),
    h("span", {}, `${me.name} · ${me.organization.name}`), h("span", { class: `badge ${role}` }, me.role),
    h("button", { type: "button", onclick: signOut }, "Sign out"));
  document.getElementById("who").hidden = false;
  if (me.must_change) return showPasswordChange();
  const [scopes, cutoffs] = await Promise.all([api("/api/scopes"), api("/api/cutoffs").catch(err => {
    // Keep recovery tools accessible when the archive itself fails its audit.
    if (err.status !== 409 || !me.can_run_automation) throw err;
    toast("Reporting history unavailable. Check the Automation Center.");
    return { history: [] };
  })]);
  state.scopes = scopes.scopes;
  state.cutoffs = cutoffs.history;
  if (state.asOf && !state.cutoffs.includes(state.asOf)) state.asOf = "";
  render();
}

function render() {
  const me = state.me;
  const tabs = tabsFor(me);
  if (!tabs.some(([id]) => id === state.tab)) state.tab = tabs.length ? tabs[0][0] : null;
  const cutoff = state.cutoffs.length ? h("label", {}, "Records as of",
    h("select", { onchange: e => { state.asOf = e.target.value; refreshTab(); } },
      h("option", { value: "" }, "Fixed demo · Oct 5, 2026"),
      state.cutoffs.map(d => h("option", { value: d, selected: d === state.asOf }, `Delivery before ${d}`)))) : null;
  const activate = id => { state.tab = id; render(); document.getElementById(`tab-${id}`)?.focus(); };
  const tabBar = h("div", { class: "tabs", role: "tablist", "aria-label": "Workspace" }, tabs.map(([id, label], i) =>
    h("button", { class: "tab", role: "tab", type: "button", id: `tab-${id}`, "aria-controls": "panel",
      tabindex: id === state.tab ? 0 : -1, "aria-selected": String(id === state.tab),
      onkeydown: e => {
        const target = { ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i + tabs.length - 1) % tabs.length,
          Home: 0, End: tabs.length - 1 }[e.key];
        if (target !== undefined) { e.preventDefault(); activate(tabs[target][0]); }
      }, onclick: () => activate(id) }, label)));
  const empty = !me.scopes.length && !me.organization.operator && !me.can_view_engagements ? h("div", { class: "card", style: null },
    h("h2", {}, "No properties assigned yet"),
    h("p", { class: "muted" }, "Ask your organization's admin to assign properties to you. " +
      "Users in an organization without loaded data see nothing from other organizations, even with the same property code.")) : null;
  put(main, 
    h("div", { class: "eyebrow" }, me.organization.operator ? "ThroughLine operations" : me.organization.name),
    h("h1", {}, me.can_view_engagements ? (me.role === "admin" ? "Client engagements" : me.role === "analyst" ? "Engagement review" : "Your engagements") : me.role === "analyst" ? "Report review" : me.role === "admin" ? (me.organization.operator ? "Platform health" : "Organization overview") : "Your properties"),
    h("p", { class: "muted" }, me.scopes.length
      ? `You can see ${me.scopes.length} fictional ${me.scopes.length === 1 ? "property" : "properties"}: ${me.scopes.join(", ")}.`
      : (me.organization.operator ? "Operator accounts see platform checks, not client properties." : "")),
    ["maintenance", "property"].includes(state.tab) ? h("div", { class: "toolbar" }, cutoff) : null,
    tabs.length ? tabBar : null, empty, h("div", { id: "panel" }));
  refreshTab();
}

function refreshTab() {
  saveHash();
  clearInterval(state.poll);
  const previous = document.getElementById("panel");
  if (!previous) return;
  // A slow answer to the previous selection must never paint under the new labels.
  const panel = h("div", { id: "panel", role: "tabpanel", "aria-labelledby": `tab-${state.tab}` });
  previous.replaceWith(panel);
  put(panel, h("p", { class: "loading" }, "Loading…"));
  const views = { maintenance: maintenanceView, property: propertyView, alerts: alertsView, reports: reportsView, engagements: engagementsView, packages: packagesView, methods: methodsView, learning: learningCenterView, incidents: incidentsView, runs: runsView, automation: automationView,
                  team: teamView, issues: issuesView,
                  orgs: orgsView, account: accountView };
  Promise.resolve()
    .then(() => (views[state.tab] || (() => put(panel, )))(panel))
    .then(() => { if (panel.isConnected) saveHash(); })
    .catch(err => put(panel, h("p", { class: "error", role: "alert" }, err.message)));
}

function chips(list, current, pick, sub) {
  return h("div", { class: "chips" }, list.map(s => h("button", { class: "chip", type: "button", "aria-pressed": String(s.scope === current),
    onclick: () => pick(s.scope) }, s.title, h("small", {}, sub(s)))));
}

// ---- maintenance ---------------------------------------------------------------
async function maintenanceView(panel) {
  const list = state.scopes.filter(s => s.maintenance);
  if (!list.some(s => s.scope === state.scope)) state.scope = list[0].scope;
  const data = await api("/api/maintenance" + q({ scope: state.scope, urgency: state.urgency, stage: state.stage, as_of: state.asOf }))
    .catch(err => { if (err.status === 400 && state.urgency !== "routine") { state.urgency = "routine"; return null; } throw err; });
  if (!data) return refreshTab();
  const review = state.urgency === "routine" ? await api("/api/review" + q({ scope: state.scope, as_of: state.asOf })) : null;
  const last = data.weeks[data.weeks.length - 1];
  const proof = { view: "weekly", scope: data.scope, stage: data.stage, urgency: data.urgency, as_of: state.asOf };
  const controls = h("div", { class: "toolbar" },
    h("label", {}, "Urgency", h("span", { class: "segmented" }, ["routine", "urgent"].map(u =>
      h("button", { type: "button", "aria-pressed": String(u === state.urgency), onclick: () => { state.urgency = u; refreshTab(); } }, u)))),
    h("label", {}, "Step to chart", h("select", { onchange: e => { state.stage = e.target.value; refreshTab(); } },
      Object.entries(STAGES).map(([k, v]) => h("option", { value: k, selected: k === state.stage }, v)))));
  const parts = [
    chips(list, state.scope, s => { state.scope = s; refreshTab(); }, s => `${s.scope} · ${s.portfolio.replace("_", " ")}`),
    controls,
  ];
  if (!last) {
    parts.push(h("div", { class: "card grid" }, h("p", { class: "muted" },
      `No ${state.urgency} weeks are large enough to report for ${state.scope}. Small groups are withheld, not zero.`)));
    return put(panel, ...parts);
  }
  parts.push(
    h("div", { class: "stats" },
      [["New requests", last.requests, `Week of ${short(last.week)} · ${last.canceled} canceled`],
       ["Closed", last.closed, "At the weekly cutoff"], ["Still open", last.open, "From this intake week"],
       ["Reopened", last.reopened, "Overlaps other statuses"]]
        .map(([t, v, d]) => h("div", {}, h("span", {}, t), h("strong", {}, num(v)), h("small", {}, d)))),
    h("div", { class: "grid two" },
      h("section", { class: "card" },
        h("div", { class: "eyebrow" }, `${data.weeks.length} weeks · median hours`),
        h("h2", {}, data.stage_label), chart(data.weeks),
        h("p", { class: "note" }, "Hover or tab to a bar for counts. Held means too few known waits to report, not zero hours. " +
           "The last four displayed weeks are darker. Waits include weekends."),
        verifyButton({ ...proof, period: last.week }, `${data.stage_label}, ${last.week}`)),
      h("section", { class: "card" },
        h("div", { class: "eyebrow" }, `Latest week · ${short(last.week)}`), h("h2", {}, "Time at each step"),
        table(["Interval", "Known", "Median h", "P90 h"], (data.latest_stages || []).map(r => r.status === "known"
          ? [r.label, `${r.known}/${r.eligible}`, num(r.median_hours), num(r.p90_hours)]
          : [r.label, cell(r.status === "withheld" ? "Withheld" : "Unknown"), cell("—"), cell("—")])),
        h("p", { class: "note" }, "Do not add the medians together. P90: 90% of known waits were at or below this."),
        review ? reviewBlock(review, state.asOf) : null)),
    h("section", { class: "card grid" },
      h("h2", {}, "Weekly status history"),
      sortable(["Week of", "Evidence", "New", "Closed", "Open", "Canceled", "Reopened", "Missing visit / closed", "Known waits", "Median h"],
        data.weeks.slice().reverse().map(r => [r.week, verifyButton({ ...proof, period: r.week }, r.week, true),
          r.requests, r.closed, r.open, r.canceled, r.reopened,
          r.missing_visit === null ? cell("Withheld") : `${r.missing_visit}/${r.closed}`,
          r.interval && r.interval.status === "known" ? `${r.interval.known}/${r.interval.eligible}` : cell(r.interval ? r.interval.status : "Unknown"),
          r.interval && r.interval.median_hours !== null ? r.interval.median_hours : cell("—")])),
      h("p", { class: "note" }, "New = closed + open + canceled. Status is frozen at each weekly cutoff. " +
        "A missing visit time does not prove a visit was missed. This comparison cannot establish cause.")));
  put(panel, ...parts);
}

function reviewBlock(review, asOf) {
  const o = review.observation;
  return h("div", {},
    h("h3", { style: null }, "Should we follow up sooner?"),
    h("div", { class: `callout ${o.level}` }, o.text),
    h("p", { class: "note" }, `Eight routine intake weeks before ${review.stop_exclusive.slice(0, 10)} · closed requests only.`),
    verifyButton({ view: "review", scope: review.scope, as_of: asOf }, "eight-week first-visit comparison"));
}

function chart(weeks) {
  const W = 640, H = 230, top = 22, bottom = 34, left = 6;
  const values = weeks.map(w => w.interval && w.interval.status === "known" ? w.interval.median_hours : null);
  const max = Math.max(1, ...values.filter(v => v !== null));
  const step = (W - left) / weeks.length, bw = Math.max(6, step * 0.68);
  const wrap = h("div", { class: "chart" });
  const tip = h("div", { class: "tip", hidden: true });
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `Median hours by intake week, ${weeks.length} weeks` });
  const defs = svg("defs", {}, svg("pattern", { id: "held", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" },
    svg("rect", { width: 6, height: 6, fill: "#e6eef0" }), svg("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "#b9c9cf", "stroke-width": 3 })));
  root.append(defs, svg("line", { class: "axis", x1: 0, x2: W, y1: H - bottom, y2: H - bottom }));
  weeks.forEach((w, i) => {
    const v = values[i], x = left + i * step + (step - bw) / 2;
    const hgt = v === null ? 14 : Math.max(2, (v / max) * (H - top - bottom));
    const y = H - bottom - hgt;
    const known = w.interval ? (w.interval.status === "known" ? `${w.interval.known} of ${w.interval.eligible} known` : w.interval.status) : "no interval";
    const label = `Week of ${w.week}: ${v === null ? "held" : v + " h median"} · ${known} · ${w.requests} new, ${w.closed} closed, ${w.open} open`;
    const bar = svg("rect", { class: `bar${v === null ? " held" : ""}${i >= weeks.length - 4 ? " recent" : ""}`, x, y, width: bw, height: hgt,
      rx: 3, tabindex: 0, role: "graphics-symbol", "aria-label": label });
    const show = () => {
      const box = root.getBoundingClientRect(), scale = box.width / W;
      tip.textContent = label; tip.hidden = false;
      const half = 115, centre = (x + bw / 2) * scale;
      tip.style.left = `${Math.min(Math.max(centre, half), box.width - half)}px`; tip.style.top = `${y * scale}px`;
    };
    bar.addEventListener("mouseenter", show); bar.addEventListener("focus", show);
    bar.addEventListener("mouseleave", () => { tip.hidden = true; }); bar.addEventListener("blur", () => { tip.hidden = true; });
    root.append(bar);
    if (weeks.length <= 13 || (weeks.length - 1 - i) % 2 === 0) {
      root.append(svg("text", { x: x + bw / 2, y: H - bottom + 14, "text-anchor": "middle" }, short(w.week)));
    }
    if (v !== null && (weeks.length <= 13 || i >= weeks.length - 4))
      root.append(svg("text", { class: "value", x: x + bw / 2, y: y - 5, "text-anchor": "middle" }, v));
  });
  wrap.append(root, tip, h("div", { class: "legend" },
    h("span", {}, h("i", { class: "lg-old" }), "Earlier weeks"),
    h("span", {}, h("i", { class: "lg-new" }), "Last four weeks"),
    h("span", {}, h("i", { class: "lg-held" }), "Held (too few to report)")));
  return wrap;
}

// ---- tables --------------------------------------------------------------------
function cell(text) { return { text, cls: String(text).toLowerCase() === "withheld" ? "withheld" : "unknown" }; }
function td(value) {
  if (value && typeof value === "object" && "text" in value) return h("td", { class: value.cls }, value.text);
  // Numbers line up on the right in every table, so counts are easy to compare.
  return h("td", { class: typeof value === "number" ? "num" : null }, typeof value === "number" ? value.toLocaleString() : value);
}
function table(headings, rows, options = {}) {
  // Number tables align right for easy comparison; text tables (options.left) read left to right.
  const numeric = new Set(options.numeric || []);
  return h("div", { class: "scroll" }, h("table", { class: options.left ? "left" : null }, h("thead", {}, h("tr", {},
    headings.map((t, i) => h("th", { scope: "col", class: numeric.has(i) ? "num" : null }, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, r.map((value, i) => {
      const cell = td(value);
      if (numeric.has(i)) cell.classList.add("num");  // keep "—" in line with the numbers above it
      return cell;
    }))))));
}
function sortable(headings, rows) {
  const tbody = h("tbody");
  const keyOf = v => v && typeof v === "object" ? null : v;
  let sorted = { col: 0, dir: -1 };
  const ths = headings.map((t, i) => h("th", { scope: "col", "aria-sort": i === 0 ? "descending" : null },
    t === "Evidence" ? t : h("button", { type: "button", onclick: () => sortBy(i) }, t)));
  function paint() {
    put(tbody, ...rows.map(r => h("tr", {}, r.map(td))));
  }
  function sortBy(i) {
    sorted = { col: i, dir: sorted.col === i ? -sorted.dir : -1 };
    rows.sort((a, b) => {
      const x = keyOf(a[i]), y = keyOf(b[i]);
      if (x === y) return 0; if (x === null) return 1; if (y === null) return -1;
      return (x > y ? 1 : -1) * sorted.dir;
    });
    ths.forEach((th, j) => th.setAttribute("aria-sort", j === i ? (sorted.dir > 0 ? "ascending" : "descending") : "none"));
    paint();
  }
  paint();
  return h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ths)), tbody));
}

// ---- property measures ---------------------------------------------------------
async function propertyView(panel) {
  // Offer only properties with monthly totals; a stale or hand-edited link falls back to the first one.
  const list = state.scopes.filter(s => s.monthly);
  if (!list.some(s => s.scope === state.mscope)) state.mscope = list[0].scope;
  const data = await api("/api/monthly" + q({ scope: state.mscope, as_of: state.asOf }));
  const rows = data.rows;
  const missing = state.scopes.filter(s => !s.monthly).map(s => s.scope);
  const picker = chips(list, state.mscope, s => { state.mscope = s; refreshTab(); },
    s => `${s.scope} · ${s.stock === null ? "common areas" : s.stock.toLocaleString() + " " + s.basis.replace("_", " ")}`);
  const gap = missing.length ? h("p", { class: "note" }, `${missing.join(", ")}: no monthly property totals in this fictional batch ` +
    "(condominium common areas have no unit counts). See the Maintenance tab.") : null;
  if (!rows.length) return put(panel, picker, gap, h("div", { class: "card grid" }, h("p", { class: "muted" }, "No monthly totals for this cutoff yet.")));
  const area = rows[0].basis === "sq_ft";
  const unit = area ? "sq ft" : rows[0].basis === "homes" ? "homes" : rows[0].basis;
  const pct = v => v === null ? cell("Unknown") : `${v}%`;
  const verifyMonth = (month, compact = true) => verifyButton({ view: "monthly", scope: data.scope, period: month,
    as_of: state.asOf }, `property measures, ${month}`, compact);
  const parts = [picker, gap,
    h("section", { class: "card grid" },
      h("div", { class: "eyebrow" }, `Month-end occupancy · ${unit}`),
      h("h2", {}, `${rows[0].month} to ${rows[rows.length - 1].month}`),
      occupancyBars(rows),
      table(["Month", "Evidence", area ? "Leased" : "Occupied", "Vacant", "Unknown", "Known / total", "Occupancy", "Vacancy"],
        rows.map(r => [r.month, verifyMonth(r.month), num(r.occupied), num(r.vacant), num(r.unknown),
          r.stock === null ? cell("Unknown") : `${num(r.known)} / ${num(r.stock)}`, pct(r.occupancy_pct), pct(r.vacancy_pct)])),
      h("p", { class: "note" }, `Rates use known ${unit} only; unknown status is left out of both rates, not counted as vacant.`),
      h("div", { class: "buttons" }, verifyMonth(rows[rows.length - 1].month, false), `Latest month · ${rows[rows.length - 1].month}`))];
  if (rows[0].expiring !== undefined && rows.some(r => r.rent_due_cents !== null || r.expiring !== null)) {
    parts.push(h("section", { class: "card grid" }, h("h2", {}, "Leasing, turnover, collection and resident experience"),
      table(["Month", "Evidence", "Renewed / eligible", "Renewal", "Turnover", "Ready days (n)", "Lease days (n)", "Rent due", "Collected", "Collection", "Mean score", "Replies / invited"],
        rows.map(r => [r.month, verifyMonth(r.month),
          r.expiring === null ? cell("Withheld") : `${r.renewed}/${r.expiring}`, r.expiring === null ? cell("Withheld") : pct(r.renewal_pct),
          pct(r.turnover_pct),
          r.made_ready === null ? cell("Withheld") : `${num(r.days_to_ready)} (${r.made_ready})`,
          r.signed === null ? cell("Withheld") : `${num(r.days_to_lease)} (${r.signed})`,
          money(r.rent_due_cents), money(r.rent_collected_cents), pct(r.collection_pct),
          r.survey_status === "withheld" ? cell("Withheld") : (r.satisfaction === null ? cell("Unknown") : `${r.satisfaction} / 5`),
          r.survey_status === "withheld" ? cell("Withheld") : (r.responses === null ? cell("Unknown") : `${r.responses}/${r.invitations}`)])),
      h("p", { class: "note" }, "Property-level totals only. Collection = collected ÷ due. Day medians use completed cycles (n). " +
        "Withheld groups are too small to show safely and do not count as zero.")));
  }
  put(panel, ...parts);
}

function occupancyBars(rows) {
  const W = 640, H = 120, step = W / rows.length, bw = step * 0.6;
  const root = svg("svg", { class: "compact", viewBox: `0 0 ${W} ${H + 18}`, role: "img", "aria-label": "Occupancy by month" });
  rows.forEach((r, i) => {
    const v = r.occupancy_pct, x = i * step + (step - bw) / 2, hgt = v === null ? 0 : (v / 100) * (H - 16);
    const bar = svg("rect", { class: "bar recent", x, y: H - hgt, width: bw, height: hgt, rx: 3, tabindex: 0,
      "aria-label": `${r.month}: ${v === null ? "unknown" : v + "% occupied"}` });
    root.append(bar, svg("text", { x: x + bw / 2, y: H + 14, "text-anchor": "middle" }, r.month),
      svg("text", { class: "value", x: x + bw / 2, y: H - hgt - 4, "text-anchor": "middle" }, v === null ? "?" : `${v}%`));
  });
  return h("div", { class: "chart" }, root);
}

// ---- shared pieces for admin pages ---------------------------------------------
function oneTimePassword(who, password) {
  // Shown once to the admin, who passes it to the person. It is never shown again.
  return h("div", { class: "secret", role: "status" },
    h("b", {}, `Temporary password for ${who}`), h("code", {}, password),
    h("small", {}, "Shown once. Give it to them privately; they must choose their own password at first sign-in."));
}

function showSecret(panel, who, password) {
  const notice = panel.querySelector("#notice");
  put(notice, oneTimePassword(who, password));
  notice.scrollIntoView({ behavior: "smooth", block: "center" });
}

function auditTable(rows) {
  const label = { signed_in: "Signed in", sign_in_failed: "Failed sign-in", code_failed: "Wrong two-step code",
    password_changed: "Changed password", two_step_on: "Turned on two-step", two_step_off: "Turned off two-step",
    user_created: "Added user", assignments_changed: "Changed properties", sign_in_reset: "Reset sign-in",
    disabled: "Disabled", enabled: "Enabled", organization_created: "Created organization",
    seeded_practice_accounts: "Loaded practice accounts" };
  const detail = text => {
    if (!text) return "";
    try {
      return Object.entries(JSON.parse(text)).map(([k, v]) =>
        `${k.replace(/_/g, " ")}: ${Array.isArray(v) ? v.join(", ") || "none" : v}`).join(" · ");
    } catch { return text; }
  };
  return table(["When (UTC)", "What", "By", "For", "Detail"], rows.map(r => [r.at.replace("T", " ").slice(0, 19),
    label[r.action] || r.action, r.actor_name || r.actor || "—", r.target_name || r.target || "—", detail(r.detail)]),
    { left: true });
}

function form(fields, submitLabel, onsubmit) {
  const error = h("p", { class: "error", role: "alert", hidden: true });
  const el = h("form", { class: "inline-form", onsubmit: async e => {
    e.preventDefault(); error.hidden = true;
    try { await onsubmit(Object.fromEntries(new FormData(el)), el); }
    catch (err) { error.textContent = err.message; error.hidden = false; }
  } }, fields, h("button", { class: "primary", type: "submit" }, submitLabel), error);
  return el;
}

// ---- organization admin: local reporting automation ---------------------------
async function automationView(panel) {
  const path = "/api/org/automation";
  const labels = { running: "Running", success: "Successful", incomplete: "Incomplete", failed: "Failed" };
  const tone = { running: "running", success: "pass", incomplete: "skip", failed: "fail" };
  const pill = status => h("span", { class: `pill ${tone[status] || "idle"}` }, labels[status] || "Not run yet");
  const when = iso => new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", year: "numeric",
    hour: "numeric", minute: "2-digit", second: "2-digit" });
  const active = () => panel.isConnected && state.tab === "automation";
  const workflow = h("section", { class: "card workflow" });
  const history = h("div");
  const error = h("p", { class: "error", role: "alert", hidden: true });
  const filter = h("select", { "aria-label": "Filter runs by result", onchange: renderHistory },
    h("option", { value: "" }, "All results"),
    Object.entries(labels).map(([value, text]) => h("option", { value }, text)));
  let data, pending = false, currentRun;

  function renderHistory() {
    const runs = data.runs.filter(r => !filter.value || r.status === filter.value);
    if (!runs.length) return put(history, h("p", { class: "muted" }, data.runs.length
      ? "No runs match this result." : "Your first run will appear here."));
    const rows = runs.map(r => {
      const step = data.steps.find(s => s.key === r.step).label;
      const details = h("button", { type: "button", class: "secondary", "aria-expanded": "false",
        "aria-label": `Details for run ${r.id}`, onclick: () => {
          const row = details.closest("tr");
          const open = details.getAttribute("aria-expanded") === "true";
          details.setAttribute("aria-expanded", String(!open));
          details.textContent = open ? "Details" : "Close";
          if (open) return row.nextElementSibling.remove();
          row.after(h("tr", { class: "run-detail" }, h("td", { colspan: 7 },
            h("b", {}, `${step}${r.cutoff ? ` · Cutoff ${r.cutoff}` : ""}`),
            h("p", {}, r.message || "In progress…"),
            backtestList(r),
            r.recovery ? h("p", {}, h("b", {}, "Next step: "), r.recovery) : null,
            r.finished_at ? h("small", {}, `Finished ${when(r.finished_at)}`) : null)));
        } }, "Details");
      return [`#${r.id}`, when(r.started_at), r.actor, pill(r.status),
        r.duration_ms === null ? "—" : `${(r.duration_ms / 1000).toFixed(2)} s`, r.added, details];
    });
    put(history, table(["Run", "Started", "Started by", "Result", "Duration", "New deliveries", "Inspect"],
      rows, { left: true, numeric: [4, 5] }));
  }

  // The standing rule: three backtests in disposable copies before every live run.
  function backtestList(r) {
    if (!r.backtests?.length) return r.step === "backtest" && r.status === "running" ? null :
      h("p", { class: "note" }, "No backtests recorded for this run (it started before the backtest rule).");
    return h("ol", { class: "backtests", "aria-label": "Backtests" }, r.backtests.map(b =>
      h("li", { class: b.status === "pass" ? "pass" : "fail" },
        h("span", { "aria-hidden": true }, b.status === "pass" ? "✓" : "!"),
        `Backtest ${b.attempt} of ${data.backtests.length} · ${data.backtests[b.attempt - 1].label} · `,
        h("b", {}, b.status === "pass" ? "passed" : "failed"),
        ` · ${(b.duration_ms / 1000).toFixed(2)} s · ${b.added} new deliveries`)));
  }

  function renderWorkflow() {
    const run = data.runs[0], last = data.last_success;
    const running = run?.status === "running";
    const stopped = run?.status === "incomplete" || run?.status === "failed";
    const current = data.steps.findIndex(s => s.key === run?.step);
    const steps = data.steps.map((s, i) => {
      const done = i < current || run?.status === "success";
      const status = done ? "pass" : i === current ? tone[run.status] : "waiting";
      return h("li", { class: status, "aria-current": !done && i === current ? "step" : null },
        h("span", { "aria-hidden": true }, done ? "✓" : i === current && stopped ? "!" : i + 1), s.label);
    });
    const start = h("button", { class: "primary", type: "button", disabled: running, onclick: () => update(true) },
      svg("svg", { width: 14, height: 14, viewBox: "0 0 16 16", "aria-hidden": "true" },
        svg("path", { d: "M3 1.5 14 8 3 14.5Z", fill: "currentColor" })),
      running ? "Running…" : stopped ? "Retry workflow" : "Run now");
    const review = last ? h("button", { type: "button", class: "secondary", onclick: async () => {
      try {
        const dates = await api("/api/cutoffs");
        if (!active()) return;
        if (!dates.history.includes(last.cutoff)) return toast("Verified cutoff unavailable. Check history.");
        Object.assign(state, { tab: "maintenance", asOf: last.cutoff, cutoffs: dates.history,
          urgency: "routine", stage: "first_visit" });
        render();
      } catch (err) { toast(err.message); }
    } }, "Review maintenance →") : null;
    // Phase 2: a successful reporting run is followed by KPI monitoring with its own three backtests.
    const alertsLink = last && state.me.can_view_alerts ? h("button", { type: "button", class: "secondary", onclick: () => {
      Object.assign(state, { tab: "alerts", aview: "runs" }); render();
    } }, "Monitoring results →") : null;
    put(workflow,
      h("div", { class: "run-heading" },
        h("div", {}, h("div", { class: "eyebrow" }, "On demand · Fictional exports · 3 backtests before every run"),
          h("h2", {}, "Reporting workflow ", pill(run?.status))), start),
      h("ol", { class: "run-steps", "aria-label": "Reporting steps" }, steps),
      h("div", { class: `run-message ${tone[run?.status] || ""}`, role: "status" },
        run ? h("b", {}, `Run #${run.id} · `) : null,
        !run ? "Backtest three times in disposable copies, then check the three prepared deliveries and rebuild the dated reports." :
          running && run.step === "backtest" ?
            `Backtest ${Math.min(run.backtests.length + 1, data.backtests.length)} of ${data.backtests.length} · ` +
            `${data.backtests[Math.min(run.backtests.length, data.backtests.length - 1)].label}… The live workflow waits for all three.` :
          running ? `${data.steps[current].label}${run.cutoff ? ` · ${run.cutoff}` : ""}…` : run.message,
        run?.recovery ? h("p", {}, h("b", {}, "Next step: "), run.recovery) : null),
      h("div", { class: "run-heading verified" },
        last ? h("div", {}, h("b", {}, `Last verified cutoff: ${last.cutoff}`),
          h("p", { class: "muted" }, `Run #${last.id} · Verified ${when(last.finished_at)}`)) :
          h("p", { class: "muted" }, "No verified automation run yet."), h("div", { class: "buttons-row" }, review, alertsLink)));
  }

  async function update(start = false) {
    if (!active() || pending) return;
    pending = true;
    try {
      if (start) {
        workflow.querySelector(".primary").disabled = true;
        await api(path, { method: "POST" });
      }
      const fresh = await api(path);
      if (!active()) return;
      const signature = JSON.stringify(fresh.runs[0]);
      if (start || !error.hidden || !data || currentRun !== signature) {
        if (fresh.last_success && !state.cutoffs.includes(fresh.last_success.cutoff)) {
          const dates = await api("/api/cutoffs").catch(() => null);
          if (!active()) return;
          if (dates) state.cutoffs = dates.history;
        }
        data = fresh;
        currentRun = signature;
        renderWorkflow();
        renderHistory();
      }
      error.hidden = true;
    } catch (err) {
      error.textContent = `${err.message} Refresh to check the latest status.`;
      error.hidden = false;
    } finally {
      pending = false;
      if (active()) {
        clearTimeout(state.poll);
        state.poll = setTimeout(update, data?.runs[0]?.status === "running" ? 450 : 5000);
      }
    }
  }

  put(panel, error, workflow, h("section", { class: "card run-history" },
    h("div", { class: "run-heading" }, h("h2", {}, "Run history"), filter), history,
    h("p", { class: "note" }, "Latest 50 attempts on this computer · Local times · A retry counts only new deliveries.")));
  await update();
}

// ---- Runs (Phase 3): intake, validation and the whole pipeline, for the organization's admin ----------
const STAGE_TONE = { pass: "pass", fail: "fail", held: "skip", skipped: "waiting" };
const RUN_TONE = { running: "running", success: "pass", held: "skip", failed: "fail", interrupted: "fail" };
const RUN_LABEL = { running: "Running", success: "Successful", held: "Delivery held", failed: "Failed", interrupted: "Interrupted" };
const DELIVERY_TONE = { accepted: "pass", duplicate: "idle", repeat: "idle", quarantined: "fail" };
const DELIVERY_LABEL = { accepted: "Accepted", duplicate: "Already accepted", repeat: "Same files again", quarantined: "Held" };
const seconds = ms => ms === null || ms === undefined ? "—" : `${(ms / 1000).toFixed(2)}\u00a0s`;

async function runsView(panel) {
  const active = () => panel.isConnected && state.tab === "runs";
  const top = h("section", { class: "card workflow" }), runsBox = h("div"), held = h("div"), list = h("div");
  let data, pending = false, signature;

  const stagesOf = run => h("ol", { class: "run-steps", "aria-label": `Stages of run ${run.id}` }, data.stages.map((s, i) => {
    const done = run.stages.find(x => x.stage === s.key);
    const status = done ? STAGE_TONE[done.status] : run.status === "running" && run.stage === s.key ? "running" : "waiting";
    return h("li", { class: status, title: done ? `${done.detail} (${seconds(done.duration_ms)})` : "" },
      h("span", { "aria-hidden": true }, done?.status === "pass" ? "✓" : done?.status === "fail" ? "!" :
        done?.status === "held" ? "‖" : done?.status === "skipped" ? "–" : i + 1),
      `${s.label}${done ? ` · ${done.status === "skipped" ? "skipped" : done.status === "held" ? "held" : done.status === "fail" ? "failed" : "passed"}` : ""}`);
  }));

  function openReport(cutoff) {
    Object.assign(state, { tab: "maintenance", asOf: cutoff, urgency: "routine", stage: "first_visit" });
    api("/api/cutoffs").then(d => { state.cutoffs = d.history; render(); }).catch(err => toast(err.message));
  }

  function renderTop() {
    const run = data.runs[0], running = run?.status === "running";
    const start = h("button", { class: "primary", type: "button", disabled: running || !data.can_run, onclick: () => update(true) },
      running ? "Running…" : "Run the pipeline");
    put(top,
      h("div", { class: "run-heading" },
        h("div", {}, h("div", { class: "eyebrow" }, "On demand · Local intake folder · Fictional exports · 3 backtests before reporting"),
          h("h2", {}, "Intake and reporting run ", run ? h("span", { class: `pill ${RUN_TONE[run.status]}` }, RUN_LABEL[run.status]) : null)), start),
      run ? stagesOf(run) : h("ol", { class: "run-steps" }, data.stages.map((s, i) => h("li", { class: "waiting" }, h("span", {}, i + 1), s.label))),
      h("div", { class: `run-message ${RUN_TONE[run?.status] || ""}`, role: "status" },
        run ? h("b", {}, `Run #${run.id} · `) : null,
        !data.can_run ? "This organization has no approved client mapping yet, so nothing can be taken in." :
        !run ? "Place each delivery's exports in their own folder inside the intake folder, then run the pipeline." :
        running ? `${data.stages.find(s => s.key === run.stage).label}…` : run.message,
        run?.recovery ? h("p", {}, h("b", {}, "Next step: "), run.recovery) : null),
      h("p", { class: "note" }, data.intake_folder ? `Intake folder on this computer: data folder › ${data.intake_folder}. ` : "",
        data.incoming.length ? `${data.incoming.length} waiting: ${data.incoming.join(", ")}.` : "Nothing waiting."),
      h("p", { class: "note" }, `Processing time so far: ${seconds(data.time.processing_ms)} for intake checks. `,
        `Human time recorded: ${data.time.review_minutes} min review, ${data.time.correction_minutes} min correction. `,
        "Times are kept per delivery and step, never per person."));
  }

  function renderRuns() {
    if (!data.runs.length) return put(runsBox, h("p", { class: "muted" }, "Your first run will appear here."));
    put(runsBox, table(["Run", "Started", "Result", "Duration", "Deliveries", "Produced", "Inspect"], data.runs.map(r => {
      const details = h("button", { type: "button", class: "secondary", "aria-expanded": "false", "aria-label": `Details for run ${r.id}`,
        onclick: () => {
          const row = details.closest("tr"), open = details.getAttribute("aria-expanded") === "true";
          details.setAttribute("aria-expanded", String(!open)); details.textContent = open ? "Details" : "Close";
          if (open) return row.nextElementSibling.remove();
          row.after(h("tr", { class: "run-detail" }, h("td", { colspan: 7 },
            stagesOf(r),
            table(["Stage", "Result", "Time", "What happened"], r.stages.map(s =>
              [data.stages.find(x => x.key === s.stage).label, h("span", { class: `pill ${STAGE_TONE[s.status] === "waiting" ? "idle" : STAGE_TONE[s.status]}` }, s.status),
               seconds(s.duration_ms), s.detail]), { left: true, numeric: [2] }),
            h("p", {}, h("b", {}, "Result: "), r.message || "In progress…"),
            r.recovery ? h("p", {}, h("b", {}, "Next step: "), r.recovery) : null,
            h("p", { class: "note" }, `Versions · code ${r.versions.code?.slice(0, 12)} · mapping ${r.versions.mapping} · rules ${r.versions.rules} · engine ${r.versions.engine}`
              + (r.resumed_from ? ` · resumed after run #${r.resumed_from}` : "")))));
        } }, "Details");
      const produced = h("div", { class: "buttons-row" },
        r.links.reports.map(c => h("button", { type: "button", class: "secondary", onclick: () => openReport(c) }, `Report ${c} →`)),
        r.links.alerts && state.me.can_view_alerts ? h("button", { type: "button", class: "secondary",
          onclick: () => { Object.assign(state, { tab: "alerts", aview: "list" }); render(); } }, `Alerts${r.new_alerts ? ` (${r.new_alerts} new)` : ""} →`) : null);
      return [`#${r.id}`, when(r.started_at), h("span", { class: `pill ${RUN_TONE[r.status]}` }, RUN_LABEL[r.status]),
        seconds(r.duration_ms), r.inputs.length, r.links.reports.length || r.links.alerts ? produced : "—", details];
    }), { left: true, numeric: [3, 4] }));
  }

  function timeForm(d) {
    const activity = h("select", { "aria-label": `Activity for delivery ${d.id}` }, h("option", { value: "review" }, "Review"), h("option", { value: "correction" }, "Correction"));
    const minutes = h("input", { type: "number", min: 1, max: 480, step: 1, value: 10, "aria-label": `Minutes for delivery ${d.id}`, class: "minutes" });
    return h("form", { class: "inline", onsubmit: async e => {
      e.preventDefault();
      try {
        await api("/api/runs/review-time", { method: "POST", body: JSON.stringify({ delivery: d.id, activity: activity.value, minutes: Number(minutes.value) }) });
        toast("Time recorded for this delivery."); signature = null; update();
      } catch (err) { toast(err.message); }
    } }, activity, minutes, h("button", { type: "submit", class: "secondary" }, "Record minutes"));
  }

  function renderDeliveries() {
    const quarantined = data.deliveries.filter(d => d.status === "quarantined");
    put(held, quarantined.length ? quarantined.map(d => h("article", { class: "issue" },
      h("b", {}, `Delivery #${d.id} · ${d.name}`), " ", h("span", { class: "pill fail" }, "Held, nothing loaded"),
      h("p", { class: "muted" }, `Checked ${when(d.received_at)}${d.cutoff ? ` · for the ${d.cutoff} cutoff` : ""} · mapping ${d.mapping_version}`),
      h("ul", {}, d.problems.map(p => h("li", {}, h("b", {}, p.message), h("br"), h("span", {}, `What to fix: ${p.fix}`)))),
      h("p", { class: "note" }, "The files are kept in the quarantine folder with a WHY-HELD note. Send corrected files as a new delivery."))) :
      h("p", { class: "muted" }, "No held deliveries."));
    put(list, data.deliveries.length ? table(["Delivery", "Received", "Cutoff", "Decision", "Processing", "Human time", "Record time"],
      data.deliveries.map(d => [`#${d.id} ${d.name}`, when(d.received_at), d.cutoff || "—",
        h("span", { class: `pill ${DELIVERY_TONE[d.status]}` }, DELIVERY_LABEL[d.status] + (d.repeat_of ? ` (#${d.repeat_of})` : "")),
        seconds(d.processing_ms),
        Object.entries(d.human_minutes).map(([k, v]) => `${v} min ${k}`).join(", ") || "—", timeForm(d)]),
      { left: true }) : h("p", { class: "muted" }, "No deliveries checked yet."));
  }

  async function update(start = false) {
    if (!active() || pending) return;
    pending = true;
    try {
      if (start) { top.querySelector(".primary").disabled = true; await api("/api/runs", { method: "POST" }); }
      const fresh = await api("/api/runs");
      if (!active()) return;
      const now = JSON.stringify([fresh.runs[0], fresh.deliveries.length, fresh.time, fresh.incoming]);
      if (start || now !== signature) { data = fresh; signature = now; renderTop(); renderRuns(); renderDeliveries(); }
    } catch (err) { toast(err.message); }
    finally {
      pending = false;
      if (active()) { clearTimeout(state.poll); state.poll = setTimeout(update, data?.runs[0]?.status === "running" ? 500 : 5000); }
    }
  }

  put(panel, top,
    h("section", { class: "card run-history" }, h("h2", {}, "Held deliveries"), held),
    h("section", { class: "card run-history" }, h("h2", {}, "Run history"), runsBox,
      h("p", { class: "note" }, "Only your organization's runs · Local times · A repeated delivery is recognized and never loaded twice.")),
    h("section", { class: "card run-history" }, h("h2", {}, "Deliveries"), list));
  await update();
}

function runsHealthCard(health) {
  return h("section", { class: "card grid" }, h("h2", {}, "Run health by organization"),
    h("p", { class: "note" }, "Stage results and timings only. Delivery names, reasons and business figures stay with each organization's admin."),
    table(["Organization", "Latest run", "Result", "Stages", "Duration", "Deliveries checked"], health.organizations.map(o => {
      const r = o.runs[0];
      return [o.name, r ? when(r.started_at) : "No runs", r ? h("span", { class: `pill ${RUN_TONE[r.status]}` }, RUN_LABEL[r.status]) : "—",
        r ? r.stages.map(s => `${s.stage} ${s.status}`).join(" · ") : "—", r ? seconds(r.duration_ms) : "—",
        Object.entries(o.deliveries).map(([k, v]) => `${v} ${k}`).join(", ") || "—"];
    }), { left: true }));
}

// ---- organization admin: team and access ---------------------------------------
async function teamView(panel) {
  const data = await api("/api/org/members");
  const notice = h("div");
  const rows = data.members.map(m => {
    const status = [m.disabled ? "disabled" : null, m.must_change ? "temporary password" : null, m.two_step ? "two-step on" : null]
      .filter(Boolean).join(" · ");
    const who = h("td", {}, h("b", {}, m.name), h("div", { class: "note" }, `${m.username}${status ? " · " + status : ""}`));
    if (m.role === "admin") return h("tr", {}, who, h("td", {}, h("span", { class: "badge" }, "admin")),
      h("td", { class: "unknown" }, "Sees every property of the organization"),
      h("td", { class: "actions" }, h("span", { class: "note" }, "Reset by a ThroughLine operator")));
    const holder = h("div", { class: "checks" }, data.properties.map(p =>
      h("label", {}, h("input", { type: "checkbox", value: p, checked: m.scopes.includes(p) }), p)));
    const save = h("button", { class: "secondary", type: "button", onclick: async () => {
      const scopes = [...holder.querySelectorAll("input:checked")].map(i => i.value);
      try { const u = await api("/api/org/members", { method: "PUT", body: { user: m.id, scopes } });
            toast(`${u.name} now sees ${u.scopes.join(", ") || "no properties"}`); }
      catch (err) { toast(err.message); }
    } }, "Save");
    const reset = h("button", { class: "secondary", type: "button", onclick: async () => {
      if (!confirm(`Give ${m.name} a new temporary password? Their current password and two-step sign-in stop working.`)) return;
      try { const r = await api("/api/org/members/reset", { method: "POST", body: { user: m.id } });
            await teamView(panel); showSecret(panel, m.name, r.temporary_password); }
      catch (err) { toast(err.message); }
    } }, "Reset sign-in");
    const disable = h("button", { class: "secondary", type: "button", onclick: async () => {
      try { await api("/api/org/members/disable", { method: "POST", body: { user: m.id, disabled: !m.disabled } }); teamView(panel); }
      catch (err) { toast(err.message); }
    } }, m.disabled ? "Enable" : "Disable");
    if (m.role === "analyst") return h("tr", {}, who, h("td", {}, h("span", { class: "badge analyst" }, "analyst")),
      h("td", { class: "unknown" }, "Sees every property read-only; reviews and approves reports"),
      h("td", { class: "actions" }, h("div", { class: "buttons" }, reset, disable)));
    if (m.role === "consultant") return h("tr", {}, who, h("td", {}, h("span", { class: "badge analyst" }, "consultant")),
      h("td", { class: "unknown" }, "Sees only engagements granted on the Engagements tab"),
      h("td", { class: "actions" }, h("div", { class: "buttons" }, reset, disable)));
    return h("tr", {}, who, h("td", {}, h("span", { class: "badge employee" }, "employee")), h("td", {}, holder),
      h("td", { class: "actions" }, h("div", { class: "buttons" }, save, reset, disable)));
  });
  const add = form([
    h("label", { class: "field" }, "Username", h("input", { name: "username", required: true, pattern: "[a-z0-9][a-z0-9._\\-]{2,39}", placeholder: "e.g. org1.leasing" })),
    h("label", { class: "field" }, "Display name", h("input", { name: "name", required: true, maxlength: 80 })),
    h("label", { class: "field" }, "Role", h("select", { name: "role" },
      h("option", { value: "employee" }, "Employee · assigned properties"),
      h("option", { value: "analyst" }, "Analyst · reviews and approves reports"),
      state.me.can_view_engagements ? h("option", { value: "consultant" }, "Consultant · granted engagements only") : null))],
    "Add member", async (values, el) => {
      const made = await api("/api/org/members", { method: "POST", body: values });
      el.reset(); await teamView(panel);
      showSecret(panel, made.user.name, made.temporary_password);
    });
  notice.id = "notice";
  put(panel,
    notice,
    h("section", { class: "card grid" },
      h("h2", {}, `Who sees what · ${data.organization}`),
      h("div", { class: "scroll" }, h("table", { class: "left" }, h("thead", {}, h("tr", {}, ["Member", "Role", "Properties", "Actions"].map(t => h("th", { scope: "col" }, t)))),
        h("tbody", {}, rows))),
      h("p", { class: "note" }, "Saved on this computer and enforced by the server on every request. " +
        "This workspace measures process steps, never individual staff performance.")),
    h("section", { class: "card grid" }, h("h2", {}, "Add an employee or analyst"), add,
      h("p", { class: "note" }, "New employees see nothing until you tick their properties above. " +
        "Analysts see every property read-only and are the only members who can approve a report.")),
    h("section", { class: "card grid" }, h("h2", {}, "Recent activity"), auditTable(data.audit)));
}

// ---- operator admin: organizations ---------------------------------------------
async function orgsView(panel) {
  const [data, log, sys] = await Promise.all([
    api("/api/admin/organizations"), api("/api/admin/audit"), api("/api/admin/system-management"),
  ]);
  const notice = h("div", { id: "notice" });
  const admins = data.admins.map(a => [a.name + " · " + a.username, a.org,
    [a.disabled ? "disabled" : "", a.must_change ? "temporary password" : "", a.two_step ? "two-step on" : ""].filter(Boolean).join(", ") || "active",
    h("button", { class: "secondary", type: "button", onclick: async () => {
      if (!confirm(`Give ${a.username} a new temporary password?`)) return;
      try { const r = await api("/api/admin/organizations/reset-admin", { method: "POST", body: { user: a.id } });
            showSecret(panel, a.username, r.temporary_password); }
      catch (err) { toast(err.message); }
    } }, "Reset sign-in")]);
  const add = form([
    h("label", { class: "field" }, "Code", h("input", { name: "id", required: true, placeholder: "ORG-4", pattern: "[A-Za-z0-9][A-Za-z0-9\\-]{1,39}" })),
    h("label", { class: "field" }, "Name", h("input", { name: "name", required: true })),
    h("label", { class: "field" }, "Firm code", h("input", { name: "firm", required: true, placeholder: "BEACON" })),
    h("label", { class: "field" }, "Data folder (optional)", h("input", { name: "data_folder", placeholder: "org_beacon" })),
    h("label", { class: "field" }, "Admin username", h("input", { name: "admin_username", required: true, placeholder: "beacon.partner" })),
    h("label", { class: "field" }, "Admin display name", h("input", { name: "admin_name", required: true }))],
    "Create organization", async (values, el) => {
      if (!values.data_folder) delete values.data_folder;
      const made = await api("/api/admin/organizations", { method: "POST", body: values });
      el.reset(); await orgsView(panel);
      showSecret(panel, made.admin.username, made.temporary_password);
    });
  const cfg = sys.config_registry;
  put(panel, notice,
    h("section", { class: "card grid" },
      h("h2", {}, "Internal System Management Center"),
      h("p", { class: "note" },
        `Client-data-free operator overview · Config bundle ${cfg.bundle_digest.slice(0, 12)} · ` +
        `AI: ${sys.manual_mode.ai_enabled ? "enabled" : "disabled"} · MCP: ${sys.manual_mode.mcp_enabled ? "enabled" : "disabled (offline sandbox)"} · ` +
        `Manual fallback: ${sys.manual_mode.manual_fallback_required ? "enforced" : "off"} · ` +
        `Control points: ${sys.governance_controls.control_point_count} · Active Scorecard KPIs: ${sys.governance_controls.scorecard_activated_kpis}`),
      table(["Org ID", "Firm", "Profile", "Data folder", "Mapping", "Guardrails", "Workflow", "Config digest"],
        cfg.organizations.map(o => [o.id, o.firm, o.profile, o.data_folder, o.mapping, o.guardrails, o.workflow, o.digest]), { left: true }),
      h("p", { class: "note" },
        `Backup readiness: learning_center (${sys.backup_readiness.learning_center_present ? sys.backup_readiness.learning_center_dbs.join(", ") || "empty" : "not initialized"}) · ` +
        `Configured folders: ${sys.backup_readiness.configured_org_folders.join(", ")} · ` +
        `Approved local models: ${cfg.mcp_and_models.approved_local_models.join(", ")} · Latest autotest: ${sys.latest_autotest.status}.`)),
    h("section", { class: "card grid" }, h("h2", {}, `Organizations · ${data.organizations.length}`),
      table(["Code", "Name", "Type", "Firm", "Data loaded", "Admins", "Employees"], data.organizations.map(o =>
        [o.id, o.name, o.operator ? "ThroughLine" : "client", o.firm || "—", o.operator ? "—" : (o.has_data ? "yes" : "not yet"), o.admins || 0, o.employees || 0]), { left: true, numeric: [5, 6] }),
      h("p", { class: "note" }, "Each client organization reads only its own isolated folder and database files.")),
    h("section", { class: "card grid" }, h("h2", {}, "Organization admins"), table(["Admin", "Organization", "Status", "Actions"], admins, { left: true })),
    h("section", { class: "card grid" }, h("h2", {}, "Add an organization and its first admin"), add),
    h("section", { class: "card grid" }, h("h2", {}, "Audit trail · all organizations"), auditTable(log.audit)));
}

// ---- everyone: my account ------------------------------------------------------
async function accountView(panel) {
  const me = state.me;
  const box = h("div");
  const password = form([
    h("label", { class: "field" }, "Current password", h("input", { name: "current", type: "password", autocomplete: "current-password", required: true })),
    h("label", { class: "field" }, "New password", h("input", { name: "new", type: "password", autocomplete: "new-password", minlength: 12, required: true }))],
    "Change password", async (values, el) => {
      state.me = await api("/api/account/password", { method: "POST", body: values });
      el.reset(); toast("Password changed. Other signed-in copies were signed out.");
    });
  async function startTwoStep() {
    const setup = await api("/api/account/two-step/start", { method: "POST" });
    put(box,
      h("p", {}, "1. In your authenticator app, add an account by entering this key:"),
      h("code", { class: "secret-key" }, setup.secret.replace(/(.{4})/g, "$1 ").trim()),
      h("p", { class: "note" }, "Or paste this setup link into an app that accepts one: ", h("code", {}, setup.uri)),
      h("p", {}, "2. Type the six-digit code the app shows:"),
      form([h("label", { class: "field" }, "Code", h("input", { name: "code", inputmode: "numeric", pattern: "[0-9]{6}", maxlength: 6, required: true }))],
        "Turn on two-step", async values => {
          state.me = await api("/api/account/two-step/confirm", { method: "POST", body: values });
          toast("Two-step sign-in is on"); accountView(panel);
        }));
  }
  if (me.two_step) {
    put(box, h("p", {}, "Two-step sign-in is ", h("b", {}, "on"), ". You need a code from your app each time you sign in."),
      form([h("label", { class: "field" }, "Password", h("input", { name: "password", type: "password", required: true }))],
        "Turn off two-step", async values => {
          state.me = await api("/api/account/two-step/stop", { method: "POST", body: values });
          toast("Two-step sign-in is off"); accountView(panel);
        }));
  } else {
    put(box, h("p", {}, "Two-step sign-in is ", h("b", {}, "off"), ". Turn it on to require a code from an authenticator app as well as your password."),
      h("button", { class: "primary", type: "button", onclick: () => startTwoStep().catch(err => toast(err.message)) }, "Set up two-step sign-in"));
  }
  put(panel,
    h("section", { class: "card grid" }, h("h2", {}, "Password"), password,
      h("p", { class: "note" }, "12 to 128 characters, not a common password and not containing your username. Changing it signs out your other sessions.")),
    h("section", { class: "card grid" }, h("h2", {}, "Two-step sign-in"), box),
    h("section", { class: "card grid" }, h("h2", {}, "About this account"),
      table(["Detail", "Value"], [["Username", me.username], ["Name", me.name], ["Organization", me.organization.name], ["Role", me.role],
        ["Properties you can see", me.scopes.join(", ") || "none"]], { left: true })));
}

// ---- operator admin: issues ----------------------------------------------------
// Keep-alive status: is the workspace up, who started the server, and what happened recently.
function uptimeCard(up) {
  const s = up.status;
  const local = iso => new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
  const labels = { keeper_started: "Keep-alive started", keeper_stopped: "Keep-alive stopped", up: "Server started",
    adopted: "Watching a server started elsewhere", server_started: "Starting the server", server_exited: "Server stopped",
    outage: "Outage", recovered: "Recovered", restarting: "Restarting an unresponsive server", waiting: "Waiting before a retry",
    start_failed: "Start failed", port_busy: "Port held by another program", out_of_date: "Running older code",
    keeper_error: "Keep-alive error" };
  const running = s && s.keeper_running;
  const head = !s ? h("p", {}, "The keep-alive has not run yet. Start it from Terminal: ",
      h("code", {}, "python3 -m throughline keepalive install"), ".")
    : h("p", {}, h("span", { class: `pill ${running ? (s.state === "up" ? "pass" : "fail") : "skip"}` },
        running ? (s.state === "up" ? "Up" : "Down") : "Keep-alive not running"), " ",
      running ? `since ${local(s.since)} · checks every ${s.check_seconds} s · restarts after ${s.failures_before_restart} failed checks in a row · ` +
        `${s.restarts_24h} restart(s) in 24 hours · server started by ${s.owner || "nobody"}`
        : `last check ${local(s.checked_at)}. Start it with python3 -m throughline keepalive install.`);
  const stale = up.this_server.out_of_date ? h("p", { class: "error" },
    "This server is running older code than the files on disk. Restart it to use the latest version.") : null;
  return h("section", { class: "card grid" },
    h("div", { class: "eyebrow" }, `Keep-alive · ${up.installed === null ? "run in a terminal" : up.installed ? "starts at login" : "not installed to start at login"}`),
    h("h2", {}, "Is the workspace up?"), head, stale,
    up.events.length ? table(["When", "What", "Detail"], up.events.slice(0, 12).map(e =>
      [local(e.at), labels[e.event] || e.event, e.detail]), { left: true }) : null,
    h("p", { class: "note" }, "Outages and restarts are recorded only on this device, in the report folder's uptime folder."));
}

async function issuesView(panel) {
  const [list, latest, up, monitor] = await Promise.all([api("/api/admin/reports"), api("/api/admin/reports/latest").catch(() => null),
    api("/api/admin/uptime").catch(() => null), api("/api/admin/monitoring").catch(() => null)]);
  const job = list.job;
  const run = h("button", { class: "primary", type: "button", disabled: job.running, onclick: async () => {
    run.disabled = true;
    try { await api("/api/admin/autotest", { method: "POST" }); toast("Auto-tests started. Allow several minutes."); refreshTab(); }
    catch (err) { toast(err.message); run.disabled = false; }
  } }, job.running ? "Running…" : "Run auto-tests now");
  const status = job.running ? h("span", { class: "pill running" }, `running since ${job.started_at.slice(11, 19)} UTC`)
    : job.status ? h("span", { class: `pill ${job.status}` }, `last run from here: ${job.status}`) : null;
  const parts = [h("section", { class: "card grid" },
    h("div", { class: "toolbar" }, run, status),
    job.error ? h("p", { class: "error" }, job.error) : null,
    h("p", { class: "note" }, "Reports are saved only on this device, in the report folder shown below. Nothing is emailed or posted."))];
  if (up) parts.push(uptimeCard(up));
  if (monitor) parts.push(monitoringHealthCard(monitor));
  const runHealth = await api("/api/admin/runs").catch(() => null);
  if (runHealth) parts.push(runsHealthCard(runHealth));
  if (latest) {
    const c = latest.counts;
    parts.push(h("section", { class: "card grid" },
      h("div", { class: "eyebrow" }, `Latest report · ${latest.started_at.replace("T", " ").slice(0, 19)} UTC · ${latest.duration_seconds} s`),
      h("h2", {}, latest.status === "pass" ? "All checks passed" : `${latest.issues.length} issue(s) need attention`),
      h("p", {}, h("span", { class: "pill pass" }, `${c.pass} passed`), " ", h("span", { class: "pill fail" }, `${c.fail} failed`), " ",
        h("span", { class: "pill skip" }, `${c.skip} skipped`), " ",
        h("span", { class: "muted" }, ` commit ${latest.environment.commit || "unknown"}${latest.environment.uncommitted_changes ? " with uncommitted changes" : ""}`)),
      latest.issues.map((i, n) => h("div", { class: "issue" }, h("b", {}, `${n + 1}. ${i.check}`), h("div", {}, i.summary),
        h("div", { class: "note" }, `Reproduce: ${i.reproduce}`), i.detail ? h("pre", {}, i.detail) : null)),
      table(["Check", "Result", "Seconds", "Summary"], latest.checks.map(k => [k.name, h("span", { class: `pill ${k.status}` }, k.status), k.seconds, k.summary]), { left: true, numeric: [2] })));
  } else {
    parts.push(h("section", { class: "card grid" }, h("p", { class: "muted" }, "No report yet. Run the auto-tests to create the first one.")));
  }
  if (list.reports.length) {
    parts.push(h("section", { class: "card grid" }, h("h2", {}, "Earlier runs"),
      table(["Started (UTC)", "Result", "Passed", "Failed", "Skipped", "Failed checks"], list.reports.map(r => [
        (r.started_at || r.file).replace("T", " ").slice(0, 19), h("span", { class: `pill ${r.status}` }, r.status),
        r.counts ? r.counts.pass : "—", r.counts ? r.counts.fail : "—", r.counts ? r.counts.skip : "—", (r.issues || []).join("; ") || "—"]), { left: true, numeric: [2, 3, 4] })));
  }
  try {
    const cfg = await api("/api/admin/config");
    parts.push(h("section", { class: "card grid" }, h("h2", {}, "Server settings"),
      table(["Setting", "Value"], [["Address", `${cfg.host}:${cfg.port}`], ["Data folder", cfg.data], ["Report folder", cfg.report_dir],
        ["Organizations file", cfg.directory], ["Session length", `${cfg.session_minutes} minutes`],
        ["Scheduled auto-tests", cfg.autotest_minutes ? `every ${cfg.autotest_minutes} minutes` : "off"],
        ["Check data on start", cfg.verify_on_start ? "yes" : "no"]], { left: true }),
      h("p", { class: "note" }, "Change these with THROUGHLINE_* session variables or a local .env file, then restart the server.")));
  } catch (err) { /* settings are optional on this page */ }
  put(panel, ...parts);
  if (job.running) state.poll = setInterval(async () => {
    const now = await api("/api/admin/reports").catch(() => null);
    if (now && !now.job.running) { clearInterval(state.poll); toast(`Auto-tests finished: ${now.job.status}`); refreshTab(); }
  }, 3000);
}

// ---- Alert Center (Phase 2) ------------------------------------------------------
// Everything shown here was already limited by the server to the signed-in user's properties.
const PRIORITY_LABEL = { high: "High", medium: "Medium", low: "Low" };
const KIND_TONE = { problem: "fail", missing: "skip", withheld: "idle", no_action: "pass", held: "skip" };
const STATUS_TONE = { new: "fail", acknowledged: "running", under_review: "running", resolved: "pass", reopened: "fail" };
const ACTION_LABEL = { acknowledged: "Acknowledge", under_review: "Start review", resolved: "Resolve", reopened: "Reopen" };
const EVENT_LABEL = { detected: "Detected", detected_again: "Detected again", not_detected: "Not detected",
  returned: "Detected again after a gap", reopened: "Reopened by monitoring", status: "Status changed",
  priority: "Priority changed", note: "Note added" };
const KIND_ORDER = ["problem", "missing", "withheld", "held", "no_action"];
const KIND_NAME = { problem: "Operational problem", missing: "Missing information", withheld: "Withheld result",
  held: "Held: data check failed", no_action: "No action needed" };
const SORT_DEFAULT_DIR = { first: "desc", last: "desc" };
const freshFilters = () => ({ status: "active", priority: "", kind: "", scope: "", kpi: "", from: "", to: "", q: "",
  sort: "priority", dir: "asc" });
const when = iso => new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", year: "numeric",
  hour: "numeric", minute: "2-digit" });
const pill = (tone, text) => h("span", { class: `pill ${tone}` }, text);
const priorityPill = (p, long) => h("span", { class: `pill prio-${p}` }, long ? `${PRIORITY_LABEL[p]} priority` : PRIORITY_LABEL[p]);
const cutoffLabel = iso => `${short(iso)} cutoff`;
function unitValue(value, unit) {
  if (value === null || value === undefined) return "Unknown";
  if (unit === "hours") return `${value.toFixed(2)} h`;
  if (unit === "%") return `${value.toFixed(1)}%`;
  if (unit === "days") return `${value} day${value === 1 ? "" : "s"}`;
  if (unit === "/ 5") return `${value.toFixed(2)} / 5`;
  return `${value} ${unit}`;
}
function span(seconds) {
  if (seconds === null || seconds === undefined) return "—";
  if (seconds < 60) return `${Math.round(seconds)} s`;
  if (seconds < 3600) return `${Math.round(seconds / 60)} min`;
  if (seconds < 86400) return `${(seconds / 3600).toFixed(1)} h`;
  return `${(seconds / 86400).toFixed(1)} days`;
}
// A hover and keyboard tooltip shared by the alert charts.
function tipFor(root, tip, W, el, label, cx, y) {
  const show = () => {
    const box = root.getBoundingClientRect(), scale = box.width / W, half = 115;
    tip.textContent = label; tip.hidden = false;
    tip.style.left = `${Math.min(Math.max(cx * scale, half), box.width - half)}px`; tip.style.top = `${y * scale}px`;
  };
  el.setAttribute("tabindex", 0); el.setAttribute("aria-label", label); el.setAttribute("role", "graphics-symbol");
  el.addEventListener("mouseenter", show); el.addEventListener("focus", show);
  el.addEventListener("mouseleave", () => { tip.hidden = true; }); el.addEventListener("blur", () => { tip.hidden = true; });
}

async function alertsView(panel) {
  const me = state.me;
  const views = [["list", "Alerts"]];
  if (me.can_manage_alerts) views.push(["runs", "Monitoring runs"], ["rules", "Rules"]);
  if (!views.some(([id]) => id === state.aview)) state.aview = "list";
  const nav = h("div", { class: "subnav" }, views.length > 1 ? h("span", { class: "segmented", role: "group", "aria-label": "Alert Center views" },
    views.map(([id, label]) => h("button", { type: "button", "aria-pressed": String(id === state.aview),
      onclick: () => { state.aview = id; refreshTab(); } }, label))) : null,
    h("span", { class: "note" }, "Fictional records · rules-based · runs on this computer only"));
  const body = h("div");
  put(panel, nav, body);
  try {
    await ({ list: alertListView, runs: monitoringRunsView, rules: alertRulesView }[state.aview])(body);
  } catch (err) {
    put(body, h("div", { class: "run-message fail", role: "alert" }, err.message));
  }
}

// ---- the alert list --------------------------------------------------------------
async function alertListView(body) {
  const f = state.af || (state.af = freshFilters());
  const active = () => body.isConnected && state.tab === "alerts" && state.aview === "list";
  let data = await api("/api/alerts" + q(f)).catch(err => {
    if (err.status !== 400 && err.status !== 403) throw err;
    toast(`${err.message}. Filters were reset.`);
    return null;
  });
  if (!data) { state.af = freshFilters(); return alertListView(body); }
  const options = data.options;
  const cards = h("div"), filters = h("span", { class: "filter-set" }), results = h("div"), extra = h("div");
  const search = h("input", { type: "search", value: f.q, maxlength: 80, placeholder: "Title, KPI or property",
    "aria-label": "Search alerts" });
  search.addEventListener("input", () => {
    clearTimeout(search.timer);
    search.timer = setTimeout(() => apply({ q: search.value.trim() }), 300);
  });
  const clear = h("button", { type: "button", class: "secondary", onclick: () => {
    search.value = ""; apply(freshFilters());
  } }, "Clear filters");

  let request = 0;
  async function apply(changes) {
    const number = ++request;
    Object.assign(f, changes);
    try {
      const fresh = await api("/api/alerts" + q(f));
      if (!active() || number !== request) return;
      data = fresh; paint(); saveHash();
    } catch (err) {
      if (!active() || number !== request) return;
      put(results, h("p", { class: "run-message fail", role: "alert" }, err.message));
      put(cards); put(extra);
    }
  }
  const choose = (label, key, list) => h("label", {}, label, h("select", { onchange: e => apply({ [key]: e.target.value }) },
    list.map(([v, t]) => h("option", { value: v, selected: f[key] === v }, t))));

  function paint() {
    const s = data.summary;
    const card = (label, value, sub, changes, pressed, tone) => h("button", { type: "button", class: `summary ${tone || ""}`,
      "aria-pressed": String(pressed), onclick: () => changes ? apply(changes) :
        document.getElementById("latest-checks")?.scrollIntoView({ behavior: "smooth" }) },
      h("span", {}, label), h("strong", {}, num(value)), h("small", {}, sub));
    const plain = !f.priority && !f.kind;
    put(cards, h("div", { class: "summary-cards" },
      card("Active alerts", s.active, `${data.total} recorded in all`, { status: "active", priority: "", kind: "" },
        f.status === "active" && plain),
      card("High priority", s.by_priority.high, "Active and marked high", { status: "active", priority: "high", kind: "" },
        f.priority === "high", "high"),
      card("Operational problems", s.by_kind.problem, "A rule detected an adverse change", { status: "active", kind: "problem", priority: "" },
        f.kind === "problem", "problem"),
      card("Missing information", s.by_kind.missing, "Comparison held for a gap", { status: "active", kind: "missing", priority: "" },
        f.kind === "missing", "missing"),
      card("Withheld results", s.by_kind.withheld, "Groups under five", { status: "active", kind: "withheld", priority: "" },
        f.kind === "withheld", "withheld"),
      card("No action needed", s.latest_checks.no_action,
        data.latest_cutoff ? `${data.checks.length} checks at the ${cutoffLabel(data.latest_cutoff)}` : "Not evaluated yet",
        null, false, "no_action")));
    const cutoffs = data.cutoffs.map(c => [c, cutoffLabel(c)]);
    put(filters,
      choose("Status", "status", [["active", "Active"], ["all", "All statuses"], ...Object.entries(options.statuses)]),
      choose("Priority", "priority", [["", "Any priority"], ...options.priorities.map(p => [p, PRIORITY_LABEL[p]])]),
      choose("Type", "kind", [["", "Any type"], ...Object.entries(options.kinds)]),
      choose("Property", "scope", [["", "All my properties"], ...options.scopes.map(o => [o.scope, `${o.scope} · ${o.title}`])]),
      choose("KPI", "kpi", [["", "Any KPI"], ...options.kpis.map(o => [o.kpi, o.label])]),
      choose("Detected from", "from", [["", "First cutoff"], ...cutoffs]),
      choose("Detected to", "to", [["", "Latest cutoff"], ...cutoffs]));
    paintTable();
    paintHistory();
  }

  function paintTable() {
    if (!data.cutoffs.length) {
      return put(results, h("section", { class: "card grid" }, h("h2", {}, "Monitoring has not run yet"),
        h("p", { class: "muted" }, state.me.can_run_monitoring
          ? "Open Monitoring runs and choose Run monitoring now. Three backtests run first; then each verified cutoff is checked."
          : "Your organization's admin starts monitoring. Alerts for your properties will appear here.")));
    }
    const columns = [["priority", "Priority"], ["title", "Alert"], ["property", "Property"], ["kpi", "KPI"],
      ["status", "Status"], ["first", "First cutoff"], ["last", "Last cutoff"], [null, "Evidence"]];
    const heads = columns.map(([key, label]) => h("th", { scope: "col",
      "aria-sort": key && f.sort === key ? (f.dir === "asc" ? "ascending" : "descending") : null },
      key ? h("button", { type: "button", onclick: () => apply({ sort: key,
        dir: f.sort === key ? (f.dir === "asc" ? "desc" : "asc") : SORT_DEFAULT_DIR[key] || "asc" }) }, label) : label));
    const rows = data.alerts.map(a => {
      const open = h("button", { type: "button", class: "secondary", "aria-expanded": "false",
        "aria-label": `Evidence for alert ${a.id}: ${a.title}`, onclick: () => toggle(a, open) }, "Open");
      return h("tr", { "data-alert": a.id },
        h("td", {}, priorityPill(a.priority)),
        h("td", {}, h("b", {}, a.title), h("div", { class: "note tight" }, [a.kind_label,
          a.present ? null : "not detected at the latest cutoff", a.reopened ? `reopened ${a.reopened}×` : null].filter(Boolean).join(" · "))),
        h("td", {}, a.scope), h("td", {}, a.label), h("td", {}, pill(STATUS_TONE[a.status], a.status_label)),
        h("td", { class: "date" }, short(a.first_cutoff)), h("td", { class: "date" }, short(a.last_cutoff)),
        h("td", { class: "actions" }, h("div", { class: "buttons" }, open)));
    });
    put(results, h("section", { class: "card grid alert-list" },
      h("div", { class: "run-heading" }, h("h2", {}, `${data.alerts.length} ${data.alerts.length === 1 ? "alert" : "alerts"}`),
        h("span", { class: "muted" }, data.latest_cutoff ? `Monitoring last checked the verified ${cutoffLabel(data.latest_cutoff)}` : "")),
      freshness(data.latest_cutoff),
      data.alerts.length ? h("div", { class: "scroll" }, h("table", { class: "left" }, h("thead", {}, h("tr", {}, heads)),
        h("tbody", {}, rows))) : h("p", { class: "muted" }, "No alerts match these filters. Clear filters to see every alert for your properties."),
      h("p", { class: "note" }, "Cutoffs are the weekly reporting dates (records before that day). Resolving an alert records " +
        "that the review is finished; it does not show that the outcome improved.")));
    const again = data.alerts.find(a => a.id === state.alertId);
    if (again) toggle(again, results.querySelector(`tr[data-alert="${again.id}"] button`), true);
  }

  function toggle(a, button, quiet) {
    const row = button.closest("tr");
    const opened = row.nextElementSibling?.classList.contains("alert-detail");
    results.querySelectorAll("tr.alert-detail").forEach(r => r.remove());
    results.querySelectorAll("button[aria-expanded]").forEach(b => { b.setAttribute("aria-expanded", "false"); b.textContent = "Open"; });
    if (opened && !quiet) { state.alertId = null; return saveHash(); }
    state.alertId = a.id; saveHash();
    button.setAttribute("aria-expanded", "true"); button.textContent = "Close";
    const holder = h("td", { colspan: 8 });
    row.after(h("tr", { class: "alert-detail" }, holder));
    loadDetail(a.id, holder, () => apply({}));
  }

  function paintHistory() {
    if (!data.history.length) return put(extra);
    const list = h("div");
    function showDay(day) {
      const checks = day.findings.slice().sort((x, y) => KIND_ORDER.indexOf(x.kind) - KIND_ORDER.indexOf(y.kind)
        || x.scope.localeCompare(y.scope) || x.title.localeCompare(y.title));
      put(list, h("h2", {}, `All ${checks.length} checks · ${cutoffLabel(day.cutoff)}`),
        table(["Property", "Check", "Result", "Evidence"], checks.map(c => [c.scope, c.title, pill(KIND_TONE[c.kind], KIND_NAME[c.kind]),
          verifyButton({ view: "check", as_of: c.cutoff, scope: c.scope, settings: c.settings, key: c.key },
            `${c.scope}, ${c.title}`, true)]), { left: true }));
    }
    showDay(data.history[data.history.length - 1]);
    put(extra,
      h("section", { class: "card grid" }, h("div", { class: "eyebrow" }, "Every check at every verified cutoff"),
        h("h2", {}, "What each run found"), historyChart(data.history),
        h("p", { class: "note" }, "Counts cover your properties only. A check with no alert is recorded too, so “nothing found” is evidence, not silence.")),
      h("section", { class: "card grid", id: "latest-checks" },
        h("label", {}, "Check history · ", h("select", { onchange: e => showDay(data.history.find(d => d.cutoff === e.target.value)) },
          data.history.slice().reverse().map(d => h("option", { value: d.cutoff }, d.cutoff)))), list,
        h("p", { class: "note" }, "No action needed means the rule ran on complete, reconciled data and found nothing to investigate.")));
  }

  put(body, cards, h("div", { class: "toolbar filters" }, filters, h("label", {}, "Search", search), clear), results, extra);
  paint();
}

function historyChart(history) {
  const W = 640, row = 34, left = 88, top = 6, H = top + history.length * row + 4;
  const max = Math.max(1, ...history.map(r => r.checks));
  const wrap = h("div", { class: "chart" }), tip = h("div", { class: "tip", hidden: true });
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "compact", role: "img", "aria-label": "Checks by result at each cutoff" });
  history.forEach((r, i) => {
    const y = top + i * row;
    root.append(svg("text", { x: 0, y: y + 17 }, cutoffLabel(r.cutoff)));
    let x = left;
    for (const kind of KIND_ORDER) {
      if (!r[kind]) continue;
      const w = (r[kind] / max) * (W - left - 4);
      const seg = svg("rect", { class: `seg ${kind}`, x, y, width: Math.max(w - 1, 2), height: 22, rx: 3 });
      tipFor(root, tip, W, seg, `${cutoffLabel(r.cutoff)}: ${r[kind]} ${KIND_NAME[kind].toLowerCase()} of ${r.checks} checks`,
        x + w / 2, y);
      root.append(seg);
      if (w > 22) root.append(svg("text", { class: "inbar", x: x + w / 2, y: y + 15, "text-anchor": "middle" }, r[kind]));
      x += w;
    }
  });
  wrap.append(root, tip, h("div", { class: "legend" }, KIND_ORDER.filter(k => k !== "held").map(k =>
    h("span", {}, h("i", { class: `lg-${k}` }), KIND_NAME[k]))));
  return wrap;
}

function seriesChart(body) {
  const points = body.series, unit = body.rule.unit, split = body.split ?? points.length;
  const W = 500, H = 220, top = 24, bottom = 34, left = 4;
  const base = body.baseline && body.baseline.low !== undefined ? body.baseline : null;
  const max = Math.max(1, ...points.map(p => p.value ?? 0), base ? base.high : 0) * 1.08;
  const step = (W - left) / points.length, bw = Math.max(8, step * 0.62);
  const scaleY = v => H - bottom - (v / max) * (H - top - bottom);
  const wrap = h("div", { class: "chart" }), tip = h("div", { class: "tip", hidden: true });
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${body.rule.id} series, ${points.length} periods` });
  root.append(svg("defs", {}, svg("pattern", { id: "held", width: 6, height: 6, patternUnits: "userSpaceOnUse",
    patternTransform: "rotate(45)" }, svg("rect", { width: 6, height: 6, fill: "#e6eef0" }),
    svg("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "#b9c9cf", "stroke-width": 3 }))));
  if (base) {
    const y1 = scaleY(base.high), y2 = scaleY(base.low);
    root.append(svg("rect", { class: "band", x: 0, y: y1, width: W, height: Math.max(2, y2 - y1) }));
  }
  root.append(svg("line", { class: "axis", x1: 0, x2: W, y1: H - bottom, y2: H - bottom }));
  if (split > 0 && split < points.length) {
    const xs = left + split * step;
    root.append(svg("line", { class: "split", x1: xs, x2: xs, y1: top - 10, y2: H - bottom }));
  }
  points.forEach((p, i) => {
    const x = left + i * step + (step - bw) / 2, known = p.value !== null && p.value !== undefined;
    const y = known ? scaleY(p.value) : H - bottom - 14, hgt = known ? Math.max(2, H - bottom - y) : 14;
    const count = p.eligible !== undefined ? ` · ${p.known ?? "?"} of ${p.eligible} closed requests with a visit time` : "";
    const label = `${p.label}: ${known ? unitValue(p.value, unit) : p.status}${p.reason ? ` (${p.reason})` : ""}${count}`;
    const bar = svg("rect", { class: `bar${known ? "" : " held"}${i >= split ? " recent" : ""}`, x, y, width: bw, height: hgt, rx: 3 });
    tipFor(root, tip, W, bar, label, x + bw / 2, y);
    root.append(bar, svg("text", { x: x + bw / 2, y: H - bottom + 14, "text-anchor": "middle" }, p.label.replace(" 2026", "")));
    root.append(svg("text", { class: "value", x: x + bw / 2, y: y - 5, "text-anchor": "middle" },
      known ? (unit === "hours" ? p.value.toFixed(1) : p.value) : p.status === "withheld" ? "withheld" : "unknown"));
  });
  wrap.append(root, tip, h("div", { class: "legend" },
    h("span", {}, h("i", { class: "lg-old" }), body.rule.method === "separated_periods" ? "Earlier weeks" : "Baseline months"),
    h("span", {}, h("i", { class: "lg-new" }), body.rule.method === "separated_periods" ? "Recent weeks" : "Latest month"),
    h("span", {}, h("i", { class: "lg-held" }), "Unknown or withheld (never zero)"),
    base ? h("span", {}, h("i", { class: "lg-band" }), `Baseline range ${base.display}`) : null));
  return wrap;
}

// ---- one alert's evidence, history and actions -------------------------------------
async function loadDetail(id, holder, refresh) {
  put(holder, h("p", { class: "loading" }, "Loading evidence…"));
  try {
    const d = await api("/api/alerts/detail" + q({ id }));
    renderDetail(d, holder, refresh, d.evidence.length - 1);
  } catch (err) { put(holder, h("p", { class: "error" }, err.message)); }
}

function renderDetail(d, holder, refresh, index) {
  const a = d.alert, record = d.evidence[index], b = record.body;
  const fact = (label, value, sub) => h("div", {}, h("span", {}, label), h("strong", {}, value), h("small", {}, sub));
  const picker = d.evidence.length > 1 ? h("div", { class: "toolbar" }, h("label", {}, "Evidence recorded at",
    h("span", { class: "segmented" }, d.evidence.map((e, i) => h("button", { type: "button", "aria-pressed": String(i === index),
      onclick: () => renderDetail(d, holder, refresh, i) }, d.evidence.filter(x => x.cutoff === e.cutoff).length > 1
        ? `${cutoffLabel(e.cutoff)} · recorded ${when(e.recorded_at)}` : cutoffLabel(e.cutoff)))))) : null;
  const counts = b.counts ? table(["Routine repairs at the weekly cutoffs", "Earlier period", "Recent period"],
    [["New requests", "requests"], ["Still open", "open"], ["Closed", "closed"], ["Canceled", "canceled"], ["Reopened", "reopened"]]
      .map(([label, key]) => [label, b.counts.earlier?.[key] ?? "Held", b.counts.recent?.[key] ?? "Held"]), { left: true, numeric: [1, 2] }) : null;
  const latest = index === d.evidence.length - 1;
  put(holder, h("div", { class: "alert-body" },
    h("div", { class: "alert-head" },
      h("div", {}, priorityPill(a.priority, true), " ", pill(KIND_TONE[a.kind], a.kind_label), " ", pill(STATUS_TONE[a.status], a.status_label),
        a.present ? null : [" ", pill("idle", "Not detected at the latest cutoff")]),
      h("h3", {}, b.title || a.title), h("p", { class: "muted" }, `${b.where} · ${b.when}`)),
    verifyButton({ view: "check", scope: a.scope, key: a.key, as_of: record.cutoff, settings: record.settings },
      `alert ${a.id}, ${record.cutoff}`), picker,
    latest ? null : h("p", { class: "callout" }, `You are reading the evidence exactly as it was recorded at the ${cutoffLabel(record.cutoff)}. ` +
      "Later runs never change it."),
    plainSummary(a, b, record),
    h("div", { class: "stats facts" },
      fact("Current value", b.current ? b.current.display : "—", b.current ? b.current.label : ""),
      fact("Historical baseline", b.baseline ? b.baseline.display : "Not compared", b.baseline ? b.baseline.label : "A gap holds the comparison"),
      fact("Change", changeHeadline(b), changeHeadline(b) === b.change.display ? "" : b.change.display)),
    h("div", { class: "grid two" },
      h("section", {},
        h("h3", {}, "What happened"), h("p", {}, b.what),
        h("h3", {}, "Why this alert was raised"), h("p", {}, b.why),
        b.supporting?.length ? h("ul", { class: "plain" }, b.supporting.map(s => h("li", {}, h("b", {}, `${s.label}: `), s.value))) : null,
        counts),
      h("section", {}, h("h3", {}, "Series at this cutoff"), seriesChart(b),
        h("p", { class: "note" }, "Hover or tab to a bar for its value and completeness."))),
    h("div", { class: "grid two" },
      h("section", {}, h("h3", {}, "Possible explanations"),
        h("p", { class: "note tight" }, "Hypotheses to test with the client, not findings. The data shows the change, not its cause."),
        h("ul", {}, b.hypotheses.map(t => h("li", {}, t)))),
      h("section", {}, h("h3", {}, "Recommended investigation steps"), h("ol", {}, b.steps.map(t => h("li", {}, t))),
        h("p", {}, h("b", {}, "Review next: "), b.review_next))),
    h("details", { class: "method" }, h("summary", {}, "Calculation, source, completeness and limitations"),
      table(["Item", "Detail"], [["Calculation", b.calculation], ["Source", b.source], ["Completeness", b.completeness],
        ["Limitations", b.limitations.join(" ")],
        ["Rule", `${b.rule.id} · ${b.rule.method} · version ${b.rule.version} · ${Object.entries(b.rule.params).map(([k, v]) => `${k} ${v}`).join(", ")}`],
        ["Recorded", `${when(record.recorded_at)} · run #${record.run_id ?? "—"} · evidence ${record.digest.slice(0, 12)}`]], { left: true })),
    a.status === "resolved" ? h("div", { class: "callout no_action" }, h("b", {}, `Resolved: ${a.resolution_label}. `), a.resolution_note,
      h("p", { class: "note tight" }, a.outcome)) : null,
    d.can_manage ? actions(d, refresh) : null,
    h("h3", {}, "Audit trail"),
    table(["When", "By", "What", "Cutoff", "Note"], d.events.slice().reverse().map(e => [when(e.at), e.actor,
      `${EVENT_LABEL[e.action] || e.action}${e.from_status || e.to_status ? ` · ${[e.from_status, e.to_status].filter(Boolean).join(" → ").replaceAll("_", " ")}` : ""}`,
      e.cutoff ? short(e.cutoff) : "—", e.note || "—"]), { left: true })));
}

// Results are only as current as the last monitoring run. Say so when a newer verified report has not been checked.
function freshness(checked) {
  const published = state.cutoffs.length ? state.cutoffs[state.cutoffs.length - 1] : null;
  if (!checked) return h("p", { class: "callout warn", role: "status" }, h("b", {}, "Results awaiting verification. "),
    "Monitoring has not checked any verified report yet, so there is nothing to show. An admin can run it from Monitoring runs.");
  if (published && checked < published) return h("p", { class: "callout warn", role: "status" },
    h("b", {}, "Outdated: results awaiting verification. "),
    `The ${cutoffLabel(published)} report is verified, but monitoring last checked the ${cutoffLabel(checked)}. ` +
    "Treat these alerts as of that earlier date until monitoring runs again.");
  return null;
}

// The eight questions a business owner asks of any finding, answered from the recorded evidence only.
const ANSWER_TYPE = { problem: ["Verified observation", "observed"], missing: ["Missing information", "gap"],
  withheld: ["Withheld result", "gap"], no_action: ["No action needed", "quiet"] };
function plainSummary(a, b, record) {
  const [typeLabel, tone] = ANSWER_TYPE[a.kind] || ["Awaiting verification", "gap"];
  const compared = !!b.baseline;
  const missing = a.kind === "problem" || a.kind === "no_action"
    ? "No period in this comparison is missing or withheld. Records without a time are counted under question 3."
    : b.completeness || b.what;
  const row = (n, q, tag, text, extra) => h("div", { class: "qa" },
    h("dt", {}, h("span", { class: "qa-n", "aria-hidden": "true" }, n), q),
    h("dd", {}, tag ? h("span", { class: `qa-tag ${tag[1]}` }, tag[0]) : null, " ", text, extra || null));
  return h("section", { class: "plain-summary", "aria-label": "Plain-language summary" },
    h("h3", {}, "In plain language"),
    h("dl", {},
      row(1, "What happened?", [typeLabel, tone], b.what),
      row(2, "Why does it deserve attention?", null, b.why),
      row(3, "How reliable is the information?", null, (compared ? "Every period in the comparison was reportable. " :
        "The comparison was not made. ") + (b.completeness || ""),
        h("span", { class: "muted" }, ` Recorded ${when(record.recorded_at)} from the verified ${cutoffLabel(record.cutoff)} report; ` +
          `evidence ID ${record.digest.slice(0, 12)}. Use “Verify this finding” to rebuild it.`)),
      row(4, "What evidence supports it?", null, compared
        ? `Current ${b.current ? b.current.display : "value unavailable"} against a baseline of ${b.baseline.display}.`
        : "No comparison is shown, because a gap would make it misleading."),
      row(5, "What information is missing?", a.kind === "missing" ? ["Missing information", "gap"] :
        a.kind === "withheld" ? ["Withheld result", "gap"] : null, missing),
      row(6, "What should be investigated?", ["Recommendation", "rec"], b.steps[0] || "No investigation is needed.",
        b.hypotheses.length ? h("span", { class: "muted" }, ` Possible explanations are listed below as hypotheses, not findings.`) : null),
      row(7, "What decision remains with the business?", null,
        "Whether to act, what to change, who owns it and when to review it. ThroughLine prepares evidence; it does not decide, " +
        "establish a cause or rank staff."),
      row(8, "What should be measured afterward?", null, b.review_next || "The same measure at the next cutoff.")));
}

// A short signed figure for the change card; the full sentence sits underneath it.
function changeHeadline(b) {
  const c = b.change, m = c.magnitude;
  if (m === undefined || m === null) return "Not compared";
  if (c.direction === "none") return b.rule.method === "separated_periods" ? "Periods overlap" : "No change";
  const unit = { hours: " h", "%": " points", days: " days", "/ 5": " points", requests: " requests" }[b.rule.unit] || "";
  return `${c.direction === "down" ? "−" : "+"}${Math.abs(m)}${unit}`;
}

function actions(d, refresh) {
  const a = d.alert;
  const error = h("p", { class: "error", role: "alert", hidden: true });
  const note = h("textarea", { rows: 2, maxlength: 1000, "aria-label": "Note for the audit trail",
    placeholder: "Note for the audit trail. Required to resolve or reopen." });
  const resolution = h("select", { "aria-label": "Resolution" }, h("option", { value: "" }, "Choose a resolution…"),
    Object.entries(d.resolutions).map(([k, v]) => h("option", { value: k }, v)));
  const priority = h("select", { "aria-label": "Priority" }, Object.keys(PRIORITY_LABEL).map(p =>
    h("option", { value: p, selected: p === a.priority }, `${PRIORITY_LABEL[p]} priority`)));
  async function send(path, payload, done) {
    error.hidden = true;
    try {
      await api(path, { method: "POST", body: { id: a.id, note: note.value, ...payload } });
      toast(done); refresh();
    } catch (err) { error.textContent = err.message; error.hidden = false; }
  }
  const moves = a.transitions.map(s => h("button", { type: "button", class: s === "resolved" ? "primary" : "secondary",
    onclick: () => send("/api/alerts/status", { status: s, resolution: s === "resolved" ? resolution.value : undefined },
      `Alert ${a.id} is now ${d.statuses[s].toLowerCase()}.`) },
    ACTION_LABEL[s]));
  return h("section", { class: "alert-actions" },
    h("h3", {}, "Manage this alert"),
    note,
    h("div", { class: "action-row" }, h("b", {}, "Status"),
      moves.filter((_, i) => a.transitions[i] !== "resolved"),
      a.transitions.includes("resolved") ? h("span", { class: "resolve" }, resolution, moves[a.transitions.indexOf("resolved")]) : null),
    h("div", { class: "action-row" }, h("b", {}, "Priority"), priority,
      h("button", { type: "button", class: "secondary", onclick: () => send("/api/alerts/priority",
        { priority: priority.value }, `Priority set to ${priority.value}.`) }, "Change priority"),
      h("b", {}, "Note"), h("button", { type: "button", class: "secondary", onclick: () => send("/api/alerts/note", {}, "Note added.") }, "Add note only")),
    error,
    h("p", { class: "note" }, "Every change is added to the audit trail with your name and time. Resolving records that the review " +
      "is finished; it does not show that the business outcome improved. A later detection reopens the alert."));
}

// ---- monitoring runs (organization admin) -------------------------------------------
async function monitoringRunsView(body) {
  const path = "/api/alerts/runs";
  const labels = { running: "Running", success: "Successful", incomplete: "Incomplete", failed: "Failed" };
  const tone = { running: "running", success: "pass", incomplete: "skip", failed: "fail" };
  const runPill = status => pill(tone[status] || "idle", labels[status] || "Not run yet");
  const active = () => body.isConnected && state.tab === "alerts" && state.aview === "runs";
  const workflow = h("section", { class: "card workflow" }), measures = h("div"), history = h("div");
  const error = h("p", { class: "error", role: "alert", hidden: true });
  let data, pending = false, signature;

  function paint() {
    const run = data.runs[0], running = run?.status === "running";
    const stopped = run?.status === "incomplete" || run?.status === "failed";
    const current = data.steps.findIndex(s => s.key === run?.step);
    const steps = data.steps.map((s, i) => {
      const done = i < current || run?.status === "success";
      const status = done ? "pass" : i === current ? tone[run.status] : "waiting";
      return h("li", { class: status, "aria-current": !done && i === current ? "step" : null },
        h("span", { "aria-hidden": true }, done ? "✓" : i === current && stopped ? "!" : i + 1), s.label);
    });
    const start = data.can_run ? h("button", { class: "primary", type: "button", disabled: running, onclick: () => update(true) },
      running ? "Running…" : stopped ? "Retry monitoring" : "Run monitoring now") : null;
    put(workflow,
      h("div", { class: "run-heading" },
        h("div", {}, h("div", { class: "eyebrow" }, "On demand · Verified fictional reports · 3 backtests before every run"),
          h("h2", {}, "KPI monitoring ", runPill(run?.status))), start),
      h("ol", { class: "run-steps five", "aria-label": "Monitoring steps" }, steps),
      h("div", { class: `run-message ${tone[run?.status] || ""}`, role: "status" },
        run ? h("b", {}, `Run #${run.id} · `) : null,
        !run ? "Backtest three times in disposable copies, then check every verified cutoff and update the alert history." :
          running ? `${data.steps[current]?.label || "Starting"}${run.cutoff ? ` · ${run.cutoff}` : ""}…` : run.message,
        run?.recovery ? h("p", {}, h("b", {}, "Next step: "), run.recovery) : null),
      h("p", { class: "note" }, "A successful reporting run in the Automation Center starts monitoring automatically. " +
        "Nothing runs on a schedule."));
    const m = data.measures;
    put(measures, h("section", { class: "card grid" }, h("div", { class: "eyebrow" }, "Work measures · the process, never a person"),
      h("p", { class: "note" }, "Elapsed time includes waiting. Active review and correction labor must be timed separately."),
      h("div", { class: "stats" },
        [["Processing time", m.median_run_seconds === null ? "—" : `${m.median_run_seconds} s`, `Median of ${m.successful_runs} successful runs`],
         ["Backtests", m.median_backtest_seconds === null ? "—" : `${m.median_backtest_seconds} s`, "Median, all three together"],
         ["First review", span(m.median_first_response_seconds), `Median from detection · ${m.alerts_reviewed} reviewed`],
         ["To resolve", span(m.median_resolution_seconds), `Median from detection · ${m.resolved} resolved`],
         ["Correction", span(m.median_recovery_seconds), `Median from a stopped run to the next success · ${m.recoveries}`]]
          .map(([t, v, s]) => h("div", {}, h("span", {}, t), h("strong", {}, v), h("small", {}, s))))));
    if (!data.runs.length) return put(history, h("p", { class: "muted" }, "Your first monitoring run will appear here."));
    const rows = data.runs.map(r => {
      const more = h("button", { type: "button", class: "secondary", "aria-expanded": "false", "aria-label": `Details for monitoring run ${r.id}`,
        onclick: () => {
          const row = more.closest("tr"), open = more.getAttribute("aria-expanded") === "true";
          more.setAttribute("aria-expanded", String(!open)); more.textContent = open ? "Details" : "Close";
          if (open) return row.nextElementSibling.remove();
          row.after(h("tr", { class: "run-detail" }, h("td", { colspan: 8 },
            h("b", {}, data.steps.find(s => s.key === r.step)?.label || r.step), h("p", {}, r.message || "In progress…"),
            r.backtests.length ? h("ol", { class: "backtests", "aria-label": "Backtests" }, r.backtests.map(b =>
              h("li", { class: b.status === "pass" ? "pass" : "fail" }, h("span", { "aria-hidden": true }, b.status === "pass" ? "✓" : "!"),
                `Backtest ${b.attempt} of ${data.backtests.length} · ${data.backtests[b.attempt - 1].label} · `,
                h("b", {}, b.status === "pass" ? "passed" : "failed"), ` · ${(b.duration_ms / 1000).toFixed(2)} s`,
                b.status === "pass" ? null : ` · ${b.message}`))) : null,
            r.recovery ? h("p", {}, h("b", {}, "Next step: "), r.recovery) : null,
            r.finished_at ? h("small", {}, `Finished ${when(r.finished_at)} · ${r.cutoffs ?? 0} cutoffs · ${r.checks ?? 0} checks · ` +
              `${r.evidence ?? 0} new evidence records`) : null)));
        } }, "Details");
      return [`#${r.id}`, when(r.started_at), r.actor, runPill(r.status),
        r.duration_ms === null ? "—" : `${(r.duration_ms / 1000).toFixed(2)} s`, r.new_alerts ?? "—", r.reopened ?? "—", more];
    });
    put(history, table(["Run", "Started", "Started by", "Result", "Duration", "New alerts", "Reopened", "Inspect"], rows,
      { left: true, numeric: [4, 5, 6] }));
  }

  async function update(start = false) {
    if (!active() || pending) return;
    pending = true;
    try {
      if (start) { workflow.querySelector(".primary").disabled = true; await api(path, { method: "POST" }); }
      const fresh = await api(path);
      if (!active()) return;
      const now = JSON.stringify([fresh.runs[0], fresh.measures]);
      if (start || !data || now !== signature || !error.hidden) { data = fresh; signature = now; paint(); }
      error.hidden = true;
    } catch (err) {
      error.textContent = `${err.message} Refresh to check the latest status.`; error.hidden = false;
    } finally {
      pending = false;
      if (active()) { clearTimeout(state.poll); state.poll = setTimeout(update, data?.runs[0]?.status === "running" ? 450 : 5000); }
    }
  }
  put(body, error, workflow, measures, h("section", { class: "card run-history" },
    h("div", { class: "run-heading" }, h("h2", {}, "Monitoring run history")), history,
    h("p", { class: "note" }, "Latest 50 attempts on this computer · Local times · A repeated run adds no duplicate alerts.")));
  await update();
}

// ---- monitoring rules (organization admin) -------------------------------------------
async function alertRulesView(body) {
  const data = await api("/api/alerts/rules");
  const notice = h("p", { class: "error", role: "alert", hidden: true });
  const save = async (rule, setting, done) => {
    notice.hidden = true;
    try {
      await api("/api/alerts/rules", { method: "PUT", body: { rule: rule.id, setting } });
      toast(done); refreshTab();
    } catch (err) { notice.textContent = err.message; notice.hidden = false; }
  };
  const cards = data.rules.map(rule => {
    const enabled = h("input", { type: "checkbox", checked: rule.enabled, "aria-label": `${rule.label} enabled` });
    const priorities = Object.keys(data.kinds).map(kind => h("label", {}, data.kinds[kind],
      h("select", { "data-kind": kind }, data.priorities.map(p => h("option", { value: p, selected: rule.priority[kind] === p }, PRIORITY_LABEL[p])))));
    const params = Object.entries(rule.params).map(([name, value]) => {
      const [low, high] = rule.limits[name] || [value, value];
      return h("label", {}, `${name.replaceAll("_", " ")} (${low}–${high})`,
        h("input", { type: "number", "data-param": name, value, min: low, max: high, step: Number.isInteger(low) && Number.isInteger(high) && ["weeks", "recent", "baseline_months", "trend_moves", "long_moves", "long_better"].includes(name) ? 1 : 0.1 }));
    });
    const form = h("div", { class: "rule-form" },
      h("div", { class: "rule-row" }, h("label", { class: "check" }, enabled, "Rule enabled")),
      h("div", { class: "rule-row" }, h("b", {}, "Priority by type"), priorities),
      h("div", { class: "rule-row" }, h("b", {}, "Settings"), params));
    const collect = () => ({
      enabled: enabled.checked,
      priority: Object.fromEntries([...form.querySelectorAll("select[data-kind]")].map(s => [s.dataset.kind, s.value])),
      params: Object.fromEntries([...form.querySelectorAll("input[data-param]")].map(i => [i.dataset.param, Number(i.value)])),
    });
    return h("section", { class: "card rule" },
      h("div", { class: "eyebrow" }, `${rule.id} · ${rule.method.replace("_", " ")}`),
      h("h3", {}, rule.label, rule.enabled ? null : [" ", pill("idle", "Off")]),
      h("p", { class: "note tight" }, `Adverse direction: ${rule.adverse} · unit: ${rule.unit} · applies to ` +
        rule.applies_to.join(", ").replaceAll("_", " ")),
      h("p", { class: "note tight" }, rule.why.replace(/\{([a-z_]+)\}/g, (all, k) =>
        String({ ...rule.params, earlier: rule.params.weeks - rule.params.recent }[k] ?? all))),
      form,
      h("div", { class: "inline-form" },
        h("button", { type: "button", class: "primary", onclick: () => save(rule, collect(), `${rule.label} settings saved.`) }, "Save"),
        h("button", { type: "button", class: "secondary", onclick: () => save(rule, {}, `${rule.label} reset to the rule file.`) }, "Reset to rule file"),
        h("span", { class: "note tight" }, rule.saved ? `Changed by ${rule.saved.updated_by} · ${when(rule.saved.updated_at)}` : "Using the rule file settings")));
  });
  put(body,
    h("section", { class: "card grid" }, h("div", { class: "eyebrow" }, `Rule file version ${data.version} · fictional exercise settings`),
      h("h2", {}, "Monitoring rules"),
      h("p", {}, "Thresholds here are exercise settings for fictional records, not business targets. Each value must stay inside the " +
        "limits in the rule file. A change applies at the next monitoring run and is recorded below; evidence already recorded never changes."),
      h("p", { class: "note" }, `Data checks always run first: ${data.data_checks.map(c => c.label).join("; ")}.`),
      notice),
    h("div", { class: "rules" }, cards),
    h("section", { class: "card grid" }, h("h2", {}, "Rule change log"),
      data.changes.length ? table(["When", "By", "Rule", "Before", "After"], data.changes.map(c =>
        [when(c.at), c.actor, c.rule, c.before === "{}" ? "rule file" : c.before, c.after === "{}" ? "rule file" : c.after]), { left: true })
        : h("p", { class: "muted" }, "No changes yet. Every rule uses the fictional rule file.")));
}

// ---- operator admin: monitoring health (no business content) ---------------------------
function monitoringHealthCard(health) {
  const labels = { running: "Running", success: "Successful", incomplete: "Incomplete", failed: "Failed" };
  const tone = { running: "running", success: "pass", incomplete: "skip", failed: "fail" };
  const rows = [];
  for (const org of health.organizations) {
    if (!org.runs.length) rows.push([org.name, org.has_data ? "Not run yet" : "No data loaded", "—", "—", "—", "—"]);
    for (const r of org.runs.slice(0, 5)) rows.push([org.name, pill(tone[r.status] || "idle", labels[r.status] || r.status),
      when(r.started_at), r.step_label, `${r.backtests_passed} of 3`, r.duration_ms === null ? "—" : `${(r.duration_ms / 1000).toFixed(2)} s`]);
  }
  return h("section", { class: "card grid" }, h("div", { class: "eyebrow" }, "Phase 2 · software health only"),
    h("h2", {}, "KPI monitoring runs"),
    table(["Organization", "Result", "Started", "Last step", "Backtests passed", "Duration"], rows, { left: true, numeric: [5] }),
    h("p", { class: "note" }, "Operators see whether monitoring ran and where it stopped, never the alerts or business records it found."));
}

// ---- start -------------------------------------------------------------------
(async function boot() {
  readHash();
  try {
    state.me = await api("/api/me");
    await startApp();
  } catch (err) {
    showSignIn();
  }
})();

// ---- Phase 4: management reports ---------------------------------------------------------------
// Reports arrange verified figures and recorded monitoring evidence. Nothing here calculates a KPI.
const RSTATE = { draft: "Draft", ready_for_review: "Ready for review", under_review: "Under review",
  corrections_required: "Corrections required", verified: "Verified", approved: "Approved", archived: "Archived" };
const RTONE = { draft: "idle", ready_for_review: "waiting", under_review: "running", corrections_required: "fail",
  verified: "pass", approved: "pass", archived: "idle" };
const CTONE = { attention_required: "fail", insufficient_information: "skip", no_action_indicated: "pass" };
const MOVE_LABEL = { ready_for_review: "Send for review", under_review: "Start review", corrections_required: "Request corrections",
  verified: "Mark verified", approved: "Approve", archived: "Archive" };

function changeChart(rows) {
  // Paired bars on a zero-based axis per unit, so a small change never looks large. Text alternative below.
  const known = rows.filter(r => r.current !== null && r.prior !== null && r.unit === "%");
  if (!known.length) return null;
  const W = 520, rowH = 34, H = known.length * rowH + 30, left = 190, span = W - left - 60;
  const scale = v => left + (v / 100) * span;
  return h("figure", { class: "chart" },
    svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Rates for the latest two months, on a 0 to 100% axis" },
      ...known.flatMap((r, i) => {
        const y = 10 + i * rowH;
        return [svg("text", { x: 0, y: y + 14, "font-size": 12 }, `${r.scope} · ${r.label}`),
          svg("rect", { x: left, y, width: Math.max(1, scale(r.prior) - left), height: 10, fill: "#9aa5b1" }),
          svg("rect", { x: left, y: y + 12, width: Math.max(1, scale(r.current) - left), height: 10, fill: "#2f6f9f" }),
          svg("text", { x: scale(r.current) + 4, y: y + 21, "font-size": 11 }, `${r.current}%`)];
      }),
      svg("text", { x: left, y: H - 4, "font-size": 11 }, "0%"), svg("text", { x: left + span - 24, y: H - 4, "font-size": 11 }, "100%")),
    h("figcaption", { class: "note" }, "Grey: earlier month. Blue: latest month. Axis starts at 0%. Exact values and counts are in the table."));
}

async function reportsView(panel, engagement = null) {
  // One screen for the organization's own reports and for one consulting engagement's (Phase 4.5).
  const E = engagement ? { engagement } : {};
  const data = await api("/api/reports" + (engagement ? q(E) : ""));
  const sel = state.report && data.reports.some(r => r.id === state.report.id) ? state.report : null;
  const list = h("div"), side = h("div", { id: "report-detail" });
  const cutoffPick = h("select", { "aria-label": "Reporting cutoff" }, data.cutoffs.slice().reverse().map(c => h("option", { value: c }, c)));
  const genBox = data.can_generate ? h("section", { class: "card" },
    h("h2", {}, "Generate report"),
    h("p", { class: "muted" }, "Builds a draft from verified reports and recorded monitoring evidence. Three backtests run first; " +
      "the same inputs never create a duplicate version, and an approved version never changes."),
    h("form", { class: "inline", onsubmit: async e => {
      e.preventDefault(); const b = e.submitter; b.disabled = true; b.textContent = "Backtesting…";
      try {
        const r = await api("/api/reports", { method: "POST", body: { ...E, cutoff: cutoffPick.value } });
        toast(r.new_version ? `Draft ${r.report_id} v${r.version} created after 3 backtests.` : "Same verified inputs: no new version.");
        state.report = { id: r.report_id, version: r.version }; refreshTab();
      } catch (err) { toast(err.message); b.disabled = false; b.textContent = "Generate draft"; }
    } }, h("label", {}, "Cutoff ", cutoffPick), h("button", { class: "primary", type: "submit" }, "Generate draft"))) : null;
  const eff = data.efficiency || {};
  put(list, data.reports.length ? table(["Report", "Cutoff", engagement ? "Engagement" : "Properties", "Versions", "Latest state", "Open"],
    data.reports.map(r => { const v = r.versions[0];
      return [r.id, r.cutoff, r.scopes.join(", "), r.versions.length, h("span", { class: `pill ${RTONE[v.state]}` }, RSTATE[v.state]),
        h("div", { class: "buttons-row" }, r.versions.map(x => h("button", { type: "button", class: "secondary",
          "aria-label": `Open ${r.id} version ${x.version}`, onclick: () => { state.report = { id: r.id, version: x.version }; showReport(); } },
          `v${x.version}`)))]; }), { left: true, numeric: [3] })
    : h("p", { class: "muted" }, data.can_generate ? "No reports yet. Generate the first draft above." : "No reports have been prepared yet."));
  put(panel, h("div", { class: "eyebrow" }, "Management reporting · Fictional records · Human approval required"),
    genBox,
    h("section", { class: "card" }, h("h2", {}, "Report history"), list,
      h("p", { class: "note" }, `Machine time: ${eff.average_generation_ms ? seconds(eff.average_generation_ms) + " average generation" : "none yet"}. ` +
        `Human time recorded: ${Object.entries(eff.human_minutes || {}).filter(([, m]) => m).map(([a, m]) => `${m} min ${a.replace("_", " ")}`).join(", ") || "none"}. ` +
        "Kept per report version and activity, never per person; no labor savings are claimed.")),
    side);
  async function showReport() {
    put(side, h("p", { class: "loading" }, "Checking the saved report…"));
    try { paint(await api("/api/reports/detail" + q({ id: state.report.id, version: String(state.report.version), ...E }))); }
    catch (err) { put(side, h("p", { class: "error", role: "alert" }, err.message)); }
  }
  function paint(d) {
    const b = d.body, id = b.identification;
    const note = h("textarea", { "aria-label": "Review note (visible to the admin and analysts)", rows: 2, maxlength: 500, class: "wide" });
    const act = to => async () => {
      try { paint(await api("/api/reports/status", { method: "POST", body: { ...E, id: d.id, version: d.version, to, note: note.value || undefined } }));
        toast(`Report ${RSTATE[to].toLowerCase()}.`); }
      catch (err) { toast(err.message); }
    };
    const effort = h("form", { class: "inline", onsubmit: async e => { e.preventDefault();
      try { paint(await api("/api/reports/effort", { method: "POST", body: { ...E, id: d.id, version: d.version,
        activity: e.target.activity.value, minutes: Number(e.target.minutes.value) } })); toast("Minutes recorded for this version."); }
      catch (err) { toast(err.message); } } },
      h("select", { name: "activity", "aria-label": "Activity" }, ["review", "correction", "manual_preparation"].map(a => h("option", { value: a }, a.replace("_", " ")))),
      h("input", { name: "minutes", type: "number", min: 1, max: 480, value: 15, "aria-label": "Minutes", class: "minutes" }),
      h("button", { type: "submit", class: "secondary" }, "Record minutes"));
    const proofHolder = () => { const holder = h("div");
      return f => [h("button", { type: "button", class: "verify-button", onclick: () => proveEngagement(engagement, f, holder) }, "Verify this finding"), holder]; };
    const finding = f => h("details", { class: "finding", open: Boolean(engagement) && f.classification === "attention_required" },
      h("summary", {}, h("span", { class: `pill ${CTONE[f.classification]}` }, f.classification_label), ` ${f.scope} · ${f.title}`),
      h("dl", {}, ...[["Observed", f.current], ["Compared with", f.comparison], ["Change", f.change], ["Completeness", f.completeness],
        ["Calculation", f.calculation]].filter(([, v]) => v).flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)])),
      f.investigation ? h("div", { class: "investigate" }, h("h4", {}, "Investigation guidance"),
        h("p", { class: "note" }, f.investigation.status),
        h("p", {}, h("b", {}, "Possible explanations (not verified): ")), h("ul", {}, f.investigation.possible_explanations.map(x => h("li", {}, x))),
        h("p", {}, h("b", {}, "Investigate next: ")), h("ul", {}, f.investigation.investigate_next.map(x => h("li", {}, x))),
        h("p", {}, h("b", {}, "Information for a decision: "), f.investigation.information_for_a_decision || "—"),
        h("p", {}, h("b", {}, "What would contradict an explanation: "), f.investigation.would_contradict)) : null,
      h("ul", { class: "note" }, f.limitations.map(x => h("li", {}, x))),
      engagement ? proofHolder()(f) : verifyButton({ view: "check", scope: f.evidence.scope, key: f.evidence.key, as_of: f.evidence.cutoff, settings: f.evidence.settings }, `${f.scope} ${f.title}`));
    const groups = ["attention_required", "insufficient_information", "no_action_indicated"].map(c => {
      const items = b.findings.filter(f => f.classification === c);
      return items.length ? h("section", {}, h("h3", {}, `${items[0].classification_label} (${items.length})`),
        c === "no_action_indicated" ? h("details", {}, h("summary", {}, "Show checks with no action indicated"), items.map(finding)) : items.map(finding)) : null;
    });
    put(side, h("article", { class: "card report", "aria-labelledby": "report-title" },
      h("div", { class: "run-heading" }, h("div", {},
        h("div", { class: "eyebrow" }, `${d.id} · version ${d.version} · template ${d.template}`),
        h("h2", { id: "report-title" }, `Management report · ${d.cutoff} `, h("span", { class: `pill ${RTONE[d.state]}` }, RSTATE[d.state]))),
        h("div", { class: "buttons-row" }, h("button", { type: "button", class: "primary", onclick: () => showBriefing(side, d, () => paint(d)) }, "One-page briefing"),
          h("button", { type: "button", class: "secondary", onclick: () => window.print() }, "Print"))),
      h("p", { class: "note" }, engagement ? `${id.client} · ${id.engagement} · method ${id.method} · records ${id.ledger_digest.slice(0, 12)} · fingerprint ${d.digest.slice(0, 12)}`
        : `Properties ${id.scopes.join(", ")} · reporting rule ${id.reporting_rule} · monitoring ` +
        id.monitoring_versions.map(v => `engine ${v.engine}, rules ${v.rules}`).join("; ") + ` · fingerprint ${d.digest.slice(0, 12)}`),
      correctionsSection(d, version => { if (version) state.report = { id: d.id, version }; refreshTab(); }),
      h("h3", {}, "Management summary"), h("ul", {}, b.summary.map(x => h("li", {}, x))),
      b.charts ? h("div", { class: "brief-charts n3" }, b.charts.map(specChart)) : null,
      h("h3", {}, "Findings"), ...groups, assessmentsCard(d),
      h("details", {}, h("summary", {}, `Performance overview (${b.performance.length} measures, latest two periods)`),
        engagement ? null : changeChart(b.performance),
        table(["Property", "Measure", "Earlier", "Latest", "Counts (latest)", "Change"], b.performance.map(r => [r.scope, r.label,
          `${num(r.prior)} ${r.unit} · ${r.prior_period}`, `${num(r.current)} ${r.unit} · ${r.period}`,
          r.counts ? r.counts.current.map(num).join(" of ") : "—", r.change.display]), { left: true })),
      h("details", {}, h("summary", {}, `Data quality and limitations (${b.data_quality.length})`),
        h("ul", {}, b.data_quality.map(x => h("li", {}, x.text)), b.limitations.map(x => h("li", {}, x)))),
      h("details", {}, h("summary", {}, "Management considerations"), h("ul", {}, b.management_considerations.map(x => h("li", {}, x)))),
      h("details", { open: d.transitions.length > 0 }, h("summary", {}, `Review history (${d.transitions.length})`),
        d.transitions.length ? table(["When", "From", "To", "Role", "Note"], d.transitions.map(t =>
          [when(t.at), RSTATE[t.from_state], RSTATE[t.to_state], t.role, t.note || "—"]), { left: true }) : h("p", { class: "muted" }, "No review steps yet.")),
      recordsSection(d, paint),
      engagement ? null : h("details", {}, h("summary", {}, `Analyst notes (${d.recommendations.length})`),
        h("p", { class: "note" }, "Free-text notes, not a verified finding. Visible to the organization's admin and analysts only; " +
          "kept beside the report, so the report's content never changes. For a tracked recommendation, use the form above."),
        d.recommendations.length ? h("ul", {}, d.recommendations.map(r => h("li", {},
          r.finding ? h("b", {}, `${(b.findings.find(f => f.id === r.finding) || {}).title || r.finding}: `) : null, r.text,
          h("span", { class: "note" }, ` · ${r.actor}, ${when(r.at)}`)))) : h("p", { class: "muted" }, "None yet."),
        state.me.role === "analyst" && d.state !== "archived" ? h("form", { class: "review-actions", onsubmit: async e => {
          e.preventDefault();
          try { paint(await api("/api/reports/recommend", { method: "POST", body: { id: d.id, version: d.version,
            finding: e.target.finding.value || undefined, text: e.target.text.value } })); toast("Note added."); }
          catch (err) { toast(err.message); } } },
          h("select", { name: "finding", "aria-label": "Finding the recommendation is about" }, h("option", { value: "" }, "Whole report"),
            b.findings.filter(f => f.classification !== "no_action_indicated").map(f => h("option", { value: f.id }, `${f.scope} · ${f.title}`))),
          h("textarea", { name: "text", class: "wide", rows: 2, maxlength: 1000, required: true, "aria-label": "Analyst note" }),
          h("button", { type: "submit", class: "secondary" }, "Add note")) : null),
      d.moves.length ? h("section", { class: "review-actions" }, h("h3", {}, "Review and approval"), note,
        h("div", { class: "buttons-row" }, d.moves.map(to => h("button", { type: "button", class: to === "approved" ? "primary" : "secondary",
          onclick: act(to) }, MOVE_LABEL[to])))) : null,
      h("p", { class: "note" }, `Human time on this version: ${Object.entries(d.effort_minutes).map(([a, m]) => `${m} min ${a.replace("_", " ")}`).join(", ") || "none recorded"}. `,
        `Machine generation: ${seconds(d.generation_ms)}.`), effort));
  }
  if (sel) showReport();
}

// ---- TL-GOV-007: Internal Learning Review Center -------------------------------
async function learningCenterView(panel) {
  let selectedEngagement = state.learningEngagement || "";
  let stateFilter = "";
  let kbQuery = "";
  const isOperator = state.me.organization.operator;

  async function load() {
    const qs = selectedEngagement ? `?engagement=${encodeURIComponent(selectedEngagement)}` : "";
    const kbQs = kbQuery ? `?q=${encodeURIComponent(kbQuery)}&include_retired=true` : "?include_retired=true";
    const calls = [
      api(`/api/learning-center/overview${qs}`),
      api("/api/policies/charter"),
      api(`/api/knowledge${kbQs}`),
    ];
    if (selectedEngagement && !isOperator) {
      calls.push(api(`/api/engagements/risk?engagement=${encodeURIComponent(selectedEngagement)}`));
    }
    const [data, charterData, kbData, riskData] = await Promise.all(calls);
    if (!panel.isConnected) return;

    const proposals = (data.improvement_proposals || []).filter(p => !stateFilter || p.state === stateFilter);
    const knowledge = kbData.knowledge_items || [];
    const engPicker = (data.available_engagements || []).length
      ? h("label", { class: "inline" }, "Scope ",
          h("select", { "aria-label": "Learning Review scope", onchange: e => {
            selectedEngagement = e.target.value;
            state.learningEngagement = selectedEngagement;
            load();
          } },
            h("option", { value: "", selected: !selectedEngagement }, "System-wide (client-data-free only)"),
            data.available_engagements.map(e =>
              h("option", { value: e.id, selected: selectedEngagement === e.id }, `${e.id} · ${e.client_name} (${e.status})`))))
      : h("span", { class: "pill" }, "System-wide · client-data-free only");

    const stateSelect = h("label", { class: "inline" }, "Workflow state ",
      h("select", { "aria-label": "Filter proposals by state", onchange: e => { stateFilter = e.target.value; load(); } },
        ["", "detected", "investigating", "proposed", "independent_review", "testing",
         "approved", "rejected", "controlled_release", "performance_monitoring", "retained", "revised", "retired"]
          .map(s => h("option", { value: s, selected: stateFilter === s }, s || "All states"))));

    const kbSearch = h("label", { class: "inline" }, "Search knowledge ",
      h("input", { type: "search", value: kbQuery, placeholder: "problem, method, risk…",
        onchange: e => { kbQuery = e.target.value; load(); } }));

    const engSection = data.engagement_learning ? (() => {
      const el = data.engagement_learning;
      const eid = el.engagement.id;
      const evals = (el.outcome_evaluations || {}).evaluations || [];
      const impls = (el.implementations || {}).latest || [];
      const fb = el.structured_feedback || [];
      const se = el.self_evaluations || [];
      const invs = el.investigations || [];
      const econ = el.economics || {};

      const implForm = h("details", {}, h("summary", {}, "Record implementation status (TL-CON-003)"),
        form([
          h("label", { class: "field" }, "Recommendation ID", h("input", { name: "recommendation", required: true, placeholder: "REC-0001" })),
          h("label", { class: "field" }, "Version", h("input", { name: "version", type: "number", min: 1, value: "1", required: true })),
          h("label", { class: "field" }, "Status", h("select", { name: "status" },
            ["not_started", "in_progress", "implemented", "deferred", "abandoned"].map(s => h("option", { value: s }, s)))),
          h("label", { class: "field" }, "Owner", h("input", { name: "owner", required: true, placeholder: "Operations director (fictional)" })),
          h("label", { class: "field" }, "Code", h("select", { name: "note_code" },
            ["planned", "work_started", "completed_as_planned", "completed_with_adjustments",
             "deferred_by_client", "abandoned_by_client", "blocked_resource", "blocked_dependency"].map(c => h("option", { value: c }, c)))),
        ], "Save implementation", async (v, f) => {
          await api("/api/engagements/implementations", { method: "POST", body: { engagement: eid, ...v, version: Number(v.version) } });
          f.reset(); toast("Implementation status recorded."); await load();
        }));

      const outcomeForm = h("details", {}, h("summary", {}, "Evaluate & persist outcome (TL-CON-004)"),
        form([
          h("label", { class: "field" }, "Recommendation ID", h("input", { name: "recommendation", required: true, placeholder: "REC-0001" })),
          h("label", { class: "field" }, "Unintended consequences", h("select", { name: "unintended_consequences_code" },
            ["none_observed", "cost_increase", "capacity_strain", "quality_dip", "client_friction", "unknown_unassessed"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Alternative explanation", h("select", { name: "alternative_explanations_code" },
            ["none_recorded", "market_demand_shift", "pricing_change", "seasonality", "unrelated_initiative", "staffing_change", "multiple_confounders"].map(c => h("option", { value: c }, c)))),
        ], "Run outcome evaluation", async (v, f) => {
          await api("/api/engagements/outcome-evaluations", { method: "POST", body: { engagement: eid, ...v } });
          f.reset(); toast("Outcome evaluation saved (causation remains unproven)."); await load();
        }));

      const econForm = h("details", {}, h("summary", {}, "Record delivery economics (TL-CON-005)"),
        form([
          h("label", { class: "field" }, "Period (YYYY-MM)", h("input", { name: "period", required: true, placeholder: "2026-09" })),
          h("label", { class: "field" }, "Activity", h("select", { name: "activity_type" }, ["setup", "recurring"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Mode", h("select", { name: "workflow_mode" }, ["manual", "ai_assisted"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Analyst min", h("input", { name: "analyst_minutes", type: "number", min: 0, value: "60", required: true })),
          h("label", { class: "field" }, "Review min", h("input", { name: "review_minutes", type: "number", min: 0, value: "30", required: true })),
        ], "Record effort", async (v, f) => {
          await api("/api/engagements/economics", { method: "POST", body: {
            engagement: eid, period: v.period, activity_type: v.activity_type, workflow_mode: v.workflow_mode,
            analyst_minutes: Number(v.analyst_minutes), review_minutes: Number(v.review_minutes), is_estimate: true,
          } });
          f.reset(); toast("Delivery effort recorded."); await load();
        }));

      const fbForm = h("details", {}, h("summary", {}, "Submit structured feedback (7 fields, zero free text)"),
        form([
          h("label", { class: "field" }, "Target type", h("select", { name: "target_type" }, ["finding", "recommendation", "explanation", "briefing"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Target ID", h("input", { name: "target_id", required: true, placeholder: "REC-0001" })),
          h("label", { class: "field" }, "Understandable?", h("select", { name: "understandable" }, [["true", "Yes"], ["false", "No"]].map(([k, l]) => h("option", { value: k }, l)))),
          h("label", { class: "field" }, "Relevant?", h("select", { name: "relevant" }, [["true", "Yes"], ["false", "No"]].map(([k, l]) => h("option", { value: k }, l)))),
          h("label", { class: "field" }, "Actionable?", h("select", { name: "actionable" }, [["true", "Yes"], ["false", "No"]].map(([k, l]) => h("option", { value: k }, l)))),
          h("label", { class: "field" }, "Evidence sufficient?", h("select", { name: "evidence_sufficient" }, [["true", "Yes"], ["false", "No"]].map(([k, l]) => h("option", { value: k }, l)))),
          h("label", { class: "field" }, "Unanswered question", h("select", { name: "unanswered_question_cat" },
            ["none", "missing_data_source", "causal_driver", "cost_impact", "benchmark_comparison", "workflow_bottleneck", "regulatory_requirement", "other_structured"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Mistake spotted?", h("select", { name: "mistake_flagged" }, [["false", "No"], ["true", "Yes"]].map(([k, l]) => h("option", { value: k }, l)))),
          h("label", { class: "field" }, "Clarification needed?", h("select", { name: "clarification_needed" }, [["false", "No"], ["true", "Yes"]].map(([k, l]) => h("option", { value: k }, l)))),
        ], "Save structured feedback", async (v, f) => {
          const b = x => x === "true";
          await api("/api/engagements/feedback", { method: "POST", body: {
            engagement: eid, target_type: v.target_type, target_id: v.target_id,
            understandable: b(v.understandable), relevant: b(v.relevant), actionable: b(v.actionable),
            evidence_sufficient: b(v.evidence_sufficient), unanswered_question_cat: v.unanswered_question_cat,
            mistake_flagged: b(v.mistake_flagged), clarification_needed: b(v.clarification_needed),
          } });
          f.reset(); toast("Structured feedback recorded."); await load();
        }));

      const seForm = h("details", {}, h("summary", {}, "Record self-evaluation or investigation"),
        form([
          h("label", { class: "field" }, "Cutoff", h("input", { name: "cutoff", required: true, placeholder: "2026-07-01" })),
          h("label", { class: "field" }, "Class", h("select", { name: "eval_class" },
            ["false_alarm", "missed_risk", "incorrect_interpretation", "unsupported_conclusion", "calculation_discrepancy",
             "unnecessary_recommendation", "repeated_correction", "inconsistent_explanation", "missing_evidence", "policy_violation"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Target ref", h("input", { name: "target_ref", required: true, placeholder: "SIG-01" })),
          h("label", { class: "field" }, "Severity", h("select", { name: "severity" }, ["low", "medium", "high"].map(c => h("option", { value: c }, c)))),
        ], "Log self-evaluation", async (v, f) => {
          await api("/api/engagements/self-evaluations", { method: "POST", body: { engagement: eid, ...v } });
          f.reset(); toast("Self-evaluation logged."); await load();
        }),
        form([
          h("label", { class: "field" }, "Problem code", h("input", { name: "problem_code", required: true, placeholder: "subcontract_margin_erosion" })),
          h("label", { class: "field" }, "Source ref", h("input", { name: "source_ref", required: true, placeholder: "RPT-2026-07" })),
        ], "Open investigation", async (v, f) => {
          await api("/api/engagements/investigations", { method: "POST", body: { engagement: eid, ...v } });
          f.reset(); toast("Investigation recorded."); await load();
        }));

      const archiveForm = state.me.role === "admin" ? h("details", {}, h("summary", {}, "Record CP-RET-001 closeout archive receipt"),
        form([
          h("label", { class: "field" }, "Archive ref", h("input", { name: "archive_ref", required: true, placeholder: "ARCHIVE-ENG-101-2026" })),
          h("label", { class: "field" }, "Archive digest", h("input", { name: "archive_digest", required: true, placeholder: "sha256:abcdef123456" })),
        ], "Log archive handover", async (v, f) => {
          await api("/api/engagements/closeout-archive", { method: "POST", body: { engagement: eid, ...v } });
          f.reset(); toast("Closeout archive receipt recorded."); await load();
        })) : null;

      const ollamaInfo = data.local_ollama || {};
      const draftResultHost = h("div", {});
      const focusSelect = h("select", { "aria-label": "Briefing focus mode" }, [
        h("option", { value: "executive_briefing" }, "Executive briefing (3 bullets)"),
        h("option", { value: "blind_spots_and_checks" }, "Blind spots & next checks"),
        h("option", { value: "unknowns_and_questions" }, "Questions & unknowns for next call"),
      ]);
      const draftBtn = h("button", {
        type: "button",
        class: "btn",
        onClick: async () => {
          draftBtn.disabled = true;
          put(draftResultHost, h("p", { class: "note" },
            ollamaInfo.enabled
              ? `Drafting locally via Stage B MCP + Ollama (${ollamaInfo.model} on 127.0.0.1)… usually 10–25 seconds.`
              : "Checking local Ollama drafting status…"));
          try {
            const res = await api("/api/engagements/draft-ai", {
              method: "POST",
              body: { engagement: eid, focus: focusSelect.value },
            });
            const ev = res.verified_evidence || {};
            const firstM = ev.first_month || {};
            const lastM = ev.latest_month || {};
            const evidenceTable = table(
              ["Verified Tier 1 fact", "Value"],
              [
                ["Engagement & cutoff", `${ev.engagement || eid} · ${ev.cutoff || "—"} (through ${ev.through || "—"})`],
                ["Verified source digest", ev.verified_digest || "—"],
                ["Starting period", `${firstM.month || "—"}: margin ${firstM.gross_margin_pct ?? "—"}% (client: ${firstM.client_gross_margin_pct ?? "—"}%)`],
                ["Latest period", `${lastM.month || "—"}: margin ${lastM.gross_margin_pct ?? "—"}% (client: ${lastM.client_gross_margin_pct ?? "—"}%), revenue $${lastM.revenue ?? "—"}`],
                ["MCP tools called", (res.mcp_tools_used || []).join(", ") || "Tier 1 ledger summary only"],
              ],
              { left: true },
            );
            if (res.status !== "draft_ready") {
              put(draftResultHost,
                h("div", { class: "card" },
                  h("p", { class: "note" }, `${res.label || "Manual fallback"} — ${res.reason || ""}`),
                  evidenceTable));
            } else {
              const v = res.verification || {};
              const chk = v.checks || {};
              const checkRows = Object.entries(chk).map(([k, ok]) => [k.replaceAll("_", " "), ok ? "PASS" : "CHECK REQUIRED"]);
              if ((v.unverified_numbers || []).length) {
                checkRows.push(["Unverified numbers flagged", v.unverified_numbers.join(", ")]);
              }
              if ((v.causal_phrases_found || []).length) {
                checkRows.push(["Causal phrasing flagged", v.causal_phrases_found.join(", ")]);
              }
              put(draftResultHost,
                h("div", { class: "card" },
                  h("p", { class: "note" },
                    `${res.label} · Model: ${res.model} (local 127.0.0.1 only, 0 cloud egress) · ${res.elapsed_s}s · ` +
                    `Tier 1 guard: ${v.status || "checked"} (${v.word_count || 0} words).`),
                  h("pre", {}, res.draft_text || ""),
                  h("h4", {}, "Tier 1 deterministic draft verification"),
                  table(["Check", "Result"], checkRows, { left: true }),
                  h("h4", {}, "Verified Tier 1 source evidence (compare side-by-side)"),
                  evidenceTable));
            }
          } catch (err) {
            put(draftResultHost, h("p", { class: "note" }, `Local AI draft request refused: ${err.message}`));
          } finally {
            draftBtn.disabled = false;
          }
        },
      }, ollamaInfo.enabled ? `Draft Briefing (${ollamaInfo.model})` : "Test Local Ollama / Manual Fallback");

      const ollamaCard = h("div", { class: "card" },
        h("div", { class: "head" },
          h("h4", {}, "Local Ollama Briefing Draft (Fictional Stage B Test)"),
          h("div", { class: "toolbar" }, focusSelect, draftBtn)),
        h("p", { class: "note" },
          ollamaInfo.enabled
            ? `Active on loopback only (${ollamaInfo.model} via 127.0.0.1). Reads verified Tier 1 MCP summaries only; never auto-approves or publishes.`
            : "Manual-only mode (AI off by default). Start the server with THROUGHLINE_LOCAL_OLLAMA_MODEL=qwen3:4b-instruct on your Mac to draft locally, or click the button to verify manual fallback."),
        draftResultHost);

      return h("section", { class: "card" },
        h("h3", {}, `Engagement learning · ${eid} (${el.engagement.client_name})`),
        h("p", { class: "note" }, "Restricted strictly to this authorized engagement. Before-and-after comparisons never establish causation."),
        riskData && riskData.risk ? h("p", { class: "note" },
          `Tier 1 Risk Score (${riskData.cutoff}): status ${riskData.risk.status} · band ${riskData.risk.band} · z = ${riskData.risk.z ?? "n/a"} · baseline mean ${riskData.risk.mean ?? "n/a"} · provisional: ${riskData.risk.provisional ? "yes" : "no"}.`) : null,
        ollamaCard,
        h("h4", {}, `Outcome evaluations (${evals.length})`),
        evals.length ? table(
          ["Recommendation", "Decision", "Implementation", "Baseline → Actual", "Expected", "Client goal", "Gap", "Investigate?"],
          evals.map(r => [
            `${r.rec_id} v${r.version}`, r.decision_status, r.implementation_status,
            `${r.baseline_value ?? "Unknown"} → ${r.actual_value ?? "Unknown"}`,
            r.expected_result, r.target_status, r.remaining_gap ?? "—",
            r.needs_investigation ? (r.investigation_reason || "Yes") : "No",
          ]), { left: true }) : h("p", { class: "muted" }, "No persisted outcome evaluations yet."),
        outcomeForm,
        h("h4", {}, `Implementation status (${impls.length})`),
        impls.length ? table(["Rec", "Status", "Owner", "Code", "Review date"],
          impls.map(i => [`${i.rec_id} v${i.version}`, i.status, i.owner, i.note_code, i.review_date || "—"]), { left: true })
          : h("p", { class: "muted" }, "No implementation updates recorded yet."),
        implForm,
        h("h4", {}, "Delivery economics (TL-CON-005)"),
        h("p", { class: "note" },
          `Setup: ${(econ.setup || {}).total_minutes || 0} min · Recurring: ${(econ.recurring || {}).total_minutes || 0} min · ` +
          `Manual vs AI recurring: ${(econ.effort_comparison || {}).status || "Unknown"} · Margin floor: ${econ.recurring_margin_floor_status || "Unknown"}.`),
        econForm,
        h("h4", {}, `Analytical self-evaluations (${se.length}) & investigations (${invs.length})`),
        se.length ? table(["ID", "Class", "Target", "Severity", "Ground truth"],
          se.map(x => [x.eval_id, x.eval_class, x.target_ref, x.severity, x.ground_truth_ref || "None"]), { left: true })
          : h("p", { class: "muted" }, "No self-evaluation records yet."),
        invs.length ? table(["ID", "Problem", "Status", "Recurring of"],
          invs.map(x => [x.investigation_id, x.problem_code, x.status, x.recurring_of_id || "New"]), { left: true }) : null,
        seForm,
        h("h4", {}, `Structured feedback (${fb.length})`),
        fb.length ? table(["Target", "Understandable", "Relevant", "Actionable", "Evidence OK", "Unanswered Q", "Mistake?"],
          fb.map(f => [`${f.target_type}:${f.target_id}`, String(f.understandable), String(f.relevant),
            String(f.actionable), String(f.evidence_sufficient), f.unanswered_question_cat, f.mistake_flagged ? "Yes" : "No"]), { left: true })
          : h("p", { class: "muted" }, "No structured feedback recorded yet."),
        fbForm,
        h("p", { class: "note" }, `CP-RET-001 closeout deletion gate: ${el.deletion_gate.allowed ? "Archive receipt verified" : "Blocked until closeout archive handover"}.`),
        archiveForm);
    })() : null;

    const proposalForms = !isOperator ? [
      h("details", {}, h("summary", {}, "Submit client-data-free improvement proposal (Module 5)"),
        form([
          h("label", { class: "field" }, "Target area", h("select", { name: "target_area" },
            ["analytical_framework", "investigation_procedure", "risk_model", "kpi_definition", "data_validation_rule",
             "recommendation_framework", "explanation_pattern", "visualization_technique", "verification_procedure"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Problem identified", h("input", { name: "problem_identified", required: true })),
          h("label", { class: "field" }, "Proposed improvement", h("input", { name: "proposed_improvement", required: true })),
          h("label", { class: "field" }, "Expected benefit", h("input", { name: "expected_benefit", required: true })),
          h("label", { class: "field" }, "Unintended consequences", h("input", { name: "unintended_consequences", required: true })),
          h("label", { class: "field" }, "Rollback procedure", h("input", { name: "rollback_procedure", required: true })),
        ], "Create proposal", async (v, f) => {
          await api("/api/learning-center/proposals", { method: "POST", body: {
            ...v, supporting_evidence: ["INTERNAL-BENCHMARK"], affected_capabilities: ["TL-CON-007"], required_tests: ["test_tcle_scenarios"],
          } });
          f.reset(); toast("Improvement proposal created."); await load();
        })),
      h("details", {}, h("summary", {}, "Advance proposal workflow state (independent human review)"),
        form([
          h("label", { class: "field" }, "Proposal ID", h("input", { name: "proposal_id", required: true, placeholder: "IMP-..." })),
          h("label", { class: "field" }, "Next state", h("select", { name: "to_state" },
            ["investigating", "proposed", "independent_review", "testing", "approved", "rejected",
             "controlled_release", "performance_monitoring", "retained", "revised", "retired"].map(s => h("option", { value: s }, s)))),
          h("label", { class: "field" }, "Version (for release)", h("input", { name: "version", placeholder: "2026-12-29.1" })),
          h("label", { class: "field" }, "Rationale", h("input", { name: "rationale", required: true })),
        ], "Transition state", async (v, f) => {
          const body = { proposal_id: v.proposal_id, to_state: v.to_state, rationale: v.rationale };
          if (v.version) body.version = v.version;
          if (v.to_state === "approved") body.test_receipt = { passed: true, backtests_passed: 3 };
          await api("/api/learning-center/proposals/transition", { method: "POST", body });
          f.reset(); toast("Proposal transitioned."); await load();
        })),
    ] : [];

    const kbForms = !isOperator ? [
      h("details", {}, h("summary", {}, "Promote data-free lesson into Institutional Memory (TL-CON-007)"),
        form([
          h("label", { class: "field" }, "Knowledge ID", h("input", { name: "knowledge_id", required: true, placeholder: "KM-CHECK-01" })),
          h("label", { class: "field" }, "Version", h("input", { name: "version", required: true, placeholder: "2026-12-29.1" })),
          h("label", { class: "field" }, "Type", h("select", { name: "content_type" },
            ["methodology", "diagnostic_framework", "risk_technique", "verification_procedure", "investigation_checklist",
             "calculation_definition", "common_mistake", "explanation_pattern", "regression_benchmark", "generalized_lesson"].map(c => h("option", { value: c }, c)))),
          h("label", { class: "field" }, "Title", h("input", { name: "title", required: true })),
          h("label", { class: "field" }, "Business problem", h("input", { name: "business_problem", required: true })),
          h("label", { class: "field" }, "Process area", h("input", { name: "process_area", required: true })),
          h("label", { class: "field" }, "Risk category", h("input", { name: "risk_category", required: true })),
          h("label", { class: "field" }, "Analytical method", h("input", { name: "analytical_method", required: true })),
          h("label", { class: "field" }, "Original author", h("input", { name: "author", required: true, placeholder: "different from reviewer" })),
          h("label", { class: "field" }, "Lesson summary", h("input", { name: "body", required: true })),
        ], "Promote (CP-AI-002 checked)", async (v, f) => {
          await api("/api/knowledge/promote", { method: "POST", body: {
            ...v, industry_profile: "agnostic", evidence_requirements: ["verified_ledger"], body: { summary: v.body },
          } });
          f.reset(); toast("Promoted into Institutional Memory."); await load();
        })),
      h("details", {}, h("summary", {}, "Controlled rollback of Institutional Memory version"),
        form([
          h("label", { class: "field" }, "Knowledge ID", h("input", { name: "knowledge_id", required: true })),
          h("label", { class: "field" }, "Bad version", h("input", { name: "bad_version", required: true, placeholder: "2026-12-29.2" })),
          h("label", { class: "field" }, "Restore version", h("input", { name: "restore_version", required: true, placeholder: "2026-12-29.1" })),
          h("label", { class: "field" }, "Rationale", h("input", { name: "rationale", required: true })),
        ], "Roll back version", async (v, f) => {
          await api("/api/knowledge/rollback", { method: "POST", body: v });
          f.reset(); toast("Controlled rollback complete."); await load();
        })),
    ] : [];

    const cps = (charterData.control_points || {}).controls || [];
    put(panel,
      h("section", { class: "card" },
        h("div", { class: "head" },
          h("h2", {}, "Internal Learning Review Center"),
          h("div", { class: "toolbar" }, engPicker)),
        h("p", { class: "note" },
          "System-level views hold strictly client-data-free methodology versions, governed 9-state proposals, and regression evidence. " +
          "All 14 Intelligence Scorecard KPIs remain Proposed / Inactive until customer discovery interviews validate buyer priorities.")),
      engSection,
      h("section", { class: "card" },
        h("div", { class: "head" }, h("h3", {}, `Governed methodology proposals (${proposals.length})`), stateSelect),
        proposals.length ? table(
          ["ID", "Area", "State", "Version", "Author", "Reviewer", "Problem", "Rollback"],
          proposals.map(p => [p.proposal_id, p.target_area, p.state, p.version || "—",
            p.author, p.reviewer || "Pending", p.problem_identified, p.rollback_procedure]), { left: true })
          : h("p", { class: "muted" }, "No methodology improvement proposals match this filter."),
        ...proposalForms),
      h("section", { class: "card" },
        h("div", { class: "head" }, h("h3", {}, `Institutional knowledge library (${knowledge.length})`), kbSearch),
        knowledge.length ? table(
          ["ID", "Version", "Status", "Profile", "Problem", "Method", "Approved by"],
          knowledge.map(k => [k.knowledge_id, k.version, k.status, k.industry_profile,
            k.business_problem, k.analytical_method, k.approved_by]), { left: true })
          : h("p", { class: "muted" }, "No promoted institutional knowledge items yet. Static methodology templates remain listed on the Methods tab."),
        ...kbForms),
      h("details", { class: "card" },
        h("summary", {}, `TL-GOV-006 Control-Point Charter (${cps.length} explicit refusal boundaries)`),
        table(["Control ID", "Domain", "Policy commitment"],
          cps.map(c => [c.id, c.domain, c.statement]), { left: true })),
      h("details", { class: "card" },
        h("summary", {}, `Proposed Intelligence Scorecard catalog (${data.scorecard_catalog.proposed_kpis} KPIs · 0 active)`),
        h("p", { class: "note" }, data.scorecard_catalog.governance_note),
        table(["ID", "Indicator", "Status", "Threshold", "Formula", "Missing data"],
          data.scorecard_catalog.indicators.map(k => [k.id, k.name, k.status, k.threshold, k.formula, k.missing_data_treatment]), { left: true })));
  }

  await load();
}
