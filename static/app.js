"use strict";
/* Các màn hình của app. Hàm dùng chung ($, esc, ic, toast, ask, openMenu, segSelect...) nằm ở ui.js. */

async function api(path, method = "GET", body) {
  const opt = { method, headers: {} };
  if (method !== "GET") {
    opt.headers["Content-Type"] = "application/json";
    opt.body = JSON.stringify(body || {});
  }
  const r = await fetch(path, opt);
  let data = {};
  try { data = await r.json(); } catch (e) { /* không phải JSON */ }
  if (method !== "GET" && !path.startsWith("/api/fb/")) fbuSoon();   // thao tác có thể đã dùng lượt gọi Facebook
  if (!r.ok) {
    const err = new Error(data.error || "Lỗi " + r.status);
    err.data = data;
    throw err;
  }
  return data;
}

/* ---------- Lượt gọi Facebook (giới hạn của app, xem core/fbgate.py) ---------- */
const fbu = { data: null, soon: null };
function renderFbu(u) {
  fbu.data = u;
  $("#fbu-chip").className = "fbu-chip " + (u.paused_minutes ? "paused" : u.level || "ok");
  $("#fbu-text").textContent = u.paused_minutes ? `Facebook tạm dừng ${u.paused_minutes} phút` : `Lượt gọi Facebook ${u.used}/${u.budget}`;
  $("#fbu-meter").style.width = Math.min(100, Math.round(100 * u.used / Math.max(u.budget, 1))) + "%";
  const bar = $("#fbu-bar");
  bar.max = Math.max(u.budget, 1);
  bar.value = Math.min(u.used, u.budget);
  $("#fbu-main").textContent = `Đã dùng ${u.used}/${u.budget} lượt, còn ${u.remaining}.` +
    (u.remaining <= 0 && u.next_free_minutes ? ` Có chỗ trống lại sau khoảng ${u.next_free_minutes} phút.` : "");
  $("#fbu-split").textContent = `Bạn thao tác ${u.user_used}, kiểm tra nền ${u.poll_used}, comment ${u.comment_used}.`;
  const f = u.usage || {};
  const pct = (x) => Math.round(Math.max(x.call_count || 0, x.total_cputime || 0, x.total_time || 0));
  const bits = [];
  if (f.app) bits.push(`app ${pct(f.app)}%`);
  if (f.page) bits.push(`Page ${pct(f.page)}%`);
  $("#fbu-fb").textContent = bits.length ? `Facebook báo đã dùng ${bits.join(", ")} hạn mức.` : "Facebook chưa báo mức dùng.";
  const p = $("#fbu-pause");
  p.hidden = !u.paused_minutes;
  p.textContent = u.paused_minutes
    ? `App đang tạm dừng mọi lệnh gọi Facebook khoảng ${u.paused_minutes} phút${u.paused_reason ? " (" + u.paused_reason + ")" : ""}, rồi tự chạy lại.` : "";
  $("#fbu-clear").hidden = !u.paused_minutes;
  const c = u.costs || {};
  $("#fbu-cost").textContent = `Mỗi video tốn khoảng: hẹn giờ ${c.schedule} lượt, huỷ ${c.cancel}, đổi giờ ${c.retime}, kiểm tra ${c.check}, comment ${c.comment}.`;
}
async function loadFbUsage() {
  try { renderFbu(await api("/api/fb/usage")); } catch (e) { /* app chưa chạy hoặc mất kết nối: giữ số cũ */ }
}
function fbuSoon() {   // sau một thao tác: cập nhật số đếm (gộp nhiều lần gọi liên tiếp)
  clearTimeout(fbu.soon);
  fbu.soon = setTimeout(loadFbUsage, 700);
}
function fbuPopup(open) {
  $("#fbu-pop").hidden = !open;
  $("#fbu-chip").setAttribute("aria-expanded", open ? "true" : "false");
  if (open) loadFbUsage();
}
$("#fbu-chip").addEventListener("click", (e) => { e.stopPropagation(); fbuPopup($("#fbu-pop").hidden); });
document.addEventListener("click", (e) => { if (!$("#fbu-pop").hidden && !e.target.closest("#fbu-pop") && !e.target.closest("dialog")) fbuPopup(false); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#fbu-pop").hidden) fbuPopup(false); });
$("#fbu-clear").addEventListener("click", async () => {
  if (!(await ask("Bỏ trạng thái tạm dừng?\n\nChỉ nên bỏ khi bạn chắc Facebook đã hết giới hạn. Bỏ sớm mà Facebook vẫn đang chặn thì thời gian bị chặn có thể kéo dài thêm.", { ok: "Bỏ tạm dừng" }))) return;
  try { renderFbu(await api("/api/fb/usage/clear", "POST")); toast("Đã bỏ trạng thái tạm dừng."); } catch (e) { toastBad(e.message); }
});
setInterval(() => { if (!document.hidden) loadFbUsage(); }, 20000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) loadFbUsage(); });
loadFbUsage();

const STATUS_LABEL = { running: "Đang chạy", done: "Xong", error: "Lỗi", cancelled: "Đã dừng" };

/* ---------- Theo dõi tác vụ nền ---------- */
function follow(jobId, pre, bar, onDone, onTick) {
  let since = 0;
  const token = pre._follow = {};
  pre.hidden = false;
  pre.textContent = "";
  if (bar) { bar.hidden = false; bar.value = 0; bar.max = 1; }
  const tick = async () => {
    if (!onDone && pre._follow !== token) return;   // Nhật ký: đã bấm xem tác vụ khác
    try {
      const j = await api(`/api/jobs/${jobId}?since=${since}`);
      if (!onDone && pre._follow !== token) return;
      since = j.next;
      if (j.logs.length) {
        pre.textContent += j.logs.join("\n") + "\n";
        pre.scrollTop = pre.scrollHeight;
      }
      if (bar) { bar.max = Math.max(j.progress.total, 1); bar.value = j.progress.done; }
      if (onTick) onTick(j);
      if (j.status === "running") {
        setTimeout(tick, 1200);
      } else {
        fbuSoon();
        pre.textContent += `— ${STATUS_LABEL[j.status] || j.status}: ${j.result}\n`;
        pre.scrollTop = pre.scrollHeight;
        if (onDone) onDone(j);
      }
    } catch (e) {
      pre.textContent += "Lỗi: " + e.message + "\n";
      if (onDone) onDone({ status: "error" });
    }
  };
  tick();
}

async function waitJob(id, onTick) {
  for (;;) {
    const j = await api(`/api/jobs/${id}`);
    if (onTick) onTick(j);
    if (j.status !== "running") { fbuSoon(); return j; }
    await new Promise((r) => setTimeout(r, 800));
  }
}

/* ---------- Danh sách Fanpage (dùng chung) ---------- */
const pg = { list: [] };
const DAY_SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const DEFAULT_TZ = "Asia/Ho_Chi_Minh";
async function loadPages() {
  try {
    pg.list = (await api("/api/pages")).pages;
    renderSide();
  } catch (e) {
    toastBad(e.message);
  }
  return pg.list;
}
function pageById(id) { return pg.list.find((p) => p.id === id); }
// Tên hiển thị: bỏ đuôi " - ID" mà app tự thêm, trừ khi có hai Page trùng tên
function pageName(p) {
  if (typeof p === "string") p = pageById(p) || { id: p, name: p };
  const short = (x) => (x.name.endsWith(" - " + x.id) ? x.name.slice(0, -(x.id.length + 3)) : x.name);
  const n = short(p);
  return pg.list.some((x) => x.id !== p.id && short(x) === n) ? p.name : n;
}
function pageColor(id) { const i = pg.list.findIndex((p) => p.id === id); return i >= 0 && i < 6 ? `var(--pg${i})` : "var(--pg)"; }
function initials(name) {
  const w = name.replace(/[^\p{L}\p{N} ]/gu, " ").trim().split(/\s+/).filter(Boolean);
  if (!w.length) return "?";
  return (w.length > 1 ? [...w[0]][0] + [...w[w.length - 1]][0] : w[0].slice(0, 2)).toUpperCase();
}
function avatar(id, cls = "") { return `<span class="ava ${cls}" style="--c:${pageColor(id)}" aria-hidden="true">${esc(initials(pageName(id)))}</span>`; }
function pageTz(p = curPage()) { return (p && p.effective && p.effective.tz) || DEFAULT_TZ; }
function pageOptions(selected) {
  return pg.list.map((p) => `<option value="${esc(p.id)}"${p.id === selected ? " selected" : ""}>${esc(pageName(p))}</option>`).join("");
}
function rememberPage(key, id) { try { localStorage.setItem(key, id); } catch (e) { /* bỏ qua */ } }
function recalledPage(key) { try { return localStorage.getItem(key) || ""; } catch (e) { return ""; } }

/* ---------- Điều hướng: màn hình (thanh bên) và Fanpage đang xem ---------- */
// app.scope = Fanpage đang xem, dùng chung cho Video, Lịch, Thống kê, Nhật ký, Tải video: "__all", "__none" (chưa gán Page) hoặc ID Page
const app = { view: "", sub: "pages", scope: recalledPage("lib-scope") || "__all" };
const VIEWS = { overview: "Tổng quan", download: "Tải video", videos: "Video", calendar: "Lịch", stats: "Thống kê", settings: "Cài đặt", jobs: "Nhật ký" };
const SUBS = ["pages", "page", "folders", "post", "download", "notify"];
const SCOPED = ["videos", "calendar", "stats", "jobs"];   // màn hình có nút chọn Fanpage cạnh tiêu đề
const side = { counts: {}, none: 0 };   // số trên thanh bên: { idPage: { new, problem } }, none = video chưa gán Page

function libPageId() { return pageById(app.scope) ? app.scope : ""; }   // "" = đang xem nhiều Page / chưa gán
function curPage() { return pageById(libPageId()); }
function busyMsg() { return schedRunning ? "Đang hẹn lịch cho Fanpage hiện tại, đợi xong rồi hãy chuyển." : ""; }

function syncHash() {
  const sc = app.scope === "__all" ? "all" : app.scope === "__none" ? "none" : encodeURIComponent(app.scope);
  const h = app.view === "settings" ? `settings/${app.sub}${app.sub === "page" ? "/" + sc : ""}` : SCOPED.includes(app.view) ? `${app.view}/${sc}` : app.view;
  history.replaceState(null, "", "#" + h);
}
const LOADERS = {
  overview: () => loadOverview(), download: () => renderDlHeader(), videos: () => loadLibrary(), calendar: () => loadCalendar(),
  stats: () => loadStats(), jobs: () => loadJobs(), settings: () => loadSettingsSub(),
};
async function showView(name, sub) {
  if (!VIEWS[name]) name = "overview";
  if (!pg.list.length) await loadPages();
  if (app.scope !== "__all" && app.scope !== "__none" && !pageById(app.scope)) app.scope = "__all";
  if (app.scope === "__none" && name !== "videos") app.scope = "__all";   // "Chưa gán Page" chỉ có nghĩa ở mục Video
  const was = app.view;
  app.view = name;
  if (name === "settings") {
    app.sub = SUBS.includes(sub) ? sub : "pages";
    if (app.sub === "page" && !libPageId()) app.sub = "pages";
    $$(".subpanel").forEach((p) => p.classList.toggle("active", p.id === "sub-" + app.sub));
    $$("#setnav button").forEach((b) => b.classList.toggle("active", b.dataset.sub === (app.sub === "page" ? "pages" : app.sub)));
  }
  if (was !== name) { lib.selected.clear(); selMsg(""); updateSchedCount(); }
  if (was !== name || name === "settings") window.scrollTo(0, 0);
  $$(".tab").forEach((s) => s.classList.toggle("active", s.id === "tab-" + name));
  document.title = `${VIEWS[name]} · Quản lý video`;
  syncHash();
  renderSide();
  LOADERS[name]();
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-view]");
  if (b) showView(b.dataset.view);
});
$("#setnav").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-sub]");
  if (b) showView("settings", b.dataset.sub);
});

