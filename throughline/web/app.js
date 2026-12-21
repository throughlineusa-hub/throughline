// ThroughLine fictional workspace. Plain JavaScript, no outside libraries, nothing loaded from the internet.
// Every figure comes from the local server, which already filtered it to the signed-in user's properties.
"use strict";

const STAGES = {
  response: "Request → acknowledgment", assignment: "Request → assignment",
  first_visit: "Assignment → first visit", after_visit: "First visit → closure", completion: "Request → closure",
};
const state = { me: null, tab: null, scope: null, mscope: null, stage: "first_visit", urgency: "routine",
                asOf: "", cutoffs: [], scopes: [], poll: null };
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
  if (response.status === 401 && path !== "/api/me") { state.me = null; showSignIn("Your session ended. Sign in again."); }
  if (!response.ok) throw Object.assign(new Error(data.error || `request failed (${response.status})`), { status: response.status });
  return data;
}
const q = params => "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();

// ---- URL state so a view can be bookmarked or shared on this computer ----------
function saveHash() {
  const p = { tab: state.tab, scope: state.scope, mscope: state.mscope, stage: state.stage, urgency: state.urgency, as_of: state.asOf };
  history.replaceState(null, "", "#" + new URLSearchParams(Object.entries(p).filter(([, v]) => v)).toString());
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  for (const [k, key] of [["tab", "tab"], ["scope", "scope"], ["mscope", "mscope"], ["stage", "stage"], ["urgency", "urgency"], ["as_of", "asOf"]])
    if (p.get(k)) state[key] = p.get(k);
}

// ---- sign-in -----------------------------------------------------------------
async function showSignIn(message) {
  document.getElementById("who").hidden = true;
  put(main, h("p", { class: "loading" }, "Loading organizations…"));
  try {
    const [health, directory] = await Promise.all([api("/api/health"), api("/api/directory")]);
    const cards = directory.organizations.map(org => h("section", { class: `card org ${org.operator ? "operator" : "client"}` },
      h("div", { class: "eyebrow" }, org.operator ? "ThroughLine team" : "Client organization"),
      h("h2", {}, org.name),
      org.members.map(m => h("button", { class: "member", type: "button", onclick: () => signIn(m.id) },
        h("span", {}, m.name), h("span", { class: `badge ${m.role}${org.operator ? " operator" : ""}` }, m.role)))));
    put(main, 
      h("div", { class: "eyebrow" }, "Practice sign-in"),
      h("h1", {}, "Choose a fictional user"),
      h("p", { class: "muted" }, "Organizations have admins and employees. Employees see only the properties assigned to them; " +
        "an organization's admin sees all of its properties and manages assignments. ThroughLine operator admins see the auto-test issue reports."),
      message ? h("p", { class: "error" }, message) : null,
      health.data ? null : h("p", { class: "error" }, "No fictional batch yet. Run python3 -m throughline demo, then reload."),
      h("div", { class: "orgs" }, cards));
  } catch (err) {
    put(main, h("p", { class: "error" }, `Could not reach the local server: ${err.message}`));
  }
}

async function signIn(userId) {
  try {
    state.me = await api("/api/session", { method: "POST", body: { user: userId } });
    Object.assign(state, { tab: null, scope: null, mscope: null, asOf: "" });
    await startApp();
  } catch (err) { toast(err.message); }
}

async function signOut() {
  await api("/api/session", { method: "DELETE" }).catch(() => {});
  state.me = null; clearInterval(state.poll); history.replaceState(null, "", "#");
  showSignIn();
}

// ---- the signed-in workspace ---------------------------------------------------
function tabsFor(me) {
  const tabs = [];
  if (state.scopes.some(s => s.maintenance)) tabs.push(["maintenance", "Maintenance"]);
  if (state.scopes.length) tabs.push(["property", "Property measures"]);
  if (me.can_manage_members) tabs.push(["team", "Team and access"]);
  if (me.can_run_autotests) tabs.push(["issues", "Issues"]);
  return tabs;
}

