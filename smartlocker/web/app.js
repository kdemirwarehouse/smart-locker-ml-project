"use strict";

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const state = {
  config: null,
  opKey: localStorage.getItem("opKey") || "demo",
  view: "courier",
  code: "",
  lastSms: null,
  forecastKind: "all",
  dropShown: false,
};

const initializers = [];
const refreshers = [];

/** Küçük DOM üretici: el("div", {class: "x"}, "metin", child...) */
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    node.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return node;
}

async function api(path, { method = "GET", body, operator = false } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (operator) headers["X-Operator-Key"] = state.opKey;
  const res = await fetch(path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch { /* gövde yok */ }
  if (!res.ok) {
    let message = data?.message || res.statusText;
    if (res.status === 401) message = "Görevli anahtarı geçersiz.";
    else if (res.status === 422 && Array.isArray(data?.detail)) message = "Girilen bilgiler geçersiz.";
    const err = new Error(message);
    err.status = res.status;
    err.code = data?.error;
    err.retryAfter = Number(res.headers.get("Retry-After")) || null;
    throw err;
  }
  return data;
}

let toastTimer;
function toast(message, kind = "ok") {
  const node = $("#toast");
  node.textContent = message;
  node.className = "toast" + (kind === "err" ? " err" : "");
  node.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { node.hidden = true; }, 3500);
}

const fmtTime = (iso) =>
  new Date(iso).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

function showView(view) {
  state.view = view;
  for (const tab of $$("[data-tab]")) tab.setAttribute("aria-selected", String(tab.dataset.tab === view));
  for (const node of $$("[data-view]")) node.hidden = node.dataset.view !== view;
  if (view === "recipient") $("#demo-sms").hidden = !state.config?.demo;
  if (!state.dropShown) $("#drop-result").hidden = true;
  refreshAll();
}

initializers.push(() => {
  for (const tab of $$("[data-tab]")) tab.addEventListener("click", () => showView(tab.dataset.tab));
});

async function refreshAll() {
  await Promise.allSettled(refreshers.map((fn) => fn()));
}

initializers.push(async () => {
  state.config = await api("/api/config");
  $("#locker-name").textContent = state.config.name;
  $("#demo-badge").hidden = !state.config.demo;
  $("#demo-tools").hidden = !state.config.demo;
  showView("courier");
  setInterval(() => { if (!document.hidden) refreshAll(); }, 5000);
});

async function renderSummary() {
  const occ = await api("/api/occupancy");
  $("#occ-rate").textContent = `%${Math.round(occ.rate * 100)}`;
  const rows = occ.by_size.map((s) => {
    const usable = s.total - s.out_of_service;
    const pct = usable ? Math.round((s.occupied / usable) * 100) : 0;
    return el("div", { class: "bar-row" },
      el("b", {}, s.size),
      el("div", { class: "bar", role: "progressbar", "aria-valuemin": 0, "aria-valuemax": 100,
                  "aria-valuenow": pct, "aria-label": `${s.size} boy doluluk` },
        el("span", { class: pct >= 90 ? "hot" : "", style: `width:${pct}%` })),
      el("span", { class: "count" }, `${s.occupied}/${s.total}`));
  });
  $("#occ-bars").replaceChildren(...rows);
}
refreshers.push(renderSummary);

document.addEventListener("DOMContentLoaded", () => {
  for (const init of initializers) init();
});