// Đổi Fanpage đang xem: trạng thái của Page cũ (video đã chọn, bộ lọc, tuần đang xem, khung lên lịch) được dọn đi
function setScope(id) {
  if (id === app.scope) return true;
  const busy = busyMsg();
  if (busy) { toastBad(busy); return false; }
  app.scope = id;
  rememberPage("lib-scope", id);
  lib.selected.clear();
  lib.hold.clear();
  lib.status = lib.edit = "all";   // Page mới thì xem từ đầu, không giữ bộ lọc của Page cũ (goPage đặt lại sau nếu cần)
  $("#lib-q").value = "";
  $("#lib-channel").value = "__all";
  selMsg("");
  cal.start = "";
  resetSchedPanel();
  return true;
}
function pickScope(id) {
  if (!setScope(id)) return;
  if (app.view === "settings") showView("settings", id === "__all" ? "pages" : "page");
  else if (id === "__none" || (app.view === "overview" && id !== "__all")) showView("videos");
  else showView(app.view);
}
// Mở một màn hình cho đúng một Page (từ Tổng quan, Cài đặt...)
function goPage(id, view, opt = {}) {
  if (!setScope(id)) return;
  lib.hold.clear();
  if (opt.status) { lib.status = opt.status; lib.edit = "all"; $("#lib-q").value = ""; }
  if (opt.edit) { lib.edit = opt.edit; lib.status = "all"; $("#lib-q").value = ""; }
  showView(view, opt.sub);
}
function scopeInfo(id = app.scope) {
  if (id === "__none") return { name: "Chưa gán Page", ava: `<span class="ava all">${ic("folder")}</span>` };
  const p = pageById(id);
  return p ? { name: pageName(p), ava: avatar(p.id) } : { name: "Tất cả Fanpage", ava: `<span class="ava all">${ic("layers")}</span>` };
}
function renderSide() {
  const lit = SCOPED.includes(app.view) || app.view === "download" || (app.view === "settings" && app.sub === "page");
  const item = (id, extra = "") => {
    const s = scopeInfo(id), on = lit && app.scope === id;
    return `<button type="button" class="scope-item${on ? " on" : ""}" data-scope="${esc(id)}" title="${esc(s.name)}"${on ? ' aria-current="true"' : ""}>${s.ava}<span class="nm">${esc(s.name)}</span>${extra}</button>`;
  };
  $("#scope-list").innerHTML = item("__all") + pg.list.map((p) => {
    const c = side.counts[p.id] || {};
    return item(p.id, (c.problem ? `<span class="n alert" title="${c.problem} bài lỗi hoặc quá giờ">${c.problem}</span>` : "") +
      (c.new && !c.problem ? `<span class="n" title="${c.new} video chưa lên lịch">${c.new}</span>` : ""));
  }).join("") + (side.none ? item("__none", `<span class="n" title="${side.none} video trong thư mục chưa gán Fanpage">${side.none}</span>`) : "");
  $$(".nav button").forEach((b) => {
    const on = b.dataset.view === app.view;
    b.classList.toggle("active", on);
    if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  const s = scopeInfo();
  $$("[data-scope-pill]").forEach((b) => { b.innerHTML = `${s.ava}<span class="nm">${esc(s.name)}</span>${ic("down")}`; });
}
$("#scope-list").addEventListener("click", (e) => {
  const b = e.target.closest("[data-scope]");
  if (b) pickScope(b.dataset.scope);
});
$$("[data-scope-pill]").forEach((b) => b.addEventListener("click", () => openMenu(b, [
  { label: "Tất cả Fanpage", icon: "layers", on: app.scope === "__all", run: () => pickScope("__all") }, "-",
  ...pg.list.map((p) => ({ label: pageName(p), on: app.scope === p.id, run: () => pickScope(p.id) })),
  side.none ? "-" : null,
  side.none ? { label: "Chưa gán Page", icon: "folder", desc: `${side.none} video`, on: app.scope === "__none", run: () => pickScope("__none") } : null,
])));

/* ---------- Tải video: chọn thư mục; Page đi theo thư mục (thư mục mới thì chọn Page ở ô "Đăng lên Fanpage") ---------- */
const dlf = { owners: new Map(), pick: "" };   // owners: tên thư mục -> Page Facebook ("" = chưa gán); pick: Page bạn tự chọn cho thư mục mới
function dlPage() { return $("#dl-target").value; }
function renderDlHeader() {
  const sel = $("#dl-target");
  sel.innerHTML = '<option value="">Chưa đăng lên đâu</option>' + pageOptions("");
  if (!sel.disabled) sel.value = dlf.pick = libPageId();
  loadDlFolders();
  dlAttach();
  dlDetect();
}
// Thư mục có sẵn thì Page theo thư mục đó (khoá ô Page); thư mục mới thì chọn Page tuỳ ý
function syncDlTarget() {
  const name = $("#dl-folder").value.trim();
  const sel = $("#dl-target"), note = $("#dl-target-note");
  if (name && dlf.owners.has(name)) {
    const p = pageById(dlf.owners.get(name));
    sel.value = p ? p.id : "";
    sel.disabled = true;
    note.textContent = p ? `Thư mục "${name}" đang thuộc ${pageName(p)}.` : `Thư mục "${name}" chưa gán Fanpage. Muốn đăng thì gán ở Cài đặt > Thư mục.`;
  } else {
    if (sel.disabled) sel.value = pageById(dlf.pick) ? dlf.pick : "";   // vừa rời thư mục có sẵn: trả lại Page bạn đã chọn
    sel.disabled = false;
    note.textContent = sel.value ? "" : "Chưa chọn Fanpage: video vẫn được tải về, muốn đăng thì gán Fanpage cho thư mục sau.";
  }
}
async function loadDlFolders() {
  try {
    const d = await api("/api/folders");
    dlf.owners = new Map(d.folders.map((f) => [f.name, f.targets.facebook.id || ""]));
    $("#dl-folders").innerHTML = d.folders.map((f) => `<option value="${esc(f.name)}">${esc(pageById(f.targets.facebook.id) ? pageName(f.targets.facebook.id) : "chưa gán Fanpage")}</option>`).join("");
  } catch (e) { /* bỏ qua, chỉ là gợi ý */ }
  syncDlTarget();
}
$("#dl-folder").addEventListener("input", syncDlTarget);
$("#dl-target").addEventListener("change", () => { dlf.pick = $("#dl-target").value; syncDlTarget(); });
// Nhận loại link đang dán: chỉ hiện ô nào có nghĩa với link đó
const DL_SRC = [["YouTube", /youtube\.com|youtu\.be/i], ["TikTok", /tiktok\.com/i], ["Rednote", /xiaohongshu\.com|rednote\.com|xhslink\.com/i], ["Bilibili", /bilibili\.com|b23\.tv/i]];
function dlDetect() {
  const links = $("#dl-url").value.match(/https?:\/\/[^\s<>"']+/gi) || [];
  const kinds = DL_SRC.map(([n, re]) => [n, links.filter((u) => re.test(u)).length]).filter((x) => x[1]);
  const other = links.length - kinds.reduce((a, x) => a + x[1], 0);
  $("#dl-detect").innerHTML = kinds.map(([n, c]) => `<span class="badge brand">${n}${c > 1 ? " " + c : ""}</span>`).join("") +
    (other ? `<span class="badge warn" title="App chỉ tải được từ YouTube, TikTok, Rednote, Bilibili">${other} link lạ</span>` : "");
  const red = kinds.some((x) => x[0] === "Rednote");
  $("#dl-content-wrap").hidden = !red;
  $("#rn-help").hidden = !red;
  $("#dl-kind-wrap").hidden = !links.some((u) => /youtube\.com\/(@|channel\/|c\/|user\/)/i.test(u));
}
$("#dl-url").addEventListener("input", dlDetect);
$("#rn-help").addEventListener("click", () => $("#rn-dlg").showModal());
$("#dl-cookies").addEventListener("click", () => showView("settings", "download"));
$$("[data-close]").forEach((b) => b.addEventListener("click", () => b.closest("dialog").close()));
["#rn-dlg", "#rm-dlg"].forEach((s) => $(s).addEventListener("click", (e) => { if (e.target === $(s)) $(s).close(); }));
let dlJob = null;
let dlRunning = false;
function fmtBytes(n) {
  if (!n) return "0 MB";
  return n >= 1e9 ? `${(n / 1e9).toFixed(2)} GB` : `${(n / 1e6).toFixed(n >= 1e8 ? 0 : 1)} MB`;
}
function fmtEta(sec) {
  if (sec == null) return "";
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
  return h ? `${h} giờ ${m} phút` : m ? `${m} phút` : `${sec} giây`;
}
// Thanh % của file đang tải (job.data.file do hàm báo tiến độ của yt-dlp ghi)
function dlFileShow(f) {
  const box = $("#dl-prog");
  if (!f) { box.hidden = true; return; }
  box.hidden = false;
  const bar = $("#dl-prog-bar");
  if (f.pct == null) bar.removeAttribute("value"); else bar.value = f.pct;
  const bits = [`${f.part ? `File ${f.part}` : "File"}: ${f.pct == null ? "?" : f.pct.toFixed(1) + "%"}`,
    f.total ? `${fmtBytes(f.got)} / ${fmtBytes(f.total)}` : fmtBytes(f.got)];
  if (f.speed) bits.push(`${fmtBytes(f.speed)}/giây`);
  if (f.eta != null) bits.push(`còn khoảng ${fmtEta(f.eta)}`);
  $("#dl-prog-txt").textContent = bits.join(" · ") + " · " + f.name;
}
function dlFollow(jobId) {
  const btn = $("#dl-btn");
  dlJob = jobId;
  dlRunning = true;
  btn.disabled = true;
  $("#dl-cancel").hidden = false;
  $("#dl-run").hidden = false;
  $("#dl-run-t").textContent = "Đang tải";
  follow(jobId, $("#dl-log"), $("#dl-bar"), (j) => {
    dlRunning = false;
    btn.disabled = false;
    $("#dl-cancel").hidden = true;
    $("#dl-bar").hidden = true;
    $("#dl-run-t").textContent = { done: "Đã tải xong", cancelled: "Đã dừng tải" }[j.status] || "Tải bị lỗi";
    dlFileShow(null);
    showDlErrors(j.data && j.data.link_errors);
    if (j.data && j.data.links_removed) $("#dl-file-info").textContent = `Đã xoá ${j.data.links_removed} link đã xong khỏi file .txt.`;
    if (j.status === "done") toast(dlFor ? "Tải xong. Video nằm ở mục Video, tab Chưa lên lịch." : "Tải xong. Muốn đăng thì gán Fanpage cho thư mục ở Cài đặt > Thư mục.", 7000);
  }, (j) => dlFileShow(j.status === "running" && j.data ? j.data.file : null));
}
// Mở lại trang (hoặc quay lại màn Tải) khi đang có lượt tải chạy: theo dõi tiếp lượt đó
async function dlAttach() {
  if (dlRunning) return;
  try {
    const run = (await api("/api/jobs")).find((j) => j.kind === "download" && j.status === "running");
    if (run && !dlRunning) { dlFor = run.page_id || ""; dlFollow(run.id); }
  } catch (e) { /* bỏ qua */ }
}
let dlFor = "";   // Page đang được tải video ("" = tải không gắn Fanpage)
let dlTxts = [];  // các file .txt đã chọn qua hộp thoại macOS [{path, name, links}]: link xong sẽ được xoá khỏi các file này
function dlTxtPaths() {   // chỉ gửi file nào mà ô link vẫn còn link lấy từ file đó
  const box = $("#dl-url").value;
  if (!box.trim()) dlTxts = [];   // ô trống: quên các file đã nạp trước đó
  return dlTxts.filter((t) => t.links.some((u) => box.includes(u))).map((t) => t.path);
}
function showDlErrors(list) {
  const el = $("#dl-errors");
  if (!list || !list.length) { el.hidden = true; el.innerHTML = ""; return; }
  el.innerHTML = `<b>${list.length} link lỗi, mở từng link để tự kiểm tra</b><ol>` +
    list.map((x) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.url)}</a><span class="hint"> ${esc(x.reason)}</span></li>`).join("") +
    `</ol><button class="ghost sm" type="button" id="dl-errors-copy">${ic("copy")}Chép danh sách link lỗi</button>`;
  el.hidden = false;
  $("#dl-errors-copy").addEventListener("click", () => veCopy(list.map((x) => x.url).join("\n"), "Đã chép link lỗi."));
}
$("#dl-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = $("#dl-btn");
  btn.disabled = true;
  dlRunning = true;
  dlFor = dlPage();
  showDlErrors([]);
  try {
    const r = await api("/api/download", "POST", {
      txt_paths: dlTxtPaths(),
      redownload_removed: $("#dl-again").checked,
      url: $("#dl-url").value,
      folder: $("#dl-folder").value,
      kind: $("#dl-kind").value,
      content: $("#dl-content").value,
      limit: $("#dl-limit").value,
      note: $("#dl-note").value,
      confirm: $("#dl-confirm").checked,
      page_id: dlPage(),
    });
    dlFollow(r.job);
  } catch (err) {
    dlRunning = false;
    btn.disabled = false;
    toastBad(err.message);
  }
});
function addDlLinks(uniq, name, canEdit) {
  const box = $("#dl-url");
  box.value = (box.value.trim() ? box.value.trim() + "\n" : "") + uniq.join("\n");
  $("#dl-file-info").textContent = `Đã lấy ${uniq.length} link từ ${name}` + (uniq.length > 1000 ? ". Nhiều hơn 1000 link: hãy chia ra tải từng đợt." :
    canEdit ? ". Link tải xong được xoá khỏi file, link lỗi giữ lại." : ". File mở bằng trình duyệt nên app không tự xoá link đã xong được.");
  dlDetect();
  toast(`Đã lấy ${uniq.length} link từ ${name}`);
}
$("#dl-file-btn").addEventListener("click", async () => {
  const btn = $("#dl-file-btn");
  btn.disabled = true;
  try {
    const r = await api("/api/download/pick-txt", "POST", {});   // hộp thoại chọn file của macOS (server biết đường dẫn để xoá link đã xong)
    if (r.cancelled) return;
    if (!r.links.length) { toastBad("Không thấy link YouTube, TikTok, Rednote hay Bilibili nào trong file này."); return; }
    if (!$("#dl-url").value.trim()) dlTxts = [];
    dlTxts = dlTxts.filter((t) => t.path !== r.path).concat([r]);
    addDlLinks(r.links, r.name, true);
  } catch (err) {
    toastBad(err.message + " Chuyển sang mở file bằng trình duyệt.");
    $("#dl-file").click();
  } finally {
    btn.disabled = false;
  }
});
$("#dl-file").addEventListener("change", async (e) => {
  const f = e.target.files && e.target.files[0];
  e.target.value = "";   // cho phép chọn lại cùng một file
  if (!f) return;
  if (f.size > 2 * 1024 * 1024) { toastBad("File quá lớn (tối đa 2 MB). Chỉ cần file .txt chứa link."); return; }
  try {
    const links = ((await f.text()).match(/https?:\/\/[^\s<>"']+/gi) || []).map((u) => u.replace(/[.,;:!?)\]}>]+$/, ""));
    const uniq = [...new Set(links)];
    if (!uniq.length) { toastBad("Không thấy link nào trong file này."); return; }
    addDlLinks(uniq, f.name, false);
  } catch (err) {
    toastBad("Không đọc được file: " + err.message);
  }
});
$("#rn-script-copy").addEventListener("click", async () => {
  try {
    const r = await fetch("/api/tools/rednote-script", { cache: "no-store" });
    if (!r.ok) throw new Error("Không đọc được script");
    await veCopy(await r.text(), "Đã chép script. Mở trang Rednote, bấm F12, vào Console rồi dán.");
  } catch (err) {
    toastBad(err.message);
  }
});
$("#dl-cancel").addEventListener("click", () => {
  if (dlJob) api(`/api/jobs/${dlJob}/cancel`, "POST").then(() => toast("Đang dừng..."));
});

/* ---------- Video ---------- */
const lib = { videos: [], loaded: false, selected: new Set(), status: "all", edit: "all", reelcheck: { available: true, enabled: true }, removed: [], hold: new Set() };
// lib.hold: video vừa đổi trạng thái bằng nhãn nền tảng, giữ lại ở tab đang xem để còn bấm tiếp (đổi tab hoặc đổi Page thì thôi)
// Video đã kiểm tra mà không đạt yêu cầu Reels: không chọn được, app cũng bỏ qua khi hẹn giờ
function isBadReel(v) { return !v.scheduled && !!v.reel_check && v.reel_check.state === "error"; }
// Loại thao tác hàng loạt áp dụng được cho video: new = lên lịch, cancel = huỷ lịch (đã hẹn, chưa đăng), rebook = hẹn lại (lỗi / không thấy), "" = không chọn được
function selKind(v) {
  if (!v.scheduled && v.is_source) return "";   // video nguồn đã có bản làm ra: không hẹn giờ, không xoá
  if (fbByHand(v)) return edDeletable(v) ? "done" : "";   // đã đăng tay: không hẹn giờ lại
  if (!v.scheduled) return isBadReel(v) ? "bad" : "new";   // bad: không đạt Reels, chỉ để xoá (không hẹn giờ được)
  if (v.scheduled === "?") return "";
  if (v.publish_status === "published") return edDeletable(v) ? "done" : "";   // done: đã đăng, chọn để xoá
  return ["error", "missing"].includes(v.publish_status) ? "rebook" : "cancel";
}
// "Chọn tất cả" của từng tab chọn loại nào (tab Tất cả chỉ chọn video chưa lên lịch để không lỡ huỷ lịch hàng loạt)
const SELALL_KINDS = { all: ["new"], new: ["new"], pending: ["cancel"], problem: ["cancel", "rebook"], published: ["done"], xmissing: [] };
const SELALL_FOR = { all: "để lên lịch", new: "để lên lịch", pending: "để huỷ lịch", problem: "để hẹn lại hoặc huỷ lịch", published: "để xoá" };
const EMPTY_TAB = {
  new: ["Không có video nào chưa lên lịch", "Tải thêm video để có bài đăng tiếp."],
  pending: ["Chưa hẹn bài nào", "Vào tab Chưa lên lịch, chọn video rồi bấm Lên lịch."],
  published: ["Chưa có bài nào đã đăng", "Bài đăng thành công sẽ nằm ở đây."],
  problem: ["Không có bài lỗi hay quá giờ", "Mọi bài đã hẹn đều ổn."],
  xmissing: ["Đã đăng đủ mọi nơi", "Không còn video nào thiếu nền tảng."],
};
function byRel(rel) { return lib.videos.find((v) => v.rel === rel); }
function selectedBy(kind) {
  const m = new Map(lib.videos.map((v) => [v.rel, v]));
  return [...lib.selected].filter((r) => m.has(r) && selKind(m.get(r)) === kind);
}
// Page của các video đã chọn ("" = thuộc nhiều Page hoặc chưa gán): đang xem Tất cả Fanpage vẫn thao tác hàng loạt được
function pageOfRels(rels, key) {
  const ids = new Set(rels.map((r) => (byRel(r) || {})[key] || ""));
  const id = ids.size === 1 ? [...ids][0] : "";
  return pageById(id) ? id : "";
}
const MIXED = "Các video đã chọn thuộc nhiều Fanpage (hoặc thư mục chưa gán Fanpage). Chọn video của một Fanpage thôi rồi thử lại.";

/* ---------- Đăng đa nền tảng: Instagram / YouTube / TikTok đăng tay, app ghi trạng thái (xpost.json) ---------- */
const XP_LABEL = { facebook: "Facebook", instagram: "Instagram", youtube: "YouTube", tiktok: "TikTok" };
const XP_ST = { todo: "Chưa đăng", scheduled: "Đã hẹn", posted: "Đã đăng" };
const XP_IC = { todo: "plus", scheduled: "clock", posted: "check", bad: "alert" };
function xpostMissing(v) {
  return (v.xpost_required || []).filter((p) => !v.xpost || !v.xpost[p] || !["scheduled", "posted"].includes(v.xpost[p].status));
}
// Đã lên ít nhất một nơi (hẹn qua app hoặc đánh dấu tay) mà còn thiếu nơi khác
function xpostPartial(v) {
  const miss = xpostMissing(v);
  return !!miss.length && (!!v.scheduled || miss.length < v.xpost_required.length);
}
function safeXpLink(u) {
  return /^https:\/\/([a-z0-9-]+\.)*(youtube\.com|youtu\.be|tiktok\.com|facebook\.com|fb\.watch|instagram\.com)\//i.test(u || "") ? u : "";
}
function fbShort(v) {
  if (v.publish_status === "published") return ["Đã đăng", "posted"];
  if (["error", "missing"].includes(v.publish_status)) return ["Lỗi", "bad"];
  return v.overdue ? ["Quá giờ", "bad"] : ["Đã hẹn", "scheduled"];
}
function xpostHtml(v) {
  const req = v.xpost_required || [];
  if (!req.length) return "";
  const own = v.scheduled ? fbShort(v) : null;   // Facebook hẹn qua app: chỉ để xem, trạng thái do lịch lo
  const fb = own ? `<span class="xp-st xp-${own[1]}" title="Facebook: ${esc(own[0])}" aria-label="Facebook: ${esc(own[0])}">${ic("facebook")}${ic(XP_IC[own[1]], "s")}</span>` : "";
  return `<div class="xp">${fb}${req.map((p) => {
    const f = xpostFace(v, p);
    return `<button class="${f.cls}" type="button" data-act="xp" data-p="${esc(p)}" title="${esc(f.tip)}" aria-label="${esc(f.tip)}">${f.html}</button>`;
  }).join("")}</div>`;
}
const XP_NEXT = { todo: "scheduled", scheduled: "posted", posted: "todo" };
const XP_DBL = 380;   // mili giây: bấm lần hai trong khoảng này là bấm đôi
let xpTap = null;     // lần bấm đang chờ xem có phải bấm đôi không: {rel, p, to, timer}
function xpostOf(v, p) { return (v.xpost && v.xpost[p]) || { status: "todo", url: "" }; }
// Hình và lời nhắc của nhãn một nền tảng ở trạng thái st
function xpostFace(v, p, st = xpostOf(v, p).status) {
  const tip = st === "posted" && xpostOf(v, p).url ? "Bấm để chọn hoặc mở bài" : `Bấm để đổi sang ${XP_ST[XP_NEXT[st]]}, bấm đôi để chọn`;
  return { cls: "xp-st xp-" + st, tip: `${XP_LABEL[p]}: ${XP_ST[st]}. ${tip}`, html: ic(p) + ic(XP_IC[st], "s") };
}
function xpostPaint(b, v, p, st) {
  const f = xpostFace(v, p, st);
  b.className = f.cls;
  b.innerHTML = f.html;
  b.setAttribute("aria-label", f.tip);
  b.removeAttribute("title");
  b.dataset.tip = f.tip;
}
function xpostChip(rel, p) {
  const card = $$("#lib-grid .card").find((c) => c.dataset.rel === rel);
  return card ? $(`[data-act="xp"][data-p="${p}"]`, card) : null;
}
function xpostTapSave() {
  const t = xpTap;
  if (!t) return;
  clearTimeout(t.timer);
  xpTap = null;
  lib.hold.add(t.rel);
  xpostSet(t.rel, t.p, t.to, undefined, true);
}
// Bấm một cái: Chưa đăng → Đã hẹn → Đã đăng → Chưa đăng. Bấm đôi: mở bảng chọn.
// Nhãn đổi hình ngay, còn ghi vào máy thì đợi hết XP_DBL để chắc không phải bấm đôi.
function xpostTap(v, b) {
  const p = b.dataset.p, x = xpostOf(v, p);
  if (b.getAttribute("aria-expanded") === "true") { closeMenu(); return; }
  if (xpTap && xpTap.rel === v.rel && xpTap.p === p) {
    clearTimeout(xpTap.timer);
    xpTap = null;
    xpostPaint(b, v, p);
    xpostMenu(b, v, p);
    return;
  }
  xpostTapSave();   // bấm sang nhãn khác thì ghi luôn nhãn trước
  if (x.status === "posted" && x.url) { xpostMenu(b, v, p); return; }   // về "Chưa đăng" là mất link đã lưu, nên để bạn tự chọn
  const to = XP_NEXT[x.status];
  xpostPaint(b, v, p, to);
  xpTap = { rel: v.rel, p, to, timer: setTimeout(xpostTapSave, XP_DBL) };
}
$("#lib-grid").addEventListener("pointerdown", (e) => {
  const b = e.target.closest('[data-act="xp"]'), card = b && b.closest(".card");
  if (!card || !xpTap || xpTap.rel !== card.dataset.rel || xpTap.p !== b.dataset.p) return;
  clearTimeout(xpTap.timer);   // đang nhấn xuống lần hai: đừng ghi giữa chừng
  xpTap.timer = setTimeout(xpostTapSave, 900);
});
function xpostMenu(anchor, v, p) {
  const x = xpostOf(v, p), link = safeXpLink(x.url);
  openMenu(anchor, [
    { head: `Bài này trên ${XP_LABEL[p]}` + (x.at ? `, đổi lúc ${x.at.replace("T", " ").slice(0, 16)}` : "") },
    ...["posted", "scheduled", "todo"].map((s) => ({ label: XP_ST[s], icon: XP_IC[s], on: x.status === s, run: () => xpostSet(v.rel, p, s) })),
    "-",
    { label: link ? "Sửa link bài" : "Lưu link bài", icon: "link", run: async () => {
      const url = await askText(`Link bài trên ${XP_LABEL[p]}`, { label: "Link", value: x.url || "", placeholder: "https://", hint: "Có link thì bấm Mở bài là tới thẳng bài đăng." });
      if (url !== null) xpostSet(v.rel, p, "posted", url.trim());
    } },
    link ? { label: "Mở bài", icon: "ext", href: link } : null,
    { label: "Copy tiêu đề + hashtag", icon: "copy", run: () => xpostCopy(v.rel, "combo") },
  ]);
}
async function xpostSet(rel, platform, status, url, say = false) {
  const v = byRel(rel);
  if (!v) return;
  const before = v.xpost, focused = document.activeElement && document.activeElement === xpostChip(rel, platform);
  v.xpost = { ...before, [platform]: { ...xpostOf(v, platform), status } };   // bấm tiếp ngay thì tính từ trạng thái mới
  try {
    const r = await api("/api/xpost", "POST", url === undefined ? { rel, platform, status } : { rel, platform, status, url });
    v.xpost = r.xpost;
    if (say) toast(`${XP_LABEL[platform]}: ${XP_ST[status]}.`, 1800);
  } catch (e) { v.xpost = before; toastBad(e.message); }
  refreshCard(rel);
  const b = focused && xpostChip(rel, platform);
  if (b) b.focus({ preventScroll: true });
}
async function xpostAll(rel) {
  const v = byRel(rel);
  if (!v) return;
  const miss = xpostMissing(v);
  if (!(await ask(`Đã đăng lên ${miss.map((p) => XP_LABEL[p]).join(", ")}?\n\nApp ghi lại là video này đã đăng đủ mọi nơi.`, { ok: "Đã đăng đủ" }))) return;
  try {
    for (const platform of miss) v.xpost = (await api("/api/xpost", "POST", { rel, platform, status: "posted" })).xpost;
  } catch (e) { toastBad(e.message); }
  refreshCard(rel);
}
// Page đăng Facebook bằng tay: video chưa hẹn nhưng đã đánh dấu đăng Facebook
function fbByHand(v) { return !v.scheduled && !!v.xpost && ["scheduled", "posted"].includes((v.xpost.facebook || {}).status); }
async function xpostCopy(rel, what) {
  try {
    const t = await api("/api/xpost/text?rel=" + encodeURIComponent(rel));
    const text = t[what] || "";
    if (!text) { toastBad("Video này chưa có nội dung để chép."); return; }
    await veCopy(text, what === "combo" ? `Đã chép tiêu đề và hashtag (${t.combo_len} ký tự).` : "Đã chép cả bài.");
  } catch (e) { toastBad(e.message); }
}
async function xpostOpen(rel, what) {
  try { await api("/api/open", "POST", { rel, what }); }
  catch (e) { toastBad(e.message); }
}
function isLand(v) { return v.post_kind === "video" || (!!v.reel_check && v.reel_check.kind === "landscape"); }
let observer = null;

function mediaUrl(rel) {
  return "/media/" + rel.split("/").map(encodeURIComponent).join("/");
}

async function fetchLibrary() {
  const d = await api("/api/library");
  lib.videos = d.videos;
  lib.reelcheck = d.reelcheck || lib.reelcheck;
  lib.loaded = true;
  side.counts = {};
  side.none = 0;
  lib.videos.forEach((v) => {
    if (!v.owner) { side.none++; return; }
    const c = side.counts[v.owner] || (side.counts[v.owner] = { new: 0, problem: 0 }), g = videoGroup(v);
    if (g in c && !(g === "new" && v.is_source)) c[g]++;
  });
}
async function loadLibrary() {
  try {
    await Promise.all([fetchLibrary(), loadPages()]);
    renderSide();
    if (app.view !== "videos") return;   // đã chuyển màn hình trong lúc chờ
    const valid = new Set(scopeVideos().filter((v) => selKind(v)).map((v) => v.rel));  // video không còn thao tác được thì tự bỏ chọn
    lib.selected = new Set([...lib.selected].filter((r) => valid.has(r)));
    renderChannelSelect();
    renderLibrary();
    loadFbStatus();
    loadRemoved();
  } catch (e) {
    toastBad(e.message);
  }
}
function renderChannelSelect() {
  const sel = $("#lib-channel");
  const cur = sel.value;
  const vs = scopeVideos();
  const names = [...new Set(vs.filter((v) => v.channel).map((v) => v.channel))].sort((a, b) => a.localeCompare(b, "vi"));
  const hasRoot = vs.some((v) => !v.channel);
  sel.innerHTML = '<option value="__all">Mọi thư mục</option>' + (hasRoot ? '<option value="__root">(thư mục gốc)</option>' : "") +
    names.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
  sel.value = [...sel.options].some((o) => o.value === cur) ? cur : "__all";
  sel.hidden = names.length + (hasRoot ? 1 : 0) < 2;   // chỉ có ích khi có từ 2 thư mục trở lên
}
function scopeVideos() {
  if (app.scope === "__none") return lib.videos.filter((v) => !v.owner);
  const id = libPageId();
  return id ? lib.videos.filter((v) => v.owner === id) : lib.videos;
}

// Mỗi video thuộc đúng một nhóm: new (chưa lên lịch), published (đã đăng), problem (lỗi hoặc quá giờ chưa đăng), pending (đã hẹn, đang chờ đăng)
function videoGroup(v) {
  if (!v.scheduled) return fbByHand(v) ? "published" : "new";
  if (v.publish_status === "published") return "published";
  if (["error", "missing"].includes(v.publish_status) || v.overdue) return "problem";
  return "pending";
}

// Bản làm ra trong ra/ (short, video dài) cũng tính là đã chỉnh sửa
function editGroup(v) { return v.has_draft ? "draft" : (v.edited || v.source) ? "done" : "todo"; }
function channelVideos(anyEdit = false) {
  const ch = $("#lib-channel").value || "__all";
  const ed = anyEdit ? "all" : lib.edit;
  const q = ($("#lib-q").value || "").trim().toLowerCase();
  return scopeVideos().filter((v) => {
    if (ch === "__root" ? v.channel : (ch !== "__all" && v.channel !== ch)) return false;
    if (ed !== "all" && editGroup(v) !== ed) return false;
    return !q || (v.title + " " + v.folder).toLowerCase().includes(q);
  });
}

function filteredVideos() {
  return channelVideos().filter((v) => lib.status === "all" || lib.hold.has(v.rel) || (lib.status === "xmissing" ? xpostPartial(v) : videoGroup(v) === lib.status));
}

// Số video của từng nhóm (theo bộ lọc đang chọn) hiện ngay trên tab
function renderStatusBar() {
  const counts = { all: 0, new: 0, pending: 0, published: 0, problem: 0, xmissing: 0 };
  let multi = false;
  channelVideos().forEach((v) => {
    counts.all++; counts[videoGroup(v)]++;
    if ((v.xpost_required || []).length) multi = true;
    if (xpostPartial(v)) counts.xmissing++;
  });
  $$("#lib-status button").forEach((b) => {
    const st = b.dataset.st;
    if (st === "xmissing") b.hidden = !multi;
    b.classList.toggle("active", st === lib.status);
    b.classList.toggle("alert", st === "problem" && counts.problem > 0);
    b.setAttribute("aria-pressed", st === lib.status);
    $("b", b).textContent = counts[st];
  });
  const ec = { all: 0, todo: 0, draft: 0, done: 0 };
  channelVideos(true).forEach((v) => { ec.all++; ec[editGroup(v)]++; });
  const names = { all: "Đã sửa và chưa sửa", todo: "Chưa chỉnh sửa", draft: "Chờ duyệt bản sửa", done: "Đã chỉnh sửa" };
  $("#lib-edit").innerHTML = Object.keys(names).filter((k) => k !== "draft" || ec.draft || lib.edit === "draft")
    .map((k) => `<option value="${k}"${k === lib.edit ? " selected" : ""}>${names[k]}${k === "all" ? "" : ` (${ec[k]})`}</option>`).join("");
}

// Giờ luôn hiển thị theo múi giờ của Fanpage (không theo múi giờ của trình duyệt)
function ymdIn(d, tz) { try { return d.toLocaleDateString("sv-SE", { timeZone: tz }); } catch (e) { return d.toLocaleDateString("sv-SE"); } }
function dayName(ymd, tz) {   // "Hôm nay", "Ngày mai", "Hôm qua" hoặc "T5 31/12"
  const today = ymdIn(new Date(), tz);
  if (ymd === today) return "Hôm nay";
  if (ymd === addDays(today, 1)) return "Ngày mai";
  if (ymd === addDays(today, -1)) return "Hôm qua";
  const [y, m, d] = ymd.split("-").map(Number);
  return `${DAY_SHORT[(new Date(Date.UTC(y, m - 1, d)).getUTCDay() + 6) % 7]} ${dm(ymd)}${ymd.slice(0, 4) === today.slice(0, 4) ? "" : "/" + y}`;
}
function fmtTime(iso, tz) {
  const d = new Date(iso), o = { hour: "2-digit", minute: "2-digit", hourCycle: "h23" };
  if (isNaN(d)) return "";
  try { return d.toLocaleTimeString("vi-VN", { ...o, timeZone: tz }); } catch (e) { return d.toLocaleTimeString("vi-VN", o); }
}
function fmtShort(iso, tz = pageTz()) {
  const d = new Date(iso);
  return isNaN(d) ? "" : `${dayName(ymdIn(d, tz), tz)} ${fmtTime(iso, tz)}`;
}

function safeLink(u) {
  return /^https:\/\/(www\.)?facebook\.com\//i.test(u || "") ? u : "";
}

// Múi giờ của Page đã hẹn video (mục Video có thể trộn nhiều Page)
function videoTz(v) { return pageTz(pageById(v.page_id) || curPage()); }
const COMMENT_LABEL = { done: "Đã comment", pending: "Chờ comment", retry: "Đang thử lại comment", error: "Comment lỗi", expired: "Quá hạn comment", skipped: "Không comment", none: "Không có comment" };

// Dòng trạng thái trên thẻ: [biểu tượng, màu, chữ, chú thích]
function videoState(v) {
  if (v.is_source) return ["layers", "", "Nguồn, không đăng", "Video nguồn đã có bản làm ra trong thư mục ra/. Hẹn giờ các bản làm ra, không hẹn giờ nguồn."];
  if (fbByHand(v)) return v.xpost.facebook.status === "posted" ? ["check", "ok", "Đã đăng tay", ""] : ["clock", "brand", "Đã hẹn tay trên Facebook", ""];
  if (!v.scheduled) return isBadReel(v) ? ["alert", "bad", `Không đạt chuẩn ${v.reel_check.kind === "landscape" ? "video ngang" : "Reels"}`, v.reel_check.messages.join(" ")] : ["minus", "", "Chưa lên lịch", ""];
  const when = v.scheduled === "?" ? "" : fmtShort(v.scheduled, videoTz(v));
  switch (v.publish_status) {
    case "published": return ["check", "ok", `Đã đăng${v.by_hand ? " tay" : ""}${when ? ", " + when.replace(/^H/, "h") : ""}`, [v.by_hand ? "Bài đăng tay, app đã khớp với bài trên Facebook." : "", v.comment_status === "done" ? "Đã comment." : ""].join(" ").trim()];
    case "error": return ["alert", "bad", "Facebook báo lỗi đăng", v.publish_detail];
    case "missing": return ["alert", "bad", "Không còn trên Facebook", v.publish_detail];
    default: return v.overdue ? ["alert", "bad", `Quá giờ, hẹn ${when.replace(/^[HN]/, (c) => c.toLowerCase())}`, "Đã quá giờ hẹn nhưng Facebook vẫn báo chưa đăng. Bấm Kiểm tra để hỏi lại Facebook."] : ["clock", "brand", when || "Đã lên lịch", "Đã hẹn giờ đăng"];
  }
}
// Chỉ những điều cần để ý mới thành nhãn trên thẻ
function noteBadges(v) {
  const b = (cls, text, tip = "") => `<span class="badge ${cls}"${tip ? ` title="${esc(tip)}"` : ""}>${esc(text)}</span>`;
  const out = [], rc = v.reel_check;
  if (v.has_draft) out.push(b("warn", "Bản nháp chờ duyệt", "Hẹn giờ vẫn dùng video hiện tại. Mở Chỉnh sửa video để xem và duyệt."));
  if (!v.scheduled && !v.is_source && rc && rc.state && !["ok", "error"].includes(rc.state)) out.push(b("warn", "Nên xem lại", rc.messages.join(" ")));
  if (v.hold_delete) out.push(b("warn", "Chờ bạn xoá tay", "Bài đăng từ trước khi app biết nhận bài đăng tay, đã quá hạn tự xoá. App không tự xoá video này."));
  if (!v.owner && app.scope === "__all") out.push(b("", "Chưa gán Fanpage", "Gán Fanpage cho thư mục ở Cài đặt > Thư mục"));
  if (v.scheduled && v.page_id && v.page_id !== v.owner) out.push(b("", "Hẹn ở " + pageName(v.page_id), "Bài này được hẹn trên một Page khác với Page của thư mục"));
  if (["retry", "error", "expired"].includes(v.comment_status)) out.push(b("warn", COMMENT_LABEL[v.comment_status], v.comment_error || (v.comment_status === "expired" ? "Quá 3 ngày sau giờ đăng nên app bỏ qua" : "")));
  if (!v.has_permission) out.push(b("warn", "Chưa ghi nhận quyền", "Thư mục này chưa có ghi chú đồng ý của chủ kênh"));
  return out.length ? `<div class="badges">${out.join("")}</div>` : "";
}
// Một nút "việc nên làm tiếp" cho mỗi thẻ: [việc, chữ, biểu tượng, có nổi bật không]
function nextAct(v) {
  if (v.is_source) return ["folder", "Mở thư mục", "folder"];
  if (!v.scheduled && v.has_draft) return ["vedit", "Xem bản nháp", "eye", 1];
  if (["error", "missing"].includes(v.publish_status)) return ["resched", "Hẹn lại", "undo", 1];
  if (v.scheduled && v.overdue) return ["check", "Kiểm tra", "refresh", 1];
  if (xpostPartial(v)) return ["xpall", "Đã đăng đủ", "check"];
  if (!v.scheduled && !fbByHand(v)) {
    if (isBadReel(v)) return ["vedit", "Sửa video", "scissors"];
    if (!v.owner) return ["vedit", "Chỉnh sửa", "scissors"];
    return (v.xpost_required || []).includes("facebook") ? ["xpall", "Đã đăng đủ", "check"] : ["schedone", "Lên lịch", "calplus"];
  }
  if (canManage(v)) return ["retime", "Đổi giờ", "clock"];
  if (safeLink(v.permalink)) return ["view", "Xem bài", "ext"];
  return ["folder", "Mở thư mục", "folder"];
}
function cardHtml(v) {
  const k = selKind(v), [stIcon, stCls, stText, stTip] = videoState(v), [act, label, icon, hot] = nextAct(v);
  const many = app.scope === "__all" && v.owner, land = isLand(v);
  const sub = [v.derived_name || dm(v.date) + "/" + v.date.slice(0, 4), String(v.size_mb).replace(".", ",") + " MB", v.channel].filter(Boolean).join(" · ");
  const btn = act === "view" ? `<a class="ghost sm next" href="${esc(safeLink(v.permalink))}" target="_blank" rel="noopener noreferrer">${ic(icon)}${label}</a>`
    : `<button class="${hot ? "primary" : "ghost"} sm next" type="button" data-act="${act}">${ic(icon)}${label}</button>`;
  return `
    <article class="card${lib.selected.has(v.rel) ? " sel" : ""}" data-rel="${esc(v.rel)}">
      <div class="thumb">
        <video${land ? ' class="land"' : ""} data-src="${esc(mediaUrl(v.rel) + ("?e=" + v.size_mb))}" playsinline muted preload="none" tabindex="-1"></video>
        ${v.thumb ? `<img class="cover${land ? " land" : ""}" src="${esc(coverUrl(v))}" alt="" loading="lazy" decoding="async">` : ""}
        <button class="play" type="button" data-act="play" aria-label="Phát ${esc(v.title)}"><span>${ic("play")}</span></button>
        ${k ? `<label class="pick" title="Chọn video"><input type="checkbox" aria-label="Chọn ${esc(v.title)}" ${lib.selected.has(v.rel) ? "checked" : ""}></label>` : ""}
        <div class="thumb-tags">${land ? '<span class="badge">16:9</span>' : ""}${many ? avatar(v.owner) : ""}</div>
      </div>
      <div class="meta">
        <div class="st-line ${stCls}"${stTip ? ` title="${esc(stTip)}"` : ""}>${ic(stIcon)}<span>${esc(stText)}</span></div>
        <h4 title="${esc(v.title)}">${esc(v.title)}</h4>
        <p class="sub" title="${esc(sub)}">${esc(sub)}</p>
        ${xpostHtml(v)}${noteBadges(v)}
        <div class="card-copy" role="group" aria-label="Copy để đăng">
          <button type="button" data-act="combo" title="Copy tiêu đề + 2 đến 3 hashtag, tối đa 100 ký tự">${ic("copy")}Tiêu đề</button>
          <button type="button" data-act="caption" title="Copy cả nội dung bài và hashtag">${ic("copy")}Cả bài</button>
        </div>
        <div class="card-act">${btn}
          <button class="icon-btn${needCover(v) ? " todo" : ""}" type="button" data-act="cover" title="${v.thumb ? "Sửa ảnh bìa" : "Tạo ảnh bìa"}">${ic("image")}</button>
          <button class="icon-btn" type="button" data-act="folder" title="Mở thư mục trong Finder">${ic("folder")}</button>
          <button class="icon-btn" type="button" data-act="menu" title="Thao tác khác" aria-haspopup="menu">${ic("more")}</button>
        </div>
      </div>
    </article>`;
}
/* ---------- Ảnh bìa (core/thumbs.py): thumb.jpg nằm cạnh video, để tải lên khi đăng tay ---------- */
function coverUrl(v) { return "/thumb/" + v.rel.split("/").map(encodeURIComponent).join("/") + "?v=" + v.thumb; }
// Video còn phải đăng (chưa lên lịch, chưa đăng ở đâu, không phải video nguồn)
function isUnposted(v) { return !v.scheduled && !v.is_source && !Object.values(v.xpost || {}).some((x) => ["scheduled", "posted"].includes(x.status)); }
function needCover(v) { return isUnposted(v) && (!v.thumb || v.thumb_old); }
function scopeCovers() { return channelVideos().filter(needCover).map((v) => v.rel); }
function selectedCovers() { return [...lib.selected].filter((r) => { const v = byRel(r); return v && isUnposted(v); }); }
let coversRunning = false;
async function makeCovers(rels, redo, sure = false) {
  if (coversRunning) { toast("Đang tạo ảnh bìa, xem tiến độ ở Nhật ký."); return; }
  if (!rels.length) return;
  if (!sure && !(await ask(`Tạo ảnh bìa cho ${rels.length} video?\n\nApp chọn khung hình đẹp trong từng video rồi in chữ do Claude viết theo tiêu đề. Ảnh lưu thành thumb.jpg cạnh video, video không bị đụng tới.${rels.length > 20 ? "\n\nNhiều video thì mất vài phút, dừng được ở Nhật ký." : ""}`, { ok: "Tạo ảnh bìa" }))) return;
  coversRunning = true;
  toast("Đang tạo ảnh bìa...", 600000);
  try {
    const r = await api("/api/thumbs/run", "POST", { rels, redo, page_id: libPageId() });
    let seen = -1;
    const j = await waitJob(r.job, (s) => { if (s.progress.total && s.progress.done !== seen) { seen = s.progress.done; toast(`Đang tạo ảnh bìa ${seen}/${s.progress.total}...`, 600000); } });
    if (j.status === "error") toastBad("Chưa tạo xong ảnh bìa: " + j.result, 9000); else toast(j.result, 8000);
    if (app.view === "videos") await loadLibrary();
  } catch (e) { toastBad(e.message); } finally { coversRunning = false; }
}
$("#lib-thumbs").addEventListener("click", () => makeCovers(scopeCovers(), false));
$("#selbar-thumb").addEventListener("click", async () => {
  const rels = selectedCovers(), fresh = rels.filter((r) => needCover(byRel(r))), had = rels.length - fresh.length;
  if (fresh.length) { if (had) selMsg(`Bỏ qua ${had} video đã có ảnh bìa. Muốn làm lại thì chỉ chọn các video đó.`); makeCovers(fresh, false); return; }
  if (await ask(`Làm lại ${had} ảnh bìa?\n\nẢnh cũ và chữ bạn đã sửa được thay bằng bản mới.`, { ok: "Làm lại" })) makeCovers(rels, true, true);
});

// Hộp thoại sửa ảnh bìa của một video
const cv = { rel: "", spec: null, info: null, seq: 0, timer: 0, url: "" };
function coverWait(text) { $("#th-wait").hidden = !text; $("#th-wait-t").textContent = text || ""; }
function coverSeg(id, val) { $$(`#${id} button`).forEach((b) => { const on = b.dataset.v === String(val); b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); }); }
function coverForm() {
  const s = cv.spec;
  coverSeg("th-hl", s.hl); coverSeg("th-style", s.style); coverSeg("th-zone", s.zone);
  $$("#th-frames button").forEach((b) => { const on = s.t !== null && Math.abs(Number(b.dataset.t) - s.t) < 0.06; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
  if (s.t !== null) $("#th-t").value = s.t;
  $("#th-t-out").textContent = s.t === null ? "" : `${s.t.toFixed(1).replace(".", ",")} giây`;
}
async function openCover(rel) {
  const v = byRel(rel);
  if (!v) return;
  let info;
  try { info = await api("/api/thumb?rel=" + encodeURIComponent(rel)); } catch (e) { toastBad(e.message); return; }
  cv.rel = rel; cv.info = info; cv.seq++;
  const s = info.spec || { lines: info.lines, hl: info.lines.length - 1, style: info.style, zone: "", t: null };
  cv.spec = { lines: [s.lines[0] || "", s.lines[1] || ""], hl: s.hl, style: s.style, zone: s.zone, t: s.t };
  $("#th-title").textContent = info.thumb ? "Sửa ảnh bìa" : "Tạo ảnh bìa";
  $("#th-name").textContent = info.thumb_old ? "Video đã đổi sau khi làm ảnh này, bấm Lưu để làm lại theo video mới." : v.title;
  $("#th-l0").value = cv.spec.lines[0]; $("#th-l1").value = cv.spec.lines[1];
  $("#th-style").innerHTML = info.styles.map(([k, n]) => `<button type="button" data-v="${esc(k)}">${esc(n)}</button>`).join("");
  $("#th-frames").innerHTML = info.times.map((t) => `<button type="button" data-t="${t}" title="Giây ${String(t).replace(".", ",")}"><img src="/api/thumb/frame?rel=${encodeURIComponent(rel)}&t=${t}" alt="Khung hình ở giây ${t}"></button>`).join("");
  $("#th-frames").classList.toggle("land", info.land);
  $("#th-view").classList.toggle("land", info.land);
  $("#th-t").max = Math.max(info.duration - 0.2, 0.1).toFixed(1);
  $("#th-opts").hidden = true;
  $("#th-ai").disabled = !info.claude;
  $("#th-ai-note").textContent = info.claude ? "" : "Máy chưa có Claude Code";
  $("#th-del").hidden = !info.thumb;
  $("#th-img").hidden = !info.thumb;
  if (info.thumb) $("#th-img").src = coverUrl({ rel, thumb: info.thumb });
  coverForm();
  if (!$("#th-dlg").open) $("#th-dlg").showModal();
  if (info.thumb && !info.thumb_old) coverWait(""); else coverPreview(0);
}
function coverBody() {
  const s = cv.spec, two = s.lines.map((x) => x.trim()), lines = two.filter(Boolean);
  return { rel: cv.rel, lines, hl: s.hl < 0 ? -1 : lines.length < 2 ? lines.length - 1 : s.hl, style: s.style, zone: s.zone, t: s.t };
}
function coverPreview(wait = 350) {
  clearTimeout(cv.timer);
  const seq = ++cv.seq;
  $("#th-save").disabled = true;
  cv.timer = setTimeout(async () => {
    coverWait(cv.spec.t === null ? "Đang chọn khung hình đẹp" : "Đang ghép ảnh");
    try {
      const r = await fetch("/api/thumb/preview", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(coverBody()) });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Lỗi " + r.status);
      const blob = await r.blob(), got = JSON.parse(r.headers.get("X-Thumb") || "{}");
      if (seq !== cv.seq) return;   // đã đổi tiếp trong lúc chờ
      if (cv.spec.t === null && typeof got.t === "number") cv.spec.t = got.t;
      if (cv.url) URL.revokeObjectURL(cv.url);
      $("#th-img").src = cv.url = URL.createObjectURL(blob);
      $("#th-img").hidden = false;
      coverForm();
      coverWait("");
      $("#th-save").disabled = false;
    } catch (e) {
      if (seq !== cv.seq) return;
      coverWait("");
      $("#th-save").disabled = false;
      toastBad(e.message);
    }
  }, wait);
}
["0", "1"].forEach((i) => $("#th-l" + i).addEventListener("input", (e) => { cv.spec.lines[i] = e.target.value; coverPreview(500); }));
[["th-hl", "hl", Number], ["th-style", "style", String], ["th-zone", "zone", String]].forEach(([id, key, cast]) => $("#" + id).addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  cv.spec[key] = cast(b.dataset.v);
  coverForm();
  coverPreview(0);
}));
$("#th-frames").addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  cv.spec.t = Number(b.dataset.t);
  coverForm();
  coverPreview(0);
});
$("#th-t").addEventListener("input", (e) => { cv.spec.t = Number(e.target.value); coverForm(); coverPreview(400); });
$("#th-ai").addEventListener("click", async () => {
  const btn = $("#th-ai"), rel = cv.rel;
  btn.disabled = true;
  $("#th-ai-note").innerHTML = '<span class="spin" aria-hidden="true"></span> Claude đang viết, khoảng 10 giây';
  try {
    const r = await api("/api/thumb/suggest", "POST", { rel });
    if (cv.rel !== rel) return;
    $("#th-opts").innerHTML = r.options.map((o) => `<button type="button" data-hl="${o.hl}" data-a="${esc(o.lines[0] || "")}" data-b="${esc(o.lines[1] || "")}">${o.lines.map(esc).join("<br>")}</button>`).join("");
    $("#th-opts").hidden = false;
    $("#th-ai-note").textContent = "Bấm một câu để dùng";
  } catch (e) { if (cv.rel === rel) $("#th-ai-note").textContent = ""; toastBad(e.message); } finally { btn.disabled = false; }
});
$("#th-opts").addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  cv.spec.lines = [b.dataset.a, b.dataset.b];
  cv.spec.hl = Number(b.dataset.hl);
  $("#th-l0").value = b.dataset.a; $("#th-l1").value = b.dataset.b;
  coverForm();
  coverPreview(0);
});
function coverChanged(rel, r) {
  const v = byRel(rel);
  if (v) Object.assign(v, { thumb: r.thumb, thumb_old: r.thumb_old });
  if (app.view === "videos") renderLibrary();
}
$("#th-save").addEventListener("click", async () => {
  const btn = $("#th-save"), rel = cv.rel;
  btn.disabled = true;
  try {
    const r = await api("/api/thumb/save", "POST", coverBody());
    coverChanged(rel, r);
    $("#th-dlg").close();
    toast("Đã lưu ảnh bìa (thumb.jpg cạnh video).");
  } catch (e) { toastBad(e.message); } finally { btn.disabled = false; }
});
$("#th-del").addEventListener("click", async () => {
  const rel = cv.rel;
  if (!(await ask("Xoá ảnh bìa này?\n\nChỉ xoá thumb.jpg, video vẫn còn. Làm lại được bất cứ lúc nào.", { ok: "Xoá ảnh bìa", danger: true }))) return;
  try {
    await api("/api/thumb/delete", "POST", { rel });
    coverChanged(rel, { thumb: "", thumb_old: false });
    $("#th-dlg").close();
    toast("Đã xoá ảnh bìa.");
  } catch (e) { toastBad(e.message); }
});
$("#th-folder").addEventListener("click", () => xpostOpen(cv.rel, "folder"));
$("#th-dlg").addEventListener("click", (e) => { if (e.target === $("#th-dlg")) $("#th-dlg").close(); });
$("#th-dlg").addEventListener("close", () => { cv.seq++; clearTimeout(cv.timer); });

function videoMenu(anchor, v) {
  const link = safeLink(v.permalink), g = videoGroup(v), del = deleteBlock(v);
  openMenu(anchor, [
    { label: "Sửa nội dung bài", icon: "pencil", desc: v.custom_caption ? "Đã sửa so với bản gốc" : "", run: () => openEdit(v.rel) },
    { label: v.thumb ? "Sửa ảnh bìa" : "Tạo ảnh bìa", icon: "image", desc: v.thumb_old ? "Video đã đổi sau khi làm ảnh này" : "", run: () => openCover(v.rel) },
    "-",
    g === "new" && !v.is_source && v.owner ? { label: "Lên lịch video này", icon: "calplus", off: isBadReel(v) ? "Video không đạt chuẩn đăng" : "", run: () => schedOne(v.rel) } : null,
    canManage(v) ? { label: "Đổi giờ đăng", icon: "clock", run: () => openRetime(v.rel, v.title, v.scheduled, videoTz(v)) } : null,
    canManage(v) ? { label: "Huỷ lịch", icon: "x", run: () => cancelSched(v.rel) } : null,
    ["error", "missing"].includes(v.publish_status) ? { label: "Hẹn lại", icon: "undo", run: () => reschedule(v.rel) } : null,
    ["pending", "retry", "error", "expired"].includes(v.comment_status) ? { label: "Comment ngay", icon: "chat", off: v.publish_status === "published" ? "" : "Bài chưa được đăng", run: () => commentNow(v.rel) } : null,
    link ? { label: "Xem bài trên Facebook", icon: "ext", href: link } : null,
    "-",
    { label: "Chỉnh sửa video", icon: "scissors", off: v.publish_status === "published" ? "Bài đã đăng, không sửa được nữa" : v.scheduled ? "Đã lên lịch, huỷ lịch trước khi sửa" : "", desc: v.edited ? "Đã chỉnh sửa và duyệt" : "Phụ đề, hook, cắt, âm thanh", run: () => openVideoEdit(v.rel) },
    { label: "Mở video bằng trình phát", icon: "play", run: () => xpostOpen(v.rel, "video") },
    { label: "Mở thư mục", icon: "folder", run: () => xpostOpen(v.rel, "folder") },
    "-",
    { label: "Xoá video", icon: "trash", danger: true, off: del, run: () => libDelete([v.rel]) },
  ]);
}

