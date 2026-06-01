"use strict";

// --- state -----------------------------------------------------------
let connectors = [];      // [{id, name, base_url, configured, env_vars, quick_actions, docs_url}]
let rawMode = null;       // {id:"raw", name, description}
let current = null;       // currently selected connector id ("raw" or a connector id)

// --- element helpers -------------------------------------------------
const $ = (sel) => document.querySelector(sel);
const el = (tag, props = {}, children = []) => {
  const node = document.createElement(tag);
  Object.assign(node, props);
  for (const c of [].concat(children)) {
    node.append(c instanceof Node ? c : document.createTextNode(c));
  }
  return node;
};

// --- boot ------------------------------------------------------------
async function boot() {
  const data = await fetch("/api/connectors").then((r) => r.json());
  connectors = data.connectors;
  rawMode = data.raw;
  renderSidebar();
  wireUI();
  select(connectors[0] ? connectors[0].id : "raw");
}

function renderSidebar() {
  const list = $("#connector-list");
  list.innerHTML = "";
  for (const c of connectors) {
    list.append(connItem(c.id, c.name, c.configured ? "on" : "off"));
  }
  list.append(connItem("raw", "Raw request", null));
}

function connItem(id, name, dotState) {
  const dot = el("span", { className: "dot" + (dotState ? " " + dotState : "") });
  const item = el("div", { className: "conn-item", dataset: { id } }, [
    dot,
    el("span", { className: "conn-name" }, name),
  ]);
  item.dataset.id = id;
  item.addEventListener("click", () => select(id));
  return item;
}

// --- selection -------------------------------------------------------
function select(id) {
  current = id;
  document.querySelectorAll(".conn-item").forEach((n) => {
    n.classList.toggle("active", n.dataset.id === id);
  });

  const isRaw = id === "raw";
  $("#auth-tab").hidden = !isRaw;
  $("#path").placeholder = isRaw ? "https://api.example.com/v1/things" : "/v3/resource";

  const conn = connectors.find((c) => c.id === id);
  renderQuickActions(conn);
  renderConfigBanner(conn);
  renderBaseUrlHint(conn, isRaw);

  // Docs link
  const docs = $("#docs-link");
  if (conn && conn.docs_url) { docs.href = conn.docs_url; docs.hidden = false; }
  else { docs.hidden = true; }

  clearKv("query-list");
  clearKv("headers-list");
  $("#body").value = "";
  switchTab("query");
}

function renderBaseUrlHint(conn, isRaw) {
  const hint = $("#base-url-hint");
  if (isRaw) {
    hint.textContent = "Enter a full URL above. Add auth under the Auth tab.";
  } else if (conn) {
    hint.textContent = conn.base_url
      ? `Base: ${conn.base_url}  (the path above is appended)`
      : "Base URL unavailable — check this connector's configuration.";
  } else {
    hint.textContent = "";
  }
}

function renderConfigBanner(conn) {
  const banner = $("#config-banner");
  if (!conn || conn.configured) { banner.classList.add("hidden"); return; }
  const missing = conn.env_vars.filter((v) => v.required && !v.set).map((v) => v.name);
  banner.classList.remove("hidden");
  banner.textContent =
    `${conn.name} is not configured. Set ${missing.join(", ")} in your .env file ` +
    `and restart the app.`;
}

function renderQuickActions(conn) {
  const wrap = $("#quick-actions");
  wrap.innerHTML = "";
  if (!conn || !conn.quick_actions) return;
  for (const qa of conn.quick_actions) {
    const chip = el("button", { className: "chip", type: "button", title: qa.description || "" }, [
      el("span", { className: "m" }, qa.method),
      qa.label,
    ]);
    chip.addEventListener("click", () => applyQuickAction(qa));
    wrap.append(chip);
  }
}

function applyQuickAction(qa) {
  $("#method").value = qa.method;
  $("#path").value = qa.path;
  clearKv("query-list");
  for (const [k, v] of Object.entries(qa.query || {})) addKvRow("query-list", k, v);
  $("#body").value = qa.body ? JSON.stringify(qa.body, null, 2) : "";
  switchTab(qa.body ? "body" : "query");
}

// --- key/value rows --------------------------------------------------
function clearKv(listId) { $("#" + listId).innerHTML = ""; }

