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
  if (response.status === 401 && state.me && !path.startsWith("/api/session")) { state.me = null; showSignIn("Your session ended. Sign in again."); }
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
function field(label, attrs) {
  return h("label", { class: "field" }, label, h("input", attrs));
}

async function showSignIn(message) {
  document.getElementById("who").hidden = true;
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
  state.me = null; clearInterval(state.poll); history.replaceState(null, "", "#");
  showSignIn();
}

// ---- the signed-in workspace ---------------------------------------------------
function tabsFor(me) {
  const tabs = [];
  if (state.scopes.some(s => s.maintenance)) tabs.push(["maintenance", "Maintenance"]);
  if (state.scopes.some(s => s.monthly)) tabs.push(["property", "Property measures"]);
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
    ["maintenance", "property"].includes(state.tab) ? h("div", { class: "toolbar" }, cutoff) : null,
    tabs.length ? tabBar : null, empty, h("div", { id: "panel" }));
  refreshTab();
}

function refreshTab() {
  saveHash();
  clearInterval(state.poll);
  const panel = document.getElementById("panel");
  if (!panel) return;
  put(panel, h("p", { class: "loading" }, "Loading…"));
  const views = { maintenance: maintenanceView, property: propertyView, automation: automationView,
                  team: teamView, issues: issuesView,
                  orgs: orgsView, account: accountView };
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
  const parts = [picker, gap,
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
          h("p", { class: "muted" }, "No verified automation run yet."), review));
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
    return h("tr", {}, who, h("td", {}, h("span", { class: "badge employee" }, "employee")), h("td", {}, holder),
      h("td", { class: "actions" }, h("div", { class: "buttons" }, save, reset, disable)));
  });
  const add = form([
    h("label", { class: "field" }, "Username", h("input", { name: "username", required: true, pattern: "[a-z0-9][a-z0-9._\\-]{2,39}", placeholder: "e.g. org1.leasing" })),
    h("label", { class: "field" }, "Display name", h("input", { name: "name", required: true, maxlength: 80 }))],
    "Add employee", async (values, el) => {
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
    h("section", { class: "card grid" }, h("h2", {}, "Add an employee"), add,
      h("p", { class: "note" }, "New employees see nothing until you tick their properties above.")),
    h("section", { class: "card grid" }, h("h2", {}, "Recent activity"), auditTable(data.audit)));
}

// ---- operator admin: organizations ---------------------------------------------
async function orgsView(panel) {
  const [data, log] = await Promise.all([api("/api/admin/organizations"), api("/api/admin/audit")]);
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
    h("label", { class: "field" }, "Code", h("input", { name: "id", required: true, placeholder: "ORG-3", pattern: "[A-Za-z0-9][A-Za-z0-9\\-]{1,39}" })),
    h("label", { class: "field" }, "Name", h("input", { name: "name", required: true })),
    h("label", { class: "field" }, "Firm code", h("input", { name: "firm", required: true, placeholder: "FIRM-3" })),
    h("label", { class: "field" }, "Admin username", h("input", { name: "admin_username", required: true, placeholder: "org3.admin" })),
    h("label", { class: "field" }, "Admin display name", h("input", { name: "admin_name", required: true }))],
    "Create organization", async (values, el) => {
      const made = await api("/api/admin/organizations", { method: "POST", body: values });
      el.reset(); await orgsView(panel);
      showSecret(panel, made.admin.username, made.temporary_password);
    });
  put(panel, notice,
    h("section", { class: "card grid" }, h("h2", {}, `Organizations · ${data.organizations.length}`),
      table(["Code", "Name", "Type", "Firm", "Data loaded", "Admins", "Employees"], data.organizations.map(o =>
        [o.id, o.name, o.operator ? "ThroughLine" : "client", o.firm || "—", o.operator ? "—" : (o.has_data ? "yes" : "not yet"), o.admins || 0, o.employees || 0]), { left: true, numeric: [5, 6] }),
      h("p", { class: "note" }, "Each client organization reads only its own database file. Loading a new organization's data is a separate, not-yet-approved step.")),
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
  const [list, latest, up] = await Promise.all([api("/api/admin/reports"), api("/api/admin/reports/latest").catch(() => null),
    api("/api/admin/uptime").catch(() => null)]);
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
  if (up) parts.push(uptimeCard(up));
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
