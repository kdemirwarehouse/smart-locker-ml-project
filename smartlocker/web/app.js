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

const randomTracking = () => "TRK-" + String(Math.floor(Math.random() * 1e6)).padStart(6, "0");
const selectedSize = () => $("input[name=size]:checked").value;

async function renderPreview() {
  const box = $("#preview");
  const submit = $("#drop-submit");
  try {
    const a = await api(`/api/assignment-preview?size=${selectedSize()}`);
    box.className = "preview" + (a.fallback ? " fallback" : "");
    box.textContent = a.fallback
      ? `Önerilen ${a.requested_size} gözü dolu → alternatif: ${a.compartment_id} (${a.compartment_size} boy). ${a.reason}`
      : `Önerilen göz: ${a.compartment_id}`;
    submit.disabled = false;
  } catch (err) {
    box.className = "preview full";
    box.textContent = err.code === "locker_full"
      ? `${selectedSize()} boyutu için boş göz kalmadı. Paket kabul edilemez.`
      : err.message;
    submit.disabled = err.code === "locker_full";
  }
}
refreshers.push(() => (state.view === "courier" ? renderPreview() : null));

function renderDropResult(r, size) {
  const card = $("#drop-result");
  state.lastSms = r.demo_code;
  card.replaceChildren(
    el("h2", {}, "Paket yerleştirildi"),
    el("div", { class: "compartment" }, r.compartment_id),
    el("p", {}, `${r.tracking_no} · ${size} boy paket`),
    r.assignment.fallback
      ? el("p", {}, el("span", { class: "chip warn" }, "Alternatif atama"), " ", r.assignment.reason)
      : el("p", {}, el("span", { class: "chip" }, "Önerilen göz")),
    el("p", {}, "Alıcıya SMS gönderildi. Son alım: ", fmtTime(r.hold_until)),
    r.demo_code
      ? el("p", {}, "Demo teslim kodu: ", el("span", { class: "code" }, r.demo_code))
      : null,
    r.demo_code
      ? el("button", { type: "button", class: "ghost",
          onclick: () => { setCode(r.demo_code); showView("recipient"); } },
          "Alıcı ekranına geç →")
      : null,
  );
  card.hidden = false;
  state.dropShown = true;
}

initializers.push(() => {
  $("#tracking").value = randomTracking();
  $("#gen-tracking").addEventListener("click", () => { $("#tracking").value = randomTracking(); });
  for (const radio of $$("input[name=size]")) radio.addEventListener("change", renderPreview);
  $("#drop-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const size = selectedSize();
    try {
      const result = await api("/api/drop-offs", {
        method: "POST",
        body: {
          tracking_no: $("#tracking").value.trim(),
          size,
          recipient_name: $("#recipient").value.trim(),
          recipient_phone: $("#phone").value.trim() || null,
        },
      });
      renderDropResult(result, size);
      $("#tracking").value = randomTracking();
      toast(`${result.compartment_id} gözüne yerleştirildi`);
      refreshAll();
    } catch (err) {
      toast(err.message, "err");
      renderPreview();
    }
  });
});

const CODE_LENGTH = 6;

function setCode(value) {
  state.code = value.replace(/\D/g, "").slice(0, CODE_LENGTH);
  const shown = state.code.padEnd(CODE_LENGTH, "·");
  $("#code-display").textContent = shown;
  $("#open-btn").disabled = state.code.length !== CODE_LENGTH;
}

function pickupMessage(text, kind) {
  const box = $("#pickup-msg");
  box.className = "pickup-msg" + (kind ? ` ${kind}` : "");
  box.textContent = text;
}

let lockTimer;
function startLockCountdown(seconds) {
  clearInterval(lockTimer);
  let left = seconds;
  const tick = () => {
    if (left <= 0) {
      clearInterval(lockTimer);
      $("#open-btn").disabled = state.code.length !== CODE_LENGTH;
      pickupMessage("", "");
      return;
    }
    $("#open-btn").disabled = true;
    pickupMessage(`Çok fazla hatalı deneme. ${left} sn sonra tekrar deneyin.`, "err");
    left -= 1;
  };
  tick();
  lockTimer = setInterval(tick, 1000);
}

