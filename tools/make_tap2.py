#!/usr/bin/env python3
"""Tập 2 "Ông bà mình ngày xưa": dưa hành (~50 giây, 9:16, giọng Thiện Minh, cảnh ban ngày).

Chạy: python3 tools/make_tap2.py          → docs/scenes/tap2/tap2.mp4 (+ tap2.html)
      python3 tools/make_tap2.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap2/voice/T1..T12.wav (tools/vieneu_worker.py; T12 = "Nhớ ngày" cắt từ "Nhớ ngày xưa").
Dùng lại khung HTML/JS của make_scene_banh_chung_dem.py (nhà, trời, nhân vật, ấm nước, phụ đề), ẩn bếp/nồi,
thêm: rá hành, hũ dưa (nước dâng, đường rơi, nắp, thanh tre), kính lúp vi khuẩn + lịch ngày, thẻ độ mặn,
mâm bánh chưng, đũa, thẻ bình chọn dưa hành / củ kiệu, vòng lặp (hết "Nhớ ngày" nối sang "Xưa").
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_scene_banh_chung_dem as m  # noqa: E402

W, H, FPS, GROUND = m.W, m.H, 30, m.GROUND
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "docs", "scenes", "tap2")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, cứ giáp Tết,", "bà lại ngồi bóc", "một rá hành củ", "ngoài hiên"]),
    ("T2", ["Tí vừa phụ bà,", "vừa lau nước mắt:", "Hành cay xè thế này,", "sao muối vài ngày", "lại chua giòn", "vậy bà?"]),
    ("T3", ["Bà cười,", "bà pha nước muối,", "đổ ngập hành,", "thêm chút đường", "rồi để đó"]),
    ("T4", ["Còn lại là việc của", "những vi khuẩn", "có lợi, nhỏ xíu"]),
    ("T5", ["Chúng ăn đường", "trong hành,", "rồi nhả ra", "axit lactic.", "Axit đó chính", "là vị chua."]),
    ("T6", ["Pha muối", "cũng quan trọng:", "ít mặn thì", "vi khuẩn có hại", "sinh sôi,", "mà mặn quá thì", "vi khuẩn có lợi", "cũng không", "làm việc được"]),
    ("T7", ["Hành cần phải", "ngâm chìm trong nước,", "nên bà lấy", "một thanh tre", "đè lên"]),
    ("T8", ["Chừng 3–4 ngày,", "hành vừa chua", "vừa giòn"]),
    ("T9", ["Ăn cùng với", "bánh chưng,", "vị chua hoà hợp", "với vị nếp,", "vị béo của", "thịt mỡ"]),
    ("T10", ["Có điều phải lưu ý.", "Khi lấy hành ra chén,", "nhớ gắp bằng", "đũa sạch,", "để hành khỏi", "nổi váng"]),
    ("T11", ["Dịp Tết này,", "nhà bạn muối", "dưa hành chua mặn,", "hay thích món", "củ kiệu chua ngọt hơn?"]),
    ("T12", ["Nhớ ngày..."]),
]
GAPS = {"T2": 0.45, "T12": 0.2}  # khoảng nghỉ trước câu (mặc định 0.55)

D = {i: m._dur(os.path.join(VDIR, f"{i}.wav")) for i, _ in LINES}
S, E = {}, {}
t = 0.35
for i, _ in LINES:
    t += GAPS.get(i, 0.55) if i != "T1" else 0
    S[i], E[i] = round(t, 3), round(t + D[i], 3)
    t = E[i]
END = round(t + 0.7, 2)
DUR = END
s = lambda i, d=0.0: round(S[i] + d, 3)  # noqa: E731
e = lambda i, d=0.0: round(E[i] + d, 3)  # noqa: E731


def silences(path):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "silencedetect=n=-38dB:d=0.1", "-f", "null", "-"], capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    du = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr)]
    return [a + b / 2 for a, b in zip(st, du) if 0.15 < a + b / 2 < 1e9]


SUBS = []
for lid, chunks in LINES:
    d = D[lid]
    sil = [x for x in silences(os.path.join(VDIR, f"{lid}.wav")) if x < d - 0.15]
    w = [len(c) for c in chunks]
    cuts = []
    for k in range(len(chunks) - 1):
        guess = d * sum(w[: k + 1]) / sum(w)
        near = [x for x in sil if abs(x - guess) < 0.3 and (not cuts or x > cuts[-1] + 0.2)]
        cuts.append(min(near, key=lambda x: abs(x - guess)) if near else guess)
    edges = [0.0] + cuts + [d]
    for k, c in enumerate(chunks):
        SUBS.append((round(S[lid] + edges[k], 3), round(S[lid] + edges[k + 1], 3), c))


def ch(prefix):
    """Giây bắt đầu của cụm phụ đề mở đầu bằng prefix."""
    return [a for a, b, c in SUBS if c.startswith(prefix)][0]


CFG = dict(
    jarIn=s("T3", -0.1), pnuoc=ch("bà pha nước muối"), pduong=ch("thêm chút đường"), pde=ch("rồi để đó"),
    tears=[s("T2", 0.3), e("T2", 0.2)], lensV=[s("T4"), e("T5", 0.3)], eat=ch("Chúng ăn"), acid=ch("rồi nhả ra"), acidtxt=ch("axit lactic"), chua=ch("là vị chua"),
    salt=[s("T6", 0.1), e("T6", 0.35)], salt1=ch("ít mặn"), salt3=ch("mà mặn quá"), salt2=e("T6", -0.9),
    stick=ch("một thanh tre"), lensD=[s("T8"), e("T8", 0.3)],
    plate=s("T9", 0.2), reset=s("T12", -0.1),
    chop=ch("nhớ gắp bằng"), chopTxt=ch("đũa sạch"), film=ch("để hành khỏi"), chopOut=e("T10", 0.3),
    poll=[s("T11", 0.3), s("T12", 0.05)], pollA=ch("dưa hành chua mặn"), pollB=ch("củ kiệu chua ngọt"),
    follow=[[s("T7", 0.2), s("T7", 2.7)], [s("T11", 0.3), END]],
)

GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "XƯA, GIÁP TẾT", *GOLD, "BÀ BÓC", "HÀNH CỦ"),
    (s("T2"), "CAY → CHUA GIÒN?", *RED, "TÍ HỎI", "SAO VẬY?"),
    (s("T3"), "NƯỚC MUỐI + ĐƯỜNG", *GRN, "NGÂM", "NGẬP HÀNH"),
    (s("T4"), "VI KHUẨN CÓ LỢI", *BLUE, "NHỎ XÍU", "VI KHUẨN"),
    (s("T5"), "ĂN ĐƯỜNG → CHUA", *ORG, "NHẢ RA", "AXIT"),
    (s("T6"), "MẶN VỪA THÔI", *GOLD, "NƯỚC MUỐI", "VỪA MẶN"),
    (s("T7"), "PHẢI NGẬP NƯỚC", *BLUE, "THANH TRE", "ĐÈ HÀNH"),
    (s("T8"), "3–4 NGÀY", *GRN, "CHỜ", "3–4 NGÀY"),
    (s("T9"), "ĂN VỚI BÁNH CHƯNG", *ORG, "TẾT", "BÁNH CHƯNG"),
    (s("T10"), "ĐŨA SẠCH NHÉ", *RED, "LƯU Ý", "ĐŨA SẠCH"),
    (s("T11"), "HÀNH HAY KIỆU?", *GRN, "TẾT NÀY", "BẠN CHỌN?"),
    (s("T12"), "NHỚ NGÀY...", *GOLD, "XƯA", "ƠI"),
]


def hide(tm, x): return [(tm, x, "dung", -1, 0)]


CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (s("T3", 0.6), 230, "chi_tay", 1, 1), (CFG["pde"], 230, "dung", 1, 1),
           (round(CFG["stick"] - 0.3, 3), 230, "chi_tay", 1, 1), (e("T7"), 230, "dung", 1, 1),
           (s("T10"), 230, "chi_tay", 1, 1), (e("T10"), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (e("T2"), 120, "dung", 1, 1)],
    "ong": [(0, 960, "dung", -1, 0), (s("T9", -0.7), 960, "dung", -1, 1), (s("T9", 0.4), 625, "chi_tay", -1, 1),
            (e("T9"), 625, "dung", -1, 1), (s("T12", -0.4), 625, "dung", -1, 1), (s("T12", 0.6), 960, "dung", 1, 1)]
           + hide(s("T12", 0.61), 960),
}
DAY = ("#8fc8ee", "#fde0b0")
SKY = [(0, *DAY), (END, *DAY)]
NIGHT = [(0, 0.0), (END, 0.0)]
KETTLE = (CFG["pnuoc"], CFG["pduong"] - 0.05)
SUN = (-3.0, 1e6)

PROPS_SVG = r'''
<g id="basket" transform="translate(360,800)">
 <ellipse cx="0" cy="-1" rx="70" ry="9" fill="#3b2a20" opacity=".15"/>
 <g id="bon"></g>
 <path d="M-62 -42 Q-62 0 -40 0 H40 Q62 0 62 -42Z" fill="#d9a85b" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <path d="M-58 -28H58M-52 -14H52" stroke="#a9772f" stroke-width="3"/>
 <path d="M-64 -42H64" stroke="#3b2a20" stroke-width="6" stroke-linecap="round"/>
</g>
<g id="jar" transform="translate(446,800)">
 <ellipse cx="0" cy="0" rx="64" ry="9" fill="#3b2a20" opacity=".15"/>
 <clipPath id="jarclip"><rect x="-50" y="-156" width="100" height="152" rx="18"/></clipPath>
 <rect x="-52" y="-160" width="104" height="160" rx="20" fill="#eaf7fc" fill-opacity=".55"/>
 <g clip-path="url(#jarclip)">
  <rect id="jwater" x="-60" y="-8" width="120" height="0" fill="#a9dcf0" opacity=".8"/>
  <g id="jon"></g><g id="jtop"></g>
  <g id="jsugar"></g>
 </g>
 <rect x="-52" y="-160" width="104" height="160" rx="20" fill="none" stroke="#3b2a20" stroke-width="5"/>
 <path d="M-40 -136 V-40" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".7"/>
 <g id="jstick"><rect x="-64" y="-5" width="128" height="10" rx="5" fill="#c9a24a" stroke="#3b2a20" stroke-width="3"/><path d="M-34 -5v10M26 -5v10" stroke="#8a6a1f" stroke-width="3"/></g>
 <g id="jlid" transform="translate(0,-160)"><rect x="-48" y="-16" width="96" height="16" rx="6" fill="#aab3bd" stroke="#3b2a20" stroke-width="4"/><rect x="-10" y="-26" width="20" height="12" rx="5" fill="#8c95a1" stroke="#3b2a20" stroke-width="4"/></g>
 <g id="jfilm" style="display:none"><ellipse cx="0" cy="-128" rx="40" ry="8" fill="#fff" stroke="#b9c4cc" stroke-width="3"/><ellipse cx="-10" cy="-130" rx="12" ry="3" fill="#e4ebef"/></g>
</g>
<g id="plate" transform="translate(520,800)" style="display:none">
 <ellipse cx="0" cy="-2" rx="80" ry="13" fill="#c98a3d" stroke="#3b2a20" stroke-width="4"/>
 <g transform="translate(-28,-12)"><rect x="-30" y="-52" width="60" height="52" rx="6" fill="#4f9c3f" stroke="#3b2a20" stroke-width="4"/><path d="M-30 -26H30M0 -52V0" stroke="#e9f3d0" stroke-width="3"/></g>
 <g transform="translate(38,-12)"><path d="M-26 -26 Q-26 2 0 2 Q26 2 26 -26Z" fill="#fffbe8" stroke="#3b2a20" stroke-width="4"/>
  <g fill="#fdf3dc" stroke="#3b2a20" stroke-width="2.5"><ellipse cx="-12" cy="-31" rx="9" ry="11"/><ellipse cx="2" cy="-35" rx="9" ry="11"/><ellipse cx="14" cy="-30" rx="9" ry="11"/></g></g>
</g>
'''

EXTRA_SVG = r'''
<g id="lensg" transform="translate(400,430)" style="display:none">
 <line x1="100" y1="100" x2="190" y2="190" stroke="#3b2a20" stroke-width="30" stroke-linecap="round"/>
 <line x1="100" y1="100" x2="190" y2="190" stroke="#c98a3d" stroke-width="20" stroke-linecap="round"/>
 <circle r="140" fill="#cfe8f7"/>
 <g clip-path="url(#lens)">
  <g id="lensV">
   <rect x="-150" y="-150" width="300" height="300" fill="#f6ecc4"/>
   <ellipse cx="-90" cy="-110" rx="70" ry="50" fill="#fdf3dc" opacity=".7"/><ellipse cx="100" cy="100" rx="80" ry="55" fill="#fdf3dc" opacity=".7"/>
   <g id="lv_cubes"></g><g id="lv_drops"></g><g id="lv_bact"></g>
   <text id="lv_txt" y="104" text-anchor="middle" font-size="21" font-weight="900" fill="#d94b3a" stroke="#fff" stroke-width="6" paint-order="stroke" style="display:none">AXIT LACTIC</text>
   <text id="lv_lemon" y="-62" text-anchor="middle" font-size="72" style="display:none">🍋</text>
  </g>
  <g id="lensD" style="display:none">
   <rect x="-150" y="-150" width="300" height="300" fill="#dff0f8"/>
   <rect x="-72" y="-96" width="144" height="170" rx="14" fill="#fffbe8" stroke="#3b2a20" stroke-width="5"/>
   <path d="M-72 -80 Q-72 -96 -56 -96 H56 Q72 -96 72 -80 V-52 H-72Z" fill="#d94b3a" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
   <text y="-64" text-anchor="middle" font-size="26" font-weight="900" fill="#fff">NGÀY</text>
   <text id="ld_num" y="46" text-anchor="middle" font-size="108" font-weight="900" fill="#3b2a20">1</text>
   <text id="ld_spark" x="82" y="-70" font-size="48" style="display:none">✨</text>
  </g>
 </g>
 <circle r="140" fill="none" stroke="#c98a3d" stroke-width="14"/><circle r="140" fill="none" stroke="#3b2a20" stroke-width="4"/>
</g>
<g id="tears" style="display:none"><path id="tr0" d="M0 -7 Q7 3 0 7 Q-7 3 0 -7Z" fill="#6ec6ff" stroke="#3b2a20" stroke-width="1.5"/><path id="tr1" d="M0 -7 Q7 3 0 7 Q-7 3 0 -7Z" fill="#6ec6ff" stroke="#3b2a20" stroke-width="1.5"/></g>
<g id="salt" transform="translate(360,590)" style="display:none"></g>
<g id="chop" style="display:none">
 <g stroke-linecap="round"><line x1="522" y1="548" x2="460" y2="692" stroke="#3b2a20" stroke-width="12"/><line x1="536" y1="552" x2="472" y2="694" stroke="#3b2a20" stroke-width="12"/>
 <line x1="522" y1="548" x2="460" y2="692" stroke="#e3b866" stroke-width="7"/><line x1="536" y1="552" x2="472" y2="694" stroke="#e3b866" stroke-width="7"/></g>
</g>
<g id="chopfx" style="display:none"><text x="552" y="560" font-size="52">✨</text><text x="500" y="520" font-size="56" fill="#2fa84f" stroke="#fff" stroke-width="7" paint-order="stroke" font-weight="900">✔</text></g>
<text id="filmx" x="446" y="690" text-anchor="middle" font-size="70" fill="#e8402f" stroke="#fff" stroke-width="8" paint-order="stroke" font-weight="900" style="display:none">✖</text>
<g id="poll" transform="translate(360,590)" style="display:none"></g>
<text id="follow" x="360" y="1195" text-anchor="middle" font-size="34" fill="#fff" stroke="#3b2a20" stroke-width="8" paint-order="stroke" style="display:none">Theo dõi để xem tập sau</text>
'''

EXTRA_JS = r'''
const SUN=__SUN__, CFG=__CFG__;
function frame(t){frame0(t);extra(t);}
const clamp=x=>Math.min(1,Math.max(0,x));
const lerpK=(L,t)=>{let i=0;while(i<L.length-1&&t>=L[i+1][0])i++;if(i>=L.length-1)return L[i][1];const a=L[i],b=L[i+1],u=clamp((t-a[0])/(b[0]-a[0]));return a[1]+(b[1]-a[1])*u};
const mk=(parent,html,tf)=>{const g=document.createElementNS(NS,"g");if(tf)g.setAttribute("transform",tf);g.innerHTML=html;parent.appendChild(g);return g;};
const onion=(r)=>'<ellipse class="jo" rx="'+(15*r)+'" ry="'+(17*r)+'" fill="#fdf3dc" stroke="#3b2a20" stroke-width="3"/><path d="M-3 '+(-15*r)+' Q0 '+(-27*r)+' 4 '+(-16*r)+'" stroke="#6fb34a" stroke-width="4" fill="none" stroke-linecap="round"/>';
// rá hành: 9 củ
const BON=[[-40,-50],[-20,-50],[0,-50],[20,-50],[40,-50],[-30,-66],[-10,-68],[10,-66],[30,-64]];
const bon=BON.map((p,i)=>mk($("bon"),onion(0.9),"translate("+p[0]+","+p[1]+")"));
// hũ dưa: 3 hàng củ + hàng nổi
[[-26,-26],[0,-26],[26,-26],[-26,-58],[0,-58],[26,-58],[-26,-90],[0,-90],[26,-90]].forEach(p=>mk($("jon"),onion(0.95),"translate("+p[0]+","+p[1]+")"));
const jtop=[-26,0,26].map(x=>mk($("jtop"),onion(0.95),"translate("+x+",0)"));
for(let i=0;i<9;i++){mk($("jsugar"),'<rect x="-4" y="-4" width="8" height="8" fill="#fff" stroke="#9aa1ab" stroke-width="1.5"/>').id="sg"+i;}
// kính lúp V: vi khuẩn, đường, giọt chua
const BP=[[-70,-50],[60,-60],[-30,45],[75,30],[-85,55]], CP=[[-22,-12],[26,6],[0,-48],[-46,26]];
BP.forEach((p,i)=>{mk($("lv_bact"),'<rect x="-22" y="-11" width="44" height="22" rx="11" fill="#7ed36b" stroke="#3b2a20" stroke-width="3"/><circle cx="-7" cy="-2" r="2.8" fill="#3b2a20"/><circle cx="7" cy="-2" r="2.8" fill="#3b2a20"/><path d="M-6 4 Q0 10 6 4" stroke="#3b2a20" stroke-width="2.5" fill="none" stroke-linecap="round"/>').id="lvb"+i;});
CP.forEach((p,i)=>{mk($("lv_cubes"),'<rect x="-13" y="-13" width="26" height="26" rx="4" fill="#fff" stroke="#3b2a20" stroke-width="3"/><path d="M-6 -3L6 -3" stroke="#cfd8dc" stroke-width="2"/>').id="lvc"+i;});
for(let i=0;i<7;i++){mk($("lv_drops"),'<circle r="10" fill="#ffe45e" stroke="#3b2a20" stroke-width="3"/><circle cx="-3" cy="-3" r="3" fill="#fff" opacity=".8"/>').id="lvd"+i;}
// thẻ độ mặn
const bad=(x)=>{let sp="";for(let k=0;k<10;k++){const a=k*Math.PI/5;sp+='<line x1="'+(Math.cos(a)*30)+'" y1="'+(Math.sin(a)*30)+'" x2="'+(Math.cos(a)*43)+'" y2="'+(Math.sin(a)*43)+'" stroke="#3b2a20" stroke-width="6" stroke-linecap="round"/>';}
 return '<g transform="translate('+x+',-5) scale(1.25)">'+sp+'<circle r="31" fill="#b07ad8" stroke="#3b2a20" stroke-width="4"/><circle cx="-11" cy="-4" r="4" fill="#fff"/><circle cx="11" cy="-4" r="4" fill="#fff"/><circle cx="-11" cy="-3" r="2" fill="#3b2a20"/><circle cx="11" cy="-3" r="2" fill="#3b2a20"/><path d="M-19 -15 L-5 -9M19 -15 L5 -9" stroke="#3b2a20" stroke-width="3.5" stroke-linecap="round"/><path d="M-9 13 Q0 5 9 13" stroke="#3b2a20" stroke-width="3.5" fill="none" stroke-linecap="round"/></g>';};
const good=(x,sleep)=>'<g transform="translate('+x+',-5) scale(1.6)"><rect x="-22" y="-12" width="44" height="24" rx="12" fill="#7ed36b" stroke="#3b2a20" stroke-width="3"/>'+(sleep?'<path d="M-12 -2 Q-7 2 -2 -2M2 -2 Q7 2 12 -2" stroke="#3b2a20" stroke-width="2.5" fill="none" stroke-linecap="round"/><path d="M-5 6 H5" stroke="#3b2a20" stroke-width="2.5" stroke-linecap="round"/>':'<circle cx="-7" cy="-2" r="2.8" fill="#3b2a20"/><circle cx="7" cy="-2" r="2.8" fill="#3b2a20"/><path d="M-6 4 Q0 10 6 4" stroke="#3b2a20" stroke-width="2.5" fill="none" stroke-linecap="round"/>')+'</g>'+(sleep?'<text x="'+(x+40)+'" y="-36" font-size="34" font-weight="900" fill="#fff" stroke="#3b2a20" stroke-width="6" paint-order="stroke">Zz</text>':'');
(function(){const p=$("salt");let h='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/><text y="-160" text-anchor="middle" font-size="40" fill="#d94b3a" font-weight="900">ĐỘ MẶN CỦA NƯỚC</text>';
 const cols=[["ÍT MẶN","#ff8a7a",bad(0),"xấu sinh sôi","✖","#e8402f"],["VỪA","#8be07a",good(0,false),"tốt làm việc","✔","#2fa84f"],["MẶN QUÁ","#9ec5ff",good(0,true),"tốt ngủ gục","✖","#e8402f"]];
 cols.forEach((c,i)=>{const x=(i-1)*205;h+='<g id="sc'+i+'" transform="translate('+x+',0)"><rect x="-90" y="-125" width="180" height="46" rx="23" fill="'+c[1]+'" stroke="#3b2a20" stroke-width="4"/><text y="-91" text-anchor="middle" font-size="25" fill="#3b2a20" font-weight="900">'+c[0]+'</text>'+c[2]+'<text y="92" text-anchor="middle" font-size="23" fill="#3b2a20" font-weight="900">'+c[3]+'</text><text y="165" text-anchor="middle" font-size="58" fill="'+c[5]+'" stroke="#fff" stroke-width="7" paint-order="stroke" font-weight="900">'+c[4]+'</text></g>';});
 p.innerHTML=h;})();
// thẻ bình chọn
(function(){const p=$("poll");
 let h='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/><text y="-160" text-anchor="middle" font-size="42" fill="#d94b3a" font-weight="900">NHÀ BẠN CHỌN GÌ?</text>';
 [["DƯA HÀNH","chua mặn","#ffcf40",-150,'<ellipse rx="34" ry="38" fill="#fdf3dc" stroke="#3b2a20" stroke-width="4"/><path d="M-6 -34 Q0 -58 8 -36" stroke="#6fb34a" stroke-width="6" fill="none" stroke-linecap="round"/>'],
  ["CỦ KIỆU","chua ngọt","#9ec5ff",150,'<path d="M0 -52 Q30 -10 22 30 Q0 46 -22 30 Q-30 -10 0 -52Z" fill="#fdf3dc" stroke="#3b2a20" stroke-width="4"/><path d="M-4 -50 Q0 -70 6 -52" stroke="#6fb34a" stroke-width="6" fill="none" stroke-linecap="round"/>']].forEach((c,i)=>{
  h+='<g id="pc'+i+'" transform="translate('+c[3]+',20)"><rect x="-125" y="-110" width="250" height="250" rx="22" fill="'+c[2]+'" stroke="#3b2a20" stroke-width="5"/><g transform="translate(0,-20)">'+c[4]+'</g><text y="62" text-anchor="middle" font-size="33" fill="#3b2a20" font-weight="900">'+c[0]+'</text><text y="104" text-anchor="middle" font-size="27" fill="#3b2a20" font-weight="900">'+c[1]+'</text></g>';});
 p.innerHTML=h;})();
const lensTf=(t,w)=>{const p=pop(t,w[0],0.4),o=Math.min(1,(w[1]-t)/0.25);return "translate(400,430) scale("+Math.max(0.01,p*Math.min(1,o))+")";};
function extra(t){
 $("stove").style.display="none";$("glowc").style.display="none";
 $("stream").setAttribute("d","M444 448 Q440 550 446 664");
 // nước mắt Tí vì cay (suốt câu hỏi)
 const tv=t>=CFG.tears[0]&&t<CFG.tears[1];$("tears").style.display=tv?"":"none";
 if(tv){[108,130].forEach((x,k)=>{const ph=((t*1.4+k*0.5)%1);$("tr"+k).setAttribute("transform","translate("+x+","+(634+ph*40)+")");$("tr"+k).setAttribute("opacity",Math.min(1,(1-ph)*1.6)*Math.min(1,(t-CFG.tears[0])/0.3));});}
 // rá hành: số củ giảm dần, cuối video đầy lại cho khớp lúc mở đầu
 const nb=t>=CFG.reset?9:Math.round(9-6*clamp(t/CFG.pnuoc));bon.forEach((g,i)=>g.style.display=i<nb?"":"none");
 // hũ dưa
 const jin=t>=CFG.jarIn&&t<CFG.reset;const jar=$("jar");jar.style.display=jin?"":"none";
 if(jin){const sc=Math.max(0.01,pop(t,CFG.jarIn,0.4)*Math.min(1,(CFG.reset+0.1-t)/0.2));jar.setAttribute("transform","translate(446,800) scale("+sc+")");
  const wl=clamp((t-CFG.pnuoc)/(CFG.pduong-0.05-CFG.pnuoc));const hh=118*wl;$("jwater").setAttribute("y",-8-hh);$("jwater").setAttribute("height",hh+8);
  // đường rơi
  for(let i=0;i<9;i++){const st=CFG.pduong+i*0.09,ph=(t-st)/0.5,el=$("sg"+i);if(ph>0&&ph<1){el.style.display="";el.setAttribute("transform","translate("+(-24+i*6)+","+(-250+ph*190)+")");}else el.style.display="none";}
  // nắp
  const lid=t>=CFG.pde&&t<CFG.stick-0.25;$("jlid").style.display=lid?"":"none";if(lid)$("jlid").setAttribute("transform","translate(0,"+(-160-(1-pop(t,CFG.pde,0.3))*40)+")");
  // thanh tre đè hành
  const sp=pop(t,CFG.stick,0.45);const sy=-135-(1-Math.min(1,sp))*110;$("jstick").style.display=t>=CFG.stick-0.05?"":"none";$("jstick").setAttribute("transform","translate(0,"+sy+")");
  const pressed=t>=CFG.stick?Math.min(1,sp):0;jtop.forEach((g,i)=>g.setAttribute("transform","translate("+[-26,0,26][i]+","+(-140+24*pressed+Math.sin(t*3+i)*(1-pressed)*2)+")"));
  jtop.forEach(g=>g.style.display=(t>=CFG.pduong-0.4)?"":"none");
  // màu củ chuyển vàng ngà theo ngày
  const du=clamp((t-CFG.lensD[0])/(CFG.lensD[1]-CFG.lensD[0]));const col=mix("#fdf3dc","#f3d58a",du);document.querySelectorAll("#jar .jo").forEach(el=>el.setAttribute("fill",col));
  // váng + dấu X
  const fv=t>=CFG.film&&t<CFG.chopOut+0.3;$("jfilm").style.display=fv?"":"none";$("filmx").style.display=fv?"":"none";
  if(fv){const fp=pop(t,CFG.film,0.35);$("jfilm").setAttribute("transform","scale("+Math.max(0.01,fp)+")");$("filmx").setAttribute("opacity",Math.min(1,fp));}
 }
 // mâm bánh chưng
 const pv=t>=CFG.plate&&t<CFG.reset;$("plate").style.display=pv?"":"none";if(pv)$("plate").setAttribute("transform","translate(520,800) scale("+Math.max(0.01,pop(t,CFG.plate,0.35))+")");
 // đũa
 const cv=t>=CFG.chop&&t<CFG.chopOut;$("chop").style.display=cv?"":"none";if(cv){const cp=Math.min(1,pop(t,CFG.chop,0.5));$("chop").setAttribute("transform","translate(0,"+(-170*(1-cp))+")");}
 const cf=t>=CFG.chopTxt&&t<CFG.chopOut;$("chopfx").style.display=cf?"":"none";if(cf)$("chopfx").setAttribute("opacity",Math.min(1,pop(t,CFG.chopTxt,0.3)));
 // kính lúp V / D
 const inV=t>=CFG.lensV[0]&&t<CFG.lensV[1],inD=t>=CFG.lensD[0]&&t<CFG.lensD[1];
 const lg=$("lensg");lg.style.display=(inV||inD)?"":"none";
 if(inV||inD){lg.setAttribute("transform",lensTf(t,inV?CFG.lensV:CFG.lensD));$("lensV").style.display=inV?"":"none";$("lensD").style.display=inD?"":"none";}
 if(inV){const ue=clamp((t-CFG.eat)/0.8),uc=clamp((t-CFG.eat-0.4)/(CFG.acid-CFG.eat+0.1));
  BP.forEach((p,i)=>{const c=CP[i%4],tx=c[0]+(i<4?-30:30),ty=c[1]+(i<4?-6:10),wx=p[0]+Math.sin(t*2+i)*14,wy=p[1]+Math.cos(t*1.7+i)*10;
   const x=wx+(tx+Math.sin(t*9+i)*3-wx)*ue,y=wy+(ty-wy)*ue,sc=1+0.12*Math.sin(t*9+i)*ue;
   $("lvb"+i).setAttribute("transform","translate("+x+","+y+") rotate("+(Math.sin(t*3+i)*12)+") scale("+(1.3*pop(t,CFG.lensV[0]+0.25+i*0.08,0.3)*sc)+")");});
  CP.forEach((c,i)=>$("lvc"+i).setAttribute("transform","translate("+c[0]+","+c[1]+") scale("+Math.max(0.001,1.3*(1-uc)*pop(t,CFG.lensV[0]+0.2,0.3))+")"));
  for(let i=0;i<7;i++){const ph=clamp((t-CFG.acid)/0.4),rise=((t-CFG.acid)*0.35+i/7)%1,el=$("lvd"+i);el.style.display=t>=CFG.acid?"":"none";
   el.setAttribute("transform","translate("+(-100+i*33+Math.sin(t*2+i)*6)+","+(70-rise*140)+") scale("+ph+")");}
  $("lv_txt").style.display=t>=CFG.acidtxt?"":"none";if(t>=CFG.acidtxt)$("lv_txt").setAttribute("transform","scale("+Math.max(0.01,pop(t,CFG.acidtxt,0.3))+")");
  $("lv_lemon").style.display=t>=CFG.chua?"":"none";if(t>=CFG.chua)$("lv_lemon").setAttribute("transform","translate(0,"+(-Math.sin(t*6)*3)+") scale("+Math.max(0.01,pop(t,CFG.chua,0.35))+")");}
 if(inD){const u=clamp((t-CFG.lensD[0])/(CFG.lensD[1]-CFG.lensD[0]-0.5));$("ld_num").textContent=String(Math.min(4,1+Math.floor(u*4)));
  $("ld_spark").style.display=u>=1?"":"none";if(u>=1)$("ld_spark").setAttribute("transform","scale("+pop(t,CFG.lensD[1]-0.5,0.3)+")");}
 // thẻ độ mặn
 const sv=t>=CFG.salt[0]&&t<CFG.salt[1];const sl=$("salt");sl.style.display=sv?"":"none";
 if(sv){const so=Math.min(1,(CFG.salt[1]-t)/0.25),spp=pop(t,CFG.salt[0],0.4);sl.setAttribute("transform","translate(360,590) scale("+Math.max(0.01,spp*so)+")");
  [CFG.salt1,CFG.salt2,CFG.salt3].forEach((tm,i)=>{const k=[0,1,2][i];$("sc"+(i==0?0:i==1?1:2)).setAttribute("opacity",clamp((t-tm)/0.25));});}
 // thẻ bình chọn + theo dõi
 const pl=$("poll"),pvv=t>=CFG.poll[0]&&t<CFG.poll[1];pl.style.display=pvv?"":"none";
 if(pvv){const po=Math.min(1,(CFG.poll[1]-t)/0.25),pp=pop(t,CFG.poll[0],0.4);pl.setAttribute("transform","translate(360,590) scale("+Math.max(0.01,pp*po)+")");
  $("pc0").setAttribute("opacity",clamp((t-CFG.pollA)/0.25));$("pc1").setAttribute("opacity",clamp((t-CFG.pollB)/0.25));}
 let fo=0;CFG.follow.forEach(w=>{if(t>=w[0]&&t<w[1])fo=Math.min(1,(t-w[0])/0.3)*Math.min(1,Math.max(0,(w[1]-t)/0.3));});
 $("follow").style.display=fo>0?"":"none";$("follow").setAttribute("opacity",fo);
}
'''


def build():
    h = m.HTML.replace("<__POSES_DEFS__/>", '<clipPath id="lens"><circle cx="0" cy="0" r="140"/></clipPath>' + m.poses_markup())
    h = h.replace("function frame(t){", "function frame0(t){", 1)
    h = h.replace('$("blabel").textContent=b[4];$("bbig").textContent=b[5];',
                  '$("blabel").textContent=b[4];const bg=$("bbig");bg.textContent=b[5];bg.setAttribute("font-size",36);const bw=bg.getBBox().width;if(bw>140)bg.setAttribute("font-size",36*140/bw);', 1)
    h = h.replace("const rise=Math.min(1,Math.max(0,(t-9.0)/2.6));",
                  "const rise=Math.min(1,Math.max(0,(t-SUN[0])/2.6))*(1-Math.min(1,Math.max(0,(t-SUN[1])/1.2)));", 1)
    h = h.replace('<g id="chars">', PROPS_SVG + '<g id="chars">', 1)
    h = h.replace('<g id="badge"', EXTRA_SVG + '<g id="badge"', 1)
    h = h.replace("</script></body>", EXTRA_JS + "</script></body>", 1)
    rep = {
        "__W__": str(W), "__H__": str(H), "__G__": str(GROUND), "__GG__": str(GROUND - 10), "__GH__": str(H - GROUND),
        "__BEATS__": json.dumps([list(b) for b in BEATS], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
        "__CHARS__": json.dumps({k: [list(r) for r in v] for k, v in CHARS.items()}),
        "__SKY__": json.dumps([list(r) for r in SKY]), "__NIGHT__": json.dumps([list(r) for r in NIGHT]),
        "__KETTLE__": json.dumps(list(KETTLE)), "__SUN__": json.dumps(list(SUN)),
        "__CFG__": json.dumps(CFG, ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap2.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap2_")
    with sync_playwright() as pw:
        try:
            br = pw.chromium.launch()
        except Exception:
            br = pw.chromium.launch(channel="chrome")
        pg = br.new_page(viewport={"width": W, "height": H})
        errs = []
        pg.on("pageerror", lambda x: errs.append(str(x)))
        pg.goto("file://" + html_path)
        pg.wait_for_timeout(300)
        if only:
            for tm in only:
                out = os.path.join(tmp, f"khung_{tm}.png")
                pg.evaluate(f"frame({tm})")
                pg.screenshot(path=out)
                print(out)
            print("lỗi JS:", errs or "không")
            return
        for i in range(int(DUR * FPS)):
            pg.evaluate(f"frame({i / FPS})")
            pg.screenshot(path=os.path.join(tmp, f"f{i:04d}.png"))
        br.close()
        print("lỗi JS:", errs or "không")
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Dưa hành vì sao chua giòn")  # kênh Nếp Nhà Xưa trong OfflineYtb
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