async function startApp() {
  const me = state.me;
  const role = me.organization.operator ? "operator" : me.role;
  put(document.getElementById("who"), 
    h("span", {}, `${me.name} · ${me.organization.name}`), h("span", { class: `badge ${role}` }, me.role),
    h("button", { type: "button", onclick: signOut }, "Sign out"));
  document.getElementById("who").hidden = false;
  const [scopes, cutoffs] = await Promise.all([api("/api/scopes"), api("/api/cutoffs")]);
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
      h("option", { value: "" }, "Latest batch"),
      state.cutoffs.map(d => h("option", { value: d, selected: d === state.asOf }, `Delivery before ${d}`)))) : null;
  const tabBar = h("div", { class: "tabs", role: "tablist" }, tabs.map(([id, label]) =>
    h("button", { class: "tab", role: "tab", type: "button", "aria-selected": String(id === state.tab),
                  onclick: () => { state.tab = id; render(); } }, label)));
  const empty = !tabs.length ? h("div", { class: "card", style: null },
    h("h2", {}, "No properties assigned yet"),
    h("p", { class: "muted" }, "Ask your organization's admin to assign properties to you. " +
      "Users in an organization without loaded data see nothing from other organizations, even with the same property code.")) : null;
  put(main, 
    h("div", { class: "eyebrow" }, me.organization.operator ? "ThroughLine operations" : me.organization.name),
    h("h1", {}, me.role === "admin" ? (me.organization.operator ? "Platform health" : "Organization overview") : "Your properties"),
    h("p", { class: "muted" }, me.scopes.length
      ? `You can see ${me.scopes.length} fictional ${me.scopes.length === 1 ? "property" : "properties"}: ${me.scopes.join(", ")}.`
      : (me.organization.operator ? "Operator accounts see platform checks, not client properties." : "")),
    state.tab === "issues" || state.tab === "team" ? null : h("div", { class: "toolbar" }, cutoff),
    tabs.length ? tabBar : null, empty, h("div", { id: "panel" }));
  refreshTab();
}

function refreshTab() {
  saveHash();
  clearInterval(state.poll);
  const panel = document.getElementById("panel");
  if (!panel) return;
  put(panel, h("p", { class: "loading" }, "Loading…"));
  const views = { maintenance: maintenanceView, property: propertyView, team: teamView, issues: issuesView };
  Promise.resolve()
    .then(() => (views[state.tab] || (() => put(panel, )))(panel))
    .then(saveHash)
    .catch(err => put(panel, h("p", { class: "error" }, err.message)));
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
          "The last four weeks are darker. Waits include weekends.")),
      h("section", { class: "card" },
        h("div", { class: "eyebrow" }, `Latest week · ${short(last.week)}`), h("h2", {}, "Time at each step"),
        table(["Interval", "Known", "Median h", "P90 h"], (data.latest_stages || []).map(r => r.status === "known"
          ? [r.label, `${r.known}/${r.eligible}`, num(r.median_hours), num(r.p90_hours)]
          : [r.label, cell(r.status === "withheld" ? "Withheld" : "Unknown"), cell("—"), cell("—")])),
        h("p", { class: "note" }, "Do not add the medians together. P90: 90% of known waits were at or below this."),
        review ? reviewBlock(review) : null)),
    h("section", { class: "card grid" },
      h("h2", {}, "Weekly status history"),
      sortable(["Week of", "New", "Closed", "Open", "Canceled", "Reopened", "Missing visit / closed", "Known waits", "Median h"],
        data.weeks.slice().reverse().map(r => [r.week, r.requests, r.closed, r.open, r.canceled, r.reopened,
          r.missing_visit === null ? cell("Withheld") : `${r.missing_visit}/${r.closed}`,
          r.interval && r.interval.status === "known" ? `${r.interval.known}/${r.interval.eligible}` : cell(r.interval ? r.interval.status : "Unknown"),
          r.interval && r.interval.median_hours !== null ? r.interval.median_hours : cell("—")])),
      h("p", { class: "note" }, "New = closed + open + canceled. Status is frozen at each weekly cutoff. " +
        "A missing visit time does not prove a visit was missed. This comparison cannot establish cause.")));
  put(panel, ...parts);
}