async function commentNow(rel) {
  if (!(await ask("Gửi comment ngay?\n\nChỉ thành công khi bài đã được đăng trên Fanpage.", { ok: "Gửi comment" }))) return;
  try {
    const r = await api("/api/comment-now", "POST", { rel });
    if (r.ok) toast("Đã comment."); else toastBad("Chưa comment được: " + r.message);
    loadLibrary();
  } catch (e) {
    toastBad(e.message);
  }
}

function renderLibrary() {
  if (lib.status === "xmissing" && !channelVideos().some((v) => (v.xpost_required || []).length)) lib.status = "all";   // tab đang ẩn
  const list = filteredVideos();
  // Chỉ giữ lại những video đang thấy trên màn hình, để thao tác hàng loạt (nhất là Huỷ lịch) đúng với những gì bạn nhìn thấy
  const visible = new Set(list.filter((v) => selKind(v)).map((v) => v.rel));
  lib.selected = new Set([...lib.selected].filter((r) => visible.has(r)));
  const grid = $("#lib-grid");
  const old = new Map($$("video", grid).filter((v) => v.src).map((v) => [v.dataset.src, v]));   // giữ lại khung hình đã nạp, đỡ chớp khi vẽ lại
  grid.innerHTML = list.map(cardHtml).join("");
  if (observer) observer.disconnect();
  observer = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return;
      const vid = en.target;
      vid.preload = "metadata";
      // video ngang chưa được kiểm tra (chưa có reels_check.json): đổi khung thẻ theo kích thước thật khi đọc được
      vid.addEventListener("loadedmetadata", () => { if (vid.videoWidth >= vid.videoHeight * 1.2) vid.classList.add("land"); }, { once: true });
      vid.src = vid.dataset.src + "#t=0.5";
      observer.unobserve(vid);
    });
  }, { rootMargin: "300px" });
  $$("video", grid).forEach((v) => {
    const o = old.get(v.dataset.src);
    if (o) { o.pause(); o.controls = false; v.replaceWith(o); } else if (!v.nextElementSibling.matches(".cover")) observer.observe(v);   // có ảnh bìa thì khỏi nạp video cho tới khi bấm phát
  });
  renderStatusBar();
  renderEmpty(list);
  $("#lib-count").textContent = list.length ? `${list.length} video` : "";
  const onePage = !!libPageId();   // kiểm tra Reels / trạng thái chạy theo một Page
  $("#lib-reels").hidden = !onePage || lib.status !== "new" || !lib.reelcheck.available;
  const nCover = scopeCovers().length;
  $("#lib-thumbs").hidden = lib.status !== "new" || !nCover;
  $("#lib-thumbs").innerHTML = `${ic("image")}Tạo ảnh bìa <b>${nCover}</b>`;
  $("#lib-check").hidden = !onePage || !["pending", "problem", "xmissing"].includes(lib.status);
  updateSchedCount();
}
function renderEmpty(list) {
  const el = $("#lib-empty");
  el.hidden = !lib.loaded || list.length > 0;
  if (el.hidden) return;
  const filtered = $("#lib-q").value.trim() || $("#lib-channel").value !== "__all" || lib.edit !== "all";
  const has = scopeVideos().length > 0;
  const [t, d] = !has ? ["Chưa có video nào ở đây", libPageId() ? "Tải video về, hoặc gán một thư mục có sẵn cho Fanpage này." : "Dán link kênh hoặc video để tải về."]
    : filtered ? ["Không có video nào khớp", "Thử bỏ bớt bộ lọc hoặc đổi từ khoá."] : EMPTY_TAB[lib.status] || ["Không có video nào", ""];
  el.innerHTML = `${ic(lib.status === "problem" && !filtered ? "check" : "film")}<b>${t}</b><span>${d}</span><div class="actions">${
    !has ? `<button class="primary" type="button" data-view="download">${ic("download")}Tải video</button>${libPageId() ? '<button class="ghost" type="button" data-go-folders>Gán thư mục</button>' : ""}`
      : filtered ? '<button class="ghost" type="button" data-clear>Bỏ bộ lọc</button>' : ""}</div>`;
}
$("#lib-empty").addEventListener("click", (e) => {
  if (e.target.closest("[data-go-folders]")) showView("settings", "folders");
  if (e.target.closest("[data-clear]")) { lib.edit = "all"; $("#lib-q").value = ""; $("#lib-channel").value = "__all"; renderLibrary(); }
});
// Vẽ lại một thẻ (sau khi đổi trạng thái nền tảng) mà không đụng tới các thẻ khác
function refreshCard(rel) {
  const v = byRel(rel), card = $$("#lib-grid .card").find((c) => c.dataset.rel === rel);
  if (app.view !== "videos" || !v || !card || !filteredVideos().includes(v)) { if (app.view === "videos") renderLibrary(); return; }
  const t = document.createElement("template");
  t.innerHTML = cardHtml(v);
  $(".meta", card).replaceWith($(".meta", t.content));
  const pick = $(".pick", t.content), cur = $(".pick", card);
  if (pick && !cur) $(".thumb", card).appendChild(pick);
  if (!pick && cur) { cur.remove(); lib.selected.delete(rel); card.classList.remove("sel"); }
  renderStatusBar();
  updateSchedCount();
}
// Cập nhật ô tích theo lib.selected (không vẽ lại lưới)
function syncSelection() {
  $$("#lib-grid .card").forEach((c) => {
    const on = lib.selected.has(c.dataset.rel), box = $(".pick input", c);
    c.classList.toggle("sel", on);
    if (box) box.checked = on;
  });
  updateSchedCount();
}