async function submitPickup() {
  if (state.code.length !== CODE_LENGTH) return;
  try {
    const r = await api("/api/pickups", { method: "POST", body: { code: state.code } });
    const hours = r.held_hours < 1 ? "1 saatten kısa" : `${Math.round(r.held_hours)} saat`;
    pickupMessage(`${r.compartment_id} numaralı göz açıldı. Merhaba ${r.recipient_name}, paketinizi alabilirsiniz. (${hours} dolapta bekledi)`, "ok");
    setCode("");
    refreshAll();
  } catch (err) {
    setCode("");
    if (err.status === 429) startLockCountdown(err.retryAfter || 60);
    else pickupMessage(err.message, "err");
  }
}

initializers.push(() => {
  const pad = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "⌫"];
  $("#keypad").replaceChildren(...pad.map((key) =>
    el("button", {
      type: "button",
      class: /\d/.test(key) ? "" : "aux",
      "aria-label": key === "C" ? "Temizle" : key === "⌫" ? "Sil" : key,
      onclick: () => {
        if (key === "C") setCode("");
        else if (key === "⌫") setCode(state.code.slice(0, -1));
        else setCode(state.code + key);
        pickupMessage("", "");
      },
    }, key)));
  $("#open-btn").addEventListener("click", submitPickup);
  document.addEventListener("keydown", (event) => {
    if (state.view !== "recipient" || event.target.matches("input, select, textarea, button")) return;
    if (/^\d$/.test(event.key)) setCode(state.code + event.key);
    else if (event.key === "Backspace") setCode(state.code.slice(0, -1));
    else if (event.key === "Enter") submitPickup();
  });
  setCode("");
});

async function renderSms() {
  if (!state.config?.demo) return;
  const box = $("#sms-box");
  try {
    const [last] = await api("/api/operator/notifications?limit=1", { operator: true });
    if (!last) { box.textContent = "Henüz SMS yok. Önce kurye ekranından bir paket bırakın."; state.lastSms = null; return; }
    box.textContent = last.message;
    state.lastSms = (last.message.match(/kodunuz: (\d+)/) || [])[1] || null;
  } catch { box.textContent = "SMS'ler görevli anahtarı gerektirir."; }
}
refreshers.push(() => (state.view === "recipient" ? renderSms() : null));
initializers.push(() => $("#use-sms-code").addEventListener("click", () => {
  if (state.lastSms) setCode(state.lastSms); else toast("Gösterilecek kod yok.", "err");
}));

const SIZE_LABEL = { L: "L · Büyük", M: "M · Orta", S: "S · Küçük" };
let parcelByCompartment = {};
let selectedCell = null;

function describeCell(c) {
  const p = parcelByCompartment[c.id];
  if (c.status === "occupied" && p) {
    return `${c.id}: ${p.tracking_no} · ${p.recipient_name} · bırakıldı ${fmtTime(p.dropped_at)} · son alım ${fmtTime(p.hold_until)}${p.overdue ? " (SÜRESİ DOLDU)" : ""}`;
  }
  if (c.status === "out_of_service") return `${c.id}: servis dışı. Tekrar açmak için göze tıklayın.`;
  return `${c.id}: boş. Arızalıysa servis dışı bırakmak için göze tıklayın.`;
}

async function toggleCompartment(c) {
  if (c.status === "occupied") { selectedCell = c.id; return renderGrid(); }
  const action = c.status === "free" ? "disable" : "enable";
  try {
    await api(`/api/operator/compartments/${c.id}/${action}`, { method: "POST", operator: true });
    toast(action === "disable" ? `${c.id} servis dışı bırakıldı` : `${c.id} servise alındı`);
    refreshAll();
  } catch (err) { toast(err.message, "err"); }
}