function reviewBlock(review) {
  const o = review.observation;
  return h("div", {},
    h("h3", { style: null }, "Should we follow up sooner?"),
    h("div", { class: `callout ${o.level}` }, o.text),
    h("p", { class: "note" }, `Reads sql/review.sql: the last eight routine weeks before ${review.stop_exclusive.slice(0, 10)}, closed requests only.`));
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
  return h("td", {}, typeof value === "number" ? value.toLocaleString() : value);
}
function table(headings, rows) {
  return h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, headings.map(t => h("th", { scope: "col" }, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, r.map(td))))));
}
function sortable(headings, rows) {
  const tbody = h("tbody");
  const keyOf = v => v && typeof v === "object" ? null : v;
  let sorted = { col: 0, dir: -1 };
  const ths = headings.map((t, i) => h("th", { scope: "col", "aria-sort": i === 0 ? "descending" : "none" },
    h("button", { type: "button", onclick: () => sortBy(i) }, t)));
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
  if (!state.scopes.some(s => s.scope === state.mscope)) state.mscope = state.scopes[0].scope;
  const data = await api("/api/monthly" + q({ scope: state.mscope, as_of: state.asOf }));
  const rows = data.rows;
  const picker = chips(state.scopes, state.mscope, s => { state.mscope = s; refreshTab(); },
    s => `${s.scope} · ${s.stock === null ? "common areas" : s.stock.toLocaleString() + " " + s.basis.replace("_", " ")}`);
  if (!rows.length) return put(panel, picker, h("div", { class: "card grid" }, h("p", { class: "muted" }, "No monthly totals for this cutoff yet.")));
  const area = rows[0].basis === "sq_ft";
  const unit = area ? "sq ft" : rows[0].basis === "homes" ? "homes" : rows[0].basis;
  const pct = v => v === null ? cell("Unknown") : `${v}%`;
  const parts = [picker,
    h("section", { class: "card grid" },
      h("div", { class: "eyebrow" }, `Month-end occupancy · ${unit}`),
      h("h2", {}, `${rows[0].month} to ${rows[rows.length - 1].month}`),
      occupancyBars(rows),
      table(["Month", area ? "Leased" : "Occupied", "Vacant", "Unknown", "Known / total", "Occupancy", "Vacancy"],
        rows.map(r => [r.month, num(r.occupied), num(r.vacant), num(r.unknown),
          r.stock === null ? cell("Unknown") : `${num(r.known)} / ${num(r.stock)}`, pct(r.occupancy_pct), pct(r.vacancy_pct)])),
      h("p", { class: "note" }, `Rates use known ${unit} only; unknown status is left out of both rates, not counted as vacant.`))];
  if (rows[0].expiring !== undefined && rows.some(r => r.rent_due_cents !== null || r.expiring !== null)) {
    parts.push(h("section", { class: "card grid" }, h("h2", {}, "Leasing, turnover, collection and resident experience"),
      table(["Month", "Renewed / eligible", "Renewal", "Turnover", "Ready days (n)", "Lease days (n)", "Rent due", "Collected", "Collection", "Mean score", "Replies / invited"],
        rows.map(r => [r.month,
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

// ---- organization admin: team and access ---------------------------------------
async function teamView(panel) {
  const data = await api("/api/org/members");
  const rows = data.members.map(m => {
    if (m.role === "admin") return h("tr", {}, h("td", {}, m.name), h("td", {}, h("span", { class: "badge" }, "admin")),
      h("td", { class: "unknown", colspan: 2 }, "Sees every property of the organization"));
    const boxes = data.properties.map(p => h("label", {}, h("input", { type: "checkbox", value: p, checked: m.scopes.includes(p) }), p));
    const holder = h("div", { class: "checks" }, boxes);
    const save = h("button", { class: "secondary", type: "button", onclick: async () => {
      const scopes = [...holder.querySelectorAll("input:checked")].map(i => i.value);
      save.disabled = true;
      try { const u = await api("/api/org/members", { method: "PUT", body: { user: m.id, scopes } });
            toast(`${u.name} now sees ${u.scopes.join(", ") || "no properties"}`); }
      catch (err) { toast(err.message); } finally { save.disabled = false; }
    } }, "Save");
    return h("tr", {}, h("td", {}, m.name), h("td", {}, h("span", { class: "badge employee" }, "employee")), h("td", { style: null }, holder), h("td", {}, save));
  });
  put(panel, h("section", { class: "card grid" },
    h("h2", {}, `Who sees what · ${data.organization}`),
    h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["Member", "Role", "Properties", ""].map(t => h("th", { scope: "col" }, t)))),
      h("tbody", {}, rows))),
    h("p", { class: "note" }, `${data.note} The server enforces these assignments on every request. ` +
      "This workspace measures process steps, never individual staff performance.")));
}

// ---- operator admin: issues ----------------------------------------------------
async function issuesView(panel) {
  const [list, latest] = await Promise.all([api("/api/admin/reports"), api("/api/admin/reports/latest").catch(() => null)]);
  const job = list.job;
  const run = h("button", { class: "primary", type: "button", disabled: job.running, onclick: async () => {
    run.disabled = true;
    try { await api("/api/admin/autotest", { method: "POST" }); toast("Auto-tests started. This takes about a minute."); refreshTab(); }
    catch (err) { toast(err.message); run.disabled = false; }
  } }, job.running ? "Running…" : "Run auto-tests now");
  const status = job.running ? h("span", { class: "pill running" }, `running since ${job.started_at.slice(11, 19)} UTC`)
    : job.status ? h("span", { class: `pill ${job.status}` }, `last run from here: ${job.status}`) : null;
  const parts = [h("section", { class: "card grid" },
    h("div", { class: "toolbar" }, run, status),
    job.error ? h("p", { class: "error" }, job.error) : null,
    h("p", { class: "note" }, "Reports are saved only on this device, in the report folder shown below. Nothing is emailed or posted."))];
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
      table(["Check", "Result", "Seconds", "Summary"], latest.checks.map(k => [k.name, h("span", { class: `pill ${k.status}` }, k.status), k.seconds, k.summary]))));
  } else {
    parts.push(h("section", { class: "card grid" }, h("p", { class: "muted" }, "No report yet. Run the auto-tests to create the first one.")));
  }
  if (list.reports.length) {
    parts.push(h("section", { class: "card grid" }, h("h2", {}, "Earlier runs"),
      table(["Started (UTC)", "Result", "Passed", "Failed", "Skipped", "Failed checks"], list.reports.map(r => [
        (r.started_at || r.file).replace("T", " ").slice(0, 19), h("span", { class: `pill ${r.status}` }, r.status),
        r.counts ? r.counts.pass : "—", r.counts ? r.counts.fail : "—", r.counts ? r.counts.skip : "—", (r.issues || []).join("; ") || "—"]))));
  }
  try {
    const cfg = await api("/api/admin/config");
    parts.push(h("section", { class: "card grid" }, h("h2", {}, "Server settings"),
      table(["Setting", "Value"], [["Address", `${cfg.host}:${cfg.port}`], ["Data folder", cfg.data], ["Report folder", cfg.report_dir],
        ["Organizations file", cfg.directory], ["Session length", `${cfg.session_minutes} minutes`],
        ["Scheduled auto-tests", cfg.autotest_minutes ? `every ${cfg.autotest_minutes} minutes` : "off"],
        ["Check data on start", cfg.verify_on_start ? "yes" : "no"]]),
      h("p", { class: "note" }, "Change these with THROUGHLINE_* session variables or a local .env file, then restart the server.")));
  } catch (err) { /* settings are optional on this page */ }
  put(panel, ...parts);
  if (job.running) state.poll = setInterval(async () => {
    const now = await api("/api/admin/reports").catch(() => null);
    if (now && !now.job.running) { clearInterval(state.poll); toast(`Auto-tests finished: ${now.job.status}`); refreshTab(); }
  }, 3000);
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
