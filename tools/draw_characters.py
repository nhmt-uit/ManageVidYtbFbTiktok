#!/usr/bin/env python3
"""Vẽ nhân vật series "Ông bà mình ngày xưa" thành SVG (ông Tư, bà Hai, bé Tí).

Chạy: python3 tools/draw_characters.py  → docs/characters/*.svg
Mỗi nhân vật vẽ bằng hàm nhỏ, tư thế = góc tay + nét mặt, nên thêm tư thế mới rất rẻ.
Nhân vật cao 400px, chân chạm y=400, thân giữa x=100 (viewBox 0 0 200 420).
"""
import math
import os
import sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "characters")
LINE = "#3b2a20"   # màu nét viền
SKIN = "#f2c9a0"
POSES = {
    # (góc tay trái, góc tay phải, nét mặt); góc đo từ thẳng xuống, dương = giơ ra ngoài
    "dung": (12, 12, "smile"),
    "chi_tay": (14, 105, "smile"),
    "ngac_nhien": (150, 150, "open"),
    "ngu_gat": (12, 12, "sleep"),     # nhắm mắt, ngáy (dùng với nghiêng người)
    "suy_nghi": (14, None, "think"),   # tay phải gập, chỉ vào đầu (think_arm)
}


def arm(side, angle, sleeve, hand=SKIN):
    """Một cánh tay (side = -1 trái, +1 phải của người xem), vai ở (100±38, 218)."""
    if angle is None:
        return ""
    sx, sy = 100 + side * 38, 218
    a = math.radians(angle)
    ex, ey = sx + side * 80 * math.sin(a), sy + 80 * math.cos(a)
    return (
        f'<line x1="{sx}" y1="{sy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{LINE}" stroke-width="24" stroke-linecap="round"/>'
        f'<line x1="{sx}" y1="{sy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{sleeve}" stroke-width="16" stroke-linecap="round"/>'
        f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="10" fill="{hand}" stroke="{LINE}" stroke-width="3"/>'
    )


def think_arm(sleeve):
    """Tay phải gập khuỷu, ngón trỏ chỉ vào thái dương. Vẽ sau cùng để nằm trên nón/tóc."""
    sx, sy, kx, ky, hx, hy = 138, 218, 170, 172, 150, 126
    seg = lambda w, c: (f'<polyline points="{sx},{sy} {kx},{ky} {hx},{hy}" fill="none" stroke="{c}" stroke-width="{w}" '
                        f'stroke-linecap="round" stroke-linejoin="round"/>')
    return (seg(24, LINE) + seg(16, sleeve)
            + f'<circle cx="{hx}" cy="{hy}" r="10" fill="{SKIN}" stroke="{LINE}" stroke-width="3"/>'
            + f'<line x1="{hx-4}" y1="{hy-2}" x2="{hx-14}" y2="{hy-5}" stroke="{LINE}" stroke-width="9" stroke-linecap="round"/>'
            + f'<line x1="{hx-4}" y1="{hy-2}" x2="{hx-14}" y2="{hy-5}" stroke="{SKIN}" stroke-width="4" stroke-linecap="round"/>')


def mouth(kind, cheeks=False):
    parts = []
    if kind == "smile":
        parts.append(f'<path d="M86 156 Q100 170 114 156" fill="none" stroke="{LINE}" stroke-width="3.5" stroke-linecap="round"/>')
    elif kind == "open":
        parts.append(f'<ellipse cx="100" cy="160" rx="9" ry="11" fill="#5a1f1f" stroke="{LINE}" stroke-width="3"/>')
        parts.append('<ellipse cx="100" cy="165" rx="5" ry="4" fill="#e0736b"/>')
    elif kind == "think":
        parts.append(f'<path d="M90 160 Q100 156 110 161" fill="none" stroke="{LINE}" stroke-width="3.5" stroke-linecap="round"/>')
    elif kind == "sleep":
        parts.append(f'<ellipse cx="100" cy="160" rx="5" ry="6" fill="#5a1f1f" stroke="{LINE}" stroke-width="2.5"/>')
    if cheeks:
        parts.append('<circle cx="76" cy="152" r="7" fill="#f2a08e" opacity=".55"/><circle cx="124" cy="152" r="7" fill="#f2a08e" opacity=".55"/>')
    return "".join(parts)