async function renderGrid() {
  const comps = await api("/api/compartments");
  try {
    const parcels = await api("/api/operator/parcels?status=stored", { operator: true });
    parcelByCompartment = Object.fromEntries(parcels.map((p) => [p.compartment_id, p]));
    $("#op-status").textContent = "";
  } catch (err) {
    parcelByCompartment = {};
    $("#op-status").textContent = err.status === 401 ? "Anahtar geçersiz: paket ayrıntıları gizli." : err.message;
  }
  const groups = ["L", "M", "S"].map((size) => {
    const cells = comps.filter((c) => c.size === size).map((c) => {
      const p = parcelByCompartment[c.id];
      return el("button", {
        type: "button",
        class: `cell ${c.status === "occupied" ? "occupied" : c.status === "out_of_service" ? "oos" : ""}${selectedCell === c.id ? " selected" : ""}`,
        title: describeCell(c),
        "aria-label": describeCell(c),
        onclick: () => { selectedCell = c.id; toggleCompartment(c); },
      }, c.id, p?.overdue ? el("small", {}, "süresi doldu") : null);
    });
    return el("div", { class: "grid-group" }, el("h3", {}, SIZE_LABEL[size]), el("div", { class: "grid-cells" }, cells));
  });
  $("#locker-grid").replaceChildren(...groups);
  const sel = comps.find((c) => c.id === selectedCell);
  $("#cell-detail").textContent = sel ? describeCell(sel) : "Ayrıntı için bir göze tıklayın.";
}

initializers.push(() => {
  const input = $("#op-key");
  input.value = state.opKey;
  input.addEventListener("change", () => {
    state.opKey = input.value;
    localStorage.setItem("opKey", state.opKey);
    refreshAll();
  });
});
refreshers.push(() => (state.view === "operator" ? renderGrid() : null));

async function renderOverdue() {
  const box = $("#overdue");
  try {
    const items = await api("/api/operator/overdue", { operator: true });
    if (!items.length) { box.replaceChildren(el("p", { class: "empty" }, "Süresi dolan paket yok.")); return; }
    const rows = items.map((p) => el("tr", {},
      el("td", {}, p.compartment_id),
      el("td", {}, p.tracking_no),
      el("td", {}, p.recipient_name),
      el("td", {}, fmtTime(p.hold_until)),
      el("td", {}, el("button", { type: "button", class: "ghost", onclick: async () => {
        try { await api(`/api/operator/parcels/${p.id}/remove`, { method: "POST", operator: true });
              toast(`${p.compartment_id} boşaltıldı`); refreshAll(); }
        catch (err) { toast(err.message, "err"); }
      } }, "Gözden çıkar"))));
    box.replaceChildren(el("div", { class: "table-wrap" }, el("table", {},
      el("thead", {}, el("tr", {}, ["Göz", "Takip no", "Alıcı", "Son alım", ""].map((h) => el("th", {}, h)))),
      el("tbody", {}, rows))));
  } catch (err) { box.replaceChildren(el("p", { class: "empty" }, err.message)); }
}
refreshers.push(() => (state.view === "operator" ? renderOverdue() : null));

const EVENT_LABEL = {
  drop_off: "Bırakma",
  fallback_assign: "Alternatif atama",
  pickup: "Teslim alma",
  pickup_failed: "Hatalı kod",
  operator_remove: "Görevli çıkardı",
  compartment_disabled: "Göz kapatıldı",
  compartment_enabled: "Göz açıldı",
};

async function renderHistory() {
  const type = $("#history-filter").value;
  const table = $("#history");
  try {
    const events = await api(`/api/operator/history?limit=30${type ? `&type=${type}` : ""}`, { operator: true });
    if (!events.length) { table.replaceChildren(el("tbody", {}, el("tr", {}, el("td", { class: "empty" }, "Kayıt yok.")))); return; }
    table.replaceChildren(
      el("thead", {}, el("tr", {}, ["Zaman", "Olay", "Göz", "Ayrıntı"].map((h) => el("th", {}, h)))),
      el("tbody", {}, events.map((e) => el("tr", {},
        el("td", {}, fmtTime(e.ts)),
        el("td", { class: `ev ${e.type}` }, EVENT_LABEL[e.type] || e.type),
        el("td", {}, e.compartment_id || "–"),
        el("td", {}, e.detail)))));
  } catch (err) { table.replaceChildren(el("tbody", {}, el("tr", {}, el("td", { class: "empty" }, err.message)))); }
}

initializers.push(() => {
  const select = $("#history-filter");
  select.replaceChildren(el("option", { value: "" }, "Tüm olaylar"),
    ...Object.entries(EVENT_LABEL).map(([value, label]) => el("option", { value }, label)));
  select.addEventListener("change", renderHistory);
});
refreshers.push(() => (state.view === "operator" ? renderHistory() : null));

document.addEventListener("DOMContentLoaded", () => {
  for (const init of initializers) init();
});
