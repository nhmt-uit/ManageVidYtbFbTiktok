"use strict";
/* Phần dùng chung của giao diện: biểu tượng, hộp thoại hỏi / nhập, menu thả xuống, chú thích khi rê chuột, thông báo nổi.
   Nạp trước app.js. Mọi tên ở đây là tên toàn cục: đừng đặt trùng trong app.js. */

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

/* ---------- Biểu tượng (vẽ nét 24x24). Thêm hình mới ở đây, dùng bằng ic("tên") ---------- */
const ICONS = {
  home: '<path d="M3.5 10.5 12 3.5l8.5 7V19a1.5 1.5 0 0 1-1.5 1.5h-4V15h-6v5.5H5A1.5 1.5 0 0 1 3.5 19z"/>',
  download: '<path d="M12 3.5V15m0 0 4.5-4.5M12 15l-4.5-4.5M4 16.5V18a2.5 2.5 0 0 0 2.5 2.5h11A2.5 2.5 0 0 0 20 18v-1.5"/>',
  upload: '<path d="M12 15.5V4m0 0L7.5 8.5M12 4l4.5 4.5M4 16.5V18a2.5 2.5 0 0 0 2.5 2.5h11A2.5 2.5 0 0 0 20 18v-1.5"/>',
  film: '<rect x="3.5" y="4.5" width="17" height="15" rx="3"/><path d="m10.2 9 5 3-5 3z"/>',
  calendar: '<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  calplus: '<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4M12 12.7v5M9.5 15.2h5"/>',
  chart: '<path d="M5 20v-7M12 20V4.5M19 20V9.5"/>',
  sliders: '<path d="M4 7h8.5M18 7h2M4 17h2M11.5 17H20"/><circle cx="15.2" cy="7" r="2.6"/><circle cx="8.8" cy="17" r="2.6"/>',
  list: '<path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/>',
  folder: '<path d="M3.5 7.5A2.5 2.5 0 0 1 6 5h3.4l2.2 2.5H18a2.5 2.5 0 0 1 2.5 2.5v6.5A2.5 2.5 0 0 1 18 19H6a2.5 2.5 0 0 1-2.5-2.5z"/>',
  image: '<rect x="3.5" y="4.5" width="17" height="15" rx="3"/><circle cx="8.7" cy="9.6" r="1.6"/><path d="m4.2 17 4.6-4.4 3.4 3.1 3.1-3 4.9 4.6"/>',
  copy: '<rect x="9" y="9" width="11.5" height="11.5" rx="2.5"/><path d="M5.5 15A2 2 0 0 1 3.5 13V5.5a2 2 0 0 1 2-2H13a2 2 0 0 1 2 2"/>',
  doc: '<path d="M13.5 3.5H7.5A2.5 2.5 0 0 0 5 6v12a2.5 2.5 0 0 0 2.5 2.5h9A2.5 2.5 0 0 0 19 18V9zM13.5 3.5V9H19M9 13h6M9 16.5h4"/>',
  more: '<g fill="currentColor" stroke="none"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></g>',
  pencil: '<path d="M4 20h4L19.3 8.7a2.2 2.2 0 0 0-3.1-3.1L5 16.9zM14 7.8l3.1 3.1"/>',
  scissors: '<circle cx="6.3" cy="6.8" r="2.7"/><circle cx="6.3" cy="17.2" r="2.7"/><path d="M8.6 8.3 20 17.5M8.6 15.7 20 6.5"/>',
  play: '<path fill="currentColor" stroke-width="1.4" d="M7.5 5v14l11-7z"/>',
  check: '<path d="m5 12.8 4.4 4.4L19 7.5"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.3V12l3.2 2"/>',
  x: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  alert: '<path d="M12 4.2 3 19.5h18zM12 10v4.3M12 16.9v.01"/>',
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11.3v4.5M12 8.2v.01"/>',
  plus: '<path d="M12 5.5v13M5.5 12h13"/>',
  minus: '<path d="M5.5 12h13"/>',
  refresh: '<path d="M19.8 10.5A8 8 0 0 0 5.6 7.2L4 9M4 4.5V9h4.5M4.2 13.5a8 8 0 0 0 14.2 3.3L20 15M20 19.5V15h-4.5"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.2 4.2"/>',
  ext: '<path d="M14 4h6v6M20 4l-8.5 8.5M18 14v3.5a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 4 17.5v-9A2.5 2.5 0 0 1 6.5 6H10"/>',
  trash: '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.9 11.2a2 2 0 0 0 2 1.8h5.2a2 2 0 0 0 2-1.8L17.5 7M10.2 11v5M13.8 11v5"/>',
  chat: '<path d="M6 5h12a2.5 2.5 0 0 1 2.5 2.5V14a2.5 2.5 0 0 1-2.5 2.5h-6L7.5 20v-3.5H6A2.5 2.5 0 0 1 3.5 14V7.5A2.5 2.5 0 0 1 6 5z"/>',
  link: '<path d="M10 13.8a4.2 4.2 0 0 0 6 0l3-3a4.2 4.2 0 0 0-6-6l-1.2 1.2M14 10.2a4.2 4.2 0 0 0-6 0l-3 3a4.2 4.2 0 0 0 6 6l1.2-1.2"/>',
  down: '<path d="m6.5 9.5 5.5 5.5 5.5-5.5"/>',
  left: '<path d="m14.5 6.5-5.5 5.5 5.5 5.5"/>',
  right: '<path d="m9.5 6.5 5.5 5.5-5.5 5.5"/>',
  bell: '<path d="M6.5 16v-5a5.5 5.5 0 0 1 11 0v5l1.5 1.8H5zM10 20.5h4"/>',
  lang: '<path d="M3.5 6.5h9M8 4.5v2M10.8 6.5c-.8 3.4-3.2 6-6.3 7.2M6 9.6c1 1.8 2.6 3.2 4.6 3.9M12.5 20l4-9.5 4 9.5M13.9 16.8h5.2"/>',
  spark: '<path d="m11 4 1.9 5.1L18 11l-5.1 1.9L11 18l-1.9-5.1L4 11l5.1-1.9zM18.5 15.5v4M20.5 17.5h-4"/>',
  mic: '<rect x="9" y="3.5" width="6" height="10.5" rx="3"/><path d="M5.8 11.5a6.2 6.2 0 0 0 12.4 0M12 17.7v2.8"/>',
  type: '<path d="M5 7.5V5h14v2.5M12 5v14M9.3 19h5.4"/>',
  eye: '<path d="M2.8 12S6 5.8 12 5.8 21.2 12 21.2 12 18 18.2 12 18.2 2.8 12 2.8 12z"/><circle cx="12" cy="12" r="2.8"/>',
  volume: '<path d="M4 9.7v4.6h3.4L12 18V6L7.4 9.7zM15.3 9.2a4 4 0 0 1 0 5.6M17.8 6.7a7.6 7.6 0 0 1 0 10.6"/>',
  layers: '<path d="m12 3.5 8.5 4.7L12 13 3.5 8.2zM3.5 12.5 12 17.2l8.5-4.7M3.5 16.3 12 21l8.5-4.7"/>',
  undo: '<path d="M4.5 9H15a5 5 0 0 1 0 10H9M4.5 9l4-4M4.5 9l4 4"/>',
  shield: '<path d="M12 3.5 5 6v5c0 4.4 2.9 8 7 9.5 4.1-1.5 7-5.1 7-9.5V6z"/>',
  flag: '<path d="M6 20.5V4M6 4.5h11.5l-2.2 4 2.2 4H6"/>',
  key: '<circle cx="8" cy="15.5" r="4"/><path d="m11 12.5 8-8M16 7.5l2.5 2.5"/>',
  facebook: '<path fill="currentColor" stroke="none" d="M14.2 8.6V7.1c0-.8.3-1.3 1.4-1.3h1.6V2.9a19 19 0 0 0-2.4-.1c-2.6 0-4.2 1.5-4.2 4.1v1.7H8v3.2h2.6V21h3.6v-9.2h2.6l.4-3.2z"/>',
  youtube: '<path fill="currentColor" stroke="none" fill-rule="evenodd" d="M21.6 7.5a2.5 2.5 0 0 0-1.8-1.8C18.2 5.3 12 5.3 12 5.3s-6.2 0-7.8.4a2.5 2.5 0 0 0-1.8 1.8A26 26 0 0 0 2 12a26 26 0 0 0 .4 4.5 2.5 2.5 0 0 0 1.8 1.8c1.6.4 7.8.4 7.8.4s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.5zM10 15V9l5.2 3z"/>',
  instagram: '<rect x="3.8" y="3.8" width="16.4" height="16.4" rx="4.8"/><circle cx="12" cy="12" r="3.8"/><path d="M16.8 7.2v.01" stroke-width="2.4"/>',
  tiktok: '<path fill="currentColor" stroke="none" d="M16 3c.3 2.4 1.7 3.9 4 4.1v3.1a7.2 7.2 0 0 1-4-1.3v6.3a5.8 5.8 0 1 1-5-5.8v3.2a2.7 2.7 0 1 0 1.8 2.6V3z"/>',
};
document.body.insertAdjacentHTML("afterbegin", `<svg width="0" height="0" style="position:absolute" aria-hidden="true">${
  Object.entries(ICONS).map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`).join("")}</svg>`);
function ic(name, cls = "") { return `<svg class="i${cls ? " " + cls : ""}" aria-hidden="true"><use href="#i-${name}"></use></svg>`; }
// Trong HTML tĩnh: <span data-ic="copy"></span> được thay bằng biểu tượng
$$("[data-ic]").forEach((el) => { el.outerHTML = ic(el.dataset.ic, el.className); });

/* ---------- Lớp nổi trên cùng (menu, chú thích, thông báo): dùng popover để không bị hộp thoại che ---------- */
function floatShow(el) {
  el.hidden = false;
  if (!el.showPopover) return;
  el.popover = "manual";
  if (el.matches(":popover-open")) el.hidePopover();   // hiện lại để luôn nằm trên hộp thoại vừa mở
  el.showPopover();
}
function floatHide(el) {
  if (el.showPopover && el.matches(":popover-open")) el.hidePopover();
  el.hidden = true;
}
function mkFloat(cls, role) {
  const el = document.createElement("div");
  el.className = cls;
  el.hidden = true;
  if (role) el.setAttribute("role", role);
  document.body.appendChild(el);
  return el;
}

/* ---------- Thông báo nổi ---------- */
const toastEl = mkFloat("toast", "status");
function toast(msg, ms = 3500, kind = "") {
  const text = String(msg == null ? "" : msg);
  const k = kind || (/^Đang .*(\.\.\.|…)$/.test(text) ? "busy" : "");
  toastEl.className = "toast" + (k ? " " + k : "");
  toastEl.innerHTML = (k === "busy" ? '<span class="spin" aria-hidden="true"></span>' : ic(k === "bad" ? "alert" : "check")) + `<span>${esc(text)}</span>`;
  floatShow(toastEl);
  clearTimeout(toast._t);
  toast._t = setTimeout(() => floatHide(toastEl), ms);
}
function toastBad(msg, ms = 6000) { toast(msg, Math.max(ms, 6000), "bad"); }

/* ---------- Hộp thoại hỏi / nhập (thay confirm, prompt, alert của trình duyệt) ---------- */
// Chuỗi "tiêu đề\n\nnội dung...": đoạn đầu thành tiêu đề, phần còn lại thành nội dung
function splitMsg(msg) {
  const t = String(msg).trim(), i = t.indexOf("\n\n");
  return i < 0 ? [t, ""] : [t.slice(0, i), t.slice(i + 2)];
}
function uiDialog({ title, body = "", fields = [], ok = "Đồng ý", cancel = "Để sau", danger = false }) {
  return new Promise((resolve) => {
    const d = document.createElement("dialog");
    d.className = "ask";
    d.setAttribute("aria-label", title);
    d.innerHTML = `<form method="dialog">
      <h2>${esc(title)}</h2>
      ${body ? `<div class="ask-body">${body.split("\n\n").map((p) => p.trim() === "———" ? "<hr>" : `<p>${esc(p).replace(/\n/g, "<br>")}</p>`).join("")}</div>` : ""}
      ${fields.map((f, i) => `<label class="fld"><span>${esc(f.label)}</span><input data-i="${i}" type="${f.type || "text"}" value="${esc(f.value || "")}" placeholder="${esc(f.placeholder || "")}" autocomplete="off">${f.hint ? `<small>${esc(f.hint)}</small>` : ""}</label>`).join("")}
      <div class="ask-act">${cancel ? `<button type="button" class="ghost" data-no>${esc(cancel)}</button>` : ""}<button type="submit" class="primary${danger ? " danger" : ""}" data-yes>${esc(ok)}</button></div>
    </form>`;
    document.body.appendChild(d);
    let val = null;
    $("form", d).addEventListener("submit", (e) => { e.preventDefault(); val = $$("input", d).map((x) => x.value); d.close(); });
    if (cancel) $("[data-no]", d).addEventListener("click", () => d.close());
    d.addEventListener("click", (e) => { if (e.target === d && !fields.length) d.close(); });
    d.addEventListener("close", () => { d.remove(); resolve(val); });
    d.showModal();
    const first = $("input", d) || $(danger ? "[data-no]" : "[data-yes]", d) || $("[data-yes]", d);
    first.focus();
    if (first.select) first.select();
  });
}
// Hỏi có / không. opts: { ok: chữ trên nút đồng ý, cancel, danger }
async function ask(msg, opts = {}) {
  const [title, body] = splitMsg(msg);
  return (await uiDialog({ title, body, ...opts })) !== null;
}
async function tell(msg) {
  const [title, body] = splitMsg(msg);
  await uiDialog({ title, body, ok: "Đã hiểu", cancel: "" });
}
// Nhập một ô (trả về chuỗi, hoặc null nếu bỏ qua)
async function askText(title, field = {}, opts = {}) {
  const r = await uiDialog({ title, body: opts.body || "", fields: [{ label: "Nội dung", ...field }], ok: "Lưu", ...opts });
  return r === null ? null : r[0];
}

/* ---------- Menu thả xuống dùng chung ---------- */
// items: { label, desc, icon, run, href, danger, off (lý do không dùng được), on (đang chọn) } hoặc "-" (vạch ngăn) hoặc { head }
const menuEl = mkFloat("menu-pop", "menu");
let menuFrom = null;
function closeMenu(refocus) {
  if (menuEl.hidden) return;
  floatHide(menuEl);
  if (menuFrom) { menuFrom.setAttribute("aria-expanded", "false"); if (refocus) menuFrom.focus(); }
  menuFrom = null;
}
function openMenu(anchor, items) {
  if (menuFrom === anchor) { closeMenu(); return; }
  closeMenu();
  const list = items.filter(Boolean).filter((x, i, a) => x !== "-" || (i > 0 && i < a.length - 1 && a[i - 1] !== "-"));
  menuEl.innerHTML = list.map((it, i) => {
    if (it === "-") return "<hr>";
    if (it.head) return `<div class="menu-head">${esc(it.head)}</div>`;
    const inner = `${it.icon ? ic(it.icon) : ""}<span class="menu-t"><span>${esc(it.label)}</span>${it.off || it.desc ? `<small>${esc(it.off || it.desc)}</small>` : ""}</span>${it.on ? ic("check", "menu-on") : ""}`;
    const cls = `menu-item${it.danger ? " danger" : ""}`;
    return it.href ? `<a class="${cls}" role="menuitem" data-i="${i}" href="${esc(it.href)}" target="_blank" rel="noopener noreferrer">${inner}</a>`
      : `<button class="${cls}" role="menuitem" data-i="${i}" type="button"${it.off ? " disabled" : ""}>${inner}</button>`;
  }).join("");
  menuEl._items = list;
  menuFrom = anchor;
  anchor.setAttribute("aria-expanded", "true");
  hideTip();
  floatShow(menuEl);
  const a = anchor.getBoundingClientRect(), m = menuEl.getBoundingClientRect(), pad = 8;
  let left = a.right - m.width, top = a.bottom + 6;
  if (left < pad) left = Math.min(a.left, innerWidth - m.width - pad);
  if (top + m.height > innerHeight - pad) top = Math.max(pad, a.top - m.height - 6);
  menuEl.style.left = Math.max(pad, left) + "px";
  menuEl.style.top = top + "px";
  const f = $(".menu-item:not(:disabled)", menuEl);
  if (f) f.focus({ preventScroll: true });
}
menuEl.addEventListener("click", (e) => {
  const b = e.target.closest(".menu-item");
  if (!b) return;
  const it = menuEl._items[Number(b.dataset.i)];
  closeMenu(true);
  if (it.run) it.run();
});
menuEl.addEventListener("keydown", (e) => {
  const all = $$(".menu-item:not(:disabled)", menuEl), i = all.indexOf(document.activeElement);
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    all[(i + (e.key === "ArrowDown" ? 1 : -1) + all.length) % all.length].focus();
  } else if (e.key === "Escape" || e.key === "Tab") { e.preventDefault(); e.stopPropagation(); closeMenu(true); }
});
document.addEventListener("pointerdown", (e) => { if (!menuEl.hidden && !menuEl.contains(e.target) && !(menuFrom && menuFrom.contains(e.target))) closeMenu(); }, true);
window.addEventListener("resize", () => closeMenu());
document.addEventListener("scroll", (e) => { if (!menuEl.contains(e.target)) closeMenu(); }, true);

/* ---------- Chú thích khi rê chuột: dùng luôn thuộc tính title có sẵn, hiện nhanh và đẹp hơn của trình duyệt ---------- */
const tipEl = mkFloat("tip", "tooltip");
let tipT = 0, tipFor = null;
function hideTip() { clearTimeout(tipT); tipFor = null; if (!tipEl.hidden) floatHide(tipEl); }
function showTip(el) {
  tipEl.textContent = el.dataset.tip;
  floatShow(tipEl);
  const a = el.getBoundingClientRect(), t = tipEl.getBoundingClientRect(), pad = 8;
  let top = a.top - t.height - 8;
  if (top < pad) top = a.bottom + 8;
  tipEl.style.left = Math.min(Math.max(pad, a.left + a.width / 2 - t.width / 2), innerWidth - t.width - pad) + "px";
  tipEl.style.top = top + "px";
}
function tipEnter(e) {
  const el = e.target.closest && e.target.closest("[title], [data-tip]");
  if (el === tipFor) return;
  hideTip();
  if (!el) return;
  if (el.title) {
    el.dataset.tip = el.title;
    if (!el.getAttribute("aria-label") && !el.textContent.trim()) el.setAttribute("aria-label", el.title);
    el.removeAttribute("title");
  }
  if (!el.dataset.tip || el === menuFrom || el.innerText.trim() === el.dataset.tip) return;   // chữ trên nút đã nói đủ thì khỏi nhắc lại
  tipFor = el;
  tipT = setTimeout(() => { if (el.isConnected) showTip(el); }, 350);
}
document.addEventListener("pointerover", tipEnter);
document.addEventListener("focusin", (e) => { if (e.target.matches && e.target.matches(":focus-visible")) tipEnter(e); });
document.addEventListener("focusout", hideTip);
document.addEventListener("pointerdown", hideTip, true);
document.addEventListener("scroll", hideTip, true);

/* ---------- <select data-seg>: hiện thành dãy nút bấm, giá trị vẫn nằm ở select như cũ ---------- */
function segSelect(sel) {
  const box = document.createElement("div");
  box.className = "seg";
  box.setAttribute("role", "radiogroup");
  sel.hidden = true;
  sel.after(box);
  const draw = () => {
    box.innerHTML = [...sel.options].map((o) => `<button type="button" role="radio" aria-checked="${o.selected}" data-v="${esc(o.value)}"${o.selected ? ' class="on"' : ""}${sel.disabled ? " disabled" : ""}>${o.dataset.icon ? ic(o.dataset.icon) : ""}${esc(o.textContent)}</button>`).join("");
  };
  const proto = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
  Object.defineProperty(sel, "value", { get() { return proto.get.call(sel); }, set(v) { proto.set.call(sel, v); draw(); } });
  box.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || b.dataset.v === sel.value) return;
    sel.value = b.dataset.v;
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  });
  draw();
}
$$("select[data-seg]").forEach(segSelect);