function addKvRow(listId, k = "", v = "") {
  const row = el("div", { className: "kv-row" });
  const key = el("input", { className: "k", placeholder: "key", value: k });
  const val = el("input", { className: "v", placeholder: "value", value: v });
  const rm = el("button", { className: "rm", type: "button", textContent: "×" });
  rm.addEventListener("click", () => row.remove());
  row.append(key, val, rm);
  $("#" + listId).append(row);
}

function collectKv(listId) {
  const out = {};
  $("#" + listId).querySelectorAll(".kv-row").forEach((row) => {
    const k = row.querySelector(".k").value.trim();
    if (k) out[k] = row.querySelector(".v").value;
  });
  return out;
}

// --- tabs ------------------------------------------------------------
function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("hidden", p.dataset.panel !== name));
}
function switchRTab(name) {
  document.querySelectorAll(".rtab").forEach((t) => t.classList.toggle("active", t.dataset.rtab === name));
  $("#response-body").classList.toggle("hidden", name !== "body");
  $("#response-headers").classList.toggle("hidden", name !== "headers");
}

// --- send ------------------------------------------------------------
async function send(evt) {
  evt.preventDefault();
  const btn = $("#send-btn");
  btn.disabled = true; btn.textContent = "…";

  const payload = {
    connector: current,
    method: $("#method").value,
    query: collectKv("query-list"),
    headers: collectKv("headers-list"),
  };

  if (current === "raw") payload.url = $("#path").value.trim();
  else payload.path = $("#path").value.trim();

  // body
  const bodyText = $("#body").value.trim();
  if (bodyText) {
    try { payload.body = JSON.parse(bodyText); }
    catch { showError("Request body is not valid JSON."); resetBtn(); return; }
  }

  // raw auth
  if (current === "raw") {
    const type = $("#auth-type").value;
    payload.auth = { type };
    if (type === "bearer") payload.auth.token = $("#auth-token").value;
    if (type === "header") {
      payload.auth.token = $("#auth-token").value;
      payload.auth.header_name = $("#auth-header-name").value || "Authorization";
    }
  }

  try {
    const result = await fetch("/api/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => r.json());
    renderResponse(result);
  } catch (e) {
    showError("Could not reach the local server: " + e.message);
  }
  resetBtn();
}

function resetBtn() {
  const btn = $("#send-btn");
  btn.disabled = false; btn.textContent = "Send";
}

function renderResponse(result) {
  const status = $("#response-status");
  if (result.error) {
    status.innerHTML = `<span class="err">Error</span> · ${escapeHtml(result.error)}`;
    $("#response-body").textContent = result.needs_config
      ? "Set the required credentials in your .env file and restart the app."
      : "";
    $("#response-headers").textContent = "";
    switchRTab("body");
    return;
  }
  const cls = result.ok ? "ok" : "err";
  status.innerHTML =
    `<span class="${cls}">${result.status} ${escapeHtml(result.reason || "")}</span>` +
    ` · ${result.elapsed_ms} ms · ${escapeHtml(result.request.method)} ${escapeHtml(result.request.url)}`;

  $("#response-body").textContent = result.body_is_json
    ? JSON.stringify(result.body, null, 2)
    : String(result.body);
  $("#response-headers").textContent = Object.entries(result.headers || {})
    .map(([k, v]) => `${k}: ${v}`).join("\n");
  switchRTab("body");
}

function showError(msg) {
  $("#response-status").innerHTML = `<span class="err">Error</span> · ${escapeHtml(msg)}`;
  $("#response-body").textContent = "";
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"]/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

// --- wiring ----------------------------------------------------------
function wireUI() {
  $("#request-form").addEventListener("submit", send);
  document.querySelectorAll(".tab").forEach((t) =>
    t.addEventListener("click", () => switchTab(t.dataset.tab)));
  document.querySelectorAll(".rtab").forEach((t) =>
    t.addEventListener("click", () => switchRTab(t.dataset.rtab)));
  document.querySelectorAll(".add-row").forEach((b) =>
    b.addEventListener("click", () => addKvRow(b.dataset.target)));

  $("#auth-type").addEventListener("change", (e) => {
    const type = e.target.value;
    $("#auth-token").hidden = type === "none";
    $("#auth-header-name").hidden = type !== "header";
  });
}

boot();