/* ---------- Xoá video (cả thư mục, vào Thùng rác) và danh sách video đã xoá ---------- */
const ED_COMMENT_FINISHED = ["done", "expired", "none", "error", "skipped"];
const ED_COMMENT_WINDOW_MS = (3 * 24 + 1) * 3600e3;   // commenter.MAX_AGE_DAYS (+1 giờ): quá hạn này app không tự comment nữa
// Lý do chưa xoá được ("" = xoá được). Giống kiểm tra ở server, removed.blocked_reason
function deleteBlock(v) {
  if (v.is_source) return "Video nguồn, xoá sẽ mất cả các bản làm ra";
  const miss = xpostMissing(v).map((p) => XP_LABEL[p]).join(", ");
  if (fbByHand(v)) return miss ? `Chưa đăng đủ ${miss}` : "";
  if (!v.scheduled) return "";
  if (v.publish_status !== "published") return "Đang có lịch đăng, huỷ lịch trước";
  if (miss) return `Chưa đăng đủ ${miss}`;
  const posted = Date.parse(v.scheduled);
  return ED_COMMENT_FINISHED.includes(v.comment_status) || (!isNaN(posted) && posted < Date.now() - ED_COMMENT_WINDOW_MS) ? "" : "Đang chờ tự comment xong";
}
function edDeletable(v) { return !deleteBlock(v); }
function deletableSelected() {
  const m = new Map(lib.videos.map((v) => [v.rel, v]));
  return [...lib.selected].filter((r) => m.has(r) && edDeletable(m.get(r)));
}
async function libDelete(rels) {
  if (!rels.length) return;
  const names = rels.slice(0, 5).map((r) => "• " + ((byRel(r) || {}).title || r).slice(0, 70)).join("\n") + (rels.length > 5 ? `\n… và ${rels.length - 5} video khác` : "");
  if (!(await ask(`Xoá ${rels.length} video?\n\n${names}\n\nCả thư mục của từng video được chuyển vào Thùng rác của máy, lấy lại được từ đó. Lần sau tải, app bỏ qua các video này.`, { ok: `Xoá ${rels.length} video`, danger: true }))) return;
  const btn = $("#selbar-del");
  btn.disabled = true;
  try {
    const r = await api("/api/videos/delete", "POST", { rels, confirm: true });
    r.deleted.forEach((x) => lib.selected.delete(x.rel));
    if (r.errors.length) {
      toastBad(`Đã xoá ${r.deleted.length} video. ${r.errors.length} video không xoá được: ` + r.errors.slice(0, 3).map((x) => x.error).join(" | "), 9000);
    } else {
      toast(`Đã chuyển ${r.deleted.length} video vào Thùng rác.`);
    }
  } catch (e) {
    toastBad(e.message);
  } finally {
    btn.disabled = false;
  }
  await loadLibrary();
}
async function loadRemoved() {
  try {
    lib.removed = (await api("/api/removed")).items;
    $("#ed-removed-list").innerHTML = lib.removed.length ? '<ul class="removed-list">' + lib.removed.map((x) => `
      <li data-id="${esc(x.id)}">
        <div><b>${esc(x.title || x.folder || x.id)}</b><br><span class="hint">Xoá ${esc((x.removed_at || "").replace("T", " ").slice(0, 16))}${x.folder ? " · " + esc(x.folder) : ""}${x.url ? ` · <a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">Link gốc</a>` : ""}</span></div>
        <button class="ghost sm ed-forget" type="button">Cho tải lại</button>
      </li>`).join("") + "</ul>" : '<p class="hint">Chưa xoá video nào.</p>';
  } catch (e) { /* không chặn danh sách video */ }
}
$("#ed-removed-list").addEventListener("click", async (e) => {
  if (!e.target.classList.contains("ed-forget")) return;
  const li = e.target.closest("li");
  try { await api("/api/removed/forget", "POST", { id: li.dataset.id }); toast("Lần tải sau, video này được tải lại như video mới."); loadRemoved(); }
  catch (err) { toastBad(err.message); }
});
$("#selbar-del").addEventListener("click", () => libDelete(deletableSelected()));
$("#lib-edit").addEventListener("change", (e) => { lib.edit = e.target.value; renderLibrary(); });
let libQT = 0;
$("#lib-q").addEventListener("input", () => { clearTimeout(libQT); libQT = setTimeout(renderLibrary, 180); });

function updateSchedCount() {
  const nNew = selectedBy("new").length, nCancel = selectedBy("cancel").length, nRebook = selectedBy("rebook").length;
  const n = lib.selected.size, nDel = deletableSelected().length;
  const parts = [];
  if (nNew) parts.push(`${nNew} chưa lên lịch`);
  if (nCancel) parts.push(`${nCancel} đã hẹn`);
  if (nRebook) parts.push(`${nRebook} lỗi`);
  $("#sc-count").textContent = `${nNew} video`;
  $("#selbar-count").textContent = `Đã chọn ${n} video` + (parts.length > 1 ? ` (${parts.join(", ")})` : "");
  $("#selbar").hidden = n === 0 || app.view !== "videos";
  const btn = (id, k, text, icon) => { const b = $(id); b.hidden = k === 0; b.innerHTML = `${ic(icon)}${text}${k === n ? "" : ` ${k}`}`; };   // chỉ ghi số khi nút áp dụng cho một phần số đã chọn
  btn("#selbar-go", nNew, "Lên lịch", "calplus");
  btn("#selbar-thumb", selectedCovers().length, "Ảnh bìa", "image");
  btn("#selbar-cancel", nCancel, "Huỷ lịch", "x");
  btn("#selbar-rebook", nRebook, "Hẹn lại", "undo");
  btn("#selbar-del", nDel, "Xoá", "trash");
  // Nút Lên lịch ở đầu trang chỉ hiện ở tab có video chưa lên lịch, ẩn khi thanh chọn đã có nút này
  $("#lib-sched").hidden = !["all", "new"].includes(lib.status) || n > 0 || app.scope === "__none";
  refreshSchedButtons();
}

/* ---------- Cửa sổ Lên lịch ---------- */
let schedRunning = false;
// Page sẽ hẹn: Page của các video đang chọn, chưa chọn gì thì Page đang xem
function schedPage() { return pageById(pageOfRels(selectedBy("new"), "owner") || libPageId()); }
function refreshSchedButtons() {
  const off = schedRunning || selectedBy("new").length === 0 || !schedPage();
  $("#sc-go").disabled = off;
  $("#sc-dry").disabled = off;
}
function openSched() {
  const rels = selectedBy("new");
  if (!rels.length) {
    if (lib.status !== "new") { lib.status = "new"; renderLibrary(); }
    selMsg(libPageId() ? 'Tích chọn video muốn đăng, hoặc bấm Chọn rồi lấy đủ video cho 1 tuần, 2 tuần.' : "Tích chọn video muốn đăng, rồi bấm Lên lịch ở thanh bên dưới.");
    return;
  }
  if (!pageOfRels(rels, "owner")) { toastBad(MIXED); return; }
  if (!recalledPage("sc-mode")) $("#sc-mode").value = schedPage().schedule.slots.length ? "auto" : "interval";
  if (!schedRunning) { $("#sc-log").hidden = true; $("#sc-plan").hidden = true; $("#sc-bar").hidden = true; schedResult("", true); }
  loadFbStatus();
  updateSchedCount();
  if (!$("#sched-dlg").open) $("#sched-dlg").showModal();
}
function schedOne(rel) {
  lib.selected = new Set([rel]);
  syncSelection();
  openSched();
}
$("#lib-sched").addEventListener("click", openSched);
$("#selbar-go").addEventListener("click", openSched);
function clearSelection() { lib.selected.clear(); selMsg(""); syncSelection(); }
$("#selbar-none").addEventListener("click", clearSelection);
$("#sc-close").addEventListener("click", () => $("#sched-dlg").close());
$("#sched-dlg").addEventListener("click", (e) => { if (e.target === $("#sched-dlg")) $("#sched-dlg").close(); });

$("#lib-grid").addEventListener("change", (e) => {
  const card = e.target.closest(".card");
  if (!card || e.target.type !== "checkbox") return;
  const rel = card.dataset.rel;
  if (e.target.checked) lib.selected.add(rel); else lib.selected.delete(rel);
  card.classList.toggle("sel", e.target.checked);
  updateSchedCount();
});
function playCard(card) {
  $$("#lib-grid .thumb.playing video").forEach((v) => v.pause());
  const box = $(".thumb", card), vid = $("video", card);
  if (!vid.src) vid.src = vid.dataset.src;
  box.classList.add("playing");
  vid.controls = true;
  vid.muted = false;
  if (vid.currentTime <= 0.6) vid.currentTime = 0;
  vid.play().catch(() => {});
  vid.onended = () => { box.classList.remove("playing"); vid.controls = false; vid.currentTime = 0.5; };
}
const CARD_ACTS = {
  play: (v, b) => playCard(b.closest(".card")),
  menu: (v, b) => videoMenu(b, v),
  xp: xpostTap,
  xpall: (v) => xpostAll(v.rel),
  combo: (v) => xpostCopy(v.rel, "combo"),
  caption: (v) => xpostCopy(v.rel, "caption"),
  folder: (v) => xpostOpen(v.rel, "folder"),
  cover: (v) => openCover(v.rel),
  vedit: (v) => openVideoEdit(v.rel),
  schedone: (v) => schedOne(v.rel),
  retime: (v) => openRetime(v.rel, v.title, v.scheduled, videoTz(v)),
  resched: (v) => reschedule(v.rel),
  check: (v) => checkStatus(v.page_id || v.owner),
};
$("#lib-grid").addEventListener("click", (e) => {
  const b = e.target.closest("[data-act]"), card = e.target.closest(".card");
  const v = b && card && byRel(card.dataset.rel);
  if (v && CARD_ACTS[b.dataset.act]) CARD_ACTS[b.dataset.act](v, b);
});
$("#lib-channel").addEventListener("change", renderLibrary);
$("#lib-status").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-st]");
  if (!b) return;
  lib.status = b.dataset.st;
  lib.hold.clear();
  selMsg("");
  renderLibrary();
});

/* ---------- Menu Chọn và Công cụ ---------- */
function selMsg(text, ok = true) {
  const m = $("#sel-msg");
  m.textContent = text;
  m.className = "msg " + (ok ? "hint" : "bad");
}
$("#lib-pick").addEventListener("click", () => {
  const kinds = SELALL_KINDS[lib.status] || [], can = filteredVideos().filter((v) => kinds.includes(selKind(v)));
  const why = !libPageId() ? "Chọn một Fanpage trước" : !["all", "new"].includes(lib.status) ? "Chỉ dùng ở tab Tất cả, Chưa lên lịch" : "";
  openMenu($("#lib-pick"), [
    { label: can.length ? `Tất cả ${can.length} video` : "Tất cả", icon: "check", desc: SELALL_FOR[lib.status] || "", off: can.length ? "" : "Không có video chọn được ở tab này",
      run: () => { can.forEach((v) => lib.selected.add(v.rel)); syncSelection(); } },
    lib.selected.size ? { label: "Bỏ chọn hết", icon: "x", run: clearSelection } : null,
    "-",
    { head: "Vừa đủ để đăng trong" },
    { label: "1 tuần", icon: "calendar", off: why, run: () => selectForDays(7) },
    { label: "2 tuần", icon: "calendar", off: why, run: () => selectForDays(14) },
    { label: "4 tuần", icon: "calendar", off: why, desc: "Facebook chỉ cho hẹn trước 29 ngày", run: () => selectForDays(28) },
  ]);
});
$("#lib-tools").addEventListener("click", () => {
  const one = libPageId() ? "" : "Chọn một Fanpage trước";
  const noProbe = lib.reelcheck.available ? "" : "Máy chưa cài ffprobe (đi kèm ffmpeg)";
  openMenu($("#lib-tools"), [
    { label: "Kiểm tra trạng thái", icon: "refresh", off: one, desc: "Hỏi Facebook về các bài đã hẹn", run: () => checkStatus(libPageId()) },
    { label: "Kiểm tra chuẩn Reels", icon: "shield", off: one || noProbe, desc: "Soát video chưa lên lịch", run: () => checkReels(false) },
    { label: "Kiểm tra Reels lại từ đầu", icon: "shield", off: one || noProbe, desc: "Kể cả video đã soát rồi", run: () => checkReels(true) },
    { label: "Tạo ảnh bìa", icon: "image", off: scopeCovers().length ? "" : "Video chưa đăng nào cũng đã có ảnh bìa", desc: `${scopeCovers().length} video chưa đăng, chưa có ảnh`, run: () => makeCovers(scopeCovers(), false) },
    { label: "Đọc lại thư mục trên máy", icon: "folder", run: async () => { await loadLibrary(); toast("Đã đọc lại thư mục video."); } },
    "-",
    { label: `Video đã xoá${lib.removed.length ? ` (${lib.removed.length})` : ""}`, icon: "trash", run: () => { loadRemoved(); $("#rm-dlg").showModal(); } },
  ]);
});

/* ---------- Chọn đủ video cho 1 tuần / 2 tuần / 4 tuần ---------- */
function orderedCandidates() {
  const list = channelVideos().filter((v) => selKind(v) === "new");
  const order = $("#sc-order").value;
  if (order === "newest") list.sort((a, b) => (a.folder < b.folder ? 1 : a.folder > b.folder ? -1 : 0));
  else if (order === "oldest") list.sort((a, b) => (a.folder < b.folder ? -1 : a.folder > b.folder ? 1 : 0));
  else if (order === "random") {
    for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [list[i], list[j]] = [list[j], list[i]]; }
  }
  return list;
}
async function selectForDays(days) {
  const pageId = libPageId();
  if (!pageId) { selMsg("Chọn một Fanpage trước.", false); return; }
  try {
    const r = await api("/api/capacity?" + new URLSearchParams({ page_id: pageId, days: String(days) }));
    const picked = orderedCandidates().slice(0, r.needed), n = picked.length;
    lib.selected = new Set(picked.map((v) => v.rel));
    syncSelection();
    const off = r.days_off.length ? `, nghỉ ${r.days_off.map((i) => DAY_SHORT[i]).join(", ")}` : "";
    let ok = n >= r.needed;
    let t = ok ? `Đã chọn ${n} video, đủ cho ${days} ngày (${r.per_day} bài mỗi ngày lúc ${r.slots.join(", ")}${off}).`
      : `Chỉ có ${n} video chưa lên lịch, thiếu ${r.needed - n} video để đủ ${days} ngày. Đã chọn hết ${n} video.`;
    if (r.cap && n > r.cap_remaining) {
      ok = false;
      t += ` Mỗi Fanpage chỉ hẹn được ${r.cap} video trong 24 giờ, còn ${r.cap_remaining}. Phần còn lại hẹn tiếp sau.`;
    }
    const skippedBad = channelVideos().filter(isBadReel).length;
    if (skippedBad) t += ` Bỏ qua ${skippedBad} video không đạt chuẩn Reels.`;
    selMsg(t, ok);
  } catch (e) {
    selMsg(e.message, false);
  }
}

/* ---------- Huỷ lịch, đổi giờ bài đã hẹn ---------- */
// Chỉ bài đã hẹn mà chưa đăng và không lỗi (bài lỗi dùng "Hẹn lại")
function canManage(v) {
  return !!v.scheduled && v.scheduled !== "?" && !["published", "error", "missing"].includes(v.publish_status);
}
function reloadSchedViews() {
  return app.view === "calendar" ? loadCalendar() : loadLibrary();
}
async function cancelSched(rel) {
  if (!(await ask('Huỷ lịch đăng bài này?\n\nApp xoá bài hẹn trên Facebook, video quay về "Chưa lên lịch" để bạn hẹn lại lúc khác.', { ok: "Huỷ lịch", cancel: "Giữ lịch", danger: true }))) return;
  try {
    const r = await api("/api/sched/cancel", "POST", { rel });
    toast(r.message, 5000);
    reloadSchedViews();
  } catch (e) {
    if (!e.data || !e.data.refused) { toastBad(e.message, 7000); return; }
    // Facebook không cho xoá qua API: có thể người dùng đã tự huỷ trong Meta Business Suite
    if (await ask("Facebook không cho app xoá bài này\n\n" + e.message + "\n\nNếu bạn đã tự huỷ bài trong Meta Business Suite (Nội dung đã lên lịch), app sẽ chỉ gỡ lịch ở đây. Nếu chưa huỷ bên đó thì bài VẪN được đăng.", { ok: "Tôi đã huỷ bên đó, gỡ lịch", cancel: "Giữ nguyên" })) {
      try {
        const r = await api("/api/sched/cancel", "POST", { rel, local_only: true });
        toast(r.message, 5000);
        reloadSchedViews();
      } catch (e2) { toastBad(e2.message, 7000); }
    }
  }
}
/* ---------- Huỷ lịch / hẹn lại hàng loạt ---------- */
let bulkRunning = false;
async function cancelMany(rels) {
  if (bulkRunning || !rels.length) return;
  const n = rels.length, pageId = pageOfRels(rels, "page_id");
  if (!pageId) { toastBad(MIXED); return; }
  let costNote = "";
  try {
    const u = await api("/api/fb/usage");
    renderFbu(u);
    if (u.paused_minutes) {
      await tell(`Facebook đang giới hạn lượt gọi\n\nApp tạm dừng mọi lệnh gọi Facebook khoảng ${u.paused_minutes} phút nữa. Chưa huỷ bài nào, thử lại sau nhé.`);
      return;
    }
    // Bài đã quá giờ hẹn tốn thêm 1 lượt: app hỏi Facebook xem đã đăng chưa rồi mới xoá
    const now = Date.now();
    const due = rels.filter((r) => { const v = byRel(r); const t = v && v.scheduled && v.scheduled !== "?" ? Date.parse(v.scheduled) : NaN; return !isNaN(t) && t <= now; }).length;
    const cost = n * u.costs.cancel + due * u.costs.check;
    const doable = Math.max(0, Math.floor(u.remaining * n / Math.max(cost, 1)));
    costNote = `\n\nTốn khoảng ${cost} lượt gọi Facebook, giờ này còn ${u.remaining}/${u.budget} lượt` +
      (cost > u.remaining
        ? `, KHÔNG đủ cho ${n} bài. App sẽ huỷ khoảng ${doable} bài rồi tự dừng, ${n - doable} bài còn lại giữ nguyên lịch. Huỷ tiếp sau khoảng ${u.next_free_minutes || 60} phút.`
        : ".");
  } catch (e) { /* không đọc được mức dùng: vẫn cho huỷ, server tự kiểm tra */ }
  if (!(await ask(`Huỷ lịch ${n} bài?\n\nApp xoá các bài hẹn này trên Facebook, video quay về "Chưa lên lịch". Bài đã đăng rồi thì bỏ qua.${costNote}\n\n` +
    "Bài nào Facebook không cho xoá thì giữ nguyên trong app, để hai bên không bị lệch.", { ok: `Huỷ lịch ${n} bài`, cancel: "Giữ lịch", danger: true }))) return;
  bulkRunning = true;
  $("#selbar-cancel").disabled = true;
  try {
    const r = await api("/api/sched/cancel-many", "POST", { page_id: pageId, rels });
    toast(`Đang huỷ lịch ${n} bài...`, 600000);
    const j = await waitJob(r.job, (s) => { if (s.progress.total) toast(`Đang huỷ lịch ${s.progress.done}/${s.progress.total}...`, 600000); });
    toast(j.result, 15000, j.status === "error" ? "bad" : "");
    const data = j.data || {};
    const refused = data.refused || [];
    const kept = new Set([...refused, ...(data.failed || [])]);
    if (data.rate_limited) rels.slice(rels.length - (data.left || 0)).forEach((x) => kept.add(x));   // bài chưa kịp xử lý vẫn đang chọn
    if (data.gone_stop && data.gone_left) rels.slice(rels.length - data.gone_left).forEach((x) => kept.add(x));
    rels.filter((x) => !kept.has(x)).forEach((x) => lib.selected.delete(x));   // bài đã xử lý xong thì bỏ chọn
    bulkRunning = false;
    $("#selbar-cancel").disabled = false;
    await reloadSchedViews();
    // Bài không huỷ được VẪN còn trên Facebook và sẽ được đăng: nói rõ, không để lướt qua
    const notes = [];
    if (data.rate_limited) {
      const mins = data.rate_limited_minutes || data.rate_limited * 60;
      const head = data.app_limited
        ? "App tự DỪNG vì đã dùng hết số lượt gọi Facebook cho phép trong giờ này (để Facebook không khoá cả app)."
        : "Facebook đang giới hạn số lượt gọi nên app đã DỪNG ngay để không làm tình hình tệ hơn.";
      notes.push(`${head}\n\nCòn ${data.left} bài CHƯA huỷ: chúng vẫn nằm trong tab Chờ đăng và VẪN được đăng đúng giờ nếu bạn không huỷ.\n` +
        `Đợi khoảng ${mins} phút rồi chọn lại các bài đó và bấm Huỷ lịch, hoặc huỷ trong Meta Business Suite (Nội dung đã lên lịch).`);
    }
    if (data.gone_stop) {
      notes.push(`App DỪNG vì ${data.gone_stop} bài liên tiếp được Facebook báo "không còn bài". Bài bị xoá thật hiếm khi dồn thành chuỗi như vậy, ` +
        "nên có thể Facebook đang trả lỗi chứ bài chưa mất.\n\n" +
        `Hãy mở Meta Business Suite (Nội dung đã lên lịch) xem ${data.gone_stop} bài vừa rồi còn không: bài nào còn thì VẪN được đăng đúng giờ. ` +
        "Nhật ký của đợt huỷ có câu gốc Facebook trả, bản sao lịch của từng bài nằm ở scheduled.old.json trong thư mục video." +
        (data.gone_left ? `\n\n${data.gone_left} bài chưa xử lý vẫn giữ nguyên trong Chờ đăng. Nếu chắc chúng đã bị xoá trên Facebook thì bấm Kiểm tra trạng thái, rồi chọn chúng và bấm Hẹn lại.` : ""));
    }
    if (refused.length) {
      notes.push(`Facebook không cho xoá ${refused.length} bài nên chúng VẪN được đăng đúng giờ.\n\n` +
        'Huỷ chúng trong Meta Business Suite (Nội dung đã lên lịch), rồi bấm Kiểm tra trạng thái: bài đã xoá thành "Không còn trên Facebook", chọn chúng và bấm Hẹn lại để đưa về Chưa lên lịch.');
    }
    if (notes.length) await tell("Có bài chưa huỷ được\n\n" + notes.join("\n\n———\n\n"));
  } catch (e) {
    toastBad(e.message, 7000);
  } finally {
    bulkRunning = false;
    $("#selbar-cancel").disabled = false;
  }
}
const REBOOK_NOTE = "App chỉ gỡ lịch cũ trong app để bạn hẹn lại, KHÔNG xoá gì trên Facebook.\n\nHãy chắc bài không còn trong Meta Business Suite (Nội dung đã lên lịch), để khỏi đăng trùng.";
async function rebookMany(rels) {
  if (bulkRunning || !rels.length) return;
  const pageId = pageOfRels(rels, "page_id");
  if (!pageId) { toastBad(MIXED); return; }
  if (!(await ask(`Hẹn lại ${rels.length} video?\n\n${REBOOK_NOTE}`, { ok: "Gỡ lịch cũ" }))) return;
  bulkRunning = true;
  try {
    const r = await api("/api/reschedule-many", "POST", { page_id: pageId, rels });
    rels.forEach((x) => lib.selected.delete(x));
    const msg = `Đã gỡ lịch cũ của ${r.done} video, chúng nằm ở tab Chưa lên lịch.`;
    if (r.failed.length) toastBad(`${msg} ${r.failed.length} video không gỡ được: ${r.failed[0].error}`, 8000); else toast(msg, 8000);
    await loadLibrary();
  } catch (e) {
    toastBad(e.message, 7000);
  } finally {
    bulkRunning = false;
  }
}
$("#selbar-cancel").addEventListener("click", () => cancelMany(selectedBy("cancel")));
$("#selbar-rebook").addEventListener("click", () => rebookMany(selectedBy("rebook")));

// "YYYY-MM-DDTHH:MM" của một thời điểm theo múi giờ của Page
function inputInTz(iso, tz) {
  const d = new Date(iso);
  if (isNaN(d)) return "";
  const p = {};
  try {
    new Intl.DateTimeFormat("en-CA", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })
      .formatToParts(d).forEach((x) => { p[x.type] = x.value; });
  } catch (e) { return ""; }
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
}
const tzLabel = (tz) => (tz === DEFAULT_TZ ? "Giờ Việt Nam" : `Múi giờ ${tz}`);
const rt = { rel: "", busy: false };
function openRetime(rel, title, whenIso, tz = pageTz()) {
  rt.rel = rel;
  $("#rt-info").textContent = `${title ? title.slice(0, 90) + ". " : ""}Đang hẹn: ${fmtShort(whenIso, tz)}.`;
  $("#rt-tz").textContent = tzLabel(tz);
  $("#rt-when").value = inputInTz(whenIso, tz);
  $("#rt-msg").textContent = "";
  $("#rt-log").hidden = true;
  $("#rt-save").disabled = false;
  $("#rt-dlg").showModal();
}
$("#rt-close").addEventListener("click", () => { if (!rt.busy) $("#rt-dlg").close(); });
$("#rt-dlg").addEventListener("cancel", (e) => { if (rt.busy) e.preventDefault(); });
function rtMsg(t, ok) { const m = $("#rt-msg"); m.textContent = t; m.className = "msg " + (ok ? "ok" : "bad"); }
$("#rt-save").addEventListener("click", async () => {
  const when = $("#rt-when").value.replace("T", " ");
  if (!when) { rtMsg("Chọn giờ mới.", false); return; }
  const btn = $("#rt-save");
  btn.disabled = true;
  rtMsg("Đang gửi cho Facebook...", true);
  try {
    const r = await api("/api/sched/retime", "POST", { rel: rt.rel, when });
    rtMsg(r.message, true);
    reloadSchedViews();
    setTimeout(() => { if (!rt.busy) $("#rt-dlg").close(); }, 1200);
  } catch (e) {
    if (e.data && e.data.refused) {
      if (await ask("Facebook không cho đổi giờ bài này\n\n" + e.message + "\n\nApp có thể huỷ bài cũ, tải lại video lên Facebook và hẹn vào giờ mới. Mất vài phút và tính thêm một lượt vào giới hạn đăng 24 giờ của Page.", { ok: "Huỷ và hẹn lại" })) {
        await rebookRetime(when);
        return;
      }
      rtMsg("Chưa đổi gì.", false);
    } else {
      rtMsg(e.message, false);
    }
    btn.disabled = false;
  }
});
async function rebookRetime(when) {
  rt.busy = true;
  schedRunning = true;
  try {
    const r = await api("/api/sched/retime", "POST", { rel: rt.rel, when, rebook: true });
    rtMsg(r.message, true);
    follow(r.job, $("#rt-log"), null, (j) => {
      rt.busy = false;
      schedRunning = false;
      refreshSchedButtons();
      $("#rt-save").disabled = false;
      rtMsg(j.status === "done" ? "Đã hẹn lại với giờ mới." : "Hẹn lại chưa xong, xem nhật ký bên dưới. Video đã về \"Chưa lên lịch\", bạn hẹn lại ở mục Video.", j.status === "done");
      reloadSchedViews();
    });
  } catch (e) {
    rt.busy = false;
    schedRunning = false;
    $("#rt-save").disabled = false;
    rtMsg(e.message, false);
  }
}

/* ---------- Hẹn lại, kiểm tra trạng thái, kiểm tra chuẩn Reels ---------- */
async function reschedule(rel) {
  if (!(await ask(`Hẹn lại video này?\n\n${REBOOK_NOTE}`, { ok: "Gỡ lịch cũ" }))) return;
  try {
    await api("/api/reschedule", "POST", { rel });
    toast("Đã gỡ lịch cũ. Video nằm ở tab Chưa lên lịch, chọn để hẹn giờ mới.", 6000);
    reloadSchedViews();
  } catch (e) {
    toastBad(e.message);
  }
}
async function checkReels(force) {
  const btn = $("#lib-reels"), pageId = libPageId();
  btn.disabled = true;
  try {
    const r = await api("/api/reelcheck", "POST", { page_id: pageId, force });
    toast("Đang kiểm tra video...", 120000);
    const j = await waitJob(r.job, (s) => { if (s.progress.total) toast(`Đang kiểm tra video ${s.progress.done}/${s.progress.total}...`, 120000); });
    if (j.status === "done") toast(j.result, 8000); else toastBad("Kiểm tra chưa xong: " + j.result, 8000);
    if (app.view === "videos") loadLibrary();
  } catch (err) {
    toastBad(err.message, 7000);
  } finally {
    btn.disabled = false;
  }
}
let statusRunning = false;
async function checkStatus(pageId) {
  if (statusRunning) return;
  statusRunning = true;
  const btn = $("#lib-check");
  btn.disabled = true;
  toast("Đang hỏi Facebook...", 600000);
  try {
    const r = await api("/api/status/check", "POST", { page_id: pageId });
    if (!r.job) { toast(r.result, 7000); return; }
    const j = await waitJob(r.job, (s) => { if (s.progress.total) toast(`Đang kiểm tra trạng thái ${s.progress.done}/${s.progress.total}...`, 600000); });
    if (j.status === "error") toastBad("Kiểm tra chưa xong: " + j.result, 15000); else toast(j.result, 15000);
    if (app.view === "videos" || app.view === "calendar") await reloadSchedViews();
  } catch (e) {
    toastBad(e.message, 7000);
  } finally {
    statusRunning = false;
    btn.disabled = false;
  }
}
$("#lib-reels").addEventListener("click", () => checkReels(false));
$("#lib-check").addEventListener("click", () => checkStatus(libPageId()));

/* ---------- Sửa nội dung ---------- */
let editRel = null;
let editComment0 = "";
async function openEdit(rel) {
  try {
    const t = await api("/api/caption?rel=" + encodeURIComponent(rel));
    if (typeof t.caption !== "string") {
      toastBad("App đang chạy bản cũ. Khởi động lại bằng ./service.sh restart.");
      return;
    }
    editRel = rel;
    editComment0 = t.comment || "";
    $("#ed-comment").value = editComment0;
    $("#ed-caption").value = t.caption;
    $("#ed-reset").hidden = !t.custom;
    updateEditCount();
    $("#edit-dlg").showModal();
    $("#ed-caption").focus();
  } catch (e) {
    toastBad(e.message);
  }
}
function updateEditCount() {
  $("#ed-count").textContent = `${$("#ed-caption").value.length}/2000 ký tự`;
}
$("#ed-caption").addEventListener("input", updateEditCount);

async function saveCaption(caption, msg, comment) {
  try {
    const body = { rel: editRel, caption };
    if (comment !== undefined && comment !== editComment0) body.comment = comment;  // chỉ gửi khi có sửa
    await api("/api/caption", "PUT", body);
    $("#edit-dlg").close();
    toast(msg);
    loadLibrary();
  } catch (e) {
    toastBad(e.message);
  }
}
$("#ed-save").addEventListener("click", () =>
  saveCaption($("#ed-caption").value, "Đã lưu nội dung.", $("#ed-comment").value));
$("#ed-reset").addEventListener("click", () => saveCaption("", "Đã lấy lại nội dung gốc."));

/* ---------- Chỉnh sửa video: phiên âm, phụ đề, giọng đọc, xuất 9:16 hoặc 16:9 ---------- */
const ve = { rel: "", st: null, cues: [], busy: false, view: "orig" };
// Các tab trong hộp thoại chỉnh sửa
function veTab(name) {
  $$("#ve-tabs button").forEach((b) => { const on = b.dataset.vt === name; b.classList.toggle("active", on); b.setAttribute("aria-pressed", on); });
  $$(".ve-pane").forEach((p) => p.classList.toggle("active", p.dataset.vp === name));
  $(".ve-main").scrollTop = 0;
  if (name === "subs" && ve.st) veTlSoon();   // dòng thời gian cần đo lại bề rộng khi hiện ra
}
$("#ve-tabs").addEventListener("click", (e) => { const b = e.target.closest("button[data-vt]"); if (b) veTab(b.dataset.vt); });
const fmtSec = (n) => (Math.round(n * 10) / 10).toString();

function veSettings() {
  return {
    aspect: $("#ve-aspect").value, framing: $("#ve-framing").value, subs: $("#ve-subs").checked, position: $("#ve-position").value, size: $("#ve-size").value,
    color: $("#ve-color").value, box: $("#ve-box").checked, loudnorm: $("#ve-loud").checked, hide_orig: $("#ve-hide").checked, trim_bars: $("#ve-trim").checked,
    audio_clean: $("#ve-aclean").value, quality: $("#ve-quality").value, hook: $("#ve-hook-use").checked, cut: $("#ve-cut-use").checked,
    orig_volume: Number($("#ve-ov").value), voice_volume: 100,
    fade: $("#ve-fade").checked, transition: $("#ve-xfade").value, zoom: $("#ve-zoom").value, grade: $("#ve-grade").value,
    mirror: $("#ve-mirror").checked, speed: Number($("#ve-speed").value),
    hook_anim: $("#ve-hookanim").value, sub_anim: $("#ve-subanim").value, word_style: $("#ve-words").value,
    hook_color: $("#ve-hookcolor").value, punch: $("#ve-punch-use").checked, sfx: $("#ve-sfx").value, sfx_scenes: $("#ve-sfx-scenes").checked,
  };
}
function veBusy(on, msg) {
  ve.busy = on;
  ["#ve-trans", "#ve-render", "#ve-discard", "#ve-approve", "#ve-tr-auto", "#ve-tr-to", "#ve-tr-paste", "#ve-tr-undo", "#ve-tr-apply", "#ve-savecues", "#ve-addcue", "#ve-voicepick", "#ve-voicedel", "#ve-os-detect", "#ve-os-save",
    "#ve-cut-add", "#ve-cut-save", "#ve-cut-clear", "#ve-punch-add", "#ve-punch-save", "#ve-punch-clear"].forEach((s) => { $(s).disabled = on || (ve.st && ve.st.scheduled); });
  $("#ve-cut-gen").disabled = on || !ve.st || ve.st.scheduled || !ve.st.claude;
  $("#ve-punch-gen").disabled = on || !ve.st || ve.st.scheduled || !ve.st.claude;
  if (!on && ve.st) veCpsAll(); else $("#ve-shorten").disabled = true;
  if (!on && ve.st && ve.st.dub) veDubAll(); else ["#ve-dub-gen", "#ve-dub-build", "#ve-dub-voice"].forEach((x) => { $(x).disabled = true; });
  if (ve.st && ve.st.draft && ve.st.draft.check && ve.st.draft.check.errors.length) $("#ve-approve").disabled = true;   // bản nháp chưa đạt chuẩn đăng
  if (!on) $("#ve-bar").hidden = true;
  if (msg !== undefined) $("#ve-msg").textContent = msg;
  if (ve.st && ve.st.translate) veTrUi();
}
function veSetView(v) {
  ve.view = v;
  const vid = $("#ve-video"), st = ve.st;
  const t = vid.currentTime || 0;
  vid.src = (v === "draft" && st.draft.exists ? mediaUrl(ve.rel) + "?draft=1&e=" + st.draft.mtime : mediaUrl(ve.rel) + "?e=" + st.source.size) + "#t=0.1";   // #t: để trình duyệt vẽ khung hình đầu
  if (t > 0.2) vid.addEventListener("loadedmetadata", () => { try { vid.currentTime = t; } catch (e) { /* bỏ qua */ } }, { once: true });
  document.querySelector(`input[name=ve-view][value=${v}]`).checked = true;
  veCap();
  veOsBox();
}
const HK_TYPES = { curiosity: "Gây tò mò", question: "Câu hỏi", number: "Con số", shock: "Gây sốc", benefit: "Lợi ích", story: "Kể chuyện", other: "Khác" };
function veHookRender() {
  const h = ve.st.hooks || { proposals: { hooks: [], trend_phrases: [], cta: [], notes: [] }, approved: null, generated_at: "" };
  const pr = h.proposals;
  $("#ve-hook-gen").disabled = !ve.st.claude;
  $("#ve-hook-info").textContent = !ve.st.claude ? "Chưa tìm thấy Claude Code (lệnh `claude`) trên máy. Cài Claude Code, đăng nhập rồi khởi động lại app, hoặc đặt CLAUDE_BIN trong .env."
    : h.approved ? `Hook đã duyệt: "${h.approved.text.replace(/\n/g, " / ")}"` : (pr.hooks.length ? "Chọn một hook bên dưới hoặc tự viết, sửa nếu muốn rồi bấm Duyệt hook." : "Chưa có gợi ý. Bấm Gợi ý hook, mất khoảng 20 đến 60 giây.");
  $("#ve-hook-list").innerHTML = pr.hooks.map((x, i) => `
    <div class="ve-hk"><div class="ve-hk-body"><div class="ve-hk-t">${esc(x.text)}</div>
      <div class="ve-hk-m"><span class="ve-hk-tag">${esc(HK_TYPES[x.type] || "Khác")}</span>${esc(x.why)}${x.voice ? ` Câu nói mở đầu gợi ý: "${esc(x.voice)}"` : ""}</div></div>
      <button class="ghost ve-hk-use" type="button" data-i="${i}">Dùng</button></div>`).join("");
  const extra = [];
  if (pr.trend_phrases.length) extra.push("<p class=\"hint\"><b>Câu trend gợi ý</b> (chưa kiểm chứng đang hot, tự kiểm tra trước khi dùng):<br>" + pr.trend_phrases.map((x) => `• ${esc(x.text)}${x.use ? ` <i>(${esc(x.use)})</i>` : ""}`).join("<br>") + "</p>");
  if (pr.cta.length) extra.push("<p class=\"hint\"><b>Câu kêu gọi cuối video</b>:<br>" + pr.cta.map((x) => `• ${esc(x)}`).join("<br>") + "</p>");
  if (pr.notes.length) extra.push("<p class=\"hint\"><b>Lưu ý từ Claude</b>:<br>" + pr.notes.map((x) => `• ${esc(x)}`).join("<br>") + "</p>");
  $("#ve-hook-extra").innerHTML = extra.join("");
  $("#ve-hook-text").value = h.approved ? h.approved.text : $("#ve-hook-text").value;
  $("#ve-hook-use").disabled = !h.approved;
  $("#ve-hook-use").checked = !!(h.approved && ve.st.settings.hook);
  veHookPv();
}
function veHookPv() {
  const vid = $("#ve-video"), pv = $("#ve-hook-pv");
  const ap = ve.st && ve.st.hooks && ve.st.hooks.approved;
  const show = ap && $("#ve-hook-use").checked && ve.view === "orig" && vid.currentTime < 3;
  if (show && pv.hidden) veAnimRestart(pv, "ve-a-h" + $("#ve-hookanim").value);
  pv.classList.toggle("hc-white", $("#ve-hookcolor").value === "white");
  pv.hidden = !show;
  if (show) pv.textContent = ap.text;
}
$("#ve-video").addEventListener("timeupdate", veHookPv);
$("#ve-hook-use").addEventListener("change", veHookPv);
$("#ve-hook-list").addEventListener("click", (e) => {
  const b = e.target.closest(".ve-hk-use");
  if (b) $("#ve-hook-text").value = ve.st.hooks.proposals.hooks[Number(b.dataset.i)].text;
});
$("#ve-hook-gen").addEventListener("click", async () => {
  try {
    await veRunJob("/api/edit/hook/generate", { rel: ve.rel, notes: $("#ve-hook-notes").value }, "Claude đang nghĩ hook...");
    await veLoad(ve.view);
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-hook-ok").addEventListener("click", async () => {
  try {
    const text = $("#ve-hook-text").value;
    if (!text.trim()) { toast("Chọn hoặc viết chữ hook trước.", 5000); return; }
    await api("/api/edit/hook", "POST", { rel: ve.rel, text });
    await veLoad(ve.view);
    $("#ve-hook-use").checked = true;
    veHookPv();
    toast("Đã duyệt hook, sẽ in khi bấm Xuất video.");
  } catch (e) { toastBad(e.message, 8000); }
});
$("#ve-hook-clear").addEventListener("click", async () => {
  try {
    await api("/api/edit/hook", "POST", { rel: ve.rel, text: "" });
    $("#ve-hook-text").value = "";
    await veLoad(ve.view);
  } catch (e) { toastBad(e.message, 8000); }
});
// Xem trước "tô màu từng chữ": cùng cách chia thời gian với editor.karaoke_text (theo số ký tự, 90% thời gian câu)
const VE_CJK = /[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff]/;
function veKaraHtml(c, now) {
  const lines = c.text.split("\n").map((ln) => {
    const w = ln.split(/\s+/).filter(Boolean);
    return w.length <= 1 && VE_CJK.test(ln) ? [...ln].filter((ch) => ch.trim()) : w;
  });
  const total = lines.flat().reduce((a, w) => a + Math.max(1, [...w].length), 0) || 1;
  const span = (c.end - c.start) * 0.9, hl = $("#ve-color").value === "yellow" ? "#00e6ff" : "#ffe600";
  let acc = 0;
  return lines.map((ln) => ln.map((w) => {
    const on = now - c.start >= span * acc / total;   // chữ sáng lên khi tới lượt
    acc += Math.max(1, [...w].length);
    return on ? `<span style="color:${hl}">${esc(w)}</span>` : esc(w);
  }).join(ln.length > 1 && ln.every((w) => [...w].length === 1) && VE_CJK.test(ln.join("")) ? "" : " ")).join("\n");
}
// Xem trước "chữ nhảy": cùng cách chia thời gian với editor.word_timing; chữ đang đọc đổi màu và nảy, chữ cuối câu giữ tới hết câu
const VE_WS = ["yellow", "black", "white", "reveal"];
function veWordHtml(c, now, style) {
  const lines = c.text.split("\n").map((ln) => {
    const w = ln.split(/\s+/).filter(Boolean);
    return w.length <= 1 && VE_CJK.test(ln) ? [...ln].filter((ch) => ch.trim()) : w;
  });
  const flat = lines.flat(), total = flat.reduce((a, w) => a + Math.max(1, [...w].length), 0) || 1;
  const span = (c.end - c.start) * 0.9, el = now - c.start;
  let acc = 0, k = 0, active = -1;
  const html = lines.map((ln) => ln.map((w) => {
    const a = span * acc / total;
    acc += Math.max(1, [...w].length);
    const b = span * acc / total, i = k++;
    const on = el >= a && (el < b || i === flat.length - 1);
    if (on) active = i;
    const cls = on ? "ve-w on" : style === "reveal" && el < a ? "ve-w off" : "ve-w";
    return `<span class="${cls}">${esc(w)}</span>`;
  }).join(ln.length > 1 && ln.every((w) => [...w].length === 1) && VE_CJK.test(ln.join("")) ? "" : " ")).join("\n");
  return { html, key: active };
}
function veWordUi() {   // kiểu chữ nhảy dùng viền đậm, không nền: Màu chữ và Nền mờ không áp dụng
  const ws = VE_WS.includes($("#ve-words").value);
  $("#ve-color").disabled = ws; $("#ve-box").disabled = ws;
  $("#ve-words-hint").hidden = !ws;
}
function veAnimRestart(el, cls) {   // chạy lại hiệu ứng CSS mỗi lần câu/hook mới hiện
  el.classList.remove(...[...el.classList].filter((x) => x.startsWith("ve-a-")));
  if (cls) { void el.offsetWidth; el.classList.add(cls); }
}
function veCap() {
  const vid = $("#ve-video"), cap = $("#ve-cap");
  const c = ve.view === "orig" && $("#ve-subs").checked ? ve.cues.find((x) => vid.currentTime >= x.start && vid.currentTime < x.end) : null;
  cap.hidden = !c;
  const key = c ? c.start + "|" + c.text : "";
  if (key !== ve.capKey) { ve.capKey = key; if (c) veAnimRestart(cap, $("#ve-subanim").value !== "none" ? "ve-a-" + $("#ve-subanim").value : ""); }
  const ws = $("#ve-words").value;
  cap.classList.remove(...[...cap.classList].filter((x) => x.startsWith("ws-")));
  if (c && VE_WS.includes(ws)) {
    cap.classList.add("ws-" + ws);
    const r = veWordHtml(c, vid.currentTime, ws), wk = key + "#" + r.key;
    if (wk !== ve.wordKey) { ve.wordKey = wk; cap.innerHTML = r.html; }   // chỉ vẽ lại khi đổi chữ, để hiệu ứng nảy chạy một lần
  } else if (c) { ve.wordKey = null; if (ws === "karaoke") cap.innerHTML = veKaraHtml(c, vid.currentTime); else cap.textContent = c.text; }
  const r = $("#ve-position").value === "orig" ? veBandRect() : null;   // "Đúng chỗ sub gốc": phụ đề mới nằm chính giữa vùng sub cũ
  cap.style.top = r ? r.top + r.height / 2 + "px" : "";
  cap.style.bottom = r ? "auto" : "";
  cap.style.transform = r ? "translateY(-50%)" : "";
}
// giờ của câu phụ đề dạng 00:01.5 (phút:giây); nhận cả "1.5", "1,5", "0:01.5", "1:02:03.4"
function veClock(sec) {
  const cs = Math.max(0, Math.round(Number(sec) * 100)), m = Math.floor(cs / 6000), r = (cs % 6000) / 100;
  let ss = r.toFixed(2).replace(/0$/, "");
  if (r < 10) ss = "0" + ss;
  return String(m).padStart(2, "0") + ":" + ss;
}
function veParseClock(v) {
  const t = String(v || "").trim().replace(",", ".");
  if (!/^\d+(\.\d+)?$|^\d+:\d{1,2}(\.\d+)?$|^\d+:\d{1,2}:\d{1,2}(\.\d+)?$/.test(t)) return NaN;
  const p = t.split(":").map(Number);
  if (p.length > 1 && p[p.length - 1] >= 60) return NaN;
  if (p.length > 2 && p[1] >= 60) return NaN;
  return p.reduce((a, x) => a * 60 + x, 0);
}
function veTimeOf(row, cls) {   // giờ trong ô; gõ sai thì giữ giờ cũ của câu (đừng để câu bị bỏ khi lưu)
  const v = veParseClock(row.querySelector(cls).value);
  if (isFinite(v)) return v;
  const c = ve.cues[Number(row.dataset.i)] || {};
  return Number(cls === ".ve-s" ? c.start : c.end) || 0;
}
// ô giờ dùng chung cho Cắt ngắn, Chữ lớn: hiện 00:01.5, gõ sai thì giữ giờ cũ (data-v)
function veClockInput(cls, sec, label) {
  const v = Math.max(0, Number(sec) || 0);
  return `<input type="text" class="${cls} ve-clock" inputmode="decimal" data-v="${v}" value="${veClock(v)}" title="${label}" aria-label="${label}">`;
}
function veClockVal(el) {
  const v = veParseClock(el.value);
  return isFinite(v) ? v : Number(el.dataset.v) || 0;
}
document.addEventListener("change", (e) => {
  if (!e.target.matches || !e.target.matches("input.ve-clock")) return;
  const v = veParseClock(e.target.value), bad = !isFinite(v);
  e.target.classList.toggle("bad", bad);
  if (bad) toast("Giờ phải có dạng phút:giây, ví dụ 00:01.5 (hoặc chỉ số giây như 1.5). Chưa sửa thì giữ giờ cũ.", 6000);
  else { e.target.value = veClock(v); e.target.dataset.v = v; }
}, true);
function veRenderCues() {
  $("#ve-cuecount").textContent = ve.cues.length ? `(${ve.cues.length} dòng)` : "(chưa có)";
  $("#ve-cues").innerHTML = ve.cues.length ? ve.cues.map((c, i) => `
    <div class="ve-cue" data-i="${i}">
      <span class="ve-n" aria-label="Câu số ${i + 1}">${i + 1}</span>
      <button class="icon-btn ve-play" type="button" title="Nghe lại đoạn này">${ic("play")}</button>
      <span class="ve-time"><input class="ve-s" type="text" inputmode="decimal" value="${veClock(c.start)}" title="Lúc câu bắt đầu hiện (phút:giây)" aria-label="Bắt đầu (phút:giây)"><span aria-hidden="true">→</span><input class="ve-e" type="text" inputmode="decimal" value="${veClock(c.end)}" title="Lúc câu tắt (phút:giây)" aria-label="Kết thúc (phút:giây)"></span>
      <textarea class="ve-t" rows="2" maxlength="200" aria-label="Nội dung">${esc(c.text)}</textarea>
      <span class="ve-acts"><button class="icon-btn ve-copy" type="button" title="Chép câu gốc để đem đi dịch">${ic("copy")}</button><button class="icon-btn ve-del" type="button" title="Xoá dòng này">${ic("trash")}</button></span>
      ${c.src ? `<div class="ve-src"><span>Gốc: ${esc(c.src)}</span></div>` : ""}
      <div class="ve-meta"><span class="ve-cps"></span><span class="ve-dub" hidden></span></div>
      <div class="ve-short" hidden></div>
    </div>`).join("") : '<p class="hint">Chưa có phụ đề. Bấm Phiên âm ở trên, hoặc tự thêm từng dòng.</p>';
  if (ve.st && ve.st.translate) veTrUi();
  veCpsAll();
  veDubAll();
  veTlSoon();
}
// ---------- timeline phụ đề (giờ theo video gốc) ----------
const veTl = { pps: 0, fit: true, drag: null, sel: -1, raf: 0 };
function veTlDur() {
  const d = ve.st && ve.st.source && ve.st.source.duration;
  return d > 0 ? d : Math.max(10, ...ve.cues.map((c) => c.end || 0));
}
function veTlRows() {
  return [...document.querySelectorAll("#ve-cues .ve-cue")].map((row) => ({ row, i: Number(row.dataset.i), s: veTimeOf(row, ".ve-s"), e: veTimeOf(row, ".ve-e"),
    text: row.querySelector(".ve-t").value, fast: row.classList.contains("fast") }));
}
function veTlFitPps() { return Math.max(1, ($("#ve-tl-scroll").clientWidth - 4) / veTlDur()); }
const VE_TL_MAX = 240;   // điểm ảnh / giây khi phóng to hết
function veTlSoon() { if (!veTl.raf) veTl.raf = requestAnimationFrame(() => { veTl.raf = 0; veTlRender(); }); }
function veTlLabel(t) { const c = veClock(t); return c.endsWith(".0") ? c.slice(0, -2) : c; }
function veTlRender() {
  const box = $("#ve-tl");
  if (!ve.st || !document.querySelector("#ve-cues .ve-cue")) { box.hidden = true; return; }
  box.hidden = false;
  const dur = veTlDur(), fit = veTlFitPps();
  if (veTl.fit || !veTl.pps) veTl.pps = fit;
  veTl.pps = Math.min(Math.max(veTl.pps, fit), VE_TL_MAX);
  const pps = veTl.pps, W = Math.ceil(dur * pps);
  $("#ve-tl-inner").style.width = W + "px";
  $("#ve-tl-z").value = String(Math.round(100 * Math.log(pps / fit) / Math.log(Math.max(VE_TL_MAX / fit, 1.0001))));
  // thước giờ: vạch chính cách nhau ít nhất ~70 px
  const step = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600].find((x) => x * pps >= 70) || 600;
  const minor = step / 5 * pps >= 8 ? step / 5 : 0;
  let ticks = "";
  for (let t = 0; t <= dur + 0.001; t += minor || step) {
    const major = Math.abs(t / step - Math.round(t / step)) < 1e-6;
    ticks += `<i class="${major ? "mj" : ""}" style="left:${(t * pps).toFixed(1)}px">${major ? `<b>${veTlLabel(t)}</b>` : ""}</i>`;
  }
  // phần bị cắt bỏ (khi bật cắt ngắn): tô xám
  const segs = $("#ve-cut-use") && $("#ve-cut-use").checked ? veCutRows().filter((g) => g.end > g.start).sort((a, b) => a.start - b.start) : [];
  let off = "", last = 0;
  if (segs.length) {
    for (const g of segs.concat([{ start: dur, end: dur }])) {
      if (g.start > last) off += `<u style="left:${(last * pps).toFixed(1)}px;width:${((g.start - last) * pps).toFixed(1)}px"></u>`;
      last = Math.max(last, g.end);
    }
  }
  $("#ve-tl-ruler").innerHTML = ticks + off;
  const rows = veTlRows();
  $("#ve-tl-sub").innerHTML = off + rows.map((r) => {
    const w = Math.max(3, (r.e - r.s) * pps);
    return `<div class="ve-tl-cue${r.fast ? " fast" : ""}${r.i === veTl.sel ? " sel" : ""}" data-i="${r.i}" style="left:${(r.s * pps).toFixed(1)}px;width:${w.toFixed(1)}px" title="#${r.i + 1} ${veClock(r.s)} → ${veClock(r.e)}: ${esc(r.text)}">`
      + `<span>${w > 34 ? `#${r.i + 1} ${esc(r.text.replace(/\s+/g, " "))}` : w > 14 ? r.i + 1 : ""}</span></div>`;
  }).join("");
  const d = ve.st.dub, showDub = veDubOn() && d && d.rows && d.rows.some((r) => r.has);
  $("#ve-tl-dub").hidden = !showDub;
  $("#ve-tl-dub").innerHTML = !showDub ? "" : d.rows.filter((r) => r.has && r.at != null).map((r) => {
    const lvl = r.status === "over" && r.over > 0.3 ? "bad" : r.status === "ok" ? "ok" : "warn";
    return `<div class="ve-tl-voice ${lvl}" style="left:${(r.at * pps).toFixed(1)}px;width:${Math.max(2, (r.end - r.at) * pps).toFixed(1)}px" title="Giọng máy ${veClock(r.at)} → ${veClock(r.end)}"></div>`;
  }).join("");
  const dirty = rows.some((r) => { const c = ve.cues[r.i]; return c && (Math.abs(c.start - r.s) > 0.004 || Math.abs(c.end - r.e) > 0.004); });
  const locked = ve.busy || !!ve.st.scheduled;
  $("#ve-tl-hint").textContent = dirty ? "Đã đổi giờ, nhớ bấm Lưu phụ đề." : locked ? "" : "Kéo khối để dời câu, kéo mép để đổi giờ hiện / tắt. Bấm chỗ trống để tua, bấm đúp để thêm câu.";
  $("#ve-tl-hint").classList.toggle("warn", dirty);
  veTlHead();
}
function veTlHead() {
  const h = $("#ve-tl-head"), vid = $("#ve-video");
  h.hidden = ve.view !== "orig";
  if (h.hidden || !veTl.pps) return;
  const x = (vid.currentTime || 0) * veTl.pps;
  h.style.left = x.toFixed(1) + "px";
  const sc = $("#ve-tl-scroll");
  if (!vid.paused && !veTl.drag && (x < sc.scrollLeft || x > sc.scrollLeft + sc.clientWidth - 20)) sc.scrollLeft = x - sc.clientWidth * 0.2;   // đang phát: cuộn theo đầu phát
}
function veTlZoom(pps, anchorT) {
  const sc = $("#ve-tl-scroll"), old = veTl.pps || veTlFitPps();
  const t = anchorT != null ? anchorT : (sc.scrollLeft + sc.clientWidth / 2) / old;
  const px = anchorT != null ? t * old - sc.scrollLeft : sc.clientWidth / 2;   // giữ điểm đang nhìn đứng yên khi phóng
  veTl.pps = Math.min(Math.max(pps, veTlFitPps()), VE_TL_MAX);
  veTl.fit = veTl.pps <= veTlFitPps() + 1e-6;
  veTlRender();
  sc.scrollLeft = t * veTl.pps - px;
}
function veTlSelect(i, seek) {
  veTl.sel = i;
  document.querySelectorAll("#ve-cues .ve-cue.sel").forEach((r) => r.classList.remove("sel"));
  const row = document.querySelector(`#ve-cues .ve-cue[data-i="${i}"]`);
  if (!row) return;
  row.classList.add("sel");
  const list = $("#ve-cues"), a = row.getBoundingClientRect(), b = list.getBoundingClientRect();
  if (a.top < b.top || a.bottom > b.bottom) list.scrollTop += a.top - b.top - 8;   // chỉ cuộn danh sách, không cuộn cả hộp thoại
  const sc = $("#ve-tl-scroll"), x = veTimeOf(row, ".ve-s") * veTl.pps;
  if (x < sc.scrollLeft || x > sc.scrollLeft + sc.clientWidth - 30) sc.scrollLeft = x - 40;
  document.querySelectorAll("#ve-tl-sub .ve-tl-cue").forEach((el) => el.classList.toggle("sel", Number(el.dataset.i) === i));
  if (seek) veTlSeek(veTimeOf(row, ".ve-s"));
}
function veTlSeek(t) {
  veDubStop();
  const vid = $("#ve-video"), go = () => { try { vid.currentTime = Math.max(0, Math.min(t, veTlDur())); } catch (e) { /* bỏ qua */ } veTlHead(); };
  if (ve.view !== "orig") { veSetView("orig"); vid.addEventListener("loadedmetadata", go, { once: true }); } else go();
}
function veTlTime(ev) { const r = $("#ve-tl-inner").getBoundingClientRect(); return Math.max(0, Math.min((ev.clientX - r.left) / veTl.pps, veTlDur())); }
$("#ve-tl-inner").addEventListener("pointerdown", (ev) => {
  if (ev.button !== 0) return;
  const blk = ev.target.closest(".ve-tl-cue");
  if (!blk) {   // chỗ trống: tua (kéo để tua liên tục)
    veTl.drag = { mode: "seek" };
    $("#ve-video").pause();
    veTlSeek(veTlTime(ev));
    $("#ve-tl-inner").setPointerCapture(ev.pointerId);
    return;
  }
  const i = Number(blk.dataset.i), rows = veTlRows(), k = rows.findIndex((r) => r.i === i), r = rows[k];
  const bx = blk.getBoundingClientRect(), edge = Math.min(8, bx.width / 3);
  const mode = ev.clientX - bx.left <= edge ? "s" : bx.right - ev.clientX <= edge ? "e" : "move";
  veTl.drag = { mode, i, row: r.row, blk, x0: ev.clientX, s0: r.s, e0: r.e, moved: false,
    lo: k > 0 ? rows[k - 1].e : 0, hi: k + 1 < rows.length ? rows[k + 1].s : veTlDur(), locked: ve.busy || !!ve.st.scheduled };
  blk.setPointerCapture(ev.pointerId);
  ev.preventDefault();
});
$("#ve-tl-inner").addEventListener("pointermove", (ev) => {
  const g = veTl.drag;
  if (!g) {   // con trỏ đổi theo chỗ đang chỉ (mép = đổi giờ, giữa = dời)
    const blk = ev.target.closest && ev.target.closest(".ve-tl-cue");
    if (blk) { const bx = blk.getBoundingClientRect(), edge = Math.min(8, bx.width / 3); blk.style.cursor = ev.clientX - bx.left <= edge || bx.right - ev.clientX <= edge ? "ew-resize" : "grab"; }
    return;
  }
  if (g.mode === "seek") { veTlSeek(veTlTime(ev)); return; }
  if (g.locked) return;
  const dt = (ev.clientX - g.x0) / veTl.pps;
  if (!g.moved && Math.abs(ev.clientX - g.x0) < 4) return;
  g.moved = true;
  const snap = (x) => Math.round(x * 20) / 20, MIN = 0.2;
  let s = g.s0, e = g.e0;
  if (g.mode === "move") { const len = g.e0 - g.s0; s = Math.min(Math.max(snap(g.s0 + dt), g.lo), g.hi - len); e = s + len; }
  else if (g.mode === "s") s = Math.min(Math.max(snap(g.s0 + dt), g.lo), e - MIN);
  else e = Math.max(Math.min(snap(g.e0 + dt), g.hi), s + MIN);
  g.row.querySelector(".ve-s").value = veClock(s); g.row.querySelector(".ve-e").value = veClock(e);
  g.blk.style.left = (s * veTl.pps).toFixed(1) + "px"; g.blk.style.width = Math.max(3, (e - s) * veTl.pps).toFixed(1) + "px";
  $("#ve-tl-hint").textContent = `#${g.i + 1}: ${veClock(s)} → ${veClock(e)} (${(e - s).toFixed(1)}s)`;
});
function veTlEnd() {
  const g = veTl.drag;
  veTl.drag = null;
  if (!g || g.mode === "seek") return;
  if (g.moved) { g.row.querySelector(".ve-s").classList.remove("bad"); g.row.querySelector(".ve-e").classList.remove("bad"); veCpsAll(); veDubAll(); veTlSelect(g.i, false); }
  else veTlSelect(g.i, true);   // bấm (không kéo) = chọn câu + tua tới đó
  if (g.moved && g.locked) toast("Đang chạy tác vụ, chưa sửa giờ được.");
}
$("#ve-tl-inner").addEventListener("pointerup", veTlEnd);
$("#ve-tl-inner").addEventListener("pointercancel", veTlEnd);
$("#ve-tl-inner").addEventListener("dblclick", (ev) => {   // bấm đúp chỗ trống ở hàng phụ đề: thêm câu 2 giây ở đó
  const lane = $("#ve-tl-sub").getBoundingClientRect();   // lần bấm đầu giữ con trỏ để tua, nên đích sự kiện là cả khung: xét theo toạ độ
  if (ev.clientY < lane.top || ev.clientY > lane.bottom || ve.busy || ve.st.scheduled) return;
  if ([...document.querySelectorAll("#ve-tl-sub .ve-tl-cue")].some((b) => { const r = b.getBoundingClientRect(); return ev.clientX >= r.left && ev.clientX <= r.right; })) return;
  const t = Math.round(veTlTime(ev) * 10) / 10, cues = veReadCues();
  const next = cues.filter((c) => c.start > t).reduce((m, c) => Math.min(m, c.start), veTlDur());
  if (next - t < 0.3) { toast("Chỗ này sát câu sau quá, không thêm được."); return; }
  cues.push({ start: t, end: Math.min(t + 2, next), text: "" });
  cues.sort((a, b) => a.start - b.start);
  ve.cues = cues;
  veRenderCues();
  const i = cues.findIndex((c) => c.start === t && !c.text);
  veTlSelect(i, true);
  const row = document.querySelector(`#ve-cues .ve-cue[data-i="${i}"]`);
  if (row) row.querySelector(".ve-t").focus({ preventScroll: true });
});
$("#ve-tl-scroll").addEventListener("wheel", (ev) => {   // Ctrl/⌘ + cuộn = phóng to quanh con trỏ
  if (!(ev.ctrlKey || ev.metaKey)) return;
  ev.preventDefault();
  veTlZoom(veTl.pps * (ev.deltaY < 0 ? 1.25 : 0.8), veTlTime(ev));
}, { passive: false });
$("#ve-tl-in").addEventListener("click", () => veTlZoom(veTl.pps * 1.5));
$("#ve-tl-out").addEventListener("click", () => veTlZoom(veTl.pps / 1.5));
$("#ve-tl-fit").addEventListener("click", () => { veTl.fit = true; veTlRender(); $("#ve-tl-scroll").scrollLeft = 0; });
$("#ve-tl-z").addEventListener("input", () => { const f = veTlFitPps(); veTlZoom(f * Math.pow(Math.max(VE_TL_MAX / f, 1), Number($("#ve-tl-z").value) / 100)); });
$("#ve-cues").addEventListener("focusin", (e) => { const row = e.target.closest(".ve-cue"); if (row && Number(row.dataset.i) !== veTl.sel) veTlSelect(Number(row.dataset.i), false); });
window.addEventListener("resize", () => { if ($("#ve-dlg").open) veTlSoon(); });
// ---------- lồng tiếng từng câu (VieNeu) ----------
const VE_DUB_LABEL = { none: "Chưa có giọng", stale: "Chữ đã đổi, cần đọc lại", ok: "Khớp tốt", auto: "Tự tăng tốc", over: "Lấn sang câu sau" };
function veDubRowOf(row) {   // giọng của câu đang hiện: khớp theo giờ bắt đầu và đúng chữ đã lưu
  const dub = ve.st && ve.st.dub;
  if (!dub || !dub.rows) return null;
  const s = Math.round(veTimeOf(row, ".ve-s") * 100) / 100;
  return dub.rows.find((r) => r.start === s) || null;
}
function veDubOn() { const d = ve.st && ve.st.dub; return !!(d && d.ok && (d.has_any || ve.dubOn)); }
function veDubAll() {
  const d = ve.st && ve.st.dub, box = $("#ve-dubbox");
  if (!d) { box.hidden = true; return; }
  box.hidden = false;
  const sel = $("#ve-dub-voice");
  if (sel.dataset.n !== String(d.voices.length)) {
    sel.innerHTML = d.voices.map((v) => `<option value="${esc(v.name)}" title="${esc(v.description)}">${esc(v.name)}${v.description ? " · " + esc(v.description) : ""}</option>`).join("");
    sel.dataset.n = String(d.voices.length);
  }
  sel.value = d.voice || d.default;
  const busy = ve.busy || !!(ve.st && ve.st.scheduled), n = ve.cues.length;
  sel.disabled = busy || !d.ok; $("#ve-dub-gen").disabled = busy || !d.ok || !n; $("#ve-dub-build").disabled = busy || !d.ok || !d.has_any;
  const rows = [...document.querySelectorAll("#ve-cues .ve-cue")];
  let has = 0, stale = 0, over = 0, low = 0, dirty = 0;
  rows.forEach((row) => {
    const el = row.querySelector(".ve-dub"), r = veDubRowOf(row), on = veDubOn();
    el.hidden = !on;
    if (!on) return;
    const text = row.querySelector(".ve-t").value.split("\n").map((x) => x.trim()).filter(Boolean).join("\n");
    const changed = !r || r.text !== text;   // sửa chữ / giờ mà chưa lưu: giọng cũ không còn đúng câu này
    const st = changed ? (r && r.has ? "stale" : "none") : r.status;
    if (changed) dirty++;
    if (!changed && r.has) has++;
    if (st === "stale") stale++;
    if (st === "over") over++;
    const lowCl = !changed && r.has && r.clarity != null && r.clarity < 0.8;
    if (lowCl) low++;
    const tag = st === "auto" ? `Tự tăng tốc x${r.tempo.toFixed(2)}` : st === "over" ? `Lấn sang câu sau ${r.over.toFixed(1)}s` : VE_DUB_LABEL[st];
    const lvl = st === "over" && r.over > 0.3 ? "bad" : st === "ok" ? "ok" : st === "none" ? "" : "warn";   // đỏ chỉ khi lấn rõ rệt
    const can = !changed && r.has;
    el.innerHTML = `<span class="ve-dub-tag ${lvl}" title="Giọng máy của câu này">${ic("volume")}${tag}</span>`
      + (can && r.clarity != null ? `<span class="ve-dub-cl${lowCl ? " low" : ""}" title="Máy nghe lại giọng đọc và so với chữ: 100% là đọc đúng hết; dưới 80% nên đọc lại">nghe rõ ${Math.round(r.clarity * 100)}%</span>` : "")
      + (can ? `<button class="link ve-dub-play" type="button" title="Nghe giọng câu này kèm hình (tắt tiếng video)">${ic("play")}Nghe</button>` : "")
      + `<button class="link ve-dub-redo" type="button" title="${changed ? "Lưu phụ đề rồi đọc câu này" : "Đọc lại câu này (lấy bản rõ nhất)"}">${ic("refresh")}${r && r.has ? "Đọc lại" : "Đọc"}</button>`
      + (can ? `<span class="ve-dub-sp" title="Tốc độ đọc của riêng câu này (không phải tốc độ video)">Tốc độ đọc <button class="ghost ve-dub-minus" type="button" aria-label="Chậm hơn">−</button><b>${r.speed.toFixed(2)}</b><button class="ghost ve-dub-plus" type="button" aria-label="Nhanh hơn">+</button></span>` : "")
      + `<button class="link ve-dub-saytog" type="button" title="Viết cách đọc khác chữ hiện trên màn hình, ví dụ cardigan → các-đi-gần">Đọc là${r && r.say ? ": " + esc(r.say) : "…"}</button>`
      + `<input class="ve-dub-say" type="text" maxlength="200" value="${esc((r && r.say) || "")}" placeholder="Cách đọc (để trống = đọc đúng chữ phụ đề)" hidden>`;
  });
  const parts = [];
  if (!d.ok) parts.push(d.problem);
  else if (!n) parts.push("Chưa có phụ đề để lồng tiếng.");
  else {
    parts.push(`${has}/${n} câu có giọng` + (stale ? ` · ${stale} câu cần đọc lại` : "") + (over ? ` · ${over} câu lấn sang câu sau` : "") + (low ? ` · ${low} câu đọc chưa rõ` : "") + ".");
    if (dirty && d.has_any) parts.push("Có thay đổi chưa lưu: bấm Lưu phụ đề để cập nhật trạng thái.");
    parts.push(d.built && has < n ? `Đã ghép vào giọng đọc nhưng còn ${n - has} câu chưa có giọng: đọc xong rồi bấm Ghép giọng lại.`
      : d.built ? "Đã ghép vào giọng đọc. Hạ âm lượng gốc ở tab Âm thanh rồi Xuất video." : d.has_any ? "Chưa ghép bản mới nhất, bấm Ghép giọng." : "Mỗi câu mất khoảng 2 đến 6 giây. Câu nào chưa ưng thì sửa chữ hoặc ô Đọc là, rồi bấm Đọc lại ở câu đó.");
  }
  $("#ve-dub-sum").textContent = parts.join(" ");
  veTlSoon();
}
const veDubAudio = new Audio();
function veDubDone() { if (!ve.dubPlaying) return; ve.dubPlaying = false; const v = $("#ve-video"); v.pause(); v.muted = !!ve.dubMuted; }
veDubAudio.addEventListener("ended", veDubDone);
veDubAudio.addEventListener("error", () => { if (ve.dubPlaying) toast("Không phát được giọng câu này. Bấm Đọc lại."); veDubAudio.pause(); veDubDone(); });
function veDubStop() { if (!veDubAudio.paused) veDubAudio.pause(); veDubDone(); }
$("#ve-video").addEventListener("pause", () => { if (ve.dubPlaying && !veDubAudio.paused) { veDubAudio.pause(); veDubDone(); } });   // dừng video = dừng nghe thử
async function veDubSet(body) {
  try {
    const p = await api("/api/edit/dub/item", "POST", { rel: ve.rel, ...body });
    Object.assign(ve.st.dub, p);
    veDubAll();
  } catch (e) { toastBad(e.message, 6000); }
}
async function veDubGen(starts, label) {
  try {
    if (document.querySelector("#ve-cues .ve-cue")) await veSaveCues();
    ve.dubOn = true;
    await veRunJob("/api/edit/dub/gen", { rel: ve.rel, starts, voice: $("#ve-dub-voice").value }, label);
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
  try { await veLoad(ve.view); } catch (e) { /* bỏ qua */ }
}
// ---------- đọc quá nhanh: ký tự/giây ----------
function veChars(t) { return String(t || "").replace(/\s+/g, " ").trim().length; }   // giống editor.char_count
function veCpsMax() { const n = Number($("#ve-cps-max").value); return n >= 8 && n <= 30 ? n : 17; }
function veSpeed() { return (Number($("#ve-speed").value) || 100) / 100; }
function veCpsOf(start, end, text) { const d = (end - start) / veSpeed(); return d > 0 ? veChars(text) / Math.max(d, 0.05) : Infinity; }
function veShortFor(row) {   // đề xuất viết gọn còn khớp câu đang hiện (cùng giờ bắt đầu, cùng chữ)
  const s = Math.round(veTimeOf(row, ".ve-s") * 100) / 100, t = row.querySelector(".ve-t").value.split("\n").map((x) => x.trim()).filter(Boolean).join("\n");
  return ((ve.st && ve.st.shorten) || []).find((p) => p.start === s && p.before === t);
}
function veCpsRow(row) {
  const s = veTimeOf(row, ".ve-s"), e = veTimeOf(row, ".ve-e"), t = row.querySelector(".ve-t").value;
  const v = veCpsOf(s, e, t), bad = v > veCpsMax() && veChars(t) > 0;
  row.classList.toggle("fast", bad);
  const el = row.querySelector(".ve-cps");
  el.textContent = `${Math.max(e - s, 0).toFixed(1)}s · ${veChars(t)} ký tự · ${isFinite(v) ? v.toFixed(1) : "∞"} ký tự/giây${bad ? " (quá nhanh)" : ""}`;
  const p = veShortFor(row), box = row.querySelector(".ve-short");
  box.hidden = !p;
  if (p) {
    const pv = veCpsOf(s, e, p.text);
    box.innerHTML = `<span>Gọn hơn: <b>${esc(p.text)}</b> <small>(${veChars(p.text)} ký tự · ${pv.toFixed(1)}/giây${pv > veCpsMax() ? ", vẫn nhanh: nên kéo dài câu" : ""})</small></span>
      <button class="link ve-short-use" type="button">Dùng</button><button class="link ve-short-no" type="button">Bỏ</button>`;
  }
  return bad;
}
function veCpsAll() {
  const rows = [...document.querySelectorAll("#ve-cues .ve-cue")], bad = rows.filter((r) => veCpsRow(r));
  const pending = ((ve.st && ve.st.shorten) || []).length;
  $("#ve-fast").hidden = !bad.length && !pending;
  $("#ve-fast-n").textContent = `(${bad.length})`;
  $("#ve-fast-list").innerHTML = bad.map((r) => `<button class="chip ve-fast-go" type="button" data-i="${r.dataset.i}">#${Number(r.dataset.i) + 1}</button>`).join("");
  const tr = ve.st && ve.st.translate;
  $("#ve-shorten").disabled = !bad.length || ve.busy || !!(ve.st && ve.st.scheduled) || !(tr && tr.ok);
  $("#ve-fast-hint").textContent = !bad.length ? (pending ? "Không còn câu đỏ. Vẫn còn đề xuất viết gọn chưa duyệt bên dưới." : "")
    : tr && tr.ok ? "Bấm số để nhảy tới câu. Sửa tay cho gọn, kéo dài thời gian câu, hoặc bấm Viết gọn câu đỏ (AI đề xuất, bạn bấm Dùng/Bỏ từng câu)."
    : "Bấm số để nhảy tới câu rồi sửa tay cho gọn hoặc kéo dài thời gian câu. (Viết gọn bằng AI cần Claude Code trên máy.)";
}
function veShortRemove(p) { ve.st.shorten = (ve.st.shorten || []).filter((x) => x !== p); }
function veTrUi() {
  const st = ve.st, any = ve.cues.length > 0, hasSrc = ve.cues.some((c) => c.src);
  $("#ve-tr-auto").disabled = !any || ve.busy || !!st.scheduled; $("#ve-tr-copyall").disabled = !any; $("#ve-tr-copy").hidden = !hasSrc; $("#ve-tr-paste").disabled = !any || !!st.scheduled;
  $("#ve-tr-undo").hidden = !hasSrc;
  const tr = st.translate;
  $("#ve-tr-hint").textContent = !any ? "" : hasSrc
    ? `Đã dịch${st.translator ? " bằng " + st.translator : " (tay hoặc AI)"}. Dưới mỗi câu có câu gốc để đối chiếu. Hãy đọc lại: AI có thể dịch sai tên riêng hay thuật ngữ.`
    : tr.ok ? `Dịch tự động dùng ${tr.label}. Muốn dịch ở nơi khác thì bấm Chép tất cả, dịch xong bấm Dán bản dịch.`
    : `Dịch tự động chưa dùng được: ${tr.problem} Vẫn dịch tay được: bấm Chép tất cả, dịch ở nơi khác rồi bấm Dán bản dịch.`;
}
// "1. câu" / "1) câu" / "[1] câu" / "1: câu" / "1 - câu"
const VE_NUM = /^\s*[\[(]?(\d{1,4})(?:[\]).:\-]\s+|\]\s*)(.*)$/;   // cần khoảng trắng sau dấu, để "2.5 triệu" không bị coi là câu số 2
function veParseTranslation(text, n) {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (!lines.length) throw new Error("Chưa dán gì cả.");
  const first = VE_NUM.exec(lines[0]);
  let items;
  if (first && Number(first[1]) === 1) {   // có đánh số: câu nhiều dòng được nối vào câu trước
    items = [];
    for (const l of lines) {
      const m = VE_NUM.exec(l);
      if (m && Number(m[1]) === items.length + 1) items.push(m[2].trim());
      else items[items.length - 1] += "\n" + l;
    }
  } else {
    items = lines;
  }
  if (items.length !== n) throw new Error(`Bản dịch có ${items.length} câu nhưng phụ đề có ${n} dòng. Mỗi dòng phụ đề cần đúng một câu dịch (câu nào trống thì ghi lại câu gốc).`);
  if (items.some((x) => !x)) throw new Error("Có câu dịch bị trống.");
  return items;
}
async function veCopy(text, okMsg) {
  try { await navigator.clipboard.writeText(text); }
  catch (e) {
    const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } finally { ta.remove(); }
  }
  toast(okMsg);
}
const VE_VI = /[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]/i;
function veReadCues() {
  const notVi = ve.st && ve.st.language && ve.st.language !== "vi";   // phiên âm từ ngôn ngữ khác: gõ tiếng Việt đè lên = bạn đang dịch
  return [...document.querySelectorAll("#ve-cues .ve-cue")].map((r) => {
    const i = Number(r.dataset.i), prev = ve.cues[i] || {}, text = r.querySelector(".ve-t").value;
    const c = { start: veTimeOf(r, ".ve-s"), end: veTimeOf(r, ".ve-e"), text };
    if (prev.src) c.src = prev.src;
    else if (notVi && prev.text && VE_VI.test(text) && !VE_VI.test(prev.text)) c.src = prev.text;   // dịch tay: giữ câu gốc để đối chiếu (sửa lỗi chính tả tiếng Anh thì KHÔNG tính là dịch)
    return c;
  });
}
function veRender() {
  const st = ve.st, t = st.tools;
  const problems = [];
  if (!t.ffmpeg.ok || !t.ffmpeg.libass) problems.push(t.ffmpeg.problem);
  if (!t.whisper.ok) problems.push(t.whisper.problem + " Vẫn tự gõ phụ đề và xuất video được.");
  $("#ve-problem").hidden = !problems.length;
  $("#ve-problem").textContent = problems.join(" ");
  $("#ve-locked").hidden = !st.scheduled;
  const s = st.source;
  veInfoText();
  $("#ve-lang").innerHTML = Object.entries(st.langs).map(([k, n]) => `<option value="${k}"${k === (st.language || "vi") ? " selected" : ""}>${esc(n)}</option>`).join("");
  $("#ve-src-wrap").hidden = !st.voice.name;
  veRenderCues();
  veTrUi();
  const v = st.voice;
  $("#ve-voicedel").hidden = !v.name;
  $("#ve-voiceinfo").textContent = v.name ? `Đang dùng: ${v.name} (${v.duration} giây, ${v.size_mb} MB).` + (s.duration && v.duration > s.duration + 0.5 ? " Giọng dài hơn video nên sẽ bị cắt cho vừa." : "") : "Chưa có giọng đọc.";
  $("#ve-ov-wrap").hidden = !v.name;
  const set = st.settings;
  $("#ve-aspect").value = set.aspect || "9:16"; veInfoText();
  $("#ve-framing").value = set.framing; $("#ve-position").value = set.position; $("#ve-size").value = set.size; $("#ve-color").value = set.color;
  $("#ve-subs").checked = set.subs; $("#ve-box").checked = set.box; $("#ve-loud").checked = set.loudnorm;
  $("#ve-trim").checked = set.trim_bars; $("#ve-aclean").value = set.audio_clean; $("#ve-quality").value = set.quality;
  $("#ve-fade").checked = !!set.fade; $("#ve-xfade").value = set.transition || "none"; $("#ve-zoom").value = set.zoom || "off";
  $("#ve-grade").value = set.grade || "off"; $("#ve-mirror").checked = !!set.mirror; $("#ve-speed").value = String(set.speed || 100);
  $("#ve-hookanim").value = set.hook_anim || "pop"; $("#ve-subanim").value = set.sub_anim || "none"; $("#ve-words").value = set.word_style || "yellow";
  $("#ve-hookcolor").value = set.hook_color || "white"; $("#ve-sfx").value = set.sfx || "normal"; $("#ve-sfx-scenes").checked = set.sfx_scenes !== false;
  veWordUi();
  veAcRender();
  veHookRender();
  $("#ve-ov").value = set.orig_volume; $("#ve-ov-n").textContent = set.orig_volume + "%";
  veOsRender();
  veCutRender();
  vePunchRender();
  $("#ve-view-ed").disabled = !st.draft.exists;
  $("#ve-render").className = st.draft.exists ? "ghost" : "primary";   // đã có bản nháp thì nút chính là Duyệt
  $("#ve-discard").hidden = !st.draft.exists;
  $("#ve-approve").hidden = !st.draft.exists;
  veBusy(false);
  const ed = st.draft;
  const ck = $("#ve-check"), c = ed.check;
  ck.hidden = !(ed.exists && c);
  if (!ck.hidden) {
    ck.className = "msg " + (c.errors.length ? "bad" : "ok");
    ck.textContent = c.errors.length
      ? `Bản nháp chưa đạt chuẩn đăng ${c.standard || st.standard} nên chưa duyệt được: ${c.errors.join(" ")}`
      : `Bản nháp đạt chuẩn đăng ${c.standard || st.standard} (${c.w}x${c.h}, ${fmtSec(c.duration)} giây).` + (c.warnings.length ? " Lưu ý: " + c.warnings.join(" ") : "")
        + (c.kind === "landscape" ? " Video ngang: khi hẹn giờ sẽ đăng dạng video thường của Page (không phải Reel)." : "");
  }
  $("#ve-msg").textContent = ed.exists
    ? `Có bản nháp (${ed.size_mb} MB), chưa duyệt: hẹn giờ vẫn dùng video hiện tại.` + (ed.stale ? " Phụ đề hoặc chữ lớn đã đổi sau lần xuất, nên xuất lại." : " Xem thử rồi bấm Duyệt để thay video gốc.")
    : st.approved ? "Video này đã được chỉnh sửa và duyệt. Xuất lần nữa sẽ chồng thêm lên bản hiện tại (phụ đề cũ đã in cố định)." : "Chưa có bản nháp: hẹn giờ đăng đang dùng video gốc.";
}
// ---- Cắt ngắn: các đoạn giữ lại (giây, theo video gốc) ----
const veCut = { stopAt: null };
function veCutRows() {
  return $$("#ve-cut-list .ve-cutrow").map((r) => ({ start: veClockVal($(".c-a", r)), end: veClockVal($(".c-b", r)), note: r.dataset.note || "" }));
}
function veCutRowHtml(sg, i) {
  return `<div class="ve-cutrow" data-note="${esc(sg.note || "")}">
    <span class="ve-cut-n">${i + 1}</span>
    <label>Từ ${veClockInput("c-a", sg.start, "Giữ từ (phút:giây)")}</label>
    <label>→ ${veClockInput("c-b", sg.end, "Giữ đến (phút:giây)")}</label>
    <span class="hint c-len"></span>
    <button class="icon-btn c-play" type="button" title="Phát đoạn này trên video gốc">${ic("play")}</button>
    <button class="icon-btn c-del" type="button" title="Bỏ đoạn này">${ic("x")}</button>
    ${sg.note ? `<span class="hint c-note">${esc(sg.note)}</span>` : ""}
  </div>`;
}
// Giới hạn độ dài theo khổ xuất đang chọn: dọc 9:16 = 90 giây (Reels), ngang 16:9 = không giới hạn (0)
function veMaxSec() { return $("#ve-aspect").value === "16:9" ? 0 : 90; }
function veInfoText() {
  const s = ve.st && ve.st.source;
  if (!s || !s.width) { $("#ve-vinfo").textContent = ""; return; }
  const asp = $("#ve-aspect").value || "9:16", size = (ve.st.aspects || {})[asp] || (asp === "16:9" ? "1920x1080" : "1080x1920");
  $("#ve-vinfo").textContent = `Gốc: ${s.width}x${s.height}, ${Math.round(s.duration)} giây${s.has_audio ? "" : ", không có âm thanh"}. Xuất ra ${size} (${asp}`
    + (asp === "16:9" ? ", đăng dạng video thường trên Facebook, YouTube)." : ", Reels/Shorts).");
}
function veCutTotal() {
  const max = veMaxSec();
  let tot = 0;
  $$("#ve-cut-list .ve-cutrow").forEach((r) => {
    const a = veClockVal($(".c-a", r)), b = veClockVal($(".c-b", r));
    const d = b > a ? b - a : 0;
    tot += d;
    $(".c-len", r).textContent = d ? `${fmtSec(d)} giây` : "đoạn không hợp lệ";
  });
  const n = $$("#ve-cut-list .ve-cutrow").length;
  const el = $("#ve-cut-total");
  el.textContent = n ? `giữ ${n} đoạn · ${fmtSec(tot)} giây${max && tot > max ? ` (vượt ${max} giây)` : ""}` : "";
  el.classList.toggle("bad", !!max && tot > max);
  veTlSoon();
}
function veCutRender() {
  const st = ve.st, cu = st.cuts || { segments: [] };
  veCutHint();
  $("#ve-cut-sum").textContent = cu.segments.length
    ? (cu.source === "claude" ? "Đề xuất của Claude" : "Đoạn bạn đã lưu") + (cu.summary ? `: ${cu.summary}` : ".")
    : "Chưa có đoạn cắt nào.";
  $("#ve-cut-list").innerHTML = cu.segments.map(veCutRowHtml).join("");
  $("#ve-cut-use").disabled = !cu.segments.length;
  $("#ve-cut-use").checked = !!(cu.segments.length && st.settings.cut);
  veCutTotal();
}
function veCutHint() {
  const st = ve.st, dur = st.source.duration || 0, max = veMaxSec();
  $("#ve-cut-hint").textContent = (!max ? `Video dài ${Math.round(dur)} giây. Khổ ngang 16:9 không giới hạn 90 giây; cắt chỉ để bỏ đoạn thừa (Claude đề xuất bản dưới 90 giây, hợp làm Reels). `
    : dur > max + 0.5
    ? `Video dài ${Math.round(dur)} giây, vượt ${max} giây: bản xuất phải từ ${max} giây trở xuống mới duyệt được. `
    : `Video dài ${Math.round(dur)} giây, không bắt buộc cắt; vẫn có thể bỏ đoạn thừa. `) +
    (st.claude ? "Claude đọc phụ đề có mốc thời gian (cần phiên âm trước) rồi chọn các đoạn giữ lại; bạn xem, sửa, tích ô bên dưới rồi Xuất video."
      : "Chưa tìm thấy Claude Code (lệnh `claude`) nên chỉ tự nhập được các đoạn giữ lại.");
}
async function veSaveCuts() {
  const had = !$("#ve-cut-use").disabled;   // trước đó đã có đoạn cắt: giữ đúng lựa chọn tick / bỏ tick của bạn
  const use = $("#ve-cut-use").checked;
  const r = await api("/api/edit/cuts", "POST", { rel: ve.rel, segments: veCutRows() });
  ve.st.cuts = r;
  veCutRender();
  $("#ve-cut-use").checked = r.segments.length > 0 && (had ? use : ve.st.settings.cut);
  return r;
}
$("#ve-cut-list").addEventListener("input", veCutTotal);
$("#ve-cut-list").addEventListener("click", (e) => {
  const row = e.target.closest(".ve-cutrow");
  if (!row) return;
  if (e.target.classList.contains("c-del")) { row.remove(); $$("#ve-cut-list .ve-cut-n").forEach((n, i) => { n.textContent = i + 1; }); veCutTotal(); return; }
  if (e.target.classList.contains("c-play")) {
    const a = veClockVal($(".c-a", row)), b = veClockVal($(".c-b", row));
    if (!(b > a)) return;
    if (ve.view !== "orig") veSetView("orig");   // đoạn tính theo giờ của video gốc
    const vid = $("#ve-video");
    veCut.stopAt = b;
    const go = () => { try { vid.currentTime = a; vid.play(); } catch (err) { /* bỏ qua */ } };
    if (vid.readyState >= 1) go(); else vid.addEventListener("loadedmetadata", go, { once: true });
  }
});
$("#ve-video").addEventListener("timeupdate", () => {
  const vid = $("#ve-video");
  if (veCut.stopAt != null && vid.currentTime >= veCut.stopAt) { vid.pause(); veCut.stopAt = null; }
});
$("#ve-video").addEventListener("seeking", () => { if (veCut.stopAt != null && $("#ve-video").paused) veCut.stopAt = null; });
$("#ve-cut-add").addEventListener("click", () => {
  const rows = veCutRows(), dur = ve.st.source.duration || 0;
  const a = rows.length ? Math.min(rows[rows.length - 1].end, dur) : Math.min($("#ve-video").currentTime || 0, dur);
  const b = Math.min(dur || a + 10, a + 10);
  $("#ve-cut-list").insertAdjacentHTML("beforeend", veCutRowHtml({ start: a, end: b > a ? b : a }, rows.length));
  veCutTotal();
});
$("#ve-cut-save").addEventListener("click", async () => {
  try {
    const r = await veSaveCuts();
    toast(r.segments.length ? `Đã lưu ${r.segments.length} đoạn, tổng ${fmtSec(r.total)} giây. Tích ô Cắt theo các đoạn này khi xuất, rồi Xuất video.` : "Đã bỏ cắt.", 6000);
  } catch (e) { toastBad(e.message, 8000); }
});
$("#ve-cut-clear").addEventListener("click", async () => {
  if (!(await ask("Bỏ hết các đoạn cắt?\n\nLần xuất sau giữ nguyên độ dài video.", { ok: "Bỏ cắt" }))) return;
  try { $("#ve-cut-list").innerHTML = ""; await veSaveCuts(); } catch (e) { toastBad(e.message, 8000); }
});
$("#ve-cut-gen").addEventListener("click", async () => {
  if ($$("#ve-cut-list .ve-cutrow").length && !(await ask("Thay các đoạn đang có?\n\nClaude chọn lại từ đầu, các đoạn hiện tại sẽ mất.", { ok: "Gợi ý lại" }))) return;
  try {
    await veRunJob("/api/edit/cuts/suggest", { rel: ve.rel, notes: $("#ve-cut-notes").value }, "Claude đang chọn các đoạn giữ lại...");
    await veLoad(ve.view);
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});

// ---- Chữ lớn ở đoạn quan trọng (giây theo video gốc) ----
const PN_ANIMS = { pop: "Phóng to", slide: "Lướt vào", slam: "Đập xuống", stamp: "Đóng dấu", shake: "Lắc" };
const PN_COLORS = { white: "Trắng", yellow: "Vàng", box: "Ô đỏ" };
const PN_SOUNDS = { auto: "Theo kiểu", none: "Không tiếng", pop: "Pốp", swish: "Xoẹt", hit: "Trống", sparkle: "Lấp lánh", boing: "Lò xo", ding: "Ting", click: "Tách", whoosh: "Vút" };
const veOpts = (map, v) => Object.entries(map).map(([k, n]) => `<option value="${k}"${k === v ? " selected" : ""}>${esc(n)}</option>`).join("");
function vePunchRows() {
  return $$("#ve-punch-list .ve-pnrow").map((r) => ({ t: veClockVal($(".p-t", r)), dur: Number(r.dataset.dur) || 1.4, text: $(".p-text", r).value,
    anim: $(".p-anim", r).value, color: $(".p-color", r).value, sound: $(".p-sound", r).value }));
}
function vePunchRowHtml(p, i) {
  return `<div class="ve-cutrow ve-pnrow" data-dur="${p.dur || 1.4}">
    <span class="ve-cut-n">${i + 1}</span>
    <label>Lúc ${veClockInput("p-t", p.t, "Lúc chữ hiện (phút:giây)")}</label>
    <input type="text" class="p-text" maxlength="24" value="${esc(p.text)}" placeholder="CHỮ LỚN">
    <select class="p-anim" title="Kiểu bật">${veOpts(PN_ANIMS, p.anim || "pop")}</select>
    <select class="p-color" title="Màu">${veOpts(PN_COLORS, p.color || "white")}</select>
    <select class="p-sound" title="Tiếng hiệu ứng">${veOpts(PN_SOUNDS, p.sound || "auto")}</select>
    <button class="icon-btn p-play" type="button" title="Xem chữ này trên video gốc">${ic("play")}</button>
    <button class="icon-btn p-del" type="button" title="Bỏ chữ này">${ic("x")}</button>
  </div>`;
}
function vePunchCount() {
  const n = $$("#ve-punch-list .ve-pnrow").length;
  $("#ve-punch-count").textContent = n ? `(${n} chữ)` : "";
}
function vePunchRender() {
  const st = ve.st, pn = st.punch || { items: [], notes: [] };
  $("#ve-punch-sum").textContent = !st.claude && !pn.items.length ? "Chưa tìm thấy Claude Code (lệnh `claude`) nên chỉ tự thêm chữ được."
    : pn.items.length ? (pn.source === "claude" ? "Gợi ý của Claude" : "Chữ bạn đã lưu") + (pn.notes.length ? `. Lưu ý: ${pn.notes.join(" ")}` : ".")
      : "Chưa có chữ lớn nào.";
  $("#ve-punch-list").innerHTML = pn.items.map(vePunchRowHtml).join("");
  $("#ve-punch-use").disabled = !pn.items.length;
  $("#ve-punch-use").checked = !!(pn.items.length && st.settings.punch);
  vePunchCount();
  vePunchPv();
}
async function veSavePunch() {
  const had = !$("#ve-punch-use").disabled, use = $("#ve-punch-use").checked;
  const r = await api("/api/edit/punch", "POST", { rel: ve.rel, items: vePunchRows() });
  ve.st.punch = r;
  vePunchRender();
  $("#ve-punch-use").checked = r.items.length > 0 && (had ? use : true);   // lần đầu có chữ: bật in luôn
  return r;
}
function vePunchPv() {   // xem trước chữ lớn trên video gốc đúng giờ, đúng kiểu bật
  const vid = $("#ve-video"), pv = $("#ve-punch-pv");
  const now = vid.currentTime;
  const p = ve.view === "orig" && $("#ve-punch-use").checked ? vePunchRows().find((x) => x.text.trim() && now >= x.t && now < x.t + x.dur) : null;
  const key = p ? p.t + "|" + p.text + "|" + p.anim + "|" + p.color : "";
  if (key !== ve.punchKey) {
    ve.punchKey = key;
    if (p) {
      let txt = p.text.trim();   // như khi xuất (editor.punch_line): chữ dài tách 2 dòng ở khoảng trắng gần giữa nhất
      if (!txt.includes("\n") && txt.length > 12 && txt.includes(" ")) {
        const sp = [...txt].map((ch, i) => (ch === " " ? i : -1)).filter((i) => i >= 0);
        const mid = sp.reduce((m, i) => (Math.abs(i - txt.length / 2) < Math.abs(m - txt.length / 2) ? i : m), sp[0]);
        txt = txt.slice(0, mid) + "\n" + txt.slice(mid + 1);
      }
      pv.textContent = txt;
      pv.className = "pc-" + p.color;
      veAnimRestart(pv, "ve-a-p" + p.anim);
    }
  }
  pv.hidden = !p;
}
$("#ve-video").addEventListener("timeupdate", vePunchPv);
$("#ve-punch-use").addEventListener("change", () => { ve.punchKey = null; vePunchPv(); });
$("#ve-punch-list").addEventListener("input", () => { ve.punchKey = null; vePunchCount(); });
$("#ve-punch-list").addEventListener("change", () => { ve.punchKey = null; vePunchPv(); });
$("#ve-punch-list").addEventListener("click", (e) => {
  const row = e.target.closest(".ve-pnrow");
  if (!row) return;
  if (e.target.classList.contains("p-del")) { row.remove(); $$("#ve-punch-list .ve-cut-n").forEach((n, i) => { n.textContent = i + 1; }); vePunchCount(); return; }
  if (e.target.classList.contains("p-play")) {
    if (ve.view !== "orig") veSetView("orig");   // giờ tính theo video gốc
    const vid = $("#ve-video"), t = veClockVal($(".p-t", row));
    if (!$("#ve-punch-use").checked && !$("#ve-punch-use").disabled) $("#ve-punch-use").checked = true;
    veCut.stopAt = t + (Number(row.dataset.dur) || 1.4) + 0.3;
    const go = () => { try { vid.currentTime = Math.max(0, t - 0.5); vid.play(); } catch (err) { /* bỏ qua */ } };
    if (vid.readyState >= 1) go(); else vid.addEventListener("loadedmetadata", go, { once: true });
  }
});
$("#ve-punch-add").addEventListener("click", () => {
  const rows = vePunchRows(), t = Math.round(($("#ve-video").currentTime || 0) * 10) / 10;
  $("#ve-punch-list").insertAdjacentHTML("beforeend", vePunchRowHtml({ t, dur: 1.4, text: "", anim: Object.keys(PN_ANIMS)[rows.length % 5] }, rows.length));
  const inp = $$("#ve-punch-list .p-text"); inp[inp.length - 1].focus();
  vePunchCount();
});
$("#ve-punch-save").addEventListener("click", async () => {
  try {
    const n = vePunchRows().filter((x) => x.text.trim()).length;
    const r = await veSavePunch();
    toast(r.items.length ? `Đã lưu ${r.items.length} chữ lớn` + (r.items.length < n ? ` (bỏ ${n - r.items.length} chữ trùng giờ, quá sát nhau hoặc ngoài video)` : "") + ". Tích ô In chữ lớn khi xuất, rồi Xuất video." : "Đã bỏ hết chữ lớn.", 7000);
  } catch (e) { toastBad(e.message, 8000); }
});
$("#ve-punch-clear").addEventListener("click", async () => {
  if (!(await ask("Bỏ hết chữ lớn của video này?", { ok: "Bỏ hết", danger: true }))) return;
  try { $("#ve-punch-list").innerHTML = ""; await veSavePunch(); } catch (e) { toastBad(e.message, 8000); }
});
$("#ve-punch-gen").addEventListener("click", async () => {
  if ($$("#ve-punch-list .ve-pnrow").length && !(await ask("Thay các chữ lớn đang có?\n\nClaude chọn lại từ đầu, các chữ hiện tại sẽ mất.", { ok: "Gợi ý lại" }))) return;
  try {
    await veRunJob("/api/edit/punch/suggest", { rel: ve.rel, notes: $("#ve-punch-notes").value }, "Claude đang chọn chữ lớn...");
    await veLoad(ve.view);
    $("#ve-punch-use").checked = true;
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});

// ---- Che sub gốc (chữ in cứng trong video) ----
const AC_NAMES = { off: "Tắt", light: "Nhẹ", voice: "Rõ giọng nói" };
function veAcRender() {
  const a = ve.st.audioscan || {};
  const has = !!a.scanned_at;
  $("#ve-ac-apply").hidden = !(has && a.has_audio);
  if (!has) return;
  const m = a.metrics || {};
  const nums = m.noise_floor_db !== undefined ? ` (nền ${m.noise_floor_db} dB, chênh ${m.snr_db} dB${m.lufs !== undefined ? `, ${m.lufs} LUFS` : ""})` : "";
  $("#ve-ac-info").textContent = `Gợi ý: ${AC_NAMES[a.recommend]}.${nums} ` + (a.reasons || []).join(" ") + " Đây chỉ là số đo, hãy nghe lại bản nháp trước khi duyệt.";
}
$("#ve-ac-scan").addEventListener("click", async () => {
  try {
    await veRunJob("/api/edit/audio/scan", { rel: ve.rel }, "Đang phân tích âm thanh...");
    await veLoad(ve.view);
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-ac-apply").addEventListener("click", () => { const a = ve.st.audioscan || {}; if (a.recommend) $("#ve-aclean").value = a.recommend; });
function veOsRender() {
  const os = ve.st.origsubs || { found: false, detected_at: "", band: { x: 0.05, y: 0.74, w: 0.9, h: 0.1 }, ranges: [], mode: "ranges" };
  const ran = !!os.detected_at;
  $("#ve-hide").disabled = !os.found;
  $("#ve-hide").checked = !!(os.found && ve.st.settings.hide_orig);
  $("#ve-os-opts").hidden = !(os.found || ran);
  const b = os.found ? os.band : { x: 0.05, y: 0.74, w: 0.9, h: 0.1 };   // khoanh tay khi chưa dò: rộng 90%, cao 10%
  const pc = (n) => Math.round(n * 1000) / 10;
  $("#ve-os-x").value = pc(b.x); $("#ve-os-y").value = pc(b.y); $("#ve-os-w").value = pc(b.w); $("#ve-os-h").value = pc(b.h);
  $("#ve-os-mode").value = os.mode;
  const total = os.ranges.reduce((t, r) => t + (r[1] - r[0]), 0);
  $("#ve-os-info").textContent = os.found
    ? `Đã dò: ${os.ranges.length} khoảng có sub (tổng ${Math.round(total)} giây). Khung cam đứt nét trên video là vùng sẽ được làm mờ. Lệch thì chỉnh số bên dưới rồi bấm Lưu vùng che.`
    : ran ? 'Lần dò gần nhất không thấy sub in cứng. Nếu video vẫn có sub, tự khoanh vùng bên dưới (khung cam trên video) rồi bấm Lưu vùng che.'
    : 'Chưa dò. Bấm Dò sub gốc, mất vài giây, chạy ngay trên máy bạn.';
  veOsBox();
}
function veBandRect() {   // vùng sub gốc tính bằng pixel trên khung xem trước (null nếu chưa có vùng hoặc không ở chế độ Bản gốc)
  const vid = $("#ve-video");
  if (!ve.st || $("#ve-os-opts").hidden || ve.view !== "orig" || !(vid.videoWidth > 0)) return null;
  const cw = vid.clientWidth, ch = vid.clientHeight, ar = vid.videoWidth / vid.videoHeight;
  let w = cw, h = cw / ar;
  if (h > ch) { h = ch; w = ch * ar; }
  const ox = (cw - w) / 2, oy = (ch - h) / 2, n = (id) => (Number($(id).value) || 0) / 100;
  return { left: ox + n("#ve-os-x") * w, top: oy + n("#ve-os-y") * h, width: n("#ve-os-w") * w, height: n("#ve-os-h") * h };
}
function veOsBox() {
  const box = $("#ve-os-box"), r = veBandRect();
  box.hidden = !r;
  if (r) { box.style.left = r.left + "px"; box.style.top = r.top + "px"; box.style.width = r.width + "px"; box.style.height = r.height + "px"; }
  veCover();
  veCap();
}
function veCover() {   // xem trước việc che sub gốc: làm mờ vùng đó trong các khoảng có sub (đúng như khi xuất)
  const el = $("#ve-os-cover"), r = veBandRect(), os = ve.st && ve.st.origsubs;
  let show = !!r && $("#ve-hide").checked;
  if (show && $("#ve-os-mode").value === "ranges" && os && os.ranges && os.ranges.length) {
    const t = $("#ve-video").currentTime;
    show = os.ranges.some(([a, b]) => t >= a && t <= b);
  }
  el.hidden = !show;
  if (show) { el.style.left = r.left + "px"; el.style.top = r.top + "px"; el.style.width = r.width + "px"; el.style.height = r.height + "px"; }
}
function veOsBand() {
  const n = (id) => Math.max(0, Math.min(100, Number($(id).value) || 0)) / 100;
  return { x: n("#ve-os-x"), y: n("#ve-os-y"), w: n("#ve-os-w"), h: n("#ve-os-h") };
}
['#ve-os-x', '#ve-os-y', '#ve-os-w', '#ve-os-h'].forEach((s) => $(s).addEventListener("input", veOsBox));
$("#ve-video").addEventListener("loadedmetadata", veOsBox);
window.addEventListener("resize", veOsBox);
$("#ve-os-detect").addEventListener("click", async () => {
  try {
    await veRunJob("/api/edit/origsubs/detect", { rel: ve.rel }, "Đang dò sub gốc...");
    await veLoad(ve.view);
    if (ve.st.origsubs && ve.st.origsubs.found) {   // tìm thấy sub cũ: tự bật che và đặt phụ đề mới đè đúng lên chỗ đó (vẫn đổi lại được ở tab Kiểu chữ)
      $("#ve-hide").checked = true;
      $("#ve-position").value = "orig";
      veOsBox();
      toast("Đã bật che sub gốc và đặt phụ đề mới đúng chỗ sub cũ. Đổi lại ở tab Kiểu chữ nếu muốn.", 7000);
    }
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-os-save").addEventListener("click", async () => {
  try {
    await api("/api/edit/origsubs", "POST", { rel: ve.rel, band: veOsBand(), mode: $("#ve-os-mode").value });
    await veLoad(ve.view);
    toast("Đã lưu vùng che sub gốc.");
  } catch (e) { toastBad(e.message, 8000); }
});
$("#ve-hide").addEventListener("change", veCover);
$("#ve-position").addEventListener("change", veCap);
$("#ve-aspect").addEventListener("change", () => { if (ve.st) { veInfoText(); veCutHint(); veCutTotal(); } });
$("#ve-os-mode").addEventListener("change", veCover);
// Che sub gốc mà phụ đề mới vẫn ở "Dưới/Giữa/Trên" thì sub mới nằm lệch khỏi vùng đã che: tự chuyển sang "Đúng chỗ sub gốc"
function veAlignToOrig() {
  if (!$("#ve-hide").checked || $("#ve-hide").disabled || $("#ve-position").value === "orig") return false;
  $("#ve-position").value = "orig"; veCap();
  toast('Đã đặt vị trí phụ đề là "Đúng chỗ sub gốc" để sub mới nằm đè lên vùng sub cũ đã che. Muốn đặt chỗ khác thì chọn lại ở tab Kiểu chữ.', 7000);
  return true;
}
$("#ve-hide").addEventListener("change", veAlignToOrig);

async function veLoad(keepView) {
  ve.st = await api("/api/edit/status?rel=" + encodeURIComponent(ve.rel));
  ve.cues = ve.st.cues;
  veRender();
  veSetView(keepView && (keepView !== "draft" || ve.st.draft.exists) ? keepView : ve.st.draft.exists ? "draft" : "orig");
}
async function openVideoEdit(rel) {
  ve.rel = rel;
  const v = byRel(rel);
  $("#ve-name").textContent = v ? v.title : rel;
  veTab("subs");
  try {
    await veLoad();
    $("#ve-dlg").showModal();
  } catch (e) {
    toastBad(e.message);
  }
}
async function veRunJob(path, body, label) {
  veBusy(true, label);
  $("#ve-bar").hidden = false; $("#ve-bar").value = 0;
  try {
    const r = await api(path, "POST", body);
    const j = await waitJob(r.job, (s) => { if (s.progress.total) $("#ve-bar").value = Math.round(100 * s.progress.done / s.progress.total); });
    if (j.status === "error") throw new Error(j.result);
    toast(j.result, 6000);
    return j;
  } finally {
    veBusy(false);
  }
}
async function veSaveCues() {
  const r = await api("/api/edit/subs", "POST", { rel: ve.rel, cues: veReadCues(), shorten: ve.st.shorten || [] });
  ve.cues = r.cues; ve.st.cues = r.cues; ve.st.shorten = r.shorten || [];
  try { const st = await api("/api/edit/status?rel=" + encodeURIComponent(ve.rel)); ve.st.dub = st.dub; } catch (e) { /* bỏ qua */ }
  veRenderCues();
  return r.cues;
}
$("#ve-close").addEventListener("click", () => $("#ve-dlg").close());
$("#ve-dlg").addEventListener("close", () => { veDubStop(); $("#ve-video").pause(); loadLibrary(); });
$("#ve-dlg").addEventListener("click", (e) => { if (e.target === $("#ve-dlg") && !ve.busy) $("#ve-dlg").close(); });
document.querySelectorAll("input[name=ve-view]").forEach((r) => r.addEventListener("change", (e) => veSetView(e.target.value)));
$("#ve-video").addEventListener("timeupdate", () => { veCap(); veCover(); veTlHead(); });
$("#ve-video").addEventListener("play", function tlLoop() {   // đầu phát chạy mượt (timeupdate chỉ ~4 lần/giây)
  const step = () => { veTlHead(); if (!$("#ve-video").paused) requestAnimationFrame(step); };
  requestAnimationFrame(step);
});
$("#ve-subs").addEventListener("change", veCap);
["#ve-words", "#ve-subanim", "#ve-color"].forEach((s) => $(s).addEventListener("change", () => { ve.capKey = null; ve.wordKey = null; veWordUi(); veCap(); }));
$("#ve-hookcolor").addEventListener("change", veHookPv);
$("#ve-hookanim").addEventListener("change", () => { $("#ve-hook-pv").hidden = true; veHookPv(); });
$("#ve-ov").addEventListener("input", () => { $("#ve-ov-n").textContent = $("#ve-ov").value + "%"; });
$("#ve-cues").addEventListener("click", (e) => {
  const row = e.target.closest(".ve-cue");
  if (!row) return;
  const i = Number(row.dataset.i);
  if (e.target.classList.contains("ve-del")) { ve.cues = veReadCues(); ve.cues.splice(i, 1); veRenderCues(); }
  if (e.target.classList.contains("ve-play")) {
    veDubStop();
    veSetView("orig");
    const vid = $("#ve-video"), start = veTimeOf(row, ".ve-s");
    vid.addEventListener("loadedmetadata", () => { vid.currentTime = start; vid.play(); }, { once: true });
    if (vid.readyState >= 1) { vid.currentTime = start; vid.play(); }
  }
});
$("#ve-cues").addEventListener("input", (e) => {
  const row = e.target.closest(".ve-cue");
  if (row && e.target.matches(".ve-s, .ve-e, .ve-t")) { veCpsAll(); veTlSoon(); }
});
$("#ve-cues").addEventListener("change", (e) => {   // gõ xong ô giờ: viết lại cho đúng dạng 00:01.5, gõ sai thì báo đỏ
  if (!e.target.matches(".ve-s, .ve-e")) return;
  const v = veParseClock(e.target.value), bad = !isFinite(v);
  e.target.classList.toggle("bad", bad);
  if (bad) toast("Giờ phải có dạng phút:giây, ví dụ 00:01.5 (hoặc chỉ số giây như 1.5). Chưa sửa thì giữ giờ cũ.", 6000);
  else e.target.value = veClock(v);
  veCpsAll();
});
$("#ve-cues").addEventListener("click", (e) => {
  const row = e.target.closest(".ve-cue");
  if (!row || !e.target.matches(".ve-short-use, .ve-short-no")) return;
  if (ve.busy) { toast("Đợi tác vụ đang chạy xong đã."); return; }
  const p = veShortFor(row);
  if (!p) return;
  if (e.target.classList.contains("ve-short-use")) row.querySelector(".ve-t").value = p.text;
  veShortRemove(p);
  veCpsAll();
});
$("#ve-cps-max").addEventListener("input", veCpsAll);
$("#ve-cues").addEventListener("input", (e) => { if (e.target.matches(".ve-s, .ve-e, .ve-t")) veDubAll(); });
$("#ve-cues").addEventListener("click", async (e) => {
  const row = e.target.closest(".ve-cue");
  if (!row || !e.target.closest(".ve-dub")) return;
  if (ve.busy && !e.target.matches(".ve-dub-play, .ve-dub-saytog")) { toast("Đợi tác vụ đang chạy xong đã."); return; }
  const r = veDubRowOf(row), text = row.querySelector(".ve-t").value;
  if (e.target.matches(".ve-dub-play")) {
    if (ve.dubPlaying) { veDubStop(); return; }   // bấm lần nữa = dừng
    veSetView("orig");
    const vid = $("#ve-video");
    ve.dubMuted = vid.muted;
    veDubAudio.src = `/api/edit/dub/wav?rel=${encodeURIComponent(ve.rel)}&key=${r.key}&t=${encodeURIComponent(r.duration)}`;
    veDubAudio.playbackRate = r.tempo || 1;   // nghe đúng tốc độ sẽ ghép (giữ cao độ)
    const go = () => {
      ve.dubPlaying = true; vid.muted = true; vid.currentTime = r.at; vid.play().catch(() => {});
      veDubAudio.play().catch((err) => { veDubDone(); toast("Không phát được giọng: " + err.message); });
    };
    if (vid.readyState >= 1) go(); else vid.addEventListener("loadedmetadata", go, { once: true });
  } else if (e.target.matches(".ve-dub-redo")) {
    await veDubGen([veTimeOf(row, ".ve-s")], "Đang đọc lại câu " + (Number(row.dataset.i) + 1) + "...");
  } else if (e.target.matches(".ve-dub-minus, .ve-dub-plus")) {
    const sp = Math.round(((r.speed || 1) + (e.target.matches(".ve-dub-plus") ? 0.05 : -0.05)) * 100) / 100;
    await veDubSet({ text, speed: Math.min(1.5, Math.max(0.8, sp)) });
  } else if (e.target.matches(".ve-dub-saytog")) {
    const inp = row.querySelector(".ve-dub-say");
    inp.hidden = !inp.hidden;
    if (!inp.hidden) inp.focus();
  }
});
$("#ve-cues").addEventListener("change", (e) => {
  if (!e.target.matches(".ve-dub-say")) return;
  if (ve.busy) { toast("Đợi tác vụ đang chạy xong rồi sửa lại ô Đọc là."); return; }
  const row = e.target.closest(".ve-cue");
  veDubSet({ text: row.querySelector(".ve-t").value, say: e.target.value });
});
$("#ve-dub-voice").addEventListener("change", () => veDubSet({ voice: $("#ve-dub-voice").value }));
$("#ve-dub-gen").addEventListener("click", () => veDubGen(null, "Đang tạo giọng các câu..."));
$("#ve-dub-build").addEventListener("click", async () => {
  const d = ve.st.dub, v = ve.st.voice;
  if (v && v.name && !d.ever_built && !(await ask(`Thay giọng đọc ${v.name}?\n\nVideo đang dùng giọng đọc bạn tải lên. Ghép giọng máy sẽ thay file đó.`, { ok: "Thay bằng giọng máy" }))) return;
  try {
    if (document.querySelector("#ve-cues .ve-cue")) await veSaveCues();
    await veRunJob("/api/edit/dub/build", { rel: ve.rel }, "Đang ghép giọng...");
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
  try { await veLoad(ve.view); } catch (e) { /* bỏ qua */ }
});
$("#ve-speed").addEventListener("change", veCpsAll);
$("#ve-fast-list").addEventListener("click", (e) => {
  const b = e.target.closest(".ve-fast-go");
  if (!b) return;
  const row = document.querySelector(`#ve-cues .ve-cue[data-i="${b.dataset.i}"]`);
  if (!row) return;
  row.scrollIntoView({ block: "center", behavior: "smooth" });
  row.querySelector(".ve-t").focus({ preventScroll: true });
  const vid = $("#ve-video"), t = veTimeOf(row, ".ve-s");
  if (ve.view === "orig" && vid.readyState >= 1) { vid.pause(); vid.currentTime = t; }
});
$("#ve-shorten").addEventListener("click", async () => {
  const starts = [...document.querySelectorAll("#ve-cues .ve-cue.fast")].map((r) => veTimeOf(r, ".ve-s"));
  if (!starts.length) return;
  try {
    await veSaveCues();
    const r = await veRunJob("/api/edit/shorten", { rel: ve.rel, starts, max_cps: veCpsMax(), speed: veSpeed() }, "Đang viết gọn câu đọc quá nhanh...");
    const st = await api("/api/edit/status?rel=" + encodeURIComponent(ve.rel));
    ve.st.shorten = st.shorten || [];
    veCpsAll();
    const first = document.querySelector("#ve-cues .ve-short:not([hidden])");
    if (first) first.scrollIntoView({ block: "center", behavior: "smooth" });
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-tr-copyall").addEventListener("click", () => {
  const cues = veReadCues();
  veCopy(cues.map((c, i) => `${i + 1}. ${c.text.replace(/\n/g, " ")}`).join("\n"), `Đã chép ${cues.length} câu có đánh số. Dịch xong thì bấm Dán bản dịch.`);
});
$("#ve-tr-copy").addEventListener("click", () => {
  const cues = veReadCues();
  veCopy(cues.map((c, i) => `${i + 1}. ${(c.src || c.text).replace(/\n/g, " ")}`).join("\n"), `Đã chép ${cues.length} câu gốc. Dịch xong thì bấm Dán bản dịch.`);
});
$("#ve-tr-paste").addEventListener("click", () => { $("#ve-tr-box").hidden = false; $("#ve-tr-pmsg").textContent = ""; $("#ve-tr-text").focus(); });
$("#ve-tr-cancel").addEventListener("click", () => { $("#ve-tr-box").hidden = true; });
$("#ve-tr-apply").addEventListener("click", async () => {
  const cues = veReadCues();
  let items;
  try { items = veParseTranslation($("#ve-tr-text").value, cues.length); }
  catch (e) { $("#ve-tr-pmsg").textContent = e.message; $("#ve-tr-pmsg").className = "msg bad"; return; }
  ve.cues = cues.map((c, i) => ({ start: c.start, end: c.end, text: items[i], src: c.src || c.text }));
  veRenderCues();   // veSaveCues đọc từ các ô nhập, nên phải vẽ lại trước khi lưu
  try { await veSaveCues(); } catch (e) { toastBad(e.message); return; }
  $("#ve-tr-text").value = ""; $("#ve-tr-box").hidden = true;
  veTrUi();
  toast(`Đã áp dụng ${items.length} câu dịch. Đọc lại rồi xuất video.`);
});
$("#ve-tr-undo").addEventListener("click", async () => {
  if (!(await ask("Trả phụ đề về bản gốc?\n\nCác câu dịch hiện tại sẽ mất.", { ok: "Trả về bản gốc", danger: true }))) return;
  ve.cues = veReadCues().map((c) => ({ start: c.start, end: c.end, text: c.src || c.text }));
  veRenderCues();
  try { await veSaveCues(); veTrUi(); } catch (e) { toastBad(e.message); }
});
$("#ve-tr-auto").addEventListener("click", async () => {
  const tr = ve.st.translate;
  if (!tr.ok) { toast(tr.problem + " Hoặc dịch tay.", 8000); return; }
  if (ve.cues.some((c) => c.src) && !(await ask("Dịch lại từ đầu?\n\nCác câu đã dịch, kể cả phần bạn đã sửa, sẽ bị thay.", { ok: "Dịch lại" }))) return;
  try {
    await veSaveCues();
    await veRunJob("/api/edit/translate", { rel: ve.rel, to: $("#ve-tr-to").value }, "Đang dịch phụ đề...");
    await veLoad(ve.view);
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-cues").addEventListener("click", (e) => {
  if (!e.target.classList.contains("ve-copy")) return;
  const c = veReadCues()[Number(e.target.closest(".ve-cue").dataset.i)];
  if (c) veCopy(c.src || c.text, "Đã chép câu gốc.");
});
$("#ve-addcue").addEventListener("click", () => {
  ve.cues = veReadCues();
  const last = ve.cues[ve.cues.length - 1];
  const start = last ? last.end : Math.floor($("#ve-video").currentTime * 10) / 10;
  ve.cues.push({ start, end: start + 2, text: "" });
  veRenderCues();
  const ta = document.querySelectorAll("#ve-cues .ve-t"); ta[ta.length - 1].focus();
});
$("#ve-savecues").addEventListener("click", async () => {
  try { const c = await veSaveCues(); toast(`Đã lưu ${c.length} dòng phụ đề.`); } catch (e) { toastBad(e.message); }
});
$("#ve-trans").addEventListener("click", async () => {
  if (ve.cues.length && !(await ask("Phiên âm lại?\n\nToàn bộ phụ đề hiện có, kể cả phần bạn đã sửa, sẽ bị thay.", { ok: "Phiên âm lại" }))) return;
  try {
    await veRunJob("/api/edit/transcribe", { rel: ve.rel, lang: $("#ve-lang").value, source: $("#ve-src").value }, "Đang phiên âm...");
    await veLoad(ve.view);
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-voicepick").addEventListener("click", () => $("#ve-voicefile").click());
$("#ve-voicefile").addEventListener("change", async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  veBusy(true, "Đang tải giọng đọc lên...");
  try {
    const r = await fetch("/api/edit/voice?" + new URLSearchParams({ rel: ve.rel, name: f.name }), { method: "POST", headers: { "X-Upload": "1", "Content-Type": "application/octet-stream" }, body: f });
    let d = {}; try { d = await r.json(); } catch (x) { /* không phải JSON */ }
    if (!r.ok) throw new Error(d.error || "Lỗi " + r.status);
    await veLoad(ve.view);
    toast("Đã thêm giọng đọc.");
  } catch (err) { toastBad(err.message, 7000); veBusy(false, err.message); }
});
$("#ve-voicedel").addEventListener("click", async () => {
  if (!(await ask("Gỡ giọng đọc khỏi video này?", { ok: "Gỡ" }))) return;
  try { await api("/api/edit/voice", "DELETE", { rel: ve.rel }); await veLoad(ve.view); } catch (e) { toastBad(e.message); }
});
$("#ve-render").addEventListener("click", async () => {
  try {
    if ($("#ve-subs").checked && document.querySelector("#ve-cues .ve-cue")) await veSaveCues();
    if ($("#ve-subs").checked) veAlignToOrig();   // đừng xuất ra bản sub mới lệch khỏi chỗ đã che mà người dùng không biết
    if ($("#ve-cut-use").checked) await veSaveCuts();   // xuất đúng các đoạn đang thấy trên màn hình
    await veRunJob("/api/edit/render", { rel: ve.rel, settings: veSettings() }, "Đang xuất video...");
    await veLoad("draft");
  } catch (e) { $("#ve-msg").textContent = e.message; toastBad(e.message, 8000); }
});
$("#ve-discard").addEventListener("click", async () => {
  if (!(await ask("Bỏ bản nháp?\n\nVideo hiện tại không đổi. Phụ đề và giọng đọc vẫn được giữ để xuất lại.", { ok: "Bỏ bản nháp", danger: true }))) return;
  try { await api("/api/edit/discard", "POST", { rel: ve.rel }); await veLoad("orig"); } catch (e) { toastBad(e.message); }
});
$("#ve-approve").addEventListener("click", async () => {
  if (!(await ask("Duyệt, thay video gốc?\n\nBản nháp THAY THẾ video gốc. Video gốc bị xoá vĩnh viễn, không khôi phục được. Phụ đề và giọng đọc đã dùng cũng được dọn đi.", { ok: "Duyệt, thay video gốc", danger: true }))) return;
  veBusy(true, "Đang thay video gốc...");
  try {
    const r = await api("/api/edit/approve", "POST", { rel: ve.rel, confirm: true });
    toast(r.message, 6000);
    await veLoad("orig");
  } catch (e) { veBusy(false, e.message); toastBad(e.message, 8000); }
});

/* ---------- Lên lịch ---------- */
let scStartTouched = false, scIntervalSet = false;
// Giờ mặc định: kiểu cố định = 19:00 ngày mai; kiểu tự xếp = ngay bây giờ (app tự chọn khung giờ trống gần nhất)
function initSchedForm() {
  const tz = pageTz(schedPage());
  const inTz = (ms) => {
    try { return new Date(ms).toLocaleString("sv-SE", { timeZone: tz }); } catch (e) { return new Date(ms).toLocaleString("sv-SE"); }
  };
  $("#sc-start").value = $("#sc-mode").value === "auto" ? inTz(Date.now()).slice(0, 16).replace(" ", "T")
    : inTz(Date.now() + 86400000).slice(0, 10) + "T19:00";
  scStartTouched = false;
}
$("#sc-start").addEventListener("input", () => { scStartTouched = true; });

// Đưa cửa sổ Lên lịch về trạng thái ban đầu (giữ lại khoảng cách giờ đã chọn)
function resetSchedPanel() {
  initSchedForm();
  $("#sc-confirm").checked = false;
  $("#sc-plan").hidden = true;
  $("#sc-log").hidden = true;
  $("#sc-log").textContent = "";
  $("#sc-bar").hidden = true;
  $("#sc-bar").value = 0;
  $("#sc-cancel").hidden = true;
  refreshSchedButtons();
}

function schedResult(text, ok) {
  const m = $("#sc-result");
  m.textContent = text;
  m.className = "msg " + (ok ? "ok" : "bad");
}

async function loadFbStatus() {
  const p = schedPage();
  $("#sc-tz").textContent = tzLabel(pageTz(p));
  $("#fb-status").textContent = p ? `Đăng lên ${pageName(p)}${p.has_token ? "" : ". Page này chưa có token, lấy lại ở Cài đặt > Fanpage"}` : "";
  try {
    if (!scIntervalSet) { $("#sc-interval").value = (await api("/api/settings")).values.SCHEDULE_INTERVAL_HOURS; scIntervalSet = true; }
  } catch (e) { /* bỏ qua, giữ số mặc định */ }
  if (!scStartTouched) initSchedForm();   // giờ mặc định phải tính theo múi giờ của Page
  syncSchedMode();
}

// Kiểu hẹn: "Cách nhau cố định" dùng khoảng giờ; "Tự xếp" dùng khung giờ của Page
function syncSchedMode() {
  const p = schedPage(), auto = $("#sc-mode").value === "auto", blocked = !!(p && p.blocked_until);
  $("#sc-block").hidden = !blocked;
  if (blocked) $("#sc-block-note").textContent = `Facebook đang giới hạn tần suất đăng của Page này đến khoảng ${fmtShort(p.blocked_until, pageTz(p))}. Chưa nên hẹn thêm lúc này, vẫn xem trước được.`;
  $("#sc-interval-wrap").hidden = auto;
  $("#sc-start-label").textContent = auto ? "Bắt đầu xếp từ" : "Giờ đăng video đầu tiên";
  $("#sc-partial-wrap").hidden = !auto;
  const hint = $("#sc-auto-hint"), r = p && p.schedule;
  hint.className = "hint";
  if (!auto) { hint.textContent = "Bài đầu đăng vào giờ bạn chọn, các bài sau cách đều nhau."; return; }
  if (!r || !r.slots.length) {
    hint.className = "hint bad";
    hint.textContent = "Page này chưa có khung giờ đăng. Thêm ở Cài đặt > Fanpage, hoặc chọn Cách nhau cố định.";
    return;
  }
  const off = (r.days_off || []).map((i) => DAY_SHORT[i]).join(", ");
  hint.textContent = `Khung giờ: ${r.slots.join(", ")}. Tối đa ${r.max_per_day} bài mỗi ngày${off ? `, nghỉ ${off}` : ""}. App bỏ qua khung đã có bài, xếp được tối đa 29 ngày tới.`;
}
$("#sc-mode").addEventListener("change", () => {
  rememberPage("sc-mode", $("#sc-mode").value);
  if (!scStartTouched) initSchedForm();   // chưa tự sửa giờ thì đổi sang giờ mặc định của kiểu mới
  syncSchedMode();
});
$("#sc-order").addEventListener("change", () => rememberPage("sc-order", $("#sc-order").value));
{
  const m = recalledPage("sc-mode"), o = recalledPage("sc-order");
  if (["interval", "auto"].includes(m)) $("#sc-mode").value = m;
  if (["oldest", "newest", "random", "selected"].includes(o)) $("#sc-order").value = o;
}

// Bản xem trước: đọc giờ từng video trong nhật ký ("[1/4] 2026-12-29 20:46 (múi giờ) <- thư mục") rồi vẽ thành danh sách dễ đọc
function renderPlan(tz) {
  const rows = [...$("#sc-log").textContent.matchAll(/\[\d+\/\d+\] (\d{4}-\d\d-\d\d) (\d\d:\d\d) \([^)]*\) <- (.+)/g)];
  if (!rows.length) return;   // không đọc được thì để nguyên nhật ký
  const names = new Map(lib.videos.map((v) => [v.folder, v.title]));
  let day = "";
  $("#sc-plan").innerHTML = rows.map(([, d, t, f]) => {
    const h = d !== day ? `<div class="next-day">${esc(dayName(d, tz))}</div>` : "";
    day = d;
    return `${h}<div class="next-row"><time>${t}</time><span class="tt">${esc(names.get(f.trim().replace(/ \(video ngang\)$/, "")) || f.trim())}</span></div>`;
  }).join("");
  $("#sc-plan").hidden = false;
  $("#sc-log").hidden = true;
}
let scJob = null;
async function startSchedule(dry) {
  const newRels = selectedBy("new"), page = schedPage();
  if (!newRels.length || !page) { schedResult("Chưa chọn video nào. Đóng cửa sổ này và tích chọn video trước.", false); return; }
  const start = $("#sc-start").value.replace("T", " ");
  if (!start) { schedResult("Chọn giờ bắt đầu.", false); return; }
  if (!dry && !$("#sc-confirm").checked) { schedResult("Tích ô xác nhận quyền đăng trước.", false); $("#sc-confirm").focus(); return; }
  schedRunning = true;
  refreshSchedButtons();
  schedResult("", true);
  $("#sc-plan").hidden = true;
  try {
    const r = await api("/api/schedule", "POST", {
      page_id: page.id,
      rels: newRels,
      start,
      interval_hours: $("#sc-interval").value,
      mode: $("#sc-mode").value,
      order: $("#sc-order").value,
      partial: $("#sc-mode").value === "auto" && $("#sc-partial").checked,
      dry_run: dry,
      confirm: $("#sc-confirm").checked,
    });
    scJob = r.job;
    $("#sc-cancel").hidden = false;
    follow(r.job, $("#sc-log"), $("#sc-bar"), (j) => {
      schedRunning = false;
      refreshSchedButtons();
      $("#sc-cancel").hidden = true;
      $("#sc-bar").hidden = true;
      const warns = $("#sc-log").textContent.split("\n").map((l) => (l.match(/CẢNH BÁO:\s*(.*)$/) || [])[1]).filter(Boolean);
      if (dry) {
        if (j.status === "done") renderPlan(pageTz(page));
        if (j.status === "cancelled") schedResult("Đã dừng xem trước.", false);
        else if (j.status !== "done") schedResult(`Lỗi: ${j.result || "xem nhật ký phía trên"}`, false);
        else if (warns.length) schedResult(`Xem trước xong, có ${warns.length} cảnh báo: ${warns.join(" · ")}`, false);
        else schedResult("Xem trước xong, chưa gửi gì lên Facebook. Đúng ý thì bấm Lên lịch đăng.", true);
        return;
      }
      loadLibrary();  // cập nhật trạng thái và tự bỏ chọn các video đã hẹn
      if (j.status === "done") {
        const msg = j.result + (warns.length ? ` Có ${warns.length} cảnh báo: ${warns.join(" · ")}` : "");
        resetSchedPanel();
        schedResult(msg, true);
        toast(j.result, 7000);
      } else {
        // lỗi hoặc đã dừng: giữ nhật ký để đọc, các video hẹn thành công trước đó vẫn được lưu
        const msg = j.status === "cancelled" ? `Đã dừng. ${j.result || ""}` : `Lỗi: ${j.result || "xem nhật ký phía trên"}`;
        schedResult(msg, false);
        toastBad(msg, 7000);
      }
    });
  } catch (e) {
    schedRunning = false;
    refreshSchedButtons();
    schedResult(e.message, false);
  }
}
$("#sc-dry").addEventListener("click", () => startSchedule(true));
$("#sc-go").addEventListener("click", () => startSchedule(false));
$("#sc-cancel").addEventListener("click", () => {
  if (scJob) api(`/api/jobs/${scJob}/cancel`, "POST").then(() => toast("Đang dừng sau video hiện tại..."));
});

/* ---------- Cài đặt ---------- */
// [khoá, nhãn, kiểu, nhóm, chú thích, lựa chọn hoặc chữ mờ]
// nhóm (trùng tên form #<nhóm>-form): tok = kết nối Facebook, post = Đăng bài, get = Tải video, nt = Thông báo
const COOKIE_PH = "chrome, safari, firefox";
const FIELDS = [
  ["FB_APP_ID", "App ID", "text", "tok"],
  ["FB_APP_SECRET", "App Secret", "secret", "tok"],
  ["FB_USER_TOKEN", "User token", "secret", "tok", "Dán từ Graph API Explorer, hết hạn sau khoảng 1 giờ nên dán xong bấm lấy danh sách ngay."],
  ["PUBLISH_LIMIT_24H", "Tối đa video hẹn trong 24 giờ", "number", "post", "Tính riêng từng Fanpage. Hẹn quá khoảng 30 bài dễ bị chặn tạm, ghi 0 là không giới hạn."],
  ["SCHEDULE_INTERVAL_HOURS", "Khoảng cách giữa các bài (giờ)", "number", "post", "Dùng cho kiểu hẹn Cách nhau cố định."],
  ["SCHEDULE_DELAY_SECONDS", "Nghỉ giữa hai lần hẹn (giây)", "number", "post"],
  ["COMMENT_DELAY_MINUTES", "Comment sau giờ đăng (phút)", "number", "post"],
  ["COMMENT_GAP_SECONDS", "Nghỉ giữa hai comment (giây)", "number", "post"],
  ["FB_CALLS_PER_HOUR", "Lượt gọi Facebook tối đa mỗi giờ", "number", "post", "Tính chung cả app. Facebook cho khoảng 200 rồi khoá cả app, nên để 150."],
  ["FB_API_VERSION", "Phiên bản Graph API", "text", "post", "v21.0 hết hạn 21/01/2027, v25.0 dùng được đến 07/2028."],
  ["REELS_CHECK", "Kiểm tra chuẩn Reels trước khi hẹn giờ", "onoff", "post", "Video không đạt sẽ bị bỏ qua."],
  ["OUTPUT_DIR", "Thư mục lưu video", "text", "get"],
  ["DOWNLOAD_MAX_HEIGHT", "Chất lượng tối đa (px)", "number", "get"],
  ["YTDLP_COOKIES_BROWSER", "Cookie YouTube", "text", "get", "Trình duyệt đã đăng nhập, chỉ cần khi YouTube đòi xác minh.", COOKIE_PH],
  ["REDNOTE_COOKIES_BROWSER", "Cookie Rednote", "text", "get", "Trình duyệt đã đăng nhập Rednote, hoặc đường dẫn file cookies.txt.", COOKIE_PH],
  ["BILIBILI_COOKIES_BROWSER", "Cookie Bilibili", "text", "get", "Để tải bản 1080p và đọc danh sách kênh. Profile khác ghi chrome:Profile 1, hoặc dùng đường dẫn file cookies.txt.", COOKIE_PH],
  ["YTDLP_AUTO_UPDATE", "Tự cập nhật yt-dlp mỗi ngày", "onoff", "get", "YouTube hay đổi, bản cũ dễ gây lỗi tải."],
  ["NOTIFY_MAC", "Thông báo trên máy Mac", "onoff", "nt"],
  ["LOW_STOCK_DAYS", "Báo sắp hết video khi còn đủ bài cho dưới (ngày)", "number", "nt"],
  ["TELEGRAM_BOT_TOKEN", "Token bot Telegram", "secret", "nt"],
  ["TELEGRAM_CHAT_ID", "Chat ID nhận tin", "text", "nt"],
];
const SET_GROUPS = ["tok", "post", "get", "nt"];

function fieldHtml([key, label, type, , help, extra], s) {
  const small = help ? `<small>${esc(help)}</small>` : "", val = s.values[key];
  if (type === "onoff") {
    const on = !["0", "false", "off", "no"].includes(String(val || "1").toLowerCase());
    return `<label class="sw-row"><span>${esc(label)}${small}</span><input class="switch" type="checkbox" data-key="${key}"${on ? " checked" : ""}></label>`;
  }
  const secret = type === "secret";
  const ph = secret ? (s.secrets[key] ? "Đã lưu, để trống nếu không đổi" : "Chưa có") : extra || "";
  return `<label>${esc(label)}<input data-key="${key}" type="${secret ? "password" : type}"${secret ? ' autocomplete="off"' : ` value="${esc(val || "")}"`} placeholder="${esc(ph)}">${small}</label>`;
}

async function loadSettings() {
  try {
    const s = await api("/api/settings");
    SET_GROUPS.forEach((g) => {
      const mine = FIELDS.filter((f) => f[3] === g), num = mine.filter((f) => f[2] === "number"), rest = mine.filter((f) => f[2] !== "number" && f[2] !== "onoff"), sw = mine.filter((f) => f[2] === "onoff");
      const html = (list) => list.map((f) => fieldHtml(f, s)).join("");
      $(`#${g}-form`).innerHTML = g === "tok" ? `<div class="row">${html(mine.slice(0, 2))}</div>${html(mine.slice(2))}`
        : (sw.length ? `<div>${html(sw)}</div>` : "") + (num.length ? `<div class="row">${html(num)}</div>` : "") + html(rest);
    });
  } catch (e) {
    toastBad(e.message);
  }
}
SET_GROUPS.forEach((g) => $(`#${g}-form`).addEventListener("submit", (e) => e.preventDefault()));

function setMsg(group, text, ok) {
  const m = $(`#${group}-msg`);
  m.textContent = text;
  m.className = "msg " + (ok ? "ok" : "bad");
}
// Chỉ lưu các ô thuộc đúng nhóm đang mở, không đụng đến nhóm khác
async function saveGroup(group) {
  const values = {};
  $$(`#${group}-form [data-key]`).forEach((i) => { values[i.dataset.key] = i.type === "checkbox" ? (i.checked ? "1" : "0") : i.value; });
  await api("/api/settings", "POST", { values });
}
$$("[data-save]").forEach((b) => b.addEventListener("click", async () => {
  const g = b.dataset.save;
  try {
    await saveGroup(g);
    setMsg(g, "Đã lưu.", true);
    if (g === "post") { scIntervalSet = false; fbuSoon(); }
    loadSettings();
  } catch (e) { setMsg(g, e.message, false); }
}));
function loadSettingsSub() {
  $$("#tab-settings .msg").forEach((m) => { m.textContent = ""; });
  if (app.sub === "folders") { loadFolders(); return; }
  if (app.sub === "page") { openPageDetail(); return; }
  if (app.sub === "pages") loadPages().then(renderPageRows);
  if (app.sub === "download") loadYt();
  loadSettings();
}

$("#nt-test").addEventListener("click", async () => {
  setMsg("nt", "Đang gửi thử...", true);
  try {
    await saveGroup("nt");  // gửi thử bằng đúng những gì đang nhập, không cần bấm Lưu trước
    const r = await api("/api/notify/test", "POST");
    const parts = Object.entries(r.results).map(([k, v]) => `${k}: ${v}`).join(" · ");
    setMsg("nt", (r.ok ? "Đã gửi. " : "Có kênh gửi lỗi. ") + parts, r.ok);
  } catch (e) { setMsg("nt", e.message, false); }
});
$("#nt-chat").addEventListener("click", async () => {
  setMsg("nt", "Đang tìm chat ID...", true);
  try {
    await saveGroup("nt");  // lưu token vừa nhập trước khi hỏi Telegram
    const r = await api("/api/notify/telegram-chat", "POST");
    setMsg("nt", `Đã lấy chat ID ${r.chat_id}${r.name ? " (" + r.name + ")" : ""} và lưu.`, true);
    loadSettings();
  } catch (e) { setMsg("nt", e.message, false); }
});

/* ---------- yt-dlp: phiên bản và cập nhật ---------- */
async function loadYt() {
  try {
    const y = await api("/api/ytdlp");
    const parts = [`Đang dùng bản ${y.loaded || "?"}`];
    if (y.age_days != null && y.age_days >= 0) parts.push(`phát hành ${y.age_days} ngày trước`);
    if (y.latest && y.latest !== y.loaded) parts.push(`mới nhất là ${y.latest}`);
    let text = parts.join(", ") + ".";
    if (y.pending_restart) {
      text += ` Đã cài bản ${y.installed}, khởi động lại app để dùng.`;
      if (!y.service) text += " Bấm Ctrl+C rồi chạy lại ./run.sh.";
    }
    $("#yt-info").textContent = text;
    $("#yt-info").classList.toggle("bad", !!(y.age_days != null && y.age_days > 45 && !y.pending_restart));
    $("#yt-restart").hidden = !(y.service && y.pending_restart);
  } catch (e) { /* bỏ qua */ }
}
let ytRunning = false;
$("#yt-update").addEventListener("click", async () => {
  if (ytRunning) return;
  ytRunning = true;
  $("#yt-update").disabled = true;
  setMsg("yt", "Đang kiểm tra...", true);
  try {
    const r = await api("/api/ytdlp/update", "POST");
    follow(r.job, $("#yt-log"), null, (j) => {
      setMsg("yt", j.result || "Mất kết nối với app, thử lại sau.", j.status === "done");
      ytRunning = false;
      $("#yt-update").disabled = false;
      loadYt();
    });
  } catch (e) {
    setMsg("yt", e.message, false);
    ytRunning = false;
    $("#yt-update").disabled = false;
  }
});
$("#yt-restart").addEventListener("click", async () => {
  try {
    await api("/api/restart", "POST");
    setMsg("yt", "Đang khởi động lại, trang tự kết nối lại sau ít giây...", true);
    $("#yt-restart").disabled = true;
    const wait = async () => {
      try { await api("/api/ytdlp"); location.reload(); } catch (e) { setTimeout(wait, 2000); }
    };
    setTimeout(wait, 4000);
  } catch (e) { setMsg("yt", e.message, false); }
});

/* ---------- Cài đặt > Fanpage: danh sách và kết nối Facebook ---------- */
function renderPageRows() {
  $("#pg-list").innerHTML = pg.list.length ? pg.list.map((p) => {
    const bits = [p.schedule.slots.length ? `Đăng lúc ${p.schedule.slots.join(", ")}` : "Chưa có khung giờ đăng", p.auto_comment ? `${p.comment_count} câu comment` : "không tự comment",
      (p.platforms || []).length ? `đăng tay ${p.platforms.map((x) => XP_LABEL[x]).join(", ")}` : ""].filter(Boolean);
    const warn = !p.has_token ? '<span class="badge warn">Chưa có token</span>' : p.blocked_until ? '<span class="badge warn">Facebook đang giới hạn</span>' : "";
    return `<button type="button" class="pg-row" data-id="${esc(p.id)}">${avatar(p.id, "lg")}<div><b>${esc(pageName(p))}</b><p>${esc(bits.join(" · "))}</p></div>${warn}${ic("right")}</button>`;
  }).join("") : '<p class="hint">Chưa có Fanpage nào. Thêm Fanpage đầu tiên ở khung bên dưới.</p>';
}
$("#pg-list").addEventListener("click", (e) => {
  const b = e.target.closest(".pg-row");
  if (b) goPage(b.dataset.id, "settings", { sub: "page" });
});
$("#tok-save").addEventListener("click", async () => {
  try {
    await saveGroup("tok");
    setMsg("tok", "Đã lưu.", true);
    loadSettings();
  } catch (e) { setMsg("tok", e.message, false); }
});
$("#tok-check").addEventListener("click", async () => {
  setMsg("tok", "Đang kiểm tra User token...", true);
  try {
    const r = await api("/api/token/check");
    setMsg("tok", r.message, r.ok);
  } catch (e) { setMsg("tok", e.message, false); }
});
$("#pg-discover").addEventListener("click", async () => {
  setMsg("tok", "Đang lấy danh sách Fanpage từ Facebook...", true);
  $("#pg-cands").innerHTML = "";
  $("#pg-add-row").hidden = true;
  try {
    await saveGroup("tok");
    const r = await api("/api/pages/discover", "POST");
    setMsg("tok", r.message, r.ok);
    if (r.ok) {
      $("#pg-cands").innerHTML = r.candidates.length
        ? r.candidates.map((c) => `<label><input type="checkbox" value="${esc(c.id)}" checked> <span>${esc(c.name)} <small class="hint">ID ${esc(c.id)}</small></span></label>`).join("")
        : '<p class="hint">Không có Fanpage mới nào để thêm.</p>';
      $("#pg-add-row").hidden = !r.candidates.length;
    }
    await loadPages();
    renderPageRows();
    loadSettings();
  } catch (e) { setMsg("tok", e.message, false); }
});
$("#pg-add").addEventListener("click", async () => {
  const ids = $$("#pg-cands input:checked").map((i) => i.value);
  if (!ids.length) { setMsg("tok", "Chưa chọn Fanpage nào.", false); return; }
  try {
    const r = await api("/api/pages/add", "POST", { ids });
    setMsg("tok", `Đã thêm ${r.added.length} Fanpage. Bấm vào tên Fanpage để đặt khung giờ đăng.`, true);
    $("#pg-cands").innerHTML = "";
    $("#pg-add-row").hidden = true;
    await loadPages();
    renderPageRows();
  } catch (e) { setMsg("tok", e.message, false); }
});

/* ---------- Trang cài đặt riêng của một Fanpage ---------- */
const TZ_CHOICES = ["Asia/Ho_Chi_Minh", "Asia/Tokyo", "Asia/Bangkok", "Asia/Seoul", "Asia/Singapore", "UTC"];
const PAGE_NUMS = ["publish_limit_24h", "delay_seconds", "comment_delay_minutes", "comment_gap_seconds"];
$("#tz-list").innerHTML = TZ_CHOICES.map((z) => `<option value="${z}">`).join("");
$("#ps-back").addEventListener("click", () => showView("settings", "pages"));
$("#ps-folders-open").addEventListener("click", () => showView("settings", "folders"));

async function openPageDetail() {
  await loadPages();
  if (app.view !== "settings" || app.sub !== "page") return;
  renderPageDetail();
  loadPool();
  loadPsFolders();
}
function renderPageDetail() {
  const p = curPage();
  if (!p) { showView("settings", "pages"); return; }
  const own = p.settings || {}, eff = p.effective || {};
  $("#ps-head").innerHTML = `${avatar(p.id, "lg")}<div><h2>${esc(pageName(p))}</h2><p class="hint">Đã hẹn ${p.scheduled} bài, ${p.published || 0} bài đã đăng${p.pending_comment ? `, ${p.pending_comment} bài chờ comment` : ""}</p></div>`;
  $("#ps-block").hidden = !p.blocked_until;
  if (p.blocked_until) $("#ps-block-t").textContent = `Facebook đang giới hạn tần suất của Page này đến ${fmtShort(p.blocked_until, pageTz(p))}. ${p.blocked_reason || ""}`;
  renderSlots(p);
  $("#ps-max").value = p.schedule.max_per_day;
  $("#ps-off").innerHTML = DAY_SHORT.map((n, i) => `<label><input type="checkbox" value="${i}"${(p.schedule.days_off || []).includes(i) ? " checked" : ""}><span>${n}</span></label>`).join("");
  $("#ps-plats").innerHTML = ["facebook", "instagram", "youtube", "tiktok"].map((k) => `<label class="plat"${k === "facebook" ? ' title="Bật khi bạn tự đăng Facebook bằng tay thay vì hẹn giờ qua app"' : ""}>${ic(k)}<span>${k === "facebook" ? "Facebook, đăng tay" : k === "youtube" ? "YouTube Shorts" : XP_LABEL[k]}</span><input class="switch" type="checkbox" value="${k}"${(p.platforms || []).includes(k) ? " checked" : ""}></label>`).join("");
  $("#ps-auto").checked = !!p.auto_comment;
  $("#ps-name").value = pageName(p);
  $("#ps-user").value = p.username || "";
  $("#ps-tz").value = own.tz || "";
  PAGE_NUMS.forEach((k) => { const i = $("#ps-" + k); i.value = own[k] == null ? "" : own[k]; i.placeholder = `Mức chung: ${eff[k]}`; });
  $("#ps-conn").textContent = `${p.has_token ? "Đã có token riêng cho Fanpage này" : "Chưa có token, hãy lấy lại danh sách Fanpage ở trang trước"}. ID ${p.id}.`;
}
function renderSlots(p) {
  const s = p.schedule.slots || [];
  $("#ps-slots").innerHTML = s.map((t) => `<span class="slot">${esc(t)}<button type="button" data-t="${esc(t)}" aria-label="Bỏ khung giờ ${esc(t)}">${ic("x")}</button></span>`).join("") +
    `<span class="slot-add"><input type="time" id="ps-slot-t" aria-label="Khung giờ mới"><button class="ghost" type="button" id="ps-slot-add">${ic("plus")}Thêm</button></span>`;
}
async function putPage(body) {
  const id = libPageId();
  const r = await api(`/api/pages/${encodeURIComponent(id)}`, "PUT", body);
  const i = pg.list.findIndex((x) => x.id === id);
  if (i >= 0 && r.page) Object.assign(pg.list[i], r.page);
  return r.page;
}
// Khung giờ, số bài mỗi ngày, ngày nghỉ: đổi là lưu ngay
async function saveRules(slots) {
  const p = curPage();
  try {
    await putPage({ schedule: { slots: (slots || p.schedule.slots).join(", "), max_per_day: $("#ps-max").value, days_off: $$("#ps-off input:checked").map((c) => Number(c.value)) } });
    renderSlots(p);
    $("#ps-max").value = p.schedule.max_per_day;
    setMsg("psr", p.schedule.slots.length ? "Đã lưu." : "Đã lưu. Page chưa có khung giờ nên chưa tự xếp lịch được.", true);
  } catch (e) { setMsg("psr", e.message, false); }
}
$("#ps-slots").addEventListener("click", (e) => {
  const p = curPage(), del = e.target.closest("[data-t]");
  if (del) saveRules(p.schedule.slots.filter((t) => t !== del.dataset.t));
  if (e.target.closest("#ps-slot-add")) {
    const t = $("#ps-slot-t").value;
    if (!t) { $("#ps-slot-t").focus(); setMsg("psr", "Chọn giờ trước rồi bấm Thêm.", false); return; }
    if (p.schedule.slots.includes(t)) { setMsg("psr", `Đã có khung ${t}.`, false); return; }
    saveRules([...p.schedule.slots, t]);
  }
});
$("#ps-slots").addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.id === "ps-slot-t") { e.preventDefault(); $("#ps-slot-add").click(); } });
$("#ps-max").addEventListener("change", () => saveRules());
$("#ps-off").addEventListener("change", () => saveRules());
$("#ps-plats").addEventListener("change", async (e) => {
  const k = e.target.value, on = e.target.checked;
  try {
    await putPage({ platforms: { [k]: on } });
    toast(`${on ? "Đã bật" : "Đã tắt"} ${XP_LABEL[k]} cho ${pageName(curPage())}.`);
  } catch (err) { e.target.checked = !on; toastBad(err.message); }
});
$("#ps-auto").addEventListener("change", async (e) => {
  const on = e.target.checked;
  try {
    await putPage({ auto_comment: on });
    toast(on ? "Đã bật tự động comment." : "Đã tắt tự động comment.");
  } catch (err) { e.target.checked = !on; toastBad(err.message); }
});
$("#ps-name-save").addEventListener("click", async () => {
  const v = $("#ps-name").value.trim();
  if (v && v === pageName(curPage())) { setMsg("psn", "Tên không đổi.", true); return; }
  try {
    await putPage({ name: v });
    await loadPages();
    renderPageDetail();
    setMsg("psn", v ? "Đã lưu tên." : "Đã về tên mặc định trên Facebook.", true);
  } catch (e) { setMsg("psn", e.message, false); }
});
$("#ps-user-save").addEventListener("click", async () => {
  try {
    const r = await putPage({ username: $("#ps-user").value });
    $("#ps-user").value = r.username;
    setMsg("psn", r.username ? `Đã lưu. Bài đăng sẽ có #${r.username}.` : "Đã bỏ hashtag tên kênh.", true);
  } catch (e) { setMsg("psn", e.message, false); }
});
$("#ps-set-save").addEventListener("click", async () => {
  try {
    const settings = { tz: $("#ps-tz").value };
    PAGE_NUMS.forEach((k) => { settings[k] = $("#ps-" + k).value; });
    await putPage({ settings });
    await loadPages();
    renderPageDetail();
    scStartTouched = false;
    setMsg("pss", "Đã lưu.", true);
  } catch (e) { setMsg("pss", e.message, false); }
});
$("#ps-unblock").addEventListener("click", async () => {
  if (!(await ask("Bỏ cảnh báo giới hạn?\n\nChỉ bỏ khi bạn chắc Facebook đã hết chặn. Hẹn giờ hoặc comment khi vẫn bị chặn có thể làm thời gian chặn kéo dài hơn.", { ok: "Bỏ cảnh báo" }))) return;
  try {
    await api(`/api/pages/${encodeURIComponent(libPageId())}/block`, "DELETE");
    toast("Đã bỏ cảnh báo.");
    openPageDetail();
  } catch (e) { toastBad(e.message); }
});
$("#ps-check").addEventListener("click", async () => {
  setMsg("psc", "Đang kiểm tra...", true);
  try {
    const r = await api(`/api/pages/${encodeURIComponent(libPageId())}/check`);
    setMsg("psc", r.message, r.ok);
  } catch (e) { setMsg("psc", e.message, false); }
});
$("#ps-del").addEventListener("click", async () => {
  const p = curPage(), enc = encodeURIComponent(p.id), wait = p.scheduled - (p.published || 0);
  if (!(await ask(`Gỡ ${pageName(p)} khỏi app?\n\nKhông xoá gì trên Facebook.${wait > 0 ? ` ${wait} bài đã hẹn vẫn được đăng, nhưng app không comment được nữa.` : ""}`, { ok: "Gỡ khỏi app", danger: true }))) return;
  try {
    const { folders } = await api(`/api/pages/${enc}/folders`);
    let clean = false;
    if (folders.length) {
      const gb = (b) => (b >= 1e9 ? (b / 1e9).toFixed(1).replace(".", ",") + " GB" : Math.max(1, Math.round(b / 1e6)) + " MB");
      clean = await ask(`Dọn luôn ${folders.length} thư mục của Fanpage này?\n\n${folders.map((f) => `• ${f.name}: ${f.videos} video, ${gb(f.bytes)}`).join("\n")}\n\nChuyển vào Thùng rác thì lấy lại được, và các video này được bỏ khỏi danh sách đã xoá. Giữ lại thì thư mục thành chưa gán Fanpage.`,
        { ok: "Chuyển vào Thùng rác", cancel: "Giữ thư mục", danger: true });
    }
    const r = await api(`/api/pages/${enc}${clean ? "?folders=1" : ""}`, "DELETE");
    toast(r.trashed && r.trashed.length ? `Đã gỡ khỏi app, ${r.trashed.length} thư mục vào Thùng rác.` : "Đã gỡ khỏi app.");
    app.scope = "__all";
    rememberPage("lib-scope", "__all");
    showView("settings", "pages");
  } catch (e) { setMsg("psc", e.message, false); }
});
async function loadPsFolders() {
  const box = $("#ps-folder-list"), id = libPageId();
  try {
    const d = await api("/api/folders");
    if (id !== libPageId()) return;
    const mine = d.folders.filter((f) => f.targets.facebook.id === id);
    box.innerHTML = mine.length ? mine.map((f) => `<p><b>${esc(f.name)}</b> <span class="hint">${f.videos} video${f.auto_delete.enabled ? `, tự xoá sau khi đăng ${f.auto_delete.days} ngày` : ""}</span></p>`).join("")
      : '<p class="hint">Fanpage này chưa có thư mục nào. Gán một thư mục, hoặc tải video về cho Fanpage này.</p>';
  } catch (e) { box.innerHTML = `<p class="hint bad">${esc(e.message)}</p>`; }
}

/* ---------- Kho comment của một Fanpage ---------- */
async function loadPool() {
  const id = libPageId();
  if (!id) return;
  try {
    const r = await api(`/api/pages/${encodeURIComponent(id)}/comment-pool`);
    if (id === libPageId()) renderPool(r.items.length ? r.items : [""]);
  } catch (e) { toastBad(e.message); }
}
function renderPool(items) {
  $("#pl-pool").innerHTML = items.map((t, i) => `
    <div class="pool-item">
      <textarea rows="${Math.min(8, Math.max(2, t.split("\n").length))}" maxlength="2000" aria-label="Câu comment ${i + 1}" placeholder="Ví dụ: Mua tại đây 👉 https://s.shopee.vn/...">${esc(t)}</textarea>
      <button class="icon-btn pool-del" type="button" title="Xoá câu này">${ic("trash")}</button>
    </div>`).join("");
  updatePoolCount();
}
function poolValues() { return $$("#pl-pool textarea").map((t) => t.value); }
function updatePoolCount() {
  const n = poolValues().filter((v) => v.trim()).length;
  $("#pl-count").textContent = n ? `${n} câu` : "Chưa có câu nào";
}
$("#pl-add").addEventListener("click", () => {
  renderPool([...poolValues(), ""]);
  const all = $$("#pl-pool textarea");
  all[all.length - 1].focus();
});
$("#pl-pool").addEventListener("click", (e) => {
  const btn = e.target.closest(".pool-del");
  if (!btn) return;
  const idx = $$("#pl-pool .pool-del").indexOf(btn), vals = poolValues();
  vals.splice(idx, 1);
  renderPool(vals.length ? vals : [""]);
  setMsg("pl", "Chưa lưu, bấm Lưu kho comment.", true);
});
$("#pl-pool").addEventListener("input", updatePoolCount);
$("#pl-save").addEventListener("click", async () => {
  try {
    const r = await api(`/api/pages/${encodeURIComponent(libPageId())}/comment-pool`, "PUT", { items: poolValues() });
    setMsg("pl", `Đã lưu ${r.items.length} câu.`, true);
    loadPages();
  } catch (e) { setMsg("pl", e.message, false); }
});

/* ---------- Cài đặt > Thư mục: nơi đăng, tạo thư mục, tự xoá ---------- */
const fd = { list: [], days: { min: 2, max: 365 } };
function fbOptions(selected, missing) {
  return `<option value="">Chưa đăng lên đâu</option>${missing ? `<option value="${esc(selected)}" selected>(Fanpage đã bị gỡ khỏi app)</option>` : ""}${pageOptions(selected)}`;
}
async function loadFolders() {
  try {
    const [d] = await Promise.all([api("/api/folders"), loadPages()]);
    if (app.view !== "settings" || app.sub !== "folders") return;
    fd.list = d.folders;
    fd.days = d.auto_delete_days || fd.days;
    renderFolders();
  } catch (e) { toastBad(e.message); }
}
function renderFolders() {
  $("#fd-new-fb").innerHTML = fbOptions("", false);
  $("#fd-list").innerHTML = fd.list.length ? fd.list.map((f) => {
    const fb = f.targets.facebook, ad = f.auto_delete;
    return `<article class="fd-row" data-name="${esc(f.name)}" data-fb="${esc(fb.id)}">
      <div><h3>${esc(f.name)}</h3><p class="hint">${[`${f.videos} video`, f.new ? `${f.new} chưa lên lịch` : "", f.pending ? `${f.pending} chờ đăng` : "", f.published ? `${f.published} đã đăng` : ""].filter(Boolean).join(" · ")}</p></div>
      <select class="fd-fb" aria-label="Fanpage của thư mục ${esc(f.name)}">${fbOptions(fb.id, fb.missing)}</select>
      <button class="ghost fd-ad" type="button" aria-haspopup="menu" title="Tự chuyển video đã đăng vào Thùng rác sau một số ngày">${ic("trash")}<span>${ad.enabled ? `Tự xoá sau ${ad.days} ngày` : "Không tự xoá"}</span></button>
      <p class="msg fd-msg"></p>
      <pre class="log fd-log" hidden></pre>
    </article>`;
  }).join("") : '<div class="empty"><b>Chưa có thư mục nào</b><span>Tạo thư mục mới ở trên, hoặc tải video về.</span></div>';
}
function fdMsg(row, text, ok) { const m = $(".fd-msg", row); m.textContent = text; m.className = "msg fd-msg " + (ok ? "ok" : "bad"); }
// Chờ tác vụ huỷ lịch của một thư mục, hiện nhật ký ngay trong dòng thư mục (đừng đặt tên waitJob: trùng hàm chung ở trên sẽ đè mất nó)
function fdWaitJob(jobId, row) {
  return new Promise((resolve) => follow(jobId, $(".fd-log", row), null, resolve));
}
async function fdSetFacebook(row, sel) {
  const name = row.dataset.name, prev = row.dataset.fb, next = sel.value;
  const what = next ? `chuyển thư mục "${name}" sang ${pageName(next)}` : `bỏ gán Fanpage của thư mục "${name}"`;
  if (prev && !(await ask(`${what[0].toUpperCase() + what.slice(1)}?\n\nVideo đã đăng giữ nguyên. Video chưa hẹn sẽ thuộc ${next ? "Fanpage mới" : "không Fanpage nào"}.`, { ok: next ? "Chuyển" : "Bỏ gán" }))) { sel.value = prev; return; }
  sel.disabled = true;
  try {
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        await api("/api/folders/target", "POST", { name, platform: "facebook", account_id: next });
        row.dataset.fb = next;
        toast(next ? `Đã gán "${name}" cho ${pageName(next)}.` : `Đã bỏ gán "${name}".`);
        loadFolders();
        return;
      } catch (err) {
        const p = err.data && err.data.pending;
        if (p && attempt > 0) throw new Error(err.message + " Một số lịch chưa huỷ được, xem nhật ký bên dưới. Chưa đổi nơi đăng.");
        if (!p) throw err;
        if (!(await ask(`Huỷ lịch ${p.rels.length} video trước?\n\n${err.message}\n\nApp xoá các bài hẹn này trên Facebook rồi ${what}.`, { ok: "Huỷ lịch và đổi", cancel: "Giữ nguyên", danger: true }))) throw err;
        fdMsg(row, `Đang huỷ lịch ${p.rels.length} video...`, true);
        const r = await api("/api/sched/cancel-many", "POST", { page_id: p.page_id, rels: p.rels });
        await fdWaitJob(r.job, row);   // huỷ xong (hết hay chưa) thì thử đổi lại: server kiểm tra còn video chờ đăng không
      }
    }
  } catch (err) {
    sel.value = prev;
    fdMsg(row, err.message, false);
  } finally {
    sel.disabled = false;
  }
}
async function fdAutoDelete(row, on, days) {
  const name = row.dataset.name;
  if (on && !(await ask(`Tự xoá video của "${name}" sau ${days} ngày?\n\nVideo đã đăng đủ nơi và đã comment xong được chuyển cả thư mục vào Thùng rác, tính từ giờ đăng.`, { ok: "Bật tự xoá" }))) return;
  try {
    const r = await api("/api/folders/auto-delete", "POST", { name, enabled: on, days });
    const f = fd.list.find((x) => x.name === name);
    f.auto_delete = r.auto_delete;
    $(".fd-ad span", row).textContent = r.auto_delete.enabled ? `Tự xoá sau ${r.auto_delete.days} ngày` : "Không tự xoá";
    toast(r.auto_delete.enabled ? `Đã bật tự xoá sau ${r.auto_delete.days} ngày.` : "Đã tắt tự xoá.");
  } catch (err) { fdMsg(row, err.message, false); }
}
$("#fd-list").addEventListener("change", (e) => {
  if (e.target.classList.contains("fd-fb")) fdSetFacebook(e.target.closest(".fd-row"), e.target);
});
$("#fd-list").addEventListener("click", (e) => {
  const b = e.target.closest(".fd-ad");
  if (!b) return;
  const row = b.closest(".fd-row"), ad = fd.list.find((x) => x.name === row.dataset.name).auto_delete;
  const days = [...new Set([3, 7, 14, 30, ad.enabled ? ad.days : 3])].filter((n) => n >= fd.days.min).sort((x, y) => x - y);
  openMenu(b, [
    { head: "Sau khi đăng xong" },
    { label: "Không tự xoá", on: !ad.enabled, run: () => { if (ad.enabled) fdAutoDelete(row, false, ad.days); } },
    ...days.map((n) => ({ label: `Xoá sau ${n} ngày`, on: ad.enabled && ad.days === n, run: () => fdAutoDelete(row, true, n) })),
    { label: "Số ngày khác", icon: "pencil", run: async () => {
      const v = await askText("Tự xoá sau mấy ngày?", { label: "Số ngày", type: "number", value: String(ad.days), hint: `Từ ${fd.days.min} đến ${fd.days.max} ngày` }, { ok: "Tiếp tục" });
      if (v !== null && Number(v)) fdAutoDelete(row, true, Number(v));
    } },
  ]);
});
$("#fd-new-btn").addEventListener("click", async () => {
  try {
    const r = await api("/api/folders/create", "POST", { name: $("#fd-new-name").value, page_id: $("#fd-new-fb").value });
    $("#fd-new-name").value = "";
    setMsg("fd-new", `Đã tạo thư mục "${r.name}".`, true);
    loadFolders();
  } catch (err) { setMsg("fd-new", err.message, false); }
});

/* ---------- Lịch tuần ---------- */
const cal = { start: "", items: [] };
function addDays(ymd, n) {
  const [y, m, d] = ymd.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
}
const hmMin = (hm) => Number(hm.slice(0, 2)) * 60 + Number(hm.slice(3, 5));
function dm(ymd) { const [, m, d] = ymd.split("-"); return `${d}/${m}`; }

async function loadCalendar() {
  await loadPages();
  const pageId = libPageId();
  const q = new URLSearchParams({ days: "7", page_id: pageId });
  if (cal.start) q.set("start", cal.start);
  const grid = $("#cal-grid");
  try {
    const r = await api("/api/calendar?" + q);
    if (pageId !== libPageId() || app.view !== "calendar") return;
    cal.start = r.start;
    cal.items = r.items;
    const page = curPage(), rule = (page && page.schedule) || { slots: [], days_off: [], max_per_day: 0 }, off = rule.days_off || [];
    const now = fmtTime(new Date().toISOString(), r.tz), last = addDays(r.today, 29);
    $("#cal-range").textContent = `${dm(r.start)} – ${dm(addDays(r.start, 6))}`;
    $("#cal-today").disabled = r.today >= r.start && r.today <= addDays(r.start, 6);
    grid.innerHTML = Array.from({ length: 7 }, (_, i) => {
      const day = addDays(r.start, i), items = r.items.filter((it) => it.date === day);
      const rows = items.map((it) => [it.time, calItemHtml(it, !page)]);
      // khung giờ còn trống của Page đang xem (từ bây giờ đến 29 ngày tới)
      if (page && !off.includes(i) && day >= r.today && day <= last && items.length < rule.max_per_day) {
        rule.slots.filter((t) => (day > r.today || t > now) && !items.some((it) => !["error", "missing"].includes(it.publish_status) && Math.abs(hmMin(it.time) - hmMin(t)) < 30)).slice(0, rule.max_per_day - items.length)
          .forEach((t) => rows.push([t, `<button class="cal-slot" type="button" title="Khung giờ còn trống. Bấm để chọn video lên lịch.">${esc(t)}${ic("plus")}</button>`]));
      }
      rows.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
      const cls = ["cal-day", off.includes(i) ? "off" : "", day === r.today ? "today" : "", day < r.today ? "past" : ""].filter(Boolean).join(" ");
      return `<div class="${cls}"><h3><b>${DAY_SHORT[i]}</b><small>${day === r.today ? "Hôm nay" : dm(day)}</small></h3>${rows.map((x) => x[1]).join("") || `<span class="cal-none">${off.includes(i) ? "Ngày nghỉ" : "Trống"}</span>`}</div>`;
    }).join("");
    const ids = [...new Set(r.items.map((it) => it.page_id))].filter(pageById);
    $("#cal-hint").innerHTML = `<span>${r.items.length ? `${r.items.length} bài trong tuần` : "Chưa có bài nào trong tuần này"}</span>` +
      (page ? "" : pg.list.filter((p) => ids.includes(p.id)).map((p) => `<span>${avatar(p.id, "xs")}${esc(pageName(p))}</span>`).join("")) +
      (r.tz === DEFAULT_TZ ? "" : `<span>Múi giờ ${esc(r.tz)}</span>`) +
      (page && !rule.slots.length ? '<span>Page này chưa có khung giờ đăng <button class="link" type="button" data-slots>Thêm khung giờ</button></span>' : "");
  } catch (e) {
    grid.innerHTML = `<p class="msg bad">${esc(e.message)}</p>`;
  }
}
function calItemHtml(it, many) {
  const err = ["error", "missing"].includes(it.publish_status), bad = err || it.overdue;
  const icon = it.publish_status === "published" ? "check" : bad ? "alert" : "clock";
  return `<button type="button" class="cal-item${bad ? " bad" : ""}" style="--c:${pageColor(it.page_id)}" data-rel="${esc(it.rel)}" title="${esc(it.title)}" aria-haspopup="menu">
    <span class="tm">${esc(it.time)}${many ? avatar(it.page_id, "xs") : ic(icon)}</span><span class="tt">${esc(it.title)}</span>${bad ? `<span class="nt bad">${err ? "Facebook báo lỗi" : "Quá giờ chưa đăng"}</span>` : it.publish_status === "published" ? '<span class="nt ok">Đã đăng</span>' : ""}</button>`;
}
$("#cal-hint").addEventListener("click", (e) => { if (e.target.closest("[data-slots]")) showView("settings", "page"); });
$("#cal-grid").addEventListener("click", (e) => {
  if (e.target.closest(".cal-slot")) { goPage(libPageId(), "videos", { status: "new" }); return; }
  const b = e.target.closest(".cal-item"), it = b && cal.items.find((x) => x.rel === b.dataset.rel);
  if (!it) return;
  const link = safeLink(it.permalink), page = pageById(it.page_id), can = canManage({ scheduled: it.when, publish_status: it.publish_status }), err = ["error", "missing"].includes(it.publish_status);
  openMenu(b, [
    { head: `${fmtShort(it.when, pageTz(page))}${page ? " · " + pageName(page) : ""}` },
    can ? { label: "Đổi giờ đăng", icon: "clock", run: () => openRetime(it.rel, it.title, it.when, pageTz(page)) } : null,
    it.overdue && page ? { label: "Kiểm tra trạng thái", icon: "refresh", desc: "Hỏi lại Facebook các bài của Page", run: () => checkStatus(page.id) } : null,
    err ? { label: "Hẹn lại", icon: "undo", run: () => reschedule(it.rel) } : null,
    link ? { label: "Xem bài trên Facebook", icon: "ext", href: link } : null,
    { label: "Mở thư mục video", icon: "folder", run: () => xpostOpen(it.rel, "folder") },
    can ? "-" : null,
    can ? { label: "Huỷ lịch", icon: "x", danger: true, run: () => cancelSched(it.rel) } : null,
  ]);
});
$("#cal-prev").addEventListener("click", () => { if (cal.start) cal.start = addDays(cal.start, -7); loadCalendar(); });
$("#cal-next").addEventListener("click", () => { if (cal.start) cal.start = addDays(cal.start, 7); loadCalendar(); });
$("#cal-today").addEventListener("click", () => { cal.start = ""; loadCalendar(); });

/* ---------- Nhật ký ---------- */
let jobsTimer = null, jobOn = "";
const JOB_IC = { done: "check", error: "alert", cancelled: "x" };
async function loadJobs() {
  clearTimeout(jobsTimer);
  try {
    const all = await api("/api/jobs"), id = libPageId();
    const jobs = id ? all.filter((j) => j.page_id === id) : all;
    const html = jobs.length ? jobs.map((j) => {
      const at = j.created.replace(" ", "T"), today = new Date().toLocaleDateString("sv-SE");
      const when = (at.slice(0, 10) === today ? "Hôm nay" : dm(at.slice(0, 10))) + " " + at.slice(11, 16);   // giờ máy, đúng như server ghi
      return `<button type="button" class="job ${esc(j.status)}${j.id === jobOn ? " on" : ""}" data-id="${esc(j.id)}">${j.status === "running" ? '<span class="spin" aria-hidden="true"></span>' : ic(JOB_IC[j.status] || "info")}<span class="t">${esc(j.title.replace(/ - \d{9,}/g, ""))}</span>
        <small>${esc(when)} · ${esc(STATUS_LABEL[j.status] || j.status)}${j.progress.total ? ` ${j.progress.done}/${j.progress.total}` : ""}${j.file && j.file.pct != null ? ` · ${j.file.pct.toFixed(0)}%` : ""}</small></button>`;
    }).join("") : `<div class="empty">${ic("list")}<span>${id ? "Fanpage này chưa có tác vụ nào." : "Chưa có tác vụ nào."}</span></div>`;
    const box = $("#jobs-list");
    if (box._html !== html) { box._html = html; box.innerHTML = html; }   // không vẽ lại khi không đổi, đỡ mất chỗ đang bấm
  } catch (e) { /* bỏ qua */ }
  if (app.view === "jobs") jobsTimer = setTimeout(loadJobs, 3000);
}
$("#jobs-list").addEventListener("click", (e) => {
  const row = e.target.closest(".job");
  if (!row) return;
  jobOn = row.dataset.id;
  $$("#jobs-list .job").forEach((b) => b.classList.toggle("on", b === row));
  $("#jobs-none").hidden = true;
  follow(jobOn, $("#jobs-log"), null, null);
});

/* ---------- Thống kê bài đăng (chỉ đọc dữ liệu trong app, không gọi Facebook) ---------- */
const vn = (n) => String(n).replace(".", ",");
// started: Page đã có bài từ trước khoảng này. Chưa có thì các ngày trước bài đầu tiên không tính là đăng thiếu
function stBars(rows, kind, today, started = true) {
  const max = Math.max(1, ...rows.map((r) => Math.max(r.n, r.target))), first = started ? "" : (rows.find((r) => r.n) || {}).date || "9";
  return `<div class="st-rows">${rows.map((r) => {
    const miss = kind === "back" && !r.off && r.n < r.target && r.date !== today && r.date >= first, now = r.date === today;
    const label = now ? "Hôm nay" : `${DAY_SHORT[r.weekday]} ${dm(r.date)}`;
    const text = r.off ? (r.n ? `${r.n}, ngày nghỉ` : "Nghỉ") : r.target ? `${r.n}/${r.target}` : String(r.n);
    const tip = r.off ? `${label}: ngày nghỉ${r.n ? `, vẫn có ${r.n} bài` : ""}` : `${label}: ${r.n} bài${r.target ? `, mục tiêu ${r.target}` : ""}${miss ? `, thiếu ${r.target - r.n}` : ""}`;
    return `<div class="st-row${r.off ? " off" : ""}${now ? " now" : ""}" title="${esc(tip)}"><span class="st-day">${esc(label)}</span><span class="st-bar" aria-hidden="true"><i${miss ? ' class="warn"' : ""} style="width:${Math.round(100 * r.n / max)}%"></i>${r.target && !r.off ? `<em style="left:${Math.round(100 * r.target / max)}%"></em>` : ""}</span><span class="st-n${miss ? " warn" : ""}">${esc(text)}${miss ? ic("alert") : ""}</span></div>`;
  }).join("")}</div>`;
}
function renderStats(d) {
  const c = d.counts, p = d.published, q = d.queue, b = d.budget, cm = d.comments, cn = d.cancelled, pr = d.problems;
  const card = (n, label, sub = "", cls = "") => `<div class="st-card ${cls}"><span>${esc(label)}</span><b>${esc(n)}</b>${sub ? `<small>${esc(sub)}</small>` : ""}</div>`;
  const bad = [pr.error && `${pr.error} bài lỗi`, pr.missing && `${pr.missing} bài không còn trên Facebook`, pr.unconfirmed && `${pr.unconfirmed} bài quá giờ mà chưa đăng`].filter(Boolean);
  const plan = [];
  if (!d.per_day) plan.push(["warn", "Page chưa có khung giờ đăng nên chưa so được với mục tiêu mỗi ngày. Thêm ở Cài đặt > Fanpage."]);
  else plan.push([q.level === "low" ? "bad" : "", `Còn đủ bài khoảng ${q.runway_days} ngày: ${q.until ? `đã hẹn đến ${dm(q.until)}` : "chưa hẹn bài nào"}, kho ${q.new} video chưa lên lịch đủ ${q.stock_days} ngày${q.unusable ? ` (không tính ${q.unusable} video không đạt Reels)` : ""}.`]);
  plan.push(b.can_schedule_now > 0 ? ["", `Hẹn thêm được tối đa ${b.can_schedule_now} video lúc này${b.cap ? ` (24 giờ qua đã hẹn ${b.used_24h}/${b.cap})` : ""}.`]
    : ["warn", `Chưa hẹn thêm được lúc này: ${b.fb_paused_minutes ? `Facebook đang giới hạn, app tạm dừng ${b.fb_paused_minutes} phút` : b.cap && !b.cap_left ? `đã hẹn đủ ${b.cap} video trong 24 giờ` : "hết lượt gọi Facebook của giờ này"}${!b.fb_paused_minutes && b.next_free_minutes ? `. Hẹn tiếp được sau khoảng ${b.next_free_minutes} phút` : ""}.`]);
  if (bad.length) plan.push(["bad", `Có ${bad.join(", ")}. Kiểm tra trạng thái ở mục Video trước khi hẹn thêm.`]);
  const cmText = !cm.enabled && !cm.wanted ? "Page này đang tắt tự động comment."
    : cm.wanted ? `Đã comment ${cm.done}/${cm.wanted} bài đã đăng${cm.rate == null ? "" : ` (${cm.rate}%)`}.${[cm.waiting && ` Đang chờ ${cm.waiting}.`, cm.failed && ` Lỗi ${cm.failed}.`, cm.expired && ` Quá hạn ${cm.expired}.`, cm.skipped && ` Bỏ qua ${cm.skipped}.`].filter(Boolean).join("")}` : "Chưa có bài đã đăng nào cần comment.";
  const reasons = cn.reasons.length ? `, ${cn.reasons.map((r) => `${r.label}: ${r.n}`).join("; ")}` : "";
  const num = (n, cls = "") => `<td class="num${cls}">${n}</td>`;
  $("#st-root").innerHTML = `
    <div class="st-cards">
      ${card(p.total, "Đã đăng", `7 ngày qua ${p.last7} bài, khoảng ${vn(p.avg_per_day7)} bài mỗi ngày`)}
      ${card(p.success_rate == null ? "–" : p.success_rate + "%", "Đăng thành công", p.judged ? `${p.total}/${p.judged} bài đã tới giờ` : "Chưa có bài nào tới giờ", p.success_rate != null && p.success_rate < 80 ? "bad" : "")}
      ${card(c.pending, "Chờ đăng", `${q.next7} bài trong 7 ngày tới`)}
      ${card(c.new, "Chưa lên lịch", q.unusable ? `${q.unusable} không đạt Reels` : d.per_day ? `Đủ ${q.stock_days} ngày` : "")}
      ${card(c.problem, "Lỗi, quá giờ", c.problem ? "Cần xem lại" : "Mọi bài đều ổn", c.problem ? "bad" : "")}
    </div>
    <section class="panel stack"><h2>Trước khi hẹn thêm</h2>${plan.map(([k, t]) => k ? `<div class="note ${k}">${ic("alert")}<span>${esc(t)}</span></div>` : `<p>${esc(t)}</p>`).join("")}</section>
    <div class="st-two">
      <section class="panel"><h2>Đã đăng ${d.back.length} ngày qua</h2><p class="hint">Vạch dọc là mục tiêu mỗi ngày. Vàng là ngày chưa đủ bài.</p>${stBars(d.back, "back", d.today, p.total > d.back.reduce((a, r) => a + r.n, 0))}</section>
      <section class="panel"><h2>Sắp đăng ${d.ahead.length} ngày tới</h2><p class="hint">Vạch dọc là mục tiêu mỗi ngày. Chỗ trống là còn nhận thêm bài.</p>${stBars(d.ahead, "ahead", d.today)}</section>
    </div>
    <section class="panel"><h2>Theo thư mục</h2><div class="scroll-x" style="margin-top:14px"><table class="tbl"><thead><tr><th>Thư mục</th><th class="num">Video</th><th class="num">Chưa lên lịch</th><th class="num">Chờ đăng</th><th class="num">Đã đăng</th><th class="num">Lỗi</th></tr></thead>
      <tbody>${d.channels.map((x) => `<tr><td>${esc(x.name)}</td>${num(x.total)}${num(x.new)}${num(x.pending)}${num(x.published)}${num(x.problem, x.problem ? " bad" : "")}</tr>`).join("") || '<tr><td colspan="6">Chưa có video.</td></tr>'}</tbody></table></div></section>
    <div class="st-two">
      <section class="panel stack"><h2>Tự động comment</h2><p>${esc(cmText)}</p></section>
      <section class="panel stack"><h2>Huỷ lịch ${cn.days} ngày qua</h2><p>${cn.recent ? esc(`${cn.recent} bài${reasons}.`) : "Không có bài nào bị huỷ hoặc gỡ lịch."}</p></section>
    </div>
    <section class="panel"><h2>Đã đăng gần đây</h2><ul class="st-recent" style="margin-top:10px">${d.recent.map((r) => {
    const link = safeLink(r.permalink);
    return `<li><b>${esc(fmtShort(r.when, d.tz))}</b><span class="tt" title="${esc(r.title)}">${link ? `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer">${esc(r.title)}</a>` : esc(r.title)}</span><small>${esc(COMMENT_LABEL[r.comment_status] || r.comment_status)}</small></li>`;
  }).join("") || "<li><span></span><span>Chưa có bài nào được xác nhận đã đăng.</span></li>"}</ul></section>`;
}
// Xem tất cả Fanpage: một bảng so sánh, bấm vào dòng để xem chi tiết từng Page
function renderStatsAll(list) {
  const sum = (f) => list.reduce((a, d) => a + f(d), 0);
  const card = (n, label, sub = "", cls = "") => `<div class="st-card ${cls}"><span>${label}</span><b>${n}</b>${sub ? `<small>${sub}</small>` : ""}</div>`;
  const prob = sum((d) => d.counts.problem);
  $("#st-root").innerHTML = `
    <div class="st-cards">
      ${card(sum((d) => d.published.total), "Đã đăng", `${sum((d) => d.published.last7)} bài trong 7 ngày qua`)}
      ${card(sum((d) => d.counts.pending), "Chờ đăng", `${sum((d) => d.queue.next7)} bài trong 7 ngày tới`)}
      ${card(sum((d) => d.counts.new), "Chưa lên lịch")}
      ${card(prob, "Lỗi, quá giờ", prob ? "Cần xem lại" : "Mọi bài đều ổn", prob ? "bad" : "")}
    </div>
    <section class="panel"><h2>So sánh các Fanpage</h2><p class="hint">Bấm vào một dòng để xem chi tiết.</p>
      <div class="scroll-x" style="margin-top:14px"><table class="tbl"><thead><tr><th>Fanpage</th><th class="num">Đã đăng</th><th class="num">7 ngày qua</th><th class="num">Thành công</th><th class="num">Chờ đăng</th><th class="num">Chưa lên lịch</th><th class="num">Lỗi</th><th class="num">Đủ bài</th><th class="num">Đã comment</th></tr></thead>
      <tbody>${list.map((d) => `<tr class="go" data-id="${esc(d.page_id)}"><td><span class="pg-cell">${avatar(d.page_id)}<button class="link" type="button">${esc(pageName(d.page_id))}</button></span></td>
        <td class="num">${d.published.total}</td><td class="num">${d.published.last7}</td><td class="num">${d.published.success_rate == null ? "–" : d.published.success_rate + "%"}</td><td class="num">${d.counts.pending}</td><td class="num">${d.counts.new}</td>
        <td class="num${d.counts.problem ? " bad" : ""}">${d.counts.problem}</td><td class="num${d.queue.level === "low" ? " bad" : ""}">${d.queue.runway_days == null ? "–" : d.queue.runway_days + " ngày"}</td><td class="num">${d.comments.wanted ? `${d.comments.done}/${d.comments.wanted}` : "–"}</td></tr>`).join("")}</tbody></table></div></section>`;
}
$("#st-root").addEventListener("click", (e) => { const tr = e.target.closest("tr.go"); if (tr) goPage(tr.dataset.id, "stats"); });
let statsFor = "";
async function loadStats() {
  await loadPages();
  const scope = app.scope, id = libPageId(), root = $("#st-root");
  if (statsFor !== scope || !root.children.length) root.innerHTML = '<p class="hint">Đang tính...</p>';
  if (!pg.list.length) { root.innerHTML = `<div class="empty">${ic("chart")}<b>Chưa có Fanpage nào</b><span>Kết nối Fanpage để xem thống kê.</span></div>`; return; }
  try {
    const list = await Promise.all((id ? [id] : pg.list.map((p) => p.id)).map((x) => api("/api/stats?" + new URLSearchParams({ page_id: x }))));
    if (scope !== app.scope || app.view !== "stats") return;
    statsFor = scope;
    if (id) renderStats(list[0]); else renderStatsAll(list);
    $("#st-info").textContent = `Cập nhật lúc ${new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}`;
  } catch (e) {
    root.innerHTML = `<p class="msg bad">${esc(e.message)}</p>`;
  }
}
$("#st-refresh").addEventListener("click", loadStats);

/* ---------- Tổng quan ---------- */
const ov = { pages: [], unassigned: [], next: [] };
async function loadOverview() {
  const today = ymdIn(new Date(), DEFAULT_TZ);
  $("#ov-date").textContent = new Date().toLocaleDateString("vi-VN", { weekday: "long", day: "numeric", month: "long", timeZone: DEFAULT_TZ });
  try {
    const [d, c] = await Promise.all([api("/api/overview"), api("/api/calendar?" + new URLSearchParams({ days: "3", start: today, page_id: "" })), loadPages(), fetchLibrary()]);
    ov.pages = d.pages;
    ov.unassigned = d.unassigned;
    ov.next = c.items.filter((it) => Date.parse(it.when) > Date.now() && !["published", "error", "missing"].includes(it.publish_status)).sort((a, b) => Date.parse(a.when) - Date.parse(b.when));
    renderSide();
    if (app.view === "overview") renderOverview();
  } catch (e) {
    toastBad(e.message);
  }
}
// Việc cần làm, xếp theo mức gấp: [biểu tượng, màu, tiêu đề, giải thích, chữ trên nút, việc làm khi bấm]
function ovTodo() {
  const out = [], at = (p, view, opt) => () => goPage(p.id, view, opt);
  ov.pages.forEach((p) => {
    const n = pageName(p), c = p.counts, s = p.stock || {}, mine = lib.videos.filter((v) => v.owner === p.id);
    const partial = mine.filter(xpostPartial).length, drafts = mine.filter((v) => v.has_draft && !v.scheduled).length;
    if (!p.has_token) out.push([0, "key", "bad", `${n} chưa có token`, "App chưa đăng và comment được cho Page này.", "Lấy token", () => showView("settings", "pages")]);
    if (p.blocked_until) out.push([0, "shield", "bad", `Facebook đang giới hạn ${n}`, `Dự kiến hết lúc ${fmtShort(p.blocked_until, pageTz(p)).replace(/^[HN]/, (x) => x.toLowerCase())}. Chưa nên hẹn thêm.`, "Xem", at(p, "settings", { sub: "page" })]);
    if (c.problem) out.push([1, "alert", "bad", `${c.problem} bài lỗi hoặc quá giờ`, n, "Xem bài lỗi", at(p, "videos", { status: "problem" })]);
    if (!s.per_day && p.videos && !(p.platforms || []).includes("facebook")) out.push([3, "clock", "warn", `${n} chưa có khung giờ đăng`, "Thêm khung giờ để app tự xếp lịch.", "Thêm khung giờ", at(p, "settings", { sub: "page" })]);
    if (s.level === "low" && p.videos) out.push([2, "download", "warn", `${n} sắp hết video`, `Còn đủ bài khoảng ${s.runway_days} ngày.`, "Tải video", at(p, "download")]);
    if (s.per_day && s.queue_days <= 2 && s.new > (s.unusable || 0) && p.has_token && !p.blocked_until) out.push([2, "calplus", "", `Lịch ${n} sắp cạn`, `${s.queue_until ? `Đã hẹn đến ${dayName(s.queue_until, pageTz(p)).replace(/^[HN]/, (x) => x.toLowerCase())}` : "Chưa hẹn bài nào"}, kho còn ${s.new} video.`, "Lên lịch", at(p, "videos", { status: "new" })]);
    if (partial) out.push([4, "layers", "", `${partial} video chưa đăng đủ nơi`, `${n}: còn thiếu ${[...new Set(mine.filter(xpostPartial).flatMap(xpostMissing))].map((x) => XP_LABEL[x]).join(", ")}.`, "Xem video", at(p, "videos", { status: "xmissing" })]);
    if (drafts) out.push([4, "scissors", "", `${drafts} bản nháp chờ duyệt`, `${n}: xem lại rồi duyệt để dùng bản đã chỉnh sửa.`, "Xem bản nháp", at(p, "videos", { edit: "draft" })]);
  });
  return out.sort((a, b) => a[0] - b[0]);
}
let ovActs = [];
function renderOverview() {
  const has = ov.pages.length > 0;
  $("#ov-empty").hidden = has;
  $("#ov-top").hidden = !has;
  $("#ov-pages-h").hidden = !has;
  ovActs = ovTodo();
  $("#ov-todo").innerHTML = ovActs.map(([, icon, cls, t, d, btn], i) => `<div class="todo-row"><span class="todo-ic ${cls}">${ic(icon)}</span><div><b>${esc(t)}</b><p>${esc(d)}</p></div><button class="ghost sm" type="button" data-i="${i}">${esc(btn)}</button></div>`).join("") ||
    `<div class="calm">${ic("check")}<span>Không có việc gì gấp. Lịch và kho video đều ổn.</span></div>`;
  let day = "";
  const next = ov.next.slice(0, 8);
  $("#ov-next").innerHTML = next.map((it) => {
    const d = dayName(ymdIn(new Date(it.when), DEFAULT_TZ), DEFAULT_TZ), h = d !== day ? `<div class="next-day">${esc(d)}</div>` : "";
    day = d;
    return `${h}<div class="next-row"><time>${esc(fmtTime(it.when, DEFAULT_TZ))}</time>${avatar(it.page_id, "xs")}<span class="tt" title="${esc(pageName(it.page_id) + ": " + it.title)}">${esc(it.title)}</span></div>`;
  }).join("") + (ov.next.length > next.length ? `<p class="hint">và ${ov.next.length - next.length} bài nữa</p>` : "") || '<p class="hint">Chưa có bài nào hẹn trong 3 ngày tới.</p>';
  $("#ov-grid").innerHTML = ov.pages.map((p) => {
    const c = p.counts, t = p.today, s = p.stock || {}, byHand = (p.platforms || []).includes("facebook");
    const stat = (n, label, go, cls = "") => `<button type="button" class="${cls}" data-go="${go}"><b>${n}</b><span>${label}</span></button>`;
    const warn = !p.has_token ? '<span class="badge warn">Chưa có token</span>' : p.blocked_until ? '<span class="badge warn">Bị giới hạn</span>' : c.problem ? `<span class="badge bad">${c.problem} bài lỗi</span>` : "";
    const w = (n) => Math.min(100, Math.round(100 * n / 30));   // thanh kho: đầy là đủ 30 ngày
    const stock = !s.per_day ? `<div class="stock"><div class="t"><span>${byHand ? "Đăng Facebook bằng tay" : "Chưa có khung giờ đăng"}</span></div></div>`
      : `<div class="stock" title="Đậm: số ngày đã hẹn lịch. Nhạt: số ngày kho video chưa lên lịch đủ dùng. Đầy thanh là 30 ngày."><div class="t"><span>Đủ bài <b>${s.runway_days} ngày</b></span><span>${s.queue_until ? `Đã hẹn đến ${dm(s.queue_until)}` : "Chưa hẹn bài nào"}</span></div><div class="meter${s.level === "low" ? " low" : ""}"><i style="width:${w(s.queue_days)}%"></i><i class="soft" style="width:${Math.min(100 - w(s.queue_days), w(s.stock_days))}%"></i></div></div>`;
    return `<article class="ov-card" data-id="${esc(p.id)}">
      <div class="ov-head">${avatar(p.id, "lg")}<div><h3 title="${esc(pageName(p))}">${esc(pageName(p))}</h3><p>${p.next_post ? `Bài kế tiếp ${esc(fmtShort(p.next_post, pageTz(p)).replace(/^[HN]/, (x) => x.toLowerCase()))}` : "Chưa có bài nào chờ đăng"}</p></div>${warn}</div>
      <div class="ov-stats">${stat(`${t.scheduled}${t.per_day ? "/" + t.per_day : ""}`, "Hôm nay", "calendar")}${stat(c.pending, "Chờ đăng", "pending")}${stat(c.new, "Chưa hẹn", "new")}${stat(c.published, "Đã đăng", "published")}</div>
      ${stock}
      <div class="actions"><button class="${c.new ? "primary" : "ghost"}" type="button" data-go="new">${byHand ? ic("film") + "Xem video" : ic("calplus") + "Lên lịch"}</button><button class="ghost" type="button" data-go="download">${ic("download")}Tải video</button><button class="icon-btn" type="button" data-go="settings" title="Cài đặt Fanpage này">${ic("sliders")}</button></div>
    </article>`;
  }).join("");
  const un = $("#ov-unassigned"), list = ov.unassigned.filter((i) => i.videos);
  un.hidden = !list.length;
  un.innerHTML = `<span><b>${list.length} thư mục chưa gán Fanpage:</b> ${list.map((i) => `${esc(i.name)} (${i.videos} video)`).join(", ")}</span><button class="link" type="button">Gán thư mục</button>`;
}
$("#ov-todo").addEventListener("click", (e) => { const b = e.target.closest("[data-i]"); if (b) ovActs[Number(b.dataset.i)][6](); });
$("#ov-cal").addEventListener("click", () => { if (setScope("__all")) showView("calendar"); });
$("#ov-grid").addEventListener("click", (e) => {
  const b = e.target.closest("[data-go]"), id = b && b.closest(".ov-card").dataset.id, go = b && b.dataset.go;
  if (!b) return;
  if (["calendar", "download"].includes(go)) goPage(id, go);
  else if (go === "settings") goPage(id, "settings", { sub: "page" });
  else goPage(id, "videos", { status: go });
});
$("#ov-unassigned").addEventListener("click", (e) => { if (e.target.closest("button")) showView("settings", "folders"); });

/* ---------- Khởi động ---------- */
initSchedForm();
// Địa chỉ: #videos/<all|none|ID Page>, #settings/<mục>, #settings/page/<ID Page>. Địa chỉ của bản cũ (#p/<ID>/library, #folders...) vẫn mở đúng chỗ.
const OLD_VIEWS = { library: "videos", editor: "videos", fanpages: "settings/pages", token: "settings/pages", folders: "settings/folders", comment: "settings/post", pagesettings: "settings/page" };
const OLD_SUBS = { token: "pages", general: "download", comment: "post" };
async function route() {
  let parts = (location.hash.replace("#", "") || "overview").split("/").map((x) => { try { return decodeURIComponent(x); } catch (e) { return x; } });
  let id = "";
  if (parts[0] === "p") { id = parts[1] || ""; parts = [parts[2] || "library"]; }
  if (OLD_VIEWS[parts[0]]) parts = OLD_VIEWS[parts[0]].split("/");
  let [view, sub, sid] = parts;
  if (view === "settings") { sub = OLD_SUBS[sub] || sub; if (sub === "page") id = id || sid || ""; }
  else if (!id) id = sub === "all" ? "__all" : sub === "none" ? "__none" : sub || "";
  if (id === "__all" || id === "__none" || pageById(id)) setScope(id);
  await showView(view, sub);
}
loadPages().then(route).then(() => { if (!lib.loaded) fetchLibrary().then(renderSide).catch(() => {}); });   // số bài ở thanh bên cần danh sách video
window.addEventListener("hashchange", route);   // địa chỉ sửa tay hoặc dán vào (các lần chuyển trang của app dùng replaceState nên không gọi lại)