def eyes(kind, brow=None):
    y = 136
    if kind == "open":
        e = (f'<circle cx="86" cy="{y}" r="5.5" fill="{LINE}"/><circle cx="114" cy="{y}" r="5.5" fill="{LINE}"/>'
             f'<circle cx="87.5" cy="{y-2}" r="1.8" fill="#fff"/><circle cx="115.5" cy="{y-2}" r="1.8" fill="#fff"/>')
        lift = -6
    elif kind == "think":
        e = (f'<circle cx="87" cy="{y}" r="4.5" fill="{LINE}"/><circle cx="115" cy="{y}" r="4.5" fill="{LINE}"/>')
        lift = -3
    elif kind == "sleep":
        e = (f'<path d="M78 {y} Q86 {y+7} 94 {y}" fill="none" stroke="{LINE}" stroke-width="3.5" stroke-linecap="round"/>'
             f'<path d="M106 {y} Q114 {y+7} 122 {y}" fill="none" stroke="{LINE}" stroke-width="3.5" stroke-linecap="round"/>')
        lift = 2
    else:
        e = f'<circle cx="86" cy="{y}" r="4.5" fill="{LINE}"/><circle cx="114" cy="{y}" r="4.5" fill="{LINE}"/>'
        lift = 0
    b = ""
    if brow:
        b = (f'<path d="M76 {y-12+lift} Q86 {y-17+lift} 95 {y-12+lift}" fill="none" stroke="{brow}" stroke-width="5" stroke-linecap="round"/>'
             f'<path d="M105 {y-12+lift} Q114 {y-17+lift} 124 {y-12+lift}" fill="none" stroke="{brow}" stroke-width="5" stroke-linecap="round"/>')
    return e + b


def base(top, bottom, shoe, la, ra, face_expr, cheeks=False, brow=None, legs="pants", extra_back="", extra_front="", head_extra=""):
    """Thân chung: chân, áo, tay, đầu. Phần riêng từng người truyền qua extra_*."""
    s = [extra_back]
    # chân
    leg_fill = bottom if legs == "pants" else SKIN
    for dx in (-16, 16):
        s.append(f'<rect x="{100+dx-12}" y="305" width="24" height="86" rx="10" fill="{leg_fill}" stroke="{LINE}" stroke-width="3.5"/>')
        s.append(f'<ellipse cx="{100+dx}" cy="392" rx="17" ry="9" fill="{shoe}" stroke="{LINE}" stroke-width="3.5"/>')
    # thân
    s.append(f'<rect x="58" y="195" width="84" height="125" rx="26" fill="{top}" stroke="{LINE}" stroke-width="3.5"/>')
    s.append(arm(-1, la, top))
    s.append(arm(1, ra, top))
    # đầu
    s.append(f'<circle cx="60" cy="140" r="9" fill="{SKIN}" stroke="{LINE}" stroke-width="3"/><circle cx="140" cy="140" r="9" fill="{SKIN}" stroke="{LINE}" stroke-width="3"/>')
    s.append(f'<circle cx="100" cy="135" r="42" fill="{SKIN}" stroke="{LINE}" stroke-width="3.5"/>')
    s.append(eyes(face_expr, brow))
    s.append(mouth(face_expr, cheeks))
    s.append(head_extra)
    s.append(extra_front)
    return "".join(s)


def ong_tu(pose):
    la, ra, ex = POSES[pose]
    ria = (
        # râu + ria trắng
        '<path d="M64 158 Q100 214 136 158 Q100 176 64 158Z" fill="#fff" stroke="#3b2a20" stroke-width="3" stroke-linejoin="round"/>'
        '<ellipse cx="90" cy="151" rx="12" ry="5.5" fill="#fff" stroke="#3b2a20" stroke-width="2.5"/>'
        '<ellipse cx="110" cy="151" rx="12" ry="5.5" fill="#fff" stroke="#3b2a20" stroke-width="2.5"/>'
    )
    non = (
        '<path d="M60 122 Q56 168 90 180 M140 122 Q144 168 110 180" stroke="#a33" stroke-width="3" fill="none"/>'
        f'<path d="M22 116 Q100 144 178 116 L100 44 Z" fill="#ead195" stroke="{LINE}" stroke-width="3.5" stroke-linejoin="round"/>'
        '<path d="M100 44 L60 124 M100 44 L80 130 M100 44 L100 134 M100 44 L120 130 M100 44 L140 124" stroke="#c9a766" stroke-width="2" fill="none"/>'
    )
    khan = ('<rect x="72" y="190" width="56" height="16" rx="8" fill="#c0392b" stroke="#3b2a20" stroke-width="3"/>'
            '<path d="M82 192 v12 M94 192 v12 M106 192 v12 M118 192 v12" stroke="#fff" stroke-width="2.5" opacity=".8"/>')
    # ria đè lên miệng: vẽ ria sau miệng để thấy miệng trong râu → vẽ râu trước
    g = base("#8a5a3c", "#35302c", "#2a2420", la, ra, ex, brow="#fff",
             extra_front=khan, head_extra="")
    # râu nằm giữa mặt và miệng nên chèn sau khi vẽ đầu, rồi vẽ lại miệng
    g = g.replace(mouth(ex), "") + ria + mouth(ex) + non
    # cúc áo bà ba
    g += '<g fill="#e9d7b0" stroke="#3b2a20" stroke-width="1.5">' + "".join(f'<circle cx="100" cy="{y}" r="3.5"/>' for y in (230, 258, 286)) + '</g>'
    if pose == "suy_nghi":
        g += think_arm("#8a5a3c")
    return g


