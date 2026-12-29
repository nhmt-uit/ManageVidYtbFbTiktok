"""Nhận bài Facebook đăng tay: khớp video trên Page với thư mục trong máy, rồi ghi scheduled.json như bài hẹn qua app.

Chỉ chạy cho Page bật "Đăng Facebook bằng tay". Khớp xong thì trạng thái, tự comment, thống kê, tự xoá dùng chung đường với
bài hẹn qua app. Chỉ nhận bài Facebook báo ĐÃ ĐĂNG; bài còn chờ giờ thì giữ nguyên dấu bạn đánh, vòng sau xét lại.

Cách khớp (không chắc thì bỏ qua, không đoán):
  1. link Facebook bạn dán ở video có ID của bài
  2. nội dung bài trùng nội dung đăng của video (bỏ hashtag, emoji, dấu câu), hoặc trùng đúng tiêu đề
Một bài khớp nhiều video, hoặc một video khớp nhiều bài: bỏ qua.

scheduled.json có thêm: by_hand (không tính vào giới hạn 24 giờ của API), hold_delete (đã quá hạn tự xoá ngay từ lần nhận
đầu tiên của Page: tự xoá bỏ qua, bạn xem rồi xoá tay).
"""
from __future__ import annotations

import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from . import commenter, config, fbgate, library, pages, publish, ratelimit, xpost

SYNC_EVERY = 15 * 60     # giây giữa hai lần hỏi mỗi Page
PAGE_SIZE = 50
MAX_FETCH = 2            # tối đa số trang danh sách mỗi lần (100 bài gần nhất)
PREFIX = 80              # so ngần này ký tự đầu của nội dung (đã bỏ hashtag, dấu câu)
MIN_KEY = 20             # nội dung ngắn hơn thì không đủ chắc để khớp
FIELDS = "id,description,status,published,created_time,permalink_url"
_last: dict[str, float] = {}


def is_hand_page(page: dict | None) -> bool:
    return bool(page) and "facebook" in pages.platforms_of(page)


def norm(text: str) -> str:
    text = library.HASHTAG_RE.sub(" ", unicodedata.normalize("NFC", text or ""))
    return re.sub(r"[\W_]+", "", text).lower()


def _time(raw) -> datetime | None:
    d = commenter._parse(raw)   # "2026-12-28T12:52:45+0000": Python 3.11 đọc được
    return d.astimezone(timezone.utc) if d else None


def posted_at(item: dict) -> datetime | None:
    st = item.get("status") if isinstance(item.get("status"), dict) else {}
    phase = st.get("publishing_phase") if isinstance(st.get("publishing_phase"), dict) else {}
    return _time(phase.get("publish_time")) or _time(item.get("created_time"))


def fetch_posts(page: dict, want_more=lambda items: False) -> list[dict]:
    """Các video gần nhất của Page. want_more(items): còn video đang tìm mà chưa thấy thì đọc thêm trang sau."""
    out: list[dict] = []
    params = {"fields": FIELDS, "limit": PAGE_SIZE, "access_token": page["token"]}
    for _ in range(MAX_FETCH):
        r = fbgate.request("get", f"{config.graph_url()}/{page['id']}/videos", params=params, timeout=60)
        try:
            data = r.json()
        except ValueError:
            raise RuntimeError(f"phản hồi không phải JSON ({r.status_code})") from None
        err = data.get("error") if isinstance(data, dict) else {"message": "phản hồi lạ"}
        if r.status_code >= 400 or err:
            err = err if isinstance(err, dict) else {}
            msg = config.redact(f"{err.get('message', 'lỗi')} (code {err.get('code')})")
            if err.get("code") in ratelimit.CALL_LIMIT_CODES:
                raise fbgate.RateLimited(msg, max(fbgate.paused(), 1), local=False)
            raise RuntimeError(msg)
        out += [x for x in data.get("data") or [] if isinstance(x, dict) and x.get("id")]
        paging = data.get("paging") or {}
        after = (paging.get("cursors") or {}).get("after")
        if not (paging.get("next") and after) or not want_more(out):
            break
        params = {**params, "after": after}
    return out


def _candidates(page_id: str) -> tuple[list[Path], set[str]]:
    """(video của Page chưa có lịch, ID bài Facebook đã gắn với video khác)."""
    root = config.output_dir()
    folders: list[Path] = []
    if root.exists():
        for ch in sorted(root.iterdir()):
            if ch.is_dir() and not (ch / "video.mp4").exists() and library.owner_of(ch) == page_id:
                folders += [v for v in library.channel_videos(ch)
                            if not (v / "scheduled.json").exists() and not library.is_source(v)]
    used = {str(commenter.read_sched(f).get("video_id") or "") for f in commenter.find_scheduled()}
    return folders, used


def match(page_id: str, folders: list[Path], items: list[dict]) -> dict[Path, dict]:
    """{thư mục: bài Facebook}, chỉ gồm các cặp khớp một-một."""
    pairs: dict[Path, dict] = {}
    linked: set[str] = set()
    by_id = {str(x["id"]): x for x in items}
    rest = []
    for f in folders:
        m = re.search(r"/(?:reel|videos|watch)/(?:[^/?#]+/)?(\d{6,})|[?&]v=(\d{6,})", xpost.read(f)["facebook"]["url"])
        vid = (m.group(1) or m.group(2)) if m else ""
        if vid:   # đã dán link: chỉ tin link, không dò theo nội dung nữa
            if vid in by_id and vid not in linked:
                pairs[f] = by_id[vid]
                linked.add(vid)
        else:
            rest.append(f)
    hits: dict[Path, list[str]] = {}
    keys = {f: (norm(library.build_caption(f, page_id)), norm(xpost.texts(f)["title"])) for f in rest}
    for x in items:
        vid, desc = str(x["id"]), norm(x.get("description"))
        if vid in linked or len(desc) < MIN_KEY:
            continue
        for f, (cap, title) in keys.items():
            if (len(cap) >= MIN_KEY and desc[:PREFIX] == cap[:PREFIX]) or desc == title:
                hits.setdefault(f, []).append(vid)
    owners: dict[str, int] = {}
    for vids in hits.values():
        for v in vids:
            owners[v] = owners.get(v, 0) + 1
    for f, vids in hits.items():
        if len(vids) == 1 and owners[vids[0]] == 1:
            pairs[f] = by_id[vids[0]]
    return pairs


