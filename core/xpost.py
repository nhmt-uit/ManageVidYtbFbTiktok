"""Đăng đa nền tảng: theo dõi YouTube Shorts / TikTok cho video của Page đã bật (đăng tay, app chỉ ghi trạng thái).

Page bật nền tảng nào ở Cài đặt Page (pages.platforms_of). Trạng thái từng video lưu ở xpost.json trong thư mục video:
{"youtube": {"status": "scheduled", "url": "", "at": "<iso>"}, "tiktok": {...}}. Không có = "todo" (chưa đăng).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from . import pages

FILE = "xpost.json"
PLATFORMS = ("facebook", "instagram", "youtube", "tiktok")
LABELS = {"facebook": "Facebook", "instagram": "Instagram", "youtube": "YouTube Shorts", "tiktok": "TikTok"}
STATUSES = ("todo", "scheduled", "posted")
DONE = ("scheduled", "posted")   # đã hẹn trên nền tảng = file đã tải lên, coi như xong (không cần giữ file trong máy)
URL_MAX = 300
YT_TITLE_MAX = 100
COMBO_TAGS = 3          # "Tiêu đề + hashtag": tối đa 3 hashtag, chật quá thì còn 2
TAG_MAX = 30            # hashtag dài hơn thì không đưa vào ô tiêu đề (vẫn còn trong cả bài)
VI = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")   # chữ Trung, Nhật, Hàn
REMIND_AFTER_DAYS = 2   # FB đã đăng quá số ngày này mà còn thiếu nơi khác thì nhắc


def read(folder: Path) -> dict:
    """{nền tảng: {"status", "url", "at"}} cho mọi nền tảng (thiếu = todo)."""
    try:
        raw = json.loads((folder / FILE).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raw = {}
    except (OSError, ValueError):
        raw = {}
    out = {}
    for p in PLATFORMS:
        r = raw.get(p) if isinstance(raw.get(p), dict) else {}
        st = r.get("status") if r.get("status") in STATUSES else "todo"
        out[p] = {"status": st, "url": str(r.get("url") or "")[:URL_MAX], "at": str(r.get("at") or "")}
    return out


def clean_url(url) -> str:
    url = str(url or "").strip()
    if not url:
        return ""
    if len(url) > URL_MAX or not re.match(r"^https://([a-z0-9-]+\.)*(youtube\.com|youtu\.be|tiktok\.com|facebook\.com|fb\.watch|instagram\.com)/\S*$", url, re.I):
        raise ValueError("Link phải là link https của Facebook, Instagram, YouTube hoặc TikTok.")
    return url


def write(folder: Path, platform: str, status: str, url=None) -> dict:
    if platform not in PLATFORMS:
        raise ValueError("Nền tảng không hợp lệ.")
    if status not in STATUSES:
        raise ValueError("Trạng thái không hợp lệ.")
    cur = read(folder)
    entry = cur[platform]
    if url is not None:
        entry["url"] = clean_url(url)
    if status != entry["status"]:
        entry["at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    entry["status"] = status
    if status == "todo":
        entry["url"] = ""
    data = {p: v for p, v in cur.items() if v["status"] != "todo" or v["url"]}
    path = folder / FILE
    if data:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)
    elif path.exists():
        path.unlink()
    return cur


def _sched(folder: Path) -> dict:
    try:
        d = json.loads((folder / "scheduled.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def required(folder: Path, sched: dict | None = None) -> list[str]:
    """Nền tảng phải đăng tay cho video này. Đã hẹn qua app: theo Page đã hẹn (Facebook do lịch lo).
    Chưa hẹn: chỉ khi Page sở hữu thư mục đăng Facebook bằng tay."""
    sched = _sched(folder) if sched is None else sched
    if sched:
        p = pages.resolve(sched)
        return [x for x in pages.platforms_of(p) if x != "facebook"] if p else []
    from . import library
    p = pages.get(library.owner_of_dir(folder))
    plats = pages.platforms_of(p) if p else []
    return plats if "facebook" in plats else []


def missing(folder: Path, sched: dict | None = None) -> list[str]:
    """Nền tảng bắt buộc mà video chưa hẹn / chưa đăng."""
    st = read(folder)
    return [p for p in required(folder, sched) if st[p]["status"] not in DONE]


def blocked_reason(folder: Path) -> str:
    """Không xoá video khi Page bật đa nền tảng mà video chưa đăng đủ (xoá thì mất file để đăng tay)."""
    miss = missing(folder)
    if not miss:
        return ""
    return "Video chưa đánh dấu đã hẹn/đã đăng " + ", ".join(LABELS[p] for p in miss) + ": đăng hoặc hẹn xong rồi đánh dấu ở mục Video trước khi xoá."


# ---------- Nội dung để copy ----------
def text_len(s: str) -> int:
    """Độ dài kiểu ô nhập của trang web (UTF-16): biểu tượng cảm xúc tính 2."""
    return len(s.encode("utf-16-le")) // 2


def shorten(title: str, limit: int) -> str:
    """Rút tiêu đề còn tối đa `limit` ký tự: ưu tiên dừng ở hết câu, rồi hết vế, cuối cùng mới cắt giữa chừng và thêm "…"."""
    if text_len(title) <= limit:
        return title
    for marks, least in ((r"[.!?…。！？](?=\s|$)", 0.4), (r"[,;:，；：](?=\s)|\s[-–|｜]\s", 0.55)):
        ends = [m.start() + (1 if m.group()[0] in "!?…！？" else 0) for m in re.finditer(marks, title)]
        ends = [e for e in ends if limit * least <= text_len(title[:e]) <= limit]
        if ends:
            return title[:ends[-1]].rstrip(" ,;:-–|｜")
    out = title
    while text_len(out) > limit - 1:
        out = out[:-1]
    if " " in out and not title[len(out):].startswith(" "):   # đừng cắt ngang một từ (chữ Trung không có dấu cách thì cắt theo chữ)
        cut = out.rsplit(" ", 1)[0]
        if len(cut) >= len(out) * 0.6:
            out = cut
    return out.rstrip(" ,;:.-–|｜") + "…"


def combo_line(title: str, tags: list[str]) -> str:
    """Tiêu đề + 2 đến 3 hashtag, gọn trong YT_TITLE_MAX ký tự để dán thẳng vào ô tiêu đề."""
    tags = [t for t in tags if len(t) <= TAG_MAX][:COMBO_TAGS]
    for n in range(len(tags), min(len(tags), 2) - 1, -1):
        line = " ".join([x for x in [title, *tags[:n]] if x])
        if text_len(line) <= YT_TITLE_MAX:
            return line
    tail = " ".join(tags[:2])
    return f"{shorten(title, YT_TITLE_MAX - text_len(tail) - 1)} {tail}" if tail else shorten(title, YT_TITLE_MAX)


def texts(folder: Path) -> dict:
    """Tiêu đề (title.txt, không có thì dòng đầu của nội dung đăng; bỏ hashtag), hashtag (tên kênh đứng đầu), cả nội dung,
    và "combo" = tiêu đề + 2 đến 3 hashtag trên một dòng, tối đa YT_TITLE_MAX ký tự, để dán vào ô tiêu đề."""
    from . import library
    caption = library.build_caption(folder)
    tags = list(dict.fromkeys(library.HASHTAG_RE.findall(caption))) or library.file_tags(folder)
    ch = pages.channel_tag(library.page_of_video(folder))
    if ch:
        tags = [ch] + [t for t in tags if t.lower() != ch.lower()]
    # Tiêu đề thật là title.txt (ngắn). Dòng đầu của mô tả thường là cả đoạn dài, lấy nó làm tiêu đề thì nút
    # "Copy tiêu đề + hashtag" ra gần giống "Copy cả bài". Chỉ khi không có title.txt mới lấy dòng đầu nội dung.
    def clean(line: str) -> str:
        return re.sub(r"\s+", " ", library.HASHTAG_RE.sub("", line)).strip()
    title = clean(library._read(folder / "title.txt"))
    first = next((x for x in map(clean, caption.splitlines()) if x), "")
    # Video nước ngoài tải về: title.txt là chữ Trung, còn bài đã viết lại tiếng Việt thì dòng đầu của bài mới là tiêu đề
    if not title or (CJK.search(title) and VI.search(first) and not CJK.search(first)):
        title = first
    combo = combo_line(title, tags)
    return {"title": title, "hashtags": " ".join(tags), "caption": caption, "combo": combo, "combo_len": text_len(combo), "combo_max": YT_TITLE_MAX}


# ---------- Nhắc khi còn thiếu ----------
def overdue_missing(now: datetime | None = None) -> dict:
    """{page_id: [rel...]}: video FB đã đăng quá REMIND_AFTER_DAYS ngày mà còn thiếu nơi khác."""
    from . import config
    from .commenter import _parse
    now = now or datetime.now().astimezone()
    root = config.output_dir()
    out: dict[str, list[str]] = {}
    if not root.exists():
        return out
    from . import library
    for sj in library.video_glob("scheduled.json"):
        folder = sj.parent
        sched = _sched(folder)
        if sched.get("publish_status") != "published":
            continue
        when = _parse(sched.get("scheduled_for") or "")
        if when is None or when > now - timedelta(days=REMIND_AFTER_DAYS):
            continue
        if missing(folder, sched):
            p = pages.resolve(sched)
            out.setdefault(p["id"] if p else "", []).append(folder.relative_to(root).as_posix())
    return out


def alerts(job=None) -> None:
    from . import notify
    for pid, rels in overdue_missing().items():
        p = pages.get(pid)
        name = pages.label(p) if p else "Page"
        msg = f"{len(rels)} video đã lên Facebook hơn {REMIND_AFTER_DAYS} ngày nhưng chưa đánh dấu đã hẹn/đã đăng đủ các nơi khác. Mở mục Video, lọc \"Đăng chưa đủ\"."
        if job:
            job.log(f"Đa nền tảng ({name}): {msg}")
        notify.send(f"Còn đăng thiếu: {name}", msg, key=f"xpost:{pid}", ttl_hours=24)