def ba_hai(pose):
    la, ra, ex = POSES[pose]
    toc = '<circle cx="100" cy="78" r="20" fill="#d8d8e0" stroke="#3b2a20" stroke-width="3.5"/>'
    khan = (
        '<path d="M58 132 Q58 84 100 82 Q142 84 142 132 Q124 106 100 106 Q76 106 58 132Z" fill="#c8553d" stroke="#3b2a20" stroke-width="3.5" stroke-linejoin="round"/>'
        '<path d="M128 100 q22 -10 24 8 q-12 6 -24 -8Z" fill="#c8553d" stroke="#3b2a20" stroke-width="3"/>'
        '<path d="M70 96 Q100 86 130 96 M64 110 Q100 98 136 110" stroke="#f3d2c8" stroke-width="2.5" fill="none" opacity=".8"/>'
    )
    ao = '<path d="M100 200 L100 318" stroke="#5c3470" stroke-width="2.5"/>' + "".join(
        f'<circle cx="100" cy="{y}" r="3.2" fill="#f0e0f4" stroke="#3b2a20" stroke-width="1.5"/>' for y in (228, 256, 284))
    nep = f'<path d="M80 124 q6 -3 12 0 M108 124 q6 -3 12 0" stroke="{LINE}" stroke-width="2" fill="none" opacity=".5"/>'  # nếp nhăn trán
    g = base("#7b4a8c", "#3d2f4a", "#2a2420", la, ra, ex, cheeks=True, brow="#b9b9c4", head_extra=nep)
    out = toc + g + khan + ao
    return out + think_arm("#7b4a8c") if pose == "suy_nghi" else out


def be_ti(pose):
    la, ra, ex = POSES[pose]
    # đầu 3 chỏm: một chỏm trên đỉnh, hai chỏm hai bên; phần còn lại cạo trụi
    def chom(x, y, rot):
        return (f'<ellipse cx="{x}" cy="{y}" rx="10" ry="16" transform="rotate({rot} {x} {y})" fill="#241a17" '
                f'stroke="#3b2a20" stroke-width="3"/>')
    toc = chom(100, 88, 0) + chom(66, 100, -35) + chom(134, 100, 35)
    ao_ti = ('<circle cx="100" cy="255" r="14" fill="#fff3b0" opacity=".9"/>'
             '<path d="M100 245 l3 7 7 .6 -5.3 4.6 1.6 7 -6.3 -3.8 -6.3 3.8 1.6 -7 -5.3 -4.6 7 -.6z" fill="#e8a317"/>')
    g = base("#f2c230", "#3a7bd5", "#f4f4f4", la, ra, ex, cheeks=True, brow="#241a17", legs="skin")
    inner = g + toc + ao_ti
    if pose == "suy_nghi":
        inner += think_arm("#f2c230")
    # Tí thấp hơn ông bà: co cả hình theo mặt đất
    return f'<g transform="translate(100,400) scale(0.78) translate(-100,-400)">{inner}</g>'


CAST = [("ong_tu", "Ông Tư", ong_tu), ("ba_hai", "Bà Hai", ba_hai), ("be_ti", "Bé Tí", be_ti)]


def svg_one(draw, pose, bg=True):
    inner = draw(pose)
    bgs = ('<rect width="200" height="420" fill="#bfe0f5"/><rect y="380" width="200" height="40" fill="#8a6a4a"/><rect y="372" width="200" height="12" fill="#8fc46a"/>') if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-30 0 260 420" width="520" height="840">{bgs}{inner}</svg>'


def sheet(cast=None):
    cast = cast or CAST
    cols = list(POSES)
    cw, rh = 270, 450
    w, h = 110 + cw * len(cols), 60 + rh * len(cast)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{w}" height="{h}" fill="#fdf8ee"/>']
    for ci, p in enumerate(cols):
        out.append(f'<text x="{110+ci*cw+cw/2}" y="34" text-anchor="middle" font-size="20" fill="#3b2a20">{ {"dung":"Đứng","chi_tay":"Chỉ tay (giải thích)","ngac_nhien":"Ngạc nhiên","suy_nghi":"Suy nghĩ","ngu_gat":"Ngủ gật"}[p] }</text>')
    for ri, (key, name, draw) in enumerate(cast):
        y0 = 60 + ri * rh
        out.append(f'<rect x="0" y="{y0}" width="{w}" height="{rh}" fill="{"#fdf8ee" if ri%2==0 else "#f6efde"}"/>')
        out.append(f'<text x="14" y="{y0+rh/2}" font-size="22" fill="#3b2a20" font-weight="700">{name}</text>')
        for ci, p in enumerate(cols):
            x0 = 110 + ci * cw
            out.append(f'<g transform="translate({x0+5},{y0+10})">'
                       f'<rect width="260" height="420" fill="#bfe0f5" rx="10"/><rect y="372" width="260" height="12" fill="#8fc46a"/><rect y="384" width="260" height="36" fill="#8a6a4a"/>'
                       f'<g transform="translate(30,0)">{draw(p)}</g></g>')
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for key, name, draw in CAST:
        for p in POSES:
            with open(os.path.join(OUT, f"{key}_{p}.svg"), "w") as f:
                f.write(svg_one(draw, p, bg=False))
    with open(os.path.join(OUT, "sheet.svg"), "w") as f:
        f.write(sheet())
    for c in CAST:
        with open(os.path.join(OUT, f"sheet_{c[0]}.svg"), "w") as f:
            f.write(sheet([c]))
    print("ok", OUT)