def adopt(folder: Path, page: dict, item: dict, first: bool, now: datetime) -> bool:
    """Ghi scheduled.json cho video đã đăng tay. False nếu bài chưa đăng, thiếu giờ, hoặc video vừa có lịch khác."""
    res = publish.classify(item)
    when = posted_at(item)
    if res["state"] != "published" or when is None or when > now:
        return False
    sched = {
        "video_id": str(item["id"]),
        "scheduled_for": when.astimezone(pages.tz_of(page)).isoformat(),
        "created_at": when.isoformat(),
        "page_id": page["id"],
        "page_name": pages.label(page),
        "kind": "reel" if "/reel/" in res["permalink"] else "video",
        "by_hand": True,
        "adopted_at": now.isoformat(),
    }
    ch = library.channel_of(folder)
    days = library.auto_delete_of(ch)["days"] if ch else library.AUTO_DELETE_DEFAULT_DAYS
    if first and when <= now - timedelta(days=days):
        sched["hold_delete"] = True
    publish.apply(sched, res)
    with commenter._lock:
        if (folder / "scheduled.json").exists():
            return False
        commenter.write_sched(folder, sched)
    try:
        xpost.write(folder, "facebook", "posted", res["permalink"] or None)
    except ValueError:   # link lạ: vẫn ghi trạng thái
        xpost.write(folder, "facebook", "posted")
    return True


def sync_page(page: dict, log, now: datetime | None = None) -> int:
    """Nhận các bài đăng tay của một Page. Trả về số video vừa nhận. Ném RateLimited / RuntimeError / lỗi mạng."""
    now = now or datetime.now(timezone.utc)
    folders, used = _candidates(page["id"])
    if not folders:
        return 0
    marked = {f for f in folders if xpost.read(f)["facebook"]["status"] in xpost.DONE}

    def fresh(items):
        return [x for x in items if str(x["id"]) not in used]

    items = fresh(fetch_posts(page, lambda got: bool(marked - set(match(page["id"], folders, fresh(got))))))
    first = not page.get("hand_sync_at")
    n = held = 0
    for folder, item in match(page["id"], folders, items).items():
        if adopt(folder, page, item, first, now):
            n += 1
            held += bool(commenter.read_sched(folder).get("hold_delete"))
            log(f"Đã đăng tay trên Facebook: {folder.name}")
    if first:
        pages.mark_hand_synced(page["id"], now)
        if held:
            log(f"{held} video đã đăng từ trước quá hạn tự xoá: app giữ lại, bạn xem rồi xoá tay ở mục Video.")
    return n


def tick(log) -> None:
    """Gọi trong vòng lặp nền: mỗi Page đăng tay hỏi Facebook tối đa 15 phút một lần."""
    for page in pages.all_pages():
        if not is_hand_page(page) or not page.get("token") or pages.blocked_until(page):
            continue
        if time.time() - _last.get(page["id"], 0) < SYNC_EVERY:
            continue
        _last[page["id"]] = time.time()
        try:
            sync_page(page, log)
        except fbgate.RateLimited:
            _last.pop(page["id"], None)   # hết lượt gọi: vòng sau thử lại
            return
        except (RuntimeError, requests.RequestException) as exc:
            log(f"Chưa đọc được bài đăng tay của {pages.label(page)}: {config.redact(str(exc))[:200]}")


def check_page(job, page: dict, folders: list[Path]) -> str:
    """Nút Kiểm tra trạng thái của Page đăng tay: nhận bài mới lên, rồi kiểm tra các bài app đã hẹn (nếu có)."""
    _last[page["id"]] = time.time()
    try:
        n = sync_page(page, job.log)
        msg = f"Đã nhận {n} bài đăng tay trên Facebook." if n else "Không có bài đăng tay mới trên Facebook."
    except (fbgate.RateLimited, RuntimeError, requests.RequestException) as exc:
        n, msg = 0, f"Chưa đọc được bài đăng tay: {config.redact(str(exc))[:200]}"
    if folders:
        return msg + " " + commenter.check_many(job, folders)
    job.data = {"checked": n, "total": n, "counts": {"published": n} if n else {}, "overdue": 0, "stopped": False, "limited_minutes": 0}
    return msg


def page_comment(page: dict, video_id: str) -> tuple[bool, str]:
    """(đọc được không, ID comment gốc do chính Page viết): bạn đã tự comment thì app không comment lần nữa."""
    try:
        r = fbgate.request("get", f"{config.graph_url()}/{video_id}/comments", cls="comment",
                           params={"fields": "id,from", "limit": 100, "access_token": page["token"]}, timeout=30)
        data = r.json()
    except (requests.RequestException, ValueError):
        return False, ""
    if r.status_code >= 400 or not isinstance(data, dict) or "error" in data:
        return False, ""
    for c in data.get("data") or []:
        if str((c.get("from") or {}).get("id") or "") == page["id"]:
            return True, str(c.get("id") or "")
    return True, ""
