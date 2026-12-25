#!/usr/bin/env python3
"""Tập 38 "Nếp Nhà Xưa": ông Tư lạc rừng, lọc nước bằng ống tre (giọng Hải Đăng) (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap38.py          → docs/scenes/tap38/tap38.mp4 (+ tap38.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap38.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap38/voice/T1..T16.wav. Nhân vật lấy từ draw_characters.py.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_characters as dc  # noqa: E402

W, H, FPS, GROUND = 720, 1280, 30, 820
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "docs", "scenes", "tap38")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Làm đậu phụ", "bán, tính sổ", "ra lời", "chẳng bao nhiêu,", "vậy mà", "nhà ông Tư", "bà Hai", "vẫn không", "bỏ nghề."]),
    ("T2", ["Cu Tí hỏi:", "Lời ít vậy", "sao ông bà", "cứ làm hoài?"]),
    ("T3", ["Bà Hai kể:", "Xay đậu,", "lọc lấy nước,", "đun sôi,", "rót ít", "nước chua", "cho đông lại,", "rồi ép", "thành bìa đậu."]),
    ("T4", ["Ông Tư nói:", "Gánh ra chợ bán,", "trừ tiền đậu,", "trừ tiền củi,", "lời chẳng còn mấy."]),
    ("T5", ["Nhưng trong bếp", "còn nguyên", "một đống", "bã đậu.", "Để qua trưa", "là chua,", "hôi cả nhà."]),
    ("T6", ["Bà tiếc của,", "đem bã", "đổ thẳng", "cho heo.", "Nhiều nhà kể,", "bã còn sống", "thì heo", "khó tiêu,", "đau bụng", "cả chuồng."]),
    ("T7", ["Ông Tư dặn:", "Bã phải", "nấu chín,", "trộn thêm cám,", "thêm rau", "rồi mới", "cho heo ăn."]),
    ("T8", ["Bã đậu", "nhiều đạm,", "heo ăn đủ", "thì mau lớn.", "Bán một lứa,", "ông bà mới", "thấy có lời."]),
    ("T9", ["Có lời thì ham,", "ông bà", "nuôi thêm", "mấy chuồng.", "Heo đông,", "phân nhiều,", "đổ ra mương", "thì hôi cả xóm,", "nước đen ngòm."]),
    ("T10", ["Hàng xóm", "nhăn mặt.", "Ông bà", "phải xây", "một cái hầm kín,", "dồn hết", "phân heo", "xuống đó."]),
    ("T11", ["Trong hầm", "không có", "không khí,", "vi khuẩn", "ăn phân", "rồi nhả ra khí.", "Phân bớt hôi,", "mương cũng", "bớt đen."]),
    ("T12", ["Ông dẫn", "ống khí", "vào bếp,", "đốt lên", "cháy lửa xanh.", "Tiền củi", "đỡ hẳn."]),
    ("T13", ["Sáng mai", "bà lại nấu", "nồi đậu mới,", "bằng chính", "lửa đó.", "Đậu ra bã,", "bã nuôi heo,", "heo ra phân,", "phân ra khí,", "khí lại", "nấu đậu."]),
    ("T14", ["Bà Hai dặn:", "Hầm phải kín,", "để xa lửa,", "vì khí này", "cháy được."]),
    ("T15", ["Ông Tư nói:", "Chỉ sợ", "heo gặp", "dịch bệnh,", "chuồng", "trống trơn,", "cả vòng", "đứng lại.", "Lúc đó", "lại không còn", "lời nhiều."]),
    ("T16", ["Tí cười:", "Vậy chủ", "tiệm đậu phụ", "là con heo", "chứ gì!", "Bạn thấy sao:", "lời ít", "mà giữ cả vòng,", "hay chỉ", "bán đậu", "cho nhẹ nhàng?"]),
]
GAPS = {}

D = {i: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                              os.path.join(VDIR, f"{i}.wav")], capture_output=True, text=True).stdout) for i, _ in LINES}
S, E = {}, {}
t = 0.35
for i, _ in LINES:
    t += GAPS.get(i, 0.55) if i != "T1" else 0
    S[i], E[i] = round(t, 3), round(t + D[i], 3)
    t = E[i]
END = round(t + 0.05, 2)  # dừng ngay khi hết câu cuối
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


def ch(prefix, d=0.0):
    """Giây bắt đầu của cụm phụ đề mở đầu bằng prefix."""
    return round([a for a, b, c in SUBS if c.startswith(prefix)][0] + d, 3)


GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
# (giây bắt đầu, chữ tiêu đề, màu). Mỗi dòng là một cảnh, theo thứ tự SCN[] trong JS.
SC = [
    (0.0, "ĐẬU PHỤ: LỜI ÍT", GOLD),
    (ch("vậy mà", -0.05), "VẪN KHÔNG BỎ NGHỀ", GRN),
    (s("T2", -0.05), "CU TÍ HỎI", GOLD),
    (s("T3", -0.05), "XAY ĐẬU", BLUE),
    (ch("lọc lấy", -0.05), "LỌC LẤY NƯỚC", BLUE),
    (ch("rót ít", -0.05), "NƯỚC CHUA: ĐÔNG LẠI", ORG),
    (ch("rồi ép", -0.05), "ÉP THÀNH BÌA ĐẬU", GRN),
    (s("T4", -0.05), "GÁNH RA CHỢ", GOLD),
    (ch("lời chẳng", -0.05), "LỜI CHẲNG CÒN MẤY", RED),
    (ch("Nhưng trong bếp", -0.05), "ĐỐNG BÃ ĐẬU", ORG),
    (ch("Để qua trưa", -0.05), "CHUA, HÔI CẢ NHÀ", RED),
    (ch("Bà tiếc", -0.05), "ĐỔ THẲNG CHO HEO", ORG),
    (ch("bã còn", -0.05), "BÃ SỐNG: ĐAU BỤNG", RED),
    (s("T7", -0.05), "BÃ PHẢI NẤU CHÍN", GRN),
    (s("T8", -0.05), "BÃ ĐẬU NHIỀU ĐẠM", BLUE),
    (ch("Bán một lứa", -0.05), "BÁN MỘT LỨA: CÓ LỜI", GRN),
    (s("T9", -0.05), "NUÔI THÊM CHUỒNG", ORG),
    (ch("đổ ra mương", -0.05), "PHÂN ĐỔ RA MƯƠNG", RED),
    (s("T10", -0.05), "HÀNG XÓM NHĂN MẶT", GOLD),
    (ch("một cái hầm", -0.05), "XÂY HẦM KÍN", BLUE),
    (s("T11", -0.05), "TRONG HẦM KÍN", BLUE),
    (ch("vi khuẩn", -0.05), "VI KHUẨN ĂN PHÂN", GOLD),
    (s("T12", -0.05), "DẪN KHÍ VÀO BẾP", GRN),
    (s("T13", -0.05), "NẤU NỒI ĐẬU MỚI", ORG),
    (ch("Đậu ra bã", -0.05), "VÒNG KHÉP KÍN", GRN),
    (s("T14", -0.05), "HẦM KÍN, XA LỬA", RED),
    (s("T15", -0.05), "HEO GẶP DỊCH BỆNH", RED),
    (ch("cả vòng", -0.05), "CẢ VÒNG ĐỨNG LẠI", ORG),
    (s("T16", -0.05), "TÍ CƯỜI", GOLD),
    (ch("Bạn thấy sao", -0.05), "GIỮ CẢ VÒNG HAY BÁN ĐẬU?", BLUE),
]


def poses_markup():
    parts = []
    for key, draw in (("ba", dc.ba_hai), ("ti", dc.be_ti), ("ong", dc.ong_tu)):
        for p in dc.POSES:
            parts.append(f'<g id="{key}_{p}">{draw(p)}</g>')
    return "".join(parts)


HTML = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000}svg{display:block}
text{font-family:"Avenir Next","Helvetica Neue",Arial,sans-serif;font-weight:700}
</style></head><body>
<svg id="s" xmlns="http://www.w3.org/2000/svg" width="__W__" height="__H__" viewBox="0 0 __W__ __H__">
<defs>
 <linearGradient id="g_day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fc8ee"/><stop offset="1" stop-color="#d4ecf9"/></linearGradient>
 <linearGradient id="g_warm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffcf9a"/><stop offset="1" stop-color="#fff0cc"/></linearGradient>
 <linearGradient id="g_rain" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6f7f90"/><stop offset="1" stop-color="#b4bfc9"/></linearGradient>
 <linearGradient id="g_dark" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#27506a"/><stop offset="1" stop-color="#10222f"/></linearGradient>
 <linearGradient id="g_cream" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3c8"/><stop offset="1" stop-color="#ffd978"/></linearGradient>
 <linearGradient id="g_water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5cc0ea"/><stop offset="1" stop-color="#2a7db5"/></linearGradient>
 <linearGradient id="g_waterd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d6f93"/><stop offset="1" stop-color="#12364d"/></linearGradient>
 <radialGradient id="g_vig"><stop offset=".55" stop-color="#2a1608" stop-opacity="0"/><stop offset="1" stop-color="#2a1608" stop-opacity=".6"/></radialGradient>
 <radialGradient id="g_glow"><stop offset="0" stop-color="#fff6a0" stop-opacity=".95"/><stop offset="1" stop-color="#fff6a0" stop-opacity="0"/></radialGradient>
 <__POSES_DEFS__/>
</defs>
<g id="cam"></g>
<g id="title" transform="translate(360,140)"><text id="titletext" text-anchor="middle" font-size="84" font-weight="800" letter-spacing="2" stroke-linejoin="round" paint-order="stroke" stroke-width="10"></text></g>
<g id="subg" transform="translate(360,1150)"><text id="subtext" text-anchor="middle" font-size="62" fill="#fff" stroke="#3b2a20" stroke-width="12" stroke-linejoin="round" paint-order="stroke"></text></g>
<text id="follow" x="360" y="1236" text-anchor="middle" font-size="34" fill="#fff" stroke="#3b2a20" stroke-width="8" paint-order="stroke" style="display:none">Theo dõi để xem tập sau</text>
</svg>
<script>
const SC=__SC__, SUBS=__SUBS__, END=__END__, GY=__GY__, FOLLOW=__FOLLOW__;
const NS="http://www.w3.org/2000/svg", $=id=>document.getElementById(id);
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const spring=x=>{x=clamp(x);return x<=0?0:1-Math.exp(-6*x)*Math.cos(11*x)};
const pop=(lt,t0,d=0.35)=>Math.max(0.001,spring((lt-t0)/d));
const ease=x=>{x=clamp(x);return x*x*(3-2*x)};
const S=0.86;
const ST='stroke="#3b2a20" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"';
const TF=(p,id,v)=>$(p+id).setAttribute("transform",v);
const OP=(p,id,v)=>$(p+id).setAttribute("opacity",v);

// ---------- hình dựng sẵn ----------
function cloud(x,y){return `<g transform="translate(${x},${y})"><ellipse rx="62" ry="24" fill="#fff" ${ST}/><ellipse cx="-24" cy="-16" rx="30" ry="22" fill="#fff" ${ST}/><ellipse cx="22" cy="-12" rx="26" ry="18" fill="#fff"/></g>`}
function rays(n,r0,r1,w){let o="";for(let i=0;i<n;i++)o+=`<path d="M${r0} 0H${r1}" transform="rotate(${i*360/n})" stroke="#ffd84a" stroke-width="${w}" stroke-linecap="round"/>`;return o}
function meadow(p,kind,sun){
 let o=`<rect width="720" height="1280" fill="url(#g_${kind})"/>`;
 if(sun)o+=`<g id="${p}sun" transform="translate(620,260)"><g id="${p}rays">${rays(10,62,92,8)}</g><circle r="46" fill="#ffe36b" ${ST}/></g>`;
 o+=`<g id="${p}cl">${cloud(110,340)}${cloud(470,460)}</g>`;
 o+=`<path d="M0 740 Q200 640 420 730 T720 710 V840H0Z" fill="#9fd57a" ${ST}/><path d="M0 790 Q180 730 380 790 T720 770 V840H0Z" fill="#7cc254" ${ST}/>`;
 o+=`<rect y="${GY}" width="720" height="460" fill="#8a6a4a"/><rect y="${GY-12}" width="720" height="24" fill="#7fc25a" ${ST}/>`;
 o+=`<g fill="#a98763" stroke="#3b2a20" stroke-width="3"><ellipse cx="90" cy="1010" rx="18" ry="11"/><ellipse cx="620" cy="1100" rx="22" ry="12"/><ellipse cx="330" cy="1200" rx="16" ry="9"/><ellipse cx="520" cy="1000" rx="12" ry="8"/><ellipse cx="170" cy="1130" rx="20" ry="11"/></g>`;
 return o}
function plain(p,kind){return `<rect width="720" height="1280" fill="url(#g_${kind})"/><g id="${p}bigr" transform="translate(360,640)" opacity=".35">${rays(14,80,900,34)}</g>`}
function leaves(len){return `<g transform="translate(0,${-len})"><path d="M0 0Q-60 -10 -84 26Q-36 12 0 8Z" fill="#6fb34a" ${ST}/><path d="M0 -4Q60 -22 88 12Q40 4 0 6Z" fill="#6fb34a" ${ST}/><path d="M0 -6Q-20 -60 -2 -84Q22 -50 6 -4Z" fill="#7cc254" ${ST}/></g>`}
function stalkS(len,w,col,lv){col=col||"#7cc254";let o=`<rect x="${-w/2}" y="${-len}" width="${w}" height="${len}" rx="${w*0.35}" fill="${col}" ${ST}/>`;
 for(let y=-len+46;y<-10;y+=58)o+=`<path d="M${-w/2} ${y}H${w/2}" stroke="#3b2a20" stroke-width="3.5"/>`;
 o+=`<path d="M${-w*0.2} ${-len+12}V-12" stroke="#c4ee9c" stroke-width="${Math.max(2,w*0.12)}" stroke-linecap="round" opacity=".7"/>`;
 return o+(lv?leaves(len):"")}
function bundleH(len,n,w,col){len=len||240;n=n||4;w=w||18;col=col||"#7cc254";let o="";
 for(let i=0;i<n;i++){const y=(i-(n-1)/2)*(w+2);o+=`<g transform="translate(0,${y})"><rect x="${-len/2}" y="${-w/2}" width="${len}" height="${w}" rx="${w*0.4}" fill="${col}" ${ST}/>`;
  for(let x=-len/2+46;x<len/2-10;x+=58)o+=`<path d="M${x} ${-w/2}V${w/2}" stroke="#3b2a20" stroke-width="3"/>`;
  o+=`<path d="M${-len/2+10} ${-w*0.18}H${len/2-10}" stroke="#c4ee9c" stroke-width="3" stroke-linecap="round" opacity=".7"/></g>`;}
 const h=(n-1)*(w+2)+w+10;
 o+=`<rect x="-34" y="${-h/2}" width="16" height="${h}" rx="6" fill="#b8844a" ${ST}/><rect x="${len/2-60}" y="${-h/2}" width="16" height="${h}" rx="6" fill="#b8844a" ${ST}/>`;
 return o}
function bundleV(n,len,w,col){let o="";for(let i=0;i<n;i++){const x=(i-(n-1)/2)*(w+3);o+=`<g transform="translate(${x},${(i%2)*10})">${stalkS(len,w,col,false)}</g>`}
 return o+`<rect x="${-(n*(w+3))/2-4}" y="${-len*0.45}" width="${n*(w+3)+8}" height="16" rx="6" fill="#b8844a" ${ST}/>`}
function star(r,f){return `<path d="M0 ${-r}Q0 0 ${r} 0Q0 0 0 ${r}Q0 0 ${-r} 0Q0 0 0 ${-r}Z" fill="${f||"#fff6a0"}" ${ST} stroke-width="2.5"/>`}
function beetle(love){return `<g ${ST}><path d="M-30 10L-52 34M-6 16L-10 42M18 14L32 40" fill="none" stroke-width="6"/><ellipse cx="-6" cy="-6" rx="48" ry="32" fill="#8a4f2a"/><path d="M-6 -38V26" stroke-width="3.5" fill="none"/><path d="M-30 -20Q-24 -8 -30 4M20 -20Q26 -8 20 4" stroke="#c98b52" stroke-width="3" fill="none"/><circle cx="46" cy="-4" r="22" fill="#5a3420"/><path d="M58 -22Q74 -46 90 -40M50 -24Q56 -54 72 -58" stroke-width="4" fill="none"/>`
 +(love?`<path transform="translate(50,-8)" d="M0 9C-15 -4 -11 -17 0 -9C11 -17 15 -4 0 9Z" fill="#ff5a7a" stroke-width="2.5"/>`:`<circle cx="50" cy="-8" r="8" fill="#fff" stroke-width="3"/><circle cx="52" cy="-8" r="3.5" fill="#3b2a20" stroke="none"/>`)
 +`<path d="M56 6Q64 14 70 6" fill="none" stroke="#fff" stroke-width="3.5"/></g>`}
function pondShape(p,x0,x1,yt,yb,dark){
 const mud=`M${x0} ${yt}H${x1}V${yb}H${x0+50}Q${x0} ${yb} ${x0} ${yb-50}Z`;
 return `<path d="${mud}" fill="${dark?"#3d2a1c":"#6b4a32"}" ${ST}/><rect x="${x0+3}" y="${yt}" width="${x1-x0-3}" height="${yb-yt-40}" fill="url(#g_${dark?"waterd":"water"})"/>`
 +`<g fill="#5a3b26" opacity=".8"><circle cx="${x0+90}" cy="${yb-18}" r="9"/><circle cx="${x0+210}" cy="${yb-12}" r="12"/><circle cx="${x1-90}" cy="${yb-20}" r="10"/><circle cx="${x1-210}" cy="${yb-14}" r="8"/></g>`
 +`<path d="M${x0+3} ${yt+2}H${x1}" stroke="#e9fbff" stroke-width="5" opacity=".85" id="${p}wl"/>`
 +`<g id="${p}sh" stroke="#e9fbff" stroke-width="4" stroke-linecap="round" opacity=".55"><path d="M0 0h46"/><path d="M0 0h30"/><path d="M0 0h38"/></g>`
 +`<path d="${mud}" fill="none" ${ST}/>`}
function waterOv(x0,x1,yt,yb,a){return `<rect x="${x0+3}" y="${yt+2}" width="${x1-x0-3}" height="${yb-yt-42}" fill="#2a7db5" opacity="${a||0.3}"/>`}
function shim(p,x0,x1,yt,t){const g=$(p+"sh");if(!g)return;[...g.children].forEach((c,i)=>{const x=x0+30+((i*160+t*30)%(x1-x0-110));c.setAttribute("transform",`translate(${x},${yt+34+i*16})`)})}
function dropsS(p,n){let o="";for(let i=0;i<n;i++)o+=`<circle id="${p}dr${i}" r="7" fill="#bfeaff" ${ST} stroke-width="3" opacity="0"/>`;return o+`<ellipse id="${p}rp0" fill="none" stroke="#e9fbff" stroke-width="5" opacity="0"/><ellipse id="${p}rp1" fill="none" stroke="#e9fbff" stroke-width="4" opacity="0"/>`}
function dropsA(p,n,lt,t0,cx,cy){const u=lt-t0;for(let i=0;i<n;i++){const el=$(p+"dr"+i);if(u<0||u>1.0){el.setAttribute("opacity",0);continue}
  const vx=(i-(n-1)/2)*34,vy=-330-(i%3)*60;el.setAttribute("cx",cx+vx*u);el.setAttribute("cy",cy+vy*u+620*u*u);el.setAttribute("opacity",1-ease(u-0.6)/0.4*0.0>0?clamp(1.2-u):0);}
 [0,1].forEach(j=>{const r=$(p+"rp"+j),v=u-j*0.18;if(v<0||v>0.9){r.setAttribute("opacity",0);return}r.setAttribute("cx",cx);r.setAttribute("cy",cy+4);r.setAttribute("rx",20+v*150);r.setAttribute("ry",5+v*26);r.setAttribute("opacity",1-v/0.9)})}
function bubS(p,n){let o="";for(let i=0;i<n;i++)o+=`<circle id="${p}bb${i}" fill="#e9fbff" fill-opacity=".45" stroke="#e9fbff" stroke-width="3" opacity="0"/>`;return o}
function bubA(p,n,lt,cx,cy,sp,rise,t0){for(let i=0;i<n;i++){const el=$(p+"bb"+i),ph=(((lt-(t0||0))*0.5+i/n)%1),on=lt>=(t0||0);el.setAttribute("cx",cx+Math.sin(ph*7+i*2)*sp+(i%3-1)*sp*0.5);el.setAttribute("cy",cy-ph*rise);el.setAttribute("r",5+(i%3)*3+ph*4);el.setAttribute("opacity",on?(1-ph)*0.9:0)}}
function char(p,id){return `<use id="${p}${id}" href="#ba_dung"/>`}
function setCh(p,id,key,pose,x,flip,bob){const u=$(p+id);u.setAttribute("href","#"+key+"_"+pose);u.setAttribute("transform",`translate(${x},${GY+(bob||0)}) scale(${flip*S},${S}) translate(-100,-400)`)}
const idle=(t,k)=>Math.sin(t*6.2+(k||0))*3;
function txt(id,x,y,size,fill,str,sw){return `<text id="${id}" x="${x}" y="${y}" text-anchor="middle" font-size="${size}" fill="${fill}" stroke="#3b2a20" stroke-width="${sw||9}" stroke-linejoin="round" paint-order="stroke">${str}</text>`}
const scl=(x,y,s,r)=>`translate(${x},${y}) rotate(${r||0}) scale(${Math.max(0.001,s)})`;
function houseSet(p,withPop){ // nhà tre + giàn mướp + hàng rào
 let o=`<g id="${p}house" transform="translate(120,${GY})">
  <rect x="0" y="-150" width="250" height="150" fill="#e6c88c" ${ST}/><path d="M60 -150V0M125 -150V0M190 -150V0" stroke="#b08a4a" stroke-width="8"/>
  <polygon points="-26,-146 125,-262 276,-146" fill="#d6a64a" ${ST}/><path d="M-10 -160L125 -252L260 -160" fill="none" stroke="#a87a2a" stroke-width="6"/>
  <rect x="96" y="-100" width="58" height="100" fill="#8a5a3c" ${ST}/><rect x="14" y="-112" width="36" height="36" fill="#cfe8f7" ${ST}/><rect x="200" y="-112" width="36" height="36" fill="#cfe8f7" ${ST}/></g>`;
 o+=`<g id="${p}gian" transform="translate(500,${GY})"><rect x="-8" y="-250" width="16" height="250" rx="5" fill="#7cc254" ${ST}/><rect x="152" y="-250" width="16" height="250" rx="5" fill="#7cc254" ${ST}/><rect x="-20" y="-262" width="200" height="16" rx="6" fill="#7cc254" ${ST}/>
  <path d="M10 -246Q40 -200 12 -150M90 -246Q60 -200 90 -150M160 -246Q130 -190 158 -140" fill="none" stroke="#4f9a36" stroke-width="5"/>
  <g id="${p}mg0" transform="translate(40,-246)"><path d="M0 0V16" stroke="#4f9a36" stroke-width="4"/><ellipse cx="0" cy="62" rx="15" ry="48" fill="#a6d86a" ${ST}/></g>
  <g id="${p}mg1" transform="translate(100,-246)"><path d="M0 0V16" stroke="#4f9a36" stroke-width="4"/><ellipse cx="0" cy="50" rx="14" ry="38" fill="#a6d86a" ${ST}/></g>
  <g id="${p}mg2" transform="translate(140,-246)"><path d="M0 0V16" stroke="#4f9a36" stroke-width="4"/><ellipse cx="0" cy="70" rx="15" ry="54" fill="#a6d86a" ${ST}/></g></g>`;
 o+=`<g id="${p}fence" transform="translate(0,${GY+34})"><path d="M0 -34H720M0 -8H720" stroke="#7cc254" stroke-width="12" stroke-linecap="round"/><path d="M0 -34H720M0 -8H720" stroke="#3b2a20" stroke-width="3" opacity=".35"/>${[40,130,220,310,400,490,580,670].map(x=>`<rect x="${x-9}" y="-62" width="18" height="86" rx="7" fill="#7cc254" ${ST}/>`).join("")}</g>`;
 return o}

// ---------- đồ vật trong bếp ----------
function bowlS(x,y,w,legH,legW,id){const d=w*0.5,ry=w*0.24;
 let o=`<g transform="translate(${x},${y})"><path d="M${-w} ${-d}Q${-w+10} 0 0 0Q${w-10} 0 ${w} ${-d}Z" fill="#c98b52" ${ST}/><ellipse cy="${-d}" rx="${w}" ry="${ry}" fill="#8a5a30" ${ST}/><ellipse cy="${-d}" rx="${w-8}" ry="${ry-5}" fill="#5cc0ea" id="${id||""}"/>`;
 if(legH){o+=`<rect x="${-legW/2}" y="${-d-legH}" width="${legW}" height="${legH+ry*0.6}" rx="${legW*0.2}" fill="#a8743a" ${ST}/><path d="M${-w+8} ${-d}A${w-8} ${ry-5} 0 0 0 ${w-8} ${-d}Z" fill="#5cc0ea" opacity=".6"/>`}
 return o+`<path d="M${-w*0.5} ${-d+ry*0.2}q${w*0.2} ${ry*0.4} ${w*0.45} 0" stroke="#e9fbff" stroke-width="3.5" fill="none" stroke-linecap="round" opacity=".8"/></g>`}
function foodS(){const P=`${ST} stroke-width="3"`;return `<rect x="-134" y="-286" width="268" height="9" fill="#a8743a" ${ST} stroke-width="2.5"/>`
 +`<g transform="translate(-62,-288)"><ellipse rx="46" ry="9" fill="#fff" ${P}/><path d="M-30 -2Q-30 -34 0 -34Q30 -34 30 -2Z" fill="#fffbe8" ${P}/></g>`
 +`<g transform="translate(58,-288)"><ellipse rx="42" ry="9" fill="#fff" ${P}/><path d="M-30 -2Q-26 -30 0 -30Q26 -30 30 -2Z" fill="#e9a05a" ${P}/></g>`
 +`<g transform="translate(-30,-212)"><ellipse rx="52" ry="10" fill="#fff" ${P}/><path d="M-36 -3Q-30 -32 0 -32Q30 -32 36 -3Z" fill="#8bd06a" ${P}/></g>`}
function chanS(open){let o="";
 [-120,-48,48,120].forEach(x=>{o+=bowlS(x,0,31,180,14)});
 o+=`<rect x="-150" y="-380" width="300" height="190" rx="10" fill="#c98b52" ${ST}/><rect x="-134" y="-364" width="268" height="158" rx="6" fill="#3b2a20"/>`+foodS();
 if(open){o+=`<path d="M-134 -364L-178 -382V-190L-134 -206Z" fill="#e0b070" ${ST}/>`+[0,1,2].map(i=>`<path d="M${-144-i*11} ${-372+i*2}V${-200-i*2}" stroke="#3b2a20" stroke-width="3" opacity=".5"/>`).join("")}
 else{for(let i=0;i<12;i++)o+=`<rect x="${-132+i*22}" y="-364" width="12" height="158" fill="#e0b070" stroke="#3b2a20" stroke-width="2"/>`}
 return o+`<rect x="-164" y="-404" width="328" height="24" rx="8" fill="#a8743a" ${ST}/>`}
function antS(){return `<g ${ST} stroke-width="2.5"><path d="M-16 6L-24 18M-4 8L-6 20M10 6L18 18" fill="none"/><ellipse cx="-14" cy="-2" rx="12" ry="9" fill="#5a3420"/><circle cx="4" cy="-3" r="7" fill="#5a3420"/><ellipse cx="19" cy="-4" rx="9" ry="8" fill="#5a3420"/><path d="M24 -9Q28 -19 36 -18M26 -6Q34 -12 38 -8" fill="none"/></g>`}
function flyS(){return `<g ${ST} stroke-width="2.5"><ellipse cx="-4" cy="-14" rx="11" ry="6" fill="#dff3ff" opacity=".85" transform="rotate(-25 -4 -14)"/><ellipse cx="6" cy="-14" rx="11" ry="6" fill="#dff3ff" opacity=".85" transform="rotate(10 6 -14)"/><ellipse rx="14" ry="9" fill="#2f3a44"/><circle cx="14" cy="-1" r="7" fill="#2f3a44"/><circle cx="17" cy="-3" r="2.5" fill="#ff6a55" stroke="none"/></g>`}
function mosqS(){return `<g ${ST} stroke-width="2.5"><path d="M-6 6L-18 22M2 6L0 24M8 5L18 20" fill="none"/><ellipse cx="-4" cy="-14" rx="14" ry="6" fill="#dff3ff" opacity=".85" transform="rotate(-20 -4 -14)"/><ellipse rx="19" ry="5.5" fill="#6a7480"/><circle cx="20" cy="-1" r="5.5" fill="#6a7480"/><path d="M24 0L40 8" fill="none" stroke-width="3"/></g>`}
function kitchen(p,mode){const dk=mode==="dark";let o=`<rect width="720" height="1280" fill="${dk?"#2c2230":"#f1d9a8"}"/>`;
 o+=Array.from({length:9},(_,i)=>`<path d="M${i*90} 0V${GY}" stroke="${dk?"#3d3140":"#dcc08a"}" stroke-width="5"/>`).join("");
 o+=`<g transform="translate(120,330)"><rect x="-70" y="-90" width="140" height="170" rx="10" fill="${dk?"#1b2540":"#cfe8f7"}" ${ST}/><path d="M0 -90V80M-70 -5H70" stroke="#3b2a20" stroke-width="6"/>${dk?`<circle cx="30" cy="-30" r="16" fill="#fff6c8"/>`:""}</g>`;
 o+=`<rect y="${GY}" width="720" height="460" fill="${dk?"#4a3a2c":"#9a7048"}"/><rect y="${GY-12}" width="720" height="24" fill="${dk?"#5a4636":"#b8844a"}" ${ST}/>`;
 o+=Array.from({length:6},(_,i)=>`<path d="M${i*150-20} ${GY+10}L${i*190-120} 1280" stroke="#3b2a20" stroke-width="3" opacity=".25"/>`).join("");
 return o}
const chanG=(p,id)=>`<g id="${p}${id}">${chanS(false)}</g>`;
const sparkles=(p,n)=>Array.from({length:n},(_,i)=>`<g id="${p}sp${i}">${star(16+(i%3)*4)}</g>`).join("");
function spark(p,n,lt,t,t0,pts){for(let i=0;i<n;i++)TF(p,"sp"+i,`translate(${pts[i][0]},${pts[i][1]-((t*0.8+i/n)%1)*20}) rotate(${t*70+i*30}) scale(${pop(lt,t0+i*0.15,0.3)*(1+0.25*Math.sin(t*7+i))})`)}
const CX=[-120,-48,48,120];

// ---------- đồ vật hũ gạo ----------
function jarS(st){let o=`<path d="M-110 -40Q-150 -150 -105 -260Q-90 -290 -62 -298H62Q90 -290 105 -260Q150 -150 110 -40Q100 0 0 0Q-100 0 -110 -40Z" fill="#b86a3a" ${ST}/>`;
 if(st==="cut")o+=`<path d="M-62 -296H62Q92 -280 104 -240L108 -178H-108L-104 -240Q-92 -280 -62 -296Z" fill="#fffbe8"/><rect x="-96" y="-178" width="192" height="140" rx="30" fill="#e8c880"/>`;
 o+=`<path d="M-128 -170Q0 -140 128 -170" fill="none" stroke="#e0b070" stroke-width="8" stroke-linecap="round" opacity=".9"/><path d="M-118 -120Q0 -92 118 -120" fill="none" stroke="#e0b070" stroke-width="5" stroke-linecap="round" opacity=".8"/><path d="M-80 -250Q-70 -190 -76 -80" stroke="#d98a58" stroke-width="10" fill="none" stroke-linecap="round" opacity=".6"/>`
 +`<rect x="-76" y="-324" width="152" height="30" rx="12" fill="#a55a2c" ${ST}/>`;
 if(st==="rice")o+=`<ellipse cy="-322" rx="66" ry="11" fill="#fffbe8" ${ST} stroke-width="3"/><path d="M-60 -324Q-30 -350 0 -350Q30 -350 60 -324Z" fill="#fffbe8" ${ST} stroke-width="3"/>`;
 else if(st==="empty")o+=`<ellipse cy="-322" rx="66" ry="11" fill="#3b2a20" ${ST} stroke-width="3"/>`;
 else if(st==="lid")o+=`<g transform="translate(0,-318)">${lidS()}</g>`;
 return o}
function lidS(){return `<ellipse rx="86" ry="16" cy="-6" fill="#a55a2c" ${ST}/><rect x="-80" y="-26" width="160" height="20" rx="8" fill="#c98b52" ${ST}/><circle cy="-32" r="12" fill="#a55a2c" ${ST}/>`}
function garlicS(){return `<g><path d="M-4 -28Q0 -44 6 -30" fill="none" ${ST}/><path d="M0 -28Q24 -24 26 0Q22 22 0 24Q-22 22 -26 0Q-24 -24 0 -28Z" fill="#fffbe8" ${ST}/><path d="M0 -26Q-12 -4 0 22M0 -26Q12 -4 0 22" stroke="#d8c9a0" stroke-width="3" fill="none"/></g>`}
function chiliS(){return `<g><path d="M-36 -2Q-6 -30 38 8Q42 16 30 14Q-6 8 -36 -2Z" fill="#d94b3a" ${ST}/><path d="M-36 -2L-46 -12" stroke="#4f9a36" stroke-width="7" stroke-linecap="round"/><path d="M-20 -8Q4 -14 24 6" stroke="#ff8a75" stroke-width="3" fill="none" stroke-linecap="round"/></g>`}
function leafS(c){return `<path d="M0 0Q26 -30 0 -74Q-26 -30 0 0Z" fill="${c||"#8bd06a"}" ${ST} stroke-width="3"/>`}
function grainS(){return `<ellipse rx="11" ry="5.5" fill="#fffbe8" ${ST} stroke-width="2.5"/>`}
function heapS(col){let o=`<path d="M-120 0Q-100 -90 0 -100Q100 -90 120 0Z" fill="${col}" ${ST}/>`;[[-60,-20],[-20,-50],[30,-30],[70,-14],[0,-76],[-80,-8]].forEach(([x,y],i)=>o+=`<ellipse cx="${x}" cy="${y}" rx="11" ry="5.5" fill="#fff" opacity=".7" transform="rotate(${i*30} ${x} ${y})"/>`);return o}
function potS(){return `<path d="M-80 -80Q-92 0 -64 28H64Q92 0 80 -80Z" fill="#6a6a72" ${ST}/><ellipse cy="-82" rx="84" ry="16" fill="#8a8a94" ${ST}/><ellipse cy="-86" rx="70" ry="10" fill="#fffbe8"/><path d="M-84 -60H-112M84 -60H112" stroke="#3b2a20" stroke-width="10" stroke-linecap="round"/>`}
function smell(p,n){return Array.from({length:n},(_,i)=>`<path id="${p}sm${i}" d="M0 0q-24 14 -48 0q-24 -14 -48 0" stroke="#9ab34a" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>`).join("")}
function windL(p,ys){return ys.map((y,i)=>`<path id="${p}wd${i}" d="M20 ${y}C140 ${y-30} 220 ${y+40} 340 ${y}S560 ${y-30} 700 ${y+10}" stroke="#e6f6ff" stroke-width="11" fill="none" stroke-linecap="round" stroke-dasharray="110 90" opacity="0"/>`).join("")}
const JX=540;

// ---------- đồ vật nhà vách đất ----------
function bundleS(){return `<path d="M-30 0L-18 -110L0 -130L18 -110L30 0Z" fill="#e6b830" ${ST}/><path d="M-12 0L-6 -100M0 0V-118M12 0L6 -100" stroke="#b98a10" stroke-width="3"/><rect x="-32" y="-52" width="64" height="12" rx="5" fill="#a8743a" ${ST}/>`}
const CLAY="#c98a55",CLAYD="#a8683a";
const shieldS=(p)=>`<path d="M0 -70Q60 -60 60 0Q60 70 0 100Q-60 70 -60 0Q-60 -60 0 -70Z" fill="#8be07a" ${ST}/>${txt(p+"ck",0,22,66,"#fff","✓",8)}`;
const noS=`<circle r="52" fill="#ff6a55" ${ST}/><rect x="-30" y="-9" width="60" height="18" rx="6" fill="#fff"/>`;
const XS=`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#ff4a3a" stroke-width="22" stroke-linecap="round"/>`;
const sun12=(p,lt,t)=>{TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)};
function clayTex(w,h,n){let o="";for(let i=0;i<n;i++){const x=(i*53)%(w-30),y=(i*37)%(h-6)+4;o+=`<path d="M${x} ${y}h${12+i%3*6}" stroke="${CLAYD}" stroke-width="3" stroke-linecap="round" opacity=".6"/>`}return o}
function roofS(){return `<polygon points="-26,-146 125,-262 276,-146" fill="#d6a64a" ${ST}/><path d="M-10 -160L125 -252L260 -160" fill="none" stroke="#a87a2a" stroke-width="6"/>`}
function mudHouse(white,lit){const wc=white?"#fff4de":CLAY;return `<rect x="0" y="-150" width="250" height="150" fill="${wc}" ${ST}/>`+(white?"":`<g transform="translate(0,-150)">${clayTex(250,150,22)}</g>`)+roofS()+`<rect x="96" y="-100" width="58" height="100" fill="#8a5a3c" ${ST}/><rect x="16" y="-112" width="42" height="42" fill="${lit?"#ffe36b":"#cfe8f7"}" ${ST}/><rect x="192" y="-112" width="42" height="42" fill="${lit?"#ffe36b":"#cfe8f7"}" ${ST}/><rect x="0" y="-12" width="250" height="12" fill="#8a8a94" ${ST}/>`}
function frameS(){return [0,62,125,188,250].map(x=>`<rect x="${x-6}" y="-150" width="12" height="150" rx="4" fill="#c9b45a" ${ST}/>`).join("")+[-30,-75,-120].map(y=>`<rect x="-6" y="${y-5}" width="262" height="10" rx="4" fill="#e0cc72" ${ST}/>`).join("")}
function clayHeap(){return `<path d="M-130 0Q-110 -100 0 -112Q110 -100 130 0Z" fill="${CLAY}" ${ST}/>`+[[-70,-30],[-20,-70],[40,-44],[80,-18],[0,-96],[-90,-10]].map(([x,y],i)=>`<ellipse cx="${x}" cy="${y}" rx="${16+i%2*6}" ry="8" fill="${CLAYD}" opacity=".55" transform="rotate(${i*25} ${x} ${y})"/>`).join("")}
function trowelS(){return `<rect x="-6" y="-70" width="12" height="52" rx="5" fill="#8a5a3c" ${ST}/><path d="M-34 -18H34L26 8H-26Z" fill="#c8d0d8" ${ST}/>`}
function rainS(p,n){return Array.from({length:n},(_,i)=>`<path id="${p}rn${i}" d="M0 0l-8 30" stroke="#dff3ff" stroke-width="5" stroke-linecap="round" opacity=".9"/>`).join("")}
function rainA(p,n,t){for(let i=0;i<n;i++){const ph=((t*1.6+i*0.137)%1);TF(p,"rn"+i,`translate(${(i*97)%760-20+ph*-30},${300+ph*800})`)}}
function lerpC(a,b,u){const f=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)),A=f(a),B=f(b);return "#"+A.map((v,i)=>Math.round(v+(B[i]-v)*u).toString(16).padStart(2,"0")).join("")}
const wallBox=(x,y,w,h,col,tex)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${col}" ${ST}/>`+(tex?`<g transform="translate(${x},${y})">${clayTex(w,h,Math.round(w*h/2400))}</g>`:"");

// ---------- đồ vật ao chuồng vườn ----------
function fishS(c){return `<g ${ST} stroke-width="3"><path d="M-40 0Q-10 -30 30 -6Q40 0 30 8Q-10 30 -40 0Z" fill="${c}"/><path d="M-40 0L-64 -20V20Z" fill="${c}"/><path d="M-6 -22Q4 -36 14 -16" fill="${c}"/><circle cx="18" cy="-4" r="4.5" fill="#fff"/><circle cx="19" cy="-4" r="2" fill="#3b2a20" stroke="none"/></g>`}
function pigS(sick){const c=sick?"#c8d89a":"#ffb0b8",n=sick?"#b8c880":"#ff94a0";return `<g ${ST}><path d="M-44 28V56M-14 30V58M24 30V58M52 28V56" stroke-width="12" fill="none"/><ellipse rx="76" ry="48" fill="${c}"/><path d="M-76 -10Q-98 -22 -88 -40Q-80 -26 -70 -22" fill="none" stroke-width="5"/><circle cx="66" cy="-8" r="34" fill="${c}"/><ellipse cx="96" cy="2" rx="16" ry="13" fill="${n}"/><circle cx="92" cy="-2" r="2.5" fill="#3b2a20" stroke="none"/><circle cx="101" cy="-2" r="2.5" fill="#3b2a20" stroke="none"/><path d="M50 -34Q56 -58 76 -46Z" fill="${c}"/><circle cx="64" cy="-16" r="4.5" fill="#fff"/><circle cx="65" cy="-16" r="2" fill="#3b2a20" stroke="none"/></g>`}
function poopS(){return `<g ${ST}><ellipse rx="46" ry="16" fill="#7a4a28"/><ellipse cy="-16" rx="34" ry="14" fill="#8a5a33"/><ellipse cy="-31" rx="22" ry="12" fill="#7a4a28"/><path d="M-6 -43Q2 -56 10 -42" fill="#7a4a28"/></g>`}
function bucketS(f){return `<path d="M-34 -40L-26 30H26L34 -40Z" fill="#c8d0d8" ${ST}/><ellipse cy="-40" rx="34" ry="9" fill="${f||"#8a96a0"}" ${ST}/><path d="M-30 -42Q0 -96 30 -42" fill="none" stroke="#3b2a20" stroke-width="5"/>`}
function cartS(){return `<path d="M-60 -40L60 -40L44 20H-44Z" fill="#c98b52" ${ST}/><circle cx="0" cy="30" r="22" fill="#6a6a72" ${ST}/><circle cx="0" cy="30" r="6" fill="#3b2a20"/><path d="M60 -30L130 -64M60 -10L130 -44" stroke="#a8743a" stroke-width="8" stroke-linecap="round"/>`}
function sackS(){return `<path d="M-70 -90Q-84 20 -60 70H60Q84 20 70 -90Z" fill="#d8b878" ${ST}/><path d="M-70 -90Q0 -60 70 -90" fill="none" stroke="#3b2a20" stroke-width="5"/>`}
function shovelS(){return `<rect x="-5" y="-110" width="10" height="100" rx="4" fill="#8a5a3c" ${ST}/><path d="M-22 -12H22L16 26H-16Z" fill="#c8d0d8" ${ST}/>`}
function canS(){return `<path d="M-40 -30L-34 30H34L40 -30Z" fill="#6aa8d8" ${ST}/><path d="M40 -10L96 -52L104 -40L44 8Z" fill="#6aa8d8" ${ST}/><path d="M-40 -14Q-72 -30 -44 -52" fill="none" stroke="#3b2a20" stroke-width="6"/>`}
function cornS(h){return stalkS(h,16,"#7cc254",true)+`<ellipse cx="14" cy="${-h*0.55}" rx="9" ry="22" fill="#f5d04a" ${ST} stroke-width="3"/>`}
function bananaS(){const L=(r)=>`<path d="M0 -260Q-120 -300 -170 -220Q-90 -240 0 -250Z" fill="#6fb34a" ${ST} transform="rotate(${r} 0 -260)"/>`;return `<rect x="-16" y="-260" width="32" height="260" rx="10" fill="#9ac86a" ${ST}/><path d="M-16 -190H16M-16 -120H16M-16 -50H16" stroke="#3b2a20" stroke-width="3"/>`+[-30,10,50].map(L).join("")+`<path d="M0 -260Q170 -300 190 -230Q100 -240 0 -250Z" fill="#7cc254" ${ST}/><g transform="translate(30,-230)">${[0,1,2,3].map(i=>`<ellipse cx="${i*8}" cy="${i*14}" rx="9" ry="22" fill="#ffe14a" ${ST} stroke-width="3" transform="rotate(-18 ${i*8} ${i*14})"/>`).join("")}</g>`}
function grassS(){return [-30,-18,-6,6,18,30].map((x,i)=>`<path d="M${x} 0Q${x+(i%2?10:-10)} -40 ${x*1.6} ${-70-i%3*12}" stroke="#4f9a36" stroke-width="7" fill="none" stroke-linecap="round"/>`).join("")}
function stormS(){return `<ellipse cx="-130" cy="10" rx="130" ry="70" fill="#4e5a68" ${ST}/><ellipse cx="40" cy="-20" rx="160" ry="90" fill="#5a6676" ${ST}/><ellipse cx="190" cy="14" rx="120" ry="64" fill="#4e5a68" ${ST}/>`}
function pondTop(cx,cy,rx,ry){return `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="#5cc0ea" ${ST}/><path d="M${cx-rx*0.6} ${cy}h60M${cx} ${cy+ry*0.5}h90" stroke="#e9fbff" stroke-width="5" stroke-linecap="round" opacity=".8"/>`}
function critS(){return `<g ${ST} stroke-width="2.5"><ellipse rx="13" ry="9" fill="#ffd0e0"/><circle cx="5" cy="-2" r="3" fill="#fff"/><circle cx="6" cy="-2" r="1.4" fill="#3b2a20" stroke="none"/><path d="M-10 6l-4 7M-2 8l-1 8M6 7l3 7" fill="none"/></g>`}
const PX0=40,PX1=680,PYT=GY+14,PYB=GY+360;
const FS=(p,id,x,y,s,f,r)=>TF(p,id,`translate(${x},${y}) rotate(${r||0}) scale(${f*s},${s})`);
const fishG=(p,n,c)=>Array.from({length:n},(_,i)=>`<g id="${p}fi${i}">${fishS(typeof c==="function"?c(i):c)}</g>`).join("");
const ONG=(p,pose,x,bob,fl)=>setCh(p,"ong","ong",pose,x,fl||1,bob);
const gnOv=(p,a)=>`<rect id="${p}gn" x="${PX0+3}" y="${PYT+2}" width="${PX1-PX0-3}" height="${PYB-PYT-42}" fill="#4f9a36" opacity="${a||0}"/>`;
const MERGE=["#cfe2ee","#d8e8f0","#c4d8e6"];

// ---------- đồ vật rượu đế, hèm nuôi heo ----------
const BA=(p,pose,x,bob,fl)=>setCh(p,"ba","ba",pose,x,fl||1,bob);
function pigS(sick){const c=sick?"#c8d89a":"#ffb0b8",n=sick?"#b8c880":"#ff94a0";return `<g ${ST}><path d="M-44 28V56M-14 30V58M24 30V58M52 28V56" stroke-width="12" fill="none"/><ellipse rx="76" ry="48" fill="${c}"/><path d="M-76 -10Q-98 -22 -88 -40Q-80 -26 -70 -22" fill="none" stroke-width="5"/><circle cx="66" cy="-8" r="34" fill="${c}"/><ellipse cx="96" cy="2" rx="16" ry="13" fill="${n}"/><circle cx="92" cy="-2" r="2.5" fill="#3b2a20" stroke="none"/><circle cx="101" cy="-2" r="2.5" fill="#3b2a20" stroke="none"/><path d="M50 -34Q56 -58 76 -46Z" fill="${c}"/><circle cx="64" cy="-16" r="4.5" fill="#fff"/><circle cx="65" cy="-16" r="2" fill="#3b2a20" stroke="none"/></g>`}
function pigSleep(){return `<g ${ST}><ellipse rx="76" ry="46" fill="#ffb0b8"/><path d="M-76 -10Q-98 -22 -88 -40Q-80 -26 -70 -22" fill="none" stroke-width="5"/><circle cx="66" cy="-2" r="34" fill="#ffb0b8"/><ellipse cx="96" cy="8" rx="16" ry="13" fill="#ff94a0"/><circle cx="92" cy="4" r="2.5" fill="#3b2a20" stroke="none"/><circle cx="101" cy="4" r="2.5" fill="#3b2a20" stroke="none"/><path d="M50 -28Q56 -52 76 -40Z" fill="#ffb0b8"/><path d="M52 -12Q62 -6 72 -12" fill="none" stroke-width="4"/><ellipse cx="62" cy="6" rx="14" ry="8" fill="#ff5a6a" opacity=".55" stroke="none"/></g>`}
function chaiS(){return `<g ${ST}><path d="M-20 0V-90Q-20 -112 -8 -126V-170H8V-126Q20 -112 20 -90V0Z" fill="#e9f7ff"/><rect x="-10" y="-186" width="20" height="18" rx="4" fill="#a8743a"/><rect x="-20" y="-84" width="40" height="40" fill="#fff"/><path d="M-8 -64h16" stroke="#c0392b" stroke-width="5"/></g>`}
function khapS(){return `<g ${ST}><path d="M-60 -110Q-96 -40 -70 30Q-50 80 0 80Q50 80 70 30Q96 -40 60 -110Z" fill="#a8683a"/><ellipse cy="-110" rx="60" ry="14" fill="#7a4a28"/><path d="M-82 -30Q0 -10 82 -30" fill="none" stroke="#7a4a28" stroke-width="5"/></g>`}
function lidS(){return `<g ${ST}><ellipse rx="72" ry="16" fill="#d8a060"/><rect x="-12" y="-30" width="24" height="18" rx="6" fill="#a8683a"/></g>`}
function gaS(){return `<g ${ST}><path d="M-44 -4Q-82 -40 -60 -78Q-40 -44 -30 -22Z" fill="#fff"/><ellipse rx="44" ry="36" fill="#fff"/><circle cx="34" cy="-34" r="22" fill="#fff"/><path d="M28 -58Q34 -78 44 -58Q50 -74 56 -56Z" fill="#e03a3a"/><path d="M52 -34L76 -28L52 -22Z" fill="#f0a020"/><circle cx="40" cy="-38" r="3.5" fill="#3b2a20" stroke="none"/><path d="M-6 36V60M12 36V60" stroke-width="5" fill="none"/></g>`}
function coinS(r){return `<g ${ST} stroke-width="3"><circle r="${r}" fill="#ffd84a"/><circle r="${r*0.6}" fill="none" stroke="#e0a030" stroke-width="3"/></g>`}
function personS(cap,body,gun){return `<g ${ST}><path d="M-20 0V-95M20 0V-95" stroke-width="18" fill="none"/><rect x="-36" y="-190" width="72" height="104" rx="18" fill="${body}"/><circle cy="-220" r="30" fill="#f2c9a0"/><path d="M-32 -230Q0 -276 32 -230Z" fill="${cap}"/><rect x="-38" y="-232" width="76" height="10" rx="4" fill="${cap}"/><path d="M-16 -204Q0 -198 16 -204" fill="none" stroke-width="3"/><circle cx="-10" cy="-220" r="3" fill="#3b2a20" stroke="none"/><circle cx="10" cy="-220" r="3" fill="#3b2a20" stroke="none"/>`+(gun?`<path d="M34 -150L66 -270" stroke="#6a4a2a" stroke-width="10" fill="none"/>`:"")+`</g>`}
function stoveS(p){return `<g><path d="M-110 0Q-110 -120 0 -120Q110 -120 110 0Z" fill="${CLAY}" ${ST}/><path d="M-50 0Q-50 -70 0 -70Q50 -70 50 0Z" fill="#3b2a20" ${ST}/><g id="${p}fl" transform="translate(0,-4)"><path d="M0 0Q-40 -26 0 -76Q40 -26 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -4Q-18 -20 0 -46Q18 -20 0 -4Z" fill="#ffe36b"/></g><g transform="translate(0,-148)">${potS()}</g></g>`}
function flameA(p,t,k){TF(p,"fl",`translate(0,-4) scale(${(1+0.14*Math.sin(t*14))*(k||1)},${(1+0.22*Math.sin(t*11+1))*(k||1)})`)}
function puffs(p,n){return Array.from({length:n},(_,i)=>`<circle id="${p}pf${i}" r="16" fill="#fff" fill-opacity=".8" ${ST} stroke-width="3"/>`).join("")}
function puffA(p,n,t,x,y,h,on){for(let i=0;i<n;i++){const ph=((t*0.6+i/n)%1);TF(p,"pf"+i,`translate(${x+Math.sin(ph*7+i)*16+i*8-n*4},${y-ph*h}) scale(${0.6+ph*1.1})`);OP(p,"pf"+i,on*(1-ph)*0.9)}}
function sparks(p,n){return Array.from({length:n},(_,i)=>`<g id="${p}sp${i}">${star(16)}</g>`).join("")}
function sparkA(p,n,lt,t,t0,pts){spark(p,n,lt,t,t0,pts)}
function arrowS(c){return `<path d="M-60 0H40M20 -30L60 0L20 30" fill="none" stroke="${c||"#ff7a2e"}" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/>`}
function dropS(p,n){return Array.from({length:n},(_,i)=>`<circle id="${p}dp${i}" r="6" fill="#e9f7ff" ${ST} stroke-width="3"/>`).join("")}
function domeS(p){return `<g><path d="M-130 0Q-130 -140 0 -140Q130 -140 130 0Z" fill="#b8b8c0" ${ST}/><path d="M-100 0Q-100 -106 0 -106Q100 -106 100 0Z" fill="#7a4a28"/>`+[[-50,-30],[0,-52],[50,-30],[-20,-14],[30,-70]].map(([x,y],i)=>`<g id="${p}bc${i}" transform="translate(${x},${y})"><g transform="scale(1.1)">${critS().replace("#ffd0e0","#8be07a")}</g></g>`).join("")+`</g>`}
function domeA(p,t){for(let i=0;i<5;i++){const xs=[-50,0,50,-20,30][i],ys=[-30,-52,-30,-14,-70][i];TF(p,"bc"+i,`translate(${xs+Math.sin(t*1.6+i*2)*14},${ys+Math.sin(t*2+i)*7}) scale(${1+0.2*Math.sin(t*8+i)})`)}}
function gasS(p,n){return Array.from({length:n},(_,i)=>`<circle id="${p}gs${i}" r="10" fill="#ffe9a0" fill-opacity=".75" stroke="#e0b030" stroke-width="3"/>`).join("")}
function gasA(p,n,t,x,y,w,h,on){for(let i=0;i<n;i++){const ph=((t*0.5+i/n)%1);TF(p,"gs"+i,`translate(${x+((i*47)%w)-w/2+Math.sin(ph*6+i)*10},${y-ph*h}) scale(${0.7+ph*0.5})`);OP(p,"gs"+i,on*(1-ph*0.7))}}
// bộ nấu rượu: bếp + nồi + ống + thùng nước lạnh + chai
function appS(p){return `<g id="${p}ap"><path d="M20 0Q20 -90 100 -90Q180 -90 180 0Z" fill="${CLAY}" ${ST}/><g id="${p}fl" transform="translate(100,-4)"><path d="M0 0Q-44 -30 0 -86Q44 -30 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -4Q-20 -22 0 -52Q20 -22 0 -4Z" fill="#ffe36b"/></g><g transform="translate(100,-118)">${potS()}</g><path d="M30 -204Q100 -310 170 -204Z" fill="#8a8a94" ${ST}/>`
 +`<rect x="392" y="-170" width="14" height="170" fill="#a8743a" ${ST}/><rect x="614" y="-170" width="14" height="170" fill="#a8743a" ${ST}/><rect x="380" y="-420" width="260" height="250" rx="14" fill="#7fd0f0" ${ST}/><path d="M392 -380h60M560 -230h50M420 -190h40" stroke="#e9fbff" stroke-width="5" stroke-linecap="round" opacity=".9"/><g transform="translate(580,-380)">${star(14,"#ffffff")}</g><g transform="translate(430,-290)">${star(12,"#ffffff")}</g>`
 +`<path d="M100 -257V-340H420H600V-295H440V-250H600V-215H520V-150" fill="none" stroke="#8a8a94" stroke-width="22" stroke-linejoin="round"/><path d="M100 -257V-340H420H600V-295H440V-250H600V-215H520V-150" fill="none" stroke="#c8c8d0" stroke-width="12" stroke-linejoin="round"/><path id="${p}vp" d="M100 -257V-340H420H600V-295H440V-250H600V-215H520V-150" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-dasharray="14 34"/>`
 +dropS(p,3)+`<g transform="translate(520,0) scale(.7)">${chaiS()}<path id="${p}lq" d="M-18 0V-80Q0 -88 18 -80V0Z" fill="#cfeffc" stroke="none"/></g></g>`}
function appA(p,t,lv){flameA(p,t,1.2);$(p+"vp").setAttribute("stroke-dashoffset",-t*60);for(let i=0;i<3;i++){const ph=((t*1.3+i/3)%1);TF(p,"dp"+i,`translate(520,${-150+ph*80})`);OP(p,"dp"+i,ph<0.9?1:0)}TF(p,"lq",`scale(1,${Math.max(0.01,lv+0.04*Math.sin(t*2))})`)}
const lerp=(a,b,u)=>a+(b-a)*u;
const apTF=(s,ax,ay,sx,sy)=>`translate(${sx-ax*s},${sy-ay*s}) scale(${s})`;
const tray=(x,y,s)=>`<g transform="translate(${x},${y}) scale(${s})"><ellipse rx="150" ry="30" fill="#d8b878" ${ST}/><ellipse rx="120" ry="20" fill="#e8cc92"/></g>`;
const sparkPts=[[80,420],[640,380],[120,980],[610,940],[360,300]];

// ---------- đồ vật đậu phụ, bã đậu, heo, hầm khí ----------
const TI=(p,pose,x,bob,fl)=>setCh(p,"ti","ti",pose,x,fl||1,bob);
const many=(p,id,n,m)=>Array.from({length:n},(_,i)=>`<g id="${p}${id}${i}">${typeof m==="function"?m(i):m}</g>`).join("");
const bigX=()=>`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#e84a3a" stroke-width="22" stroke-linecap="round"/>`;
const okS=()=>`<circle r="52" fill="#2e9a3a" ${ST}/><path d="M-22 0L-6 18L24 -18" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const arrS=c=>`<path d="M-30 -20H10V-40L50 0L10 40V20H-30Z" fill="${c}" ${ST}/>`;
const Qm=(p,x,y,lt,t)=>TF(p,"q",scl(x,y,pop(lt,0.3,0.35),Math.sin(t*5)*8));
const PS=(p,id,x,y,s,r)=>TF(p,id,`translate(${x},${y}) rotate(${r||0}) scale(${s})`);
const bubbleZ=(p,id,inner)=>`<g id="${p}${id}"><circle r="88" fill="#fff" ${ST}/><circle cx="-60" cy="84" r="14" fill="#fff" ${ST}/><circle cx="-84" cy="112" r="8" fill="#fff" ${ST}/>${inner}</g>`;
const sourZ=()=>`<circle r="50" fill="#ffe36b" ${ST}/><path d="M-26 -12L-10 -8M26 -12L10 -8" stroke="#3b2a20" stroke-width="5" stroke-linecap="round"/><path d="M-22 22Q-11 8 0 22Q11 8 22 22" stroke="#3b2a20" stroke-width="5" fill="none" stroke-linecap="round"/>`;
const tofuZ=()=>`<rect x="-46" y="-40" width="92" height="80" rx="12" fill="#fffbe8" ${ST}/><path d="M-30 -20H30M-30 2H30M-30 24H30" stroke="#e6dcb4" stroke-width="4" stroke-linecap="round"/>`;
const beanZ=()=>`<ellipse rx="14" ry="10" fill="#e8c46a" ${ST} stroke-width="3"/><path d="M-6 -3q6 -4 12 0" stroke="#fff3c0" stroke-width="3" fill="none" stroke-linecap="round"/>`;
const millZ=p=>`<ellipse cy="26" rx="84" ry="22" fill="#8e8e96" ${ST}/><g id="${p}mt"><ellipse cy="-6" rx="78" ry="20" fill="#b4b4bc" ${ST}/><path d="M-60 -6q60 14 120 0" stroke="#8e8e96" stroke-width="4" fill="none"/><path d="M52 -14L96 -66" stroke="#a8743a" stroke-width="9" stroke-linecap="round"/><circle cx="98" cy="-68" r="9" fill="#a8743a" ${ST}/></g><path d="M-26 -22L-40 -66H40L26 -22Z" fill="#c98b52" ${ST}/>`;
const clothZ=()=>`<rect x="-80" y="-24" width="160" height="14" rx="6" fill="#a8743a" ${ST}/><path d="M-56 -8H56Q66 40 26 84H-26Q-66 40 -56 -8Z" fill="#f4eed8" ${ST}/><path d="M-40 14Q0 28 40 14" stroke="#d8cfa8" stroke-width="4" fill="none"/>`;
const bowlY=()=>`<path d="M-40 -20Q-40 22 0 22Q40 22 40 -20Z" fill="#c98b52" ${ST}/><ellipse cy="-20" rx="40" ry="9" fill="#e8f4d0" ${ST}/>`;
const stoneZ=()=>`<ellipse cy="2" rx="86" ry="10" fill="#e0b070" ${ST}/><path d="M-50 -2Q-58 -32 -24 -48Q12 -60 44 -36Q60 -14 46 -2Z" fill="#a9a9ae" ${ST}/><path d="M-28 -30Q-10 -44 14 -42" stroke="#d6d6dc" stroke-width="5" fill="none" stroke-linecap="round"/>`;
const frameZ=()=>`<rect x="-96" y="-8" width="192" height="18" rx="6" fill="#a8743a" ${ST}/><rect x="-92" y="-120" width="14" height="114" rx="5" fill="#a8743a" ${ST}/><rect x="78" y="-120" width="14" height="114" rx="5" fill="#a8743a" ${ST}/>`;
const troughZ=f=>`<path d="M-96 -34H96L74 26H-74Z" fill="#a8743a" ${ST}/>`+(f?`<path d="M-78 -34Q-40 -64 0 -66Q40 -64 78 -34Z" fill="#f3e8c4" ${ST}/>`:"");
const gankZ=()=>`<path d="M-160 -80Q0 -56 160 -80" stroke="#a8743a" stroke-width="12" fill="none" stroke-linecap="round"/><path d="M-130 -70V-30M130 -70V-30" stroke="#3b2a20" stroke-width="4"/><g transform="translate(-130,0)"><path d="M-54 -30Q-56 36 0 42Q56 36 54 -30Z" fill="#d8b878" ${ST}/><g transform="translate(0,-30) scale(.7)">${tofuZ()}</g></g><g transform="translate(130,0)"><path d="M-54 -30Q-56 36 0 42Q56 36 54 -30Z" fill="#d8b878" ${ST}/><g transform="translate(0,-30) scale(.7)">${tofuZ()}</g></g>`;
const tableZ=()=>`<rect x="-130" y="-120" width="260" height="14" rx="5" fill="#a8743a" ${ST}/><rect x="-116" y="-106" width="14" height="106" rx="4" fill="#a8743a" ${ST}/><rect x="102" y="-106" width="14" height="106" rx="4" fill="#a8743a" ${ST}/><g transform="translate(-70,-158) scale(.78)">${tofuZ()}</g><g transform="translate(0,-158) scale(.78)">${tofuZ()}</g><g transform="translate(70,-158) scale(.78)">${tofuZ()}</g>`;
const virusZ=()=>`<g ${ST} stroke-width="3">`+Array.from({length:8},(_,i)=>`<path d="M0 0L${Math.cos(i*Math.PI/4)*34} ${Math.sin(i*Math.PI/4)*34}" stroke-width="6"/><circle cx="${Math.cos(i*Math.PI/4)*36}" cy="${Math.sin(i*Math.PI/4)*36}" r="6" fill="#8a4ab8"/>`).join("")+`<circle r="24" fill="#a86ad8"/></g><circle cx="-8" cy="-4" r="3.4" fill="#fff"/><circle cx="8" cy="-4" r="3.4" fill="#fff"/><path d="M-9 -10L-2 -6M10 -10L3 -6" stroke="#241a17" stroke-width="3" stroke-linecap="round"/>`;
const ache=()=>`<path d="M-30 0q10 -16 20 0t20 0t20 0" stroke="#8a4ab8" stroke-width="7" fill="none" stroke-linecap="round"/>`;
const bactZ=()=>`<rect x="-24" y="-13" width="48" height="26" rx="13" fill="#ffd45a" ${ST} stroke-width="3"/><circle cx="-7" cy="-3" r="3.4" fill="#3b2a20"/><circle cx="8" cy="-3" r="3.4" fill="#3b2a20"/><path d="M-7 5Q0 11 8 5" stroke="#3b2a20" stroke-width="3" fill="none" stroke-linecap="round"/>`;
const airZ=()=>`<g stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round"><path d="M-60 0q30 -24 60 0t60 0"/><path d="M-40 28q30 -24 60 0t60 0"/></g>`;
const blueFlame=s=>s.replace("#ff9a2e","#3a8ce8").replace("#ffe36b","#bfe4ff");
const hamZ=(p,o)=>{o=o||{};let s=`<path d="M-150 0Q-150 -160 0 -160Q150 -160 150 0Z" fill="#c98b52" ${ST}/><path d="M-118 0Q-118 -128 0 -128Q118 -128 118 0Z" fill="#4a2e1c"/><rect x="-118" y="-78" width="236" height="78" fill="#7a4a28"/><path d="M-118 -78q30 -8 60 0t60 0t60 0t58 0" stroke="#9a6a3c" stroke-width="5" fill="none"/>`;
 s+=many(p,"hp",o.poop==null?3:o.poop,()=>`<g transform="scale(.6)">${poopS()}</g>`);
 s+=many(p,"hb",o.bac||0,()=>`<g transform="scale(.62)">${bactZ()}</g>`);
 s+=many(p,"hg",o.gas||0,()=>`<circle r="10" fill="#ffe9a0" fill-opacity=".8" stroke="#e0b030" stroke-width="3"/>`);
 if(o.lid)s+=`<rect x="-36" y="-186" width="72" height="30" rx="8" fill="#a8743a" ${ST}/>`;
 return s};
const hamA=(p,t,n,nb,ng)=>{for(let i=0;i<3;i++){if($(p+"hp"+i))TF(p,"hp"+i,`translate(${-60+i*60},${-78+Math.sin(t*2+i)*2})`)}for(let i=0;i<nb;i++){const x=((i*53)%150)-75+Math.sin(t*2+i)*8,y=-14-((i*29)%52)+Math.cos(t*2.4+i)*5;TF(p,"hb"+i,`translate(${x},${y}) rotate(${Math.sin(t*3+i)*14})`)}for(let i=0;i<ng;i++){const ph=((t*0.5+i/Math.max(1,ng))%1);TF(p,"hg"+i,`translate(${((i*61)%140)-70+Math.sin(ph*6+i)*8},${-80-ph*44}) scale(${0.7+ph*0.4})`);OP(p,"hg"+i,Math.sin(ph*Math.PI))}};
const NODE=[[360,430],[588,596],[501,864],[219,864],[132,596]];
const loopZ=p=>{let s="";for(let i=0;i<5;i++){const a=NODE[i],b=NODE[(i+1)%5];const mx=(a[0]+b[0])/2,my=(a[1]+b[1])/2,ang=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI;s+=`<g id="${p}ar${i}" transform="translate(${mx},${my}) rotate(${ang})"><path d="M-16 -16L16 0L-16 16Z" fill="#3a8ce8" ${ST}/></g>`}
 const ic=[()=>`<g transform="scale(.8)">${tofuZ()}</g>`,()=>`<g transform="translate(0,26) scale(.46)">${heapS("#f3e8c4")}</g>`,()=>`<g transform="translate(0,16) scale(.5)">${pigS(false)}</g>`,()=>`<g transform="translate(0,16) scale(1.1)">${poopS()}</g>`,()=>`<g transform="translate(0,26) scale(.7)">${blueFlame(`<path d="M0 0Q-44 -30 0 -86Q44 -30 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -4Q-20 -22 0 -52Q20 -22 0 -4Z" fill="#ffe36b"/>`)}</g>`];
 for(let i=0;i<5;i++)s+=`<g id="${p}nd${i}"><circle r="78" fill="#fff" ${ST}/>${ic[i]()}</g>`;
 return s+`<g id="${p}xx">${bigX()}</g>`};
const loopA=(p,lt,d,t,mode)=>{const act=Math.floor(clamp(lt/d)*5.2)%5;for(let i=0;i<5;i++){const k=mode==="stop"?(i===0?1:0.9):pop(lt,i*d/6,0.3)*(i===act?1.12+0.05*Math.sin(t*10):1);PS(p,"nd"+i,NODE[i][0],NODE[i][1],k);OP(p,"nd"+i,mode==="stop"&&i!==0?0.55:1);const on=mode==="stop"?0.3:clamp((lt-(i+0.5)*d/6)/0.2);OP(p,"ar"+i,on)}
 PS(p,"xx",NODE[2][0],NODE[2][1],mode==="stop"?pop(lt,0.5,0.3)*1.5:0.001)};
const SCN=[];
// 0 ĐẬU PHỤ: LỜI ÍT
SCN[0]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}tb">${tableZ()}</g>`+many(p,"cn",3,()=>coinS(18))+char(p,"ong")+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"tb",200,GY+10,1.25);for(let i=0;i<3;i++)PS(p,"cn"+i,370+i*0+0,0,0.001);PS(p,"cn0",160,GY-148+Math.sin(t*3)*3,pop(lt,0.5,0.3));PS(p,"cn1",220,GY-148+Math.sin(t*3+1)*3,pop(lt,0.9,0.3));PS(p,"cn2",280,GY-148+Math.sin(t*3+2)*3,0.001);ONG(p,"dung",470,idle(t));BA(p,"dung",620,idle(t,1),-1);sun12(p,lt,t)}});
// 1 VẪN KHÔNG BỎ NGHỀ
SCN[1]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}tf">${tofuZ()}</g><g id="${p}ok">${okS()}</g>`+sparks(p,4),
 a:(lt,d,t)=>{PS(p,"tf",360,GY-140,3.6*pop(lt,0.1,0.4),Math.sin(t*4)*3);PS(p,"ok",600,GY-380,pop(lt,0.7,0.3)*1.2);sparkA(p,4,lt,t,1.0,sparkPts);sun12(p,lt,t)}});
// 2 CU TÍ HỎI
SCN[2]=p=>({b:()=>meadow(p,"day",true)+char(p,"ti")+bubbleZ(p,"bu",`<g transform="scale(1.6)">${coinS(26)}</g>`)+txt(p+"q",0,0,150,"#ffe36b","?",14),
 a:(lt,d,t)=>{TI(p,"suy_nghi",190,idle(t));PS(p,"bu",260,GY-480,pop(lt,0.3,0.4));Qm(p,430,GY-450,lt,t);sun12(p,lt,t)}});
// 3 XAY ĐẬU
SCN[3]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}ml">${millZ(p)}</g>`+many(p,"bn",6,beanZ)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"ml",520,GY+10,1.7);TF(p,"mt",`rotate(${Math.sin(t*6)*5})`);BA(p,"chi_tay",150,idle(t));for(let i=0;i<6;i++){const ph=((t*0.8+i/6)%1);PS(p,"bn"+i,520+(i%3-1)*26,GY-330+ph*215,1,ph*220);OP(p,"bn"+i,Math.sin(ph*Math.PI)*1.2)}sun12(p,lt,t)}});
// 4 LỌC LẤY NƯỚC
SCN[4]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}pt">${potS()}</g><g id="${p}cb">${clothZ()}</g>`+many(p,"dr",4,()=>`<circle r="8" fill="#fffbe8" ${ST} stroke-width="3"/>`)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"pt",520,GY-30,1.5);TF(p,"cb",`translate(520,${GY-390}) scale(1.5,${1.5*(1+0.05*Math.sin(t*6))})`);BA(p,"chi_tay",170,idle(t));for(let i=0;i<4;i++){const ph=((t*0.9+i/4)%1);PS(p,"dr"+i,520+(i%2?12:-12),GY-262+ph*105,1);OP(p,"dr"+i,Math.sin(ph*Math.PI)*1.3)}sun12(p,lt,t)}});
// 5 NƯỚC CHUA: ĐÔNG LẠI
SCN[5]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}pt">${potS()}</g><g id="${p}bw">${bowlY()}</g>`+many(p,"cu",7,()=>`<circle r="12" fill="#fffbe8" ${ST} stroke-width="3"/>`)+many(p,"dr",5,()=>`<circle r="6" fill="#e8f4d0" ${ST} stroke-width="3"/>`)+puffs(p,5)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"pt",400,GY-30,1.5);PS(p,"bw",600,GY-380,1.3,-38);BA(p,"chi_tay",140,idle(t));for(let i=0;i<5;i++){const ph=((t*1.1+i/5)%1);PS(p,"dr"+i,566-ph*70,GY-355+ph*190,1);OP(p,"dr"+i,Math.sin(ph*Math.PI)*1.2)}for(let i=0;i<7;i++){PS(p,"cu"+i,400+((i*47)%150)-75,GY-160+((i*13)%14)-4,pop(lt,0.5+i*0.25,0.3)*(1+0.1*Math.sin(t*3+i)))}puffA(p,5,t,400,GY-250,140,0.9);sun12(p,lt,t)}});
// 6 ÉP THÀNH BÌA ĐẬU
SCN[6]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}fr">${frameZ()}</g><g id="${p}tf">${tofuZ()}</g><g id="${p}st">${stoneZ()}</g><g id="${p}ok">${okS()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{const u=ease(clamp(lt/(d*0.6)));PS(p,"fr",500,GY+14,1.7);PS(p,"tf",500,GY-62,2.3,0);TF(p,"tf",`translate(500,${GY-62}) scale(2.3,${2.3*(1-0.28*u)})`);PS(p,"st",500,GY-400+u*190,1.5);PS(p,"ok",640,GY-450,pop(lt,d*0.7,0.3));BA(p,"chi_tay",170,idle(t));sun12(p,lt,t)}});
// 7 GÁNH RA CHỢ
SCN[7]=p=>({b:()=>meadow(p,"day",true)+char(p,"ong")+`<g id="${p}gk">${gankZ()}</g><g id="${p}sg"><rect x="-90" y="-30" width="180" height="62" rx="10" fill="#d6a64a" ${ST}/>${txt(p+"sgt",0,18,46,"#fff","CHỢ",7)}</g>`,
 a:(lt,d,t)=>{const u=ease(clamp(lt/(d*0.9)));ONG(p,"chi_tay",150,idle(t));PS(p,"gk",320+u*140,GY-90+Math.sin(t*8)*6,1.0,Math.sin(t*6)*3);PS(p,"sg",600,GY-330,1.0);sun12(p,lt,t)}});
// 8 LỜI CHẲNG CÒN MẤY
SCN[8]=p=>({b:()=>meadow(p,"day",true)+many(p,"cn",6,()=>coinS(30))+char(p,"ong")+bubbleZ(p,"bu",sourZ()),
 a:(lt,d,t)=>{ONG(p,"suy_nghi",150,idle(t));const u=ease(clamp((lt-0.3)/(d*0.6)));for(let i=0;i<6;i++){const hx=420+(i%3)*42,hy=GY-70-Math.floor(i/3)*42;PS(p,"cn"+i,i===0?hx:hx+u*(220+i*30),i===0?hy:hy-u*(140+i*20),1);OP(p,"cn"+i,i===0?1:1-clamp(u*1.1))}PS(p,"bu",300,GY-480,pop(lt,0.6,0.4));sun12(p,lt,t)}});
// 9 ĐỐNG BÃ ĐẬU
SCN[9]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}hp">${heapS("#f3e8c4")}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"hp",440,GY+8,2.4*pop(lt,0.1,0.4));BA(p,"ngac_nhien",150,idle(t)*2)}});
// 10 CHUA, HÔI CẢ NHÀ
SCN[10]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}hp">${heapS("#f3e8c4")}</g>`+many(p,"fy",3,flyS)+smell(p,3)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"hp",440,GY+8,2.4);const c=Math.min(1,lt/(d*0.8));$(p+"hp").innerHTML=heapS(lerpC("#f3e8c4","#c9c070",c));for(let i=0;i<3;i++){const a=t*3+i*2.1;PS(p,"fy"+i,440+Math.cos(a)*(110+i*20),GY-250+Math.sin(a*1.3)*50,1.3)}for(let i=0;i<3;i++){const ph=((t*0.6+i/3)%1);TF(p,"sm"+i,`translate(${380+i*90},${GY-300-ph*170}) rotate(90) scale(.55)`);OP(p,"sm"+i,Math.sin(ph*Math.PI)*0.9*c)}BA(p,"ngac_nhien",150,idle(t)*2)}});
// 11 ĐỔ THẲNG CHO HEO
SCN[11]=p=>({b:()=>meadow(p,"warm",true)+`<g id="${p}tr">${troughZ(false)}</g><g id="${p}pg">${pigS(false)}</g><g id="${p}bk">${bucketS("#8a96a0")}</g>`+many(p,"ok",6,()=>`<ellipse rx="12" ry="8" fill="#f3e8c4" ${ST} stroke-width="3"/>`)+char(p,"ba"),
 a:(lt,d,t)=>{const k=ease(clamp((lt-0.3)/0.7));PS(p,"tr",330,GY+14,1.2);TF(p,"pg",`translate(520,${GY-34}) scale(-1.05,1.05)`);PS(p,"bk",330,GY-330,2.1,-70*k);BA(p,"chi_tay",120,idle(t));for(let i=0;i<6;i++){const ph=((t*1.1+i/6)%1);PS(p,"ok"+i,300+i*12-ph*0,GY-290+ph*240,1);OP(p,"ok"+i,k>0.6?Math.sin(ph*Math.PI)*1.2:0)}sun12(p,lt,t)}});
// 12 BÃ SỐNG: ĐAU BỤNG
SCN[12]=p=>({b:()=>meadow(p,"warm",true)+`<g id="${p}hp">${heapS("#f3e8c4")}</g><g id="${p}x">${bigX()}</g><g id="${p}p1">${pigS(true)}</g><g id="${p}p2">${pigS(true)}</g><g id="${p}a1">${ache()}</g><g id="${p}a2">${ache()}</g>`,
 a:(lt,d,t)=>{PS(p,"hp",360,GY+8,1.1);PS(p,"x",360,GY-130,pop(lt,0.5,0.3)*1.3);TF(p,"p1",`translate(160,${GY-40+Math.sin(t*5)*2}) scale(-0.85,0.85)`);TF(p,"p2",`translate(580,${GY-40+Math.sin(t*5+1)*2}) scale(0.85,0.85)`);PS(p,"a1",160,GY-190+Math.sin(t*6)*5,1);PS(p,"a2",580,GY-190+Math.sin(t*6+2)*5,1);sun12(p,lt,t)}});
// 13 BÃ PHẢI NẤU CHÍN
SCN[13]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}sv">${stoveS(p)}</g>`+many(p,"lf",4,()=>leafS("#8bd06a"))+many(p,"gr",5,grainS)+puffs(p,5)+`<g id="${p}ok">${okS()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"sv",520,GY,1.3);flameA(p,t,1);ONG(p,"chi_tay",150,idle(t));for(let i=0;i<4;i++){const ph=((t*0.7+i/4)%1);PS(p,"lf"+i,430+i*38,GY-500+ph*230,1.1,ph*200)}for(let i=0;i<5;i++){const ph=((t*0.9+i/5)%1);PS(p,"gr"+i,440+i*30,GY-480+ph*210,1.2,ph*300)}puffA(p,5,t,520,GY-420,150,0.9);PS(p,"ok",640,GY-560,pop(lt,d*0.7,0.3))}});
// 14 BÃ ĐẬU NHIỀU ĐẠM
SCN[14]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}tr">${troughZ(true)}</g><g id="${p}pg">${pigS(false)}</g>`+sparks(p,4),
 a:(lt,d,t)=>{const g=0.8+0.5*ease(clamp(lt/d));PS(p,"tr",530,GY+14,1.2);PS(p,"pg",300,GY-34*g-4,g);sparkA(p,4,lt,t,0.6,sparkPts);sun12(p,lt,t)}});
// 15 BÁN MỘT LỨA: CÓ LỜI
SCN[15]=p=>({b:()=>meadow(p,"day",true)+many(p,"cn",9,()=>coinS(26))+char(p,"ong")+char(p,"ba")+sparks(p,4),
 a:(lt,d,t)=>{ONG(p,"ngac_nhien",230,idle(t)*2);BA(p,"ngac_nhien",490,idle(t,1)*2,-1);for(let i=0;i<9;i++){const ph=((t*0.55+i*0.113)%1);PS(p,"cn"+i,70+((i*83)%580),100+ph*(GY-80),1,ph*420)}sparkA(p,4,lt,t,0.4,sparkPts);sun12(p,lt,t)}});
// 16 NUÔI THÊM MẤY CHUỒNG
SCN[16]=p=>({b:()=>meadow(p,"day",true)+many(p,"pg",5,()=>pigS(false))+char(p,"ong"),
 a:(lt,d,t)=>{ONG(p,"chi_tay",110,idle(t));const pos=[[260,GY-100,0.72],[430,GY-100,0.72],[600,GY-100,0.72],[340,GY-20,0.9],[540,GY-20,0.9]];for(let i=0;i<5;i++)PS(p,"pg"+i,pos[i][0],pos[i][1]+Math.sin(t*4+i)*2,pos[i][2]*pop(lt,0.2+i*0.35,0.35));sun12(p,lt,t)}});
// 17 PHÂN ĐỔ RA MƯƠNG
SCN[17]=p=>({b:()=>meadow(p,"warm",true)+`<rect x="0" y="${GY+90}" width="720" height="78" fill="#2f3a2a"/><path d="M0 ${GY+90}H720M0 ${GY+168}H720" stroke="#3b2a20" stroke-width="5"/><g id="${p}p1">${pigS(false)}</g><g id="${p}p2">${pigS(false)}</g>`+many(p,"pp",4,()=>poopS())+smell(p,3)+`<g id="${p}sh"><path d="M20 ${GY+114}q40 -10 80 0t80 0" stroke="#5a6a4a" stroke-width="4" fill="none"/></g>`,
 a:(lt,d,t)=>{TF(p,"p1",`translate(210,${GY-34}) scale(0.9,0.9)`);TF(p,"p2",`translate(500,${GY-34}) scale(-0.9,0.9)`);for(let i=0;i<4;i++){const ph=((t*0.25+i/4)%1);PS(p,"pp"+i,-60+ph*840,GY+138+Math.sin(t*3+i)*3,0.7)}for(let i=0;i<3;i++){const ph=((t*0.6+i/3)%1);TF(p,"sm"+i,`translate(${180+i*170},${GY+40-ph*210}) rotate(90) scale(.55)`);OP(p,"sm"+i,Math.sin(ph*Math.PI)*0.9)}TF(p,"sh",`translate(${(t*50)%160-160},0)`);sun12(p,lt,t)}});
// 18 HÀNG XÓM NHĂN MẶT
SCN[18]=p=>({b:()=>meadow(p,"warm",true)+`<g id="${p}nb">${personS("#c0392b","#3f8f6f",false)}</g>`+bubbleZ(p,"bu",sourZ())+smell(p,3),
 a:(lt,d,t)=>{PS(p,"nb",470,GY+6+idle(t),1.7);PS(p,"bu",330,GY-540,pop(lt,0.3,0.4));for(let i=0;i<3;i++){const ph=((t*0.5+i/3)%1);TF(p,"sm"+i,`translate(${140+ph*240},${GY-230-i*60+Math.sin(ph*9+i)*10}) scale(.6)`);OP(p,"sm"+i,Math.sin(ph*Math.PI)*0.9)}sun12(p,lt,t)}});
// 19 XÂY HẦM KÍN
SCN[19]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hm">${hamZ(p,{poop:0})}</g><g id="${p}sh">${shovelS()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"hm",470,GY+250,1.3*pop(lt,0.3,0.5));ONG(p,"chi_tay",150,idle(t));PS(p,"sh",300+Math.sin(t*5)*12,GY-60,1.4,-18+Math.sin(t*5)*10);hamA(p,t,0,0,0);sun12(p,lt,t)}});
// 20 TRONG HẦM: KHÔNG CÓ KHÔNG KHÍ
SCN[20]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hm">${hamZ(p,{lid:true})}</g><g id="${p}ai">${airZ()}</g><g id="${p}x">${bigX()}</g>`,
 a:(lt,d,t)=>{PS(p,"hm",360,GY+270,1.9);hamA(p,t,0,0,0);PS(p,"ai",190+Math.sin(t*3)*16,GY-250,1.4);PS(p,"x",190,GY-250,pop(lt,0.6,0.3)*1.1);sun12(p,lt,t)}});
// 21 VI KHUẨN ĂN PHÂN
SCN[21]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hm">${hamZ(p,{lid:true,bac:6,gas:6})}</g>`,
 a:(lt,d,t)=>{PS(p,"hm",360,GY+270,1.9);hamA(p,t,3,6,6);sun12(p,lt,t)}});
// 22 DẪN KHÍ VÀO BẾP
SCN[22]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hm">${hamZ(p,{lid:true,gas:3,bac:3})}</g><path d="M190 ${GY+30}V${GY-110}H540V${GY-190}" fill="none" stroke="#8a8a94" stroke-width="22" stroke-linejoin="round"/><path d="M190 ${GY+30}V${GY-110}H540V${GY-190}" fill="none" stroke="#c8c8d0" stroke-width="12" stroke-linejoin="round"/>`+many(p,"gs",5,()=>`<circle r="9" fill="#ffe9a0" stroke="#e0b030" stroke-width="3"/>`)+`<g id="${p}sv">${blueFlame(stoveS(p))}</g>`+puffs(p,4)+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"hm",190,GY+240,0.95);hamA(p,t,3,3,3);PS(p,"sv",540,GY,1.0);flameA(p,t,0.9);ONG(p,"chi_tay",360,idle(t));for(let i=0;i<5;i++){const ph=((t*0.35+i/5)%1);let x,y;if(ph<0.34){x=190;y=GY+30-(ph/0.34)*140}else if(ph<0.8){x=190+((ph-0.34)/0.46)*350;y=GY-110}else{x=540;y=GY-110-((ph-0.8)/0.2)*80}PS(p,"gs"+i,x,y,1)}puffA(p,4,t,540,GY-310,110,0.8);sun12(p,lt,t)}});
// 23 NẤU NỒI ĐẬU MỚI
SCN[23]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}sv">${blueFlame(stoveS(p))}</g>`+puffs(p,5)+sparks(p,4)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"sv",520,GY,1.4);flameA(p,t,1.05);BA(p,"chi_tay",170,idle(t));puffA(p,5,t,520,GY-440,160,0.9);sparkA(p,4,lt,t,0.8,sparkPts)}});
// 24 VÒNG KHÉP KÍN
SCN[24]=p=>({b:()=>meadow(p,"day",true)+loopZ(p),
 a:(lt,d,t)=>{loopA(p,lt,d,t,"run");sun12(p,lt,t)}});
// 25 HẦM KÍN, XA LỬA
SCN[25]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hm">${hamZ(p,{lid:true,gas:3,bac:3})}</g><g id="${p}fl2">${blueFlame(`<path d="M0 0Q-44 -30 0 -86Q44 -30 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -4Q-20 -22 0 -52Q20 -22 0 -4Z" fill="#ffe36b"/>`)}</g><g id="${p}ar">${arrS("#e84a3a")}</g><g id="${p}ok">${okS()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"hm",520,GY+250,1.2);hamA(p,t,3,3,3);BA(p,"chi_tay",330,idle(t));PS(p,"fl2",110,GY-10,1.3,Math.sin(t*10)*3);PS(p,"ar",230,GY-300,1.0,0);PS(p,"ok",520,GY-380,pop(lt,0.8,0.3));sun12(p,lt,t)}});
// 26 HEO GẶP DỊCH BỆNH
SCN[26]=p=>({b:()=>meadow(p,"dark",false)+`<g id="${p}p1">${pigS(true)}</g><g id="${p}p2">${pigS(true)}</g>`+many(p,"vi",4,virusZ)+char(p,"ong"),
 a:(lt,d,t)=>{ONG(p,"ngac_nhien",110,idle(t)*2);TF(p,"p1",`translate(330,${GY-40}) scale(0.85,0.85)`);TF(p,"p2",`translate(560,${GY-40}) scale(-0.85,0.85)`);for(let i=0;i<4;i++){const a=t*1.4+i*1.6;PS(p,"vi"+i,330+i*70+Math.cos(a)*40,GY-300+Math.sin(a*1.2)*40,pop(lt,0.3+i*0.2,0.3)*0.9,t*40)}}});
// 27 CẢ VÒNG ĐỨNG LẠI
SCN[27]=p=>({b:()=>meadow(p,"dark",false)+loopZ(p),
 a:(lt,d,t)=>{loopA(p,lt,d,t,"stop")}});
// 28 TÍ CƯỜI
SCN[28]=p=>({b:()=>meadow(p,"day",true)+char(p,"ti")+`<g id="${p}tb">${tableZ()}</g><g id="${p}pg">${pigS(false)}</g><g id="${p}sg"><rect x="-120" y="-34" width="240" height="68" rx="10" fill="#d6a64a" ${ST}/>${txt(p+"sgt",0,16,40,"#fff","TIỆM ĐẬU PHỤ",6)}</g>`+sparks(p,4),
 a:(lt,d,t)=>{TI(p,"ngac_nhien",140,idle(t)*2);PS(p,"tb",470,GY+10,1.15);TF(p,"pg",`translate(560,${GY-40+Math.sin(t*5)*3}) scale(-0.9,0.9)`);PS(p,"sg",470,GY-300+Math.sin(t*3)*3,1.0);sparkA(p,4,lt,t,0.8,sparkPts);sun12(p,lt,t)}});
// 29 GIỮ CẢ VÒNG HAY BÁN ĐẬU
SCN[29]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}pg">${pigS(false)}</g><g id="${p}fl2">${blueFlame(`<path d="M0 0Q-44 -30 0 -86Q44 -30 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -4Q-20 -22 0 -52Q20 -22 0 -4Z" fill="#ffe36b"/>`)}</g><g id="${p}tf">${tofuZ()}</g><g id="${p}vs">${txt(p+"vst",0,16,56,"#fff","HAY",8)}</g>`+txt(p+"q",0,0,150,"#ffe36b","?",14),
 a:(lt,d,t)=>{TF(p,"pg",`translate(170,${GY-40+Math.sin(t*5)*3}) scale(0.9,0.9)`);PS(p,"fl2",260,GY-120+0,1.2,Math.sin(t*10)*3);PS(p,"tf",540,GY-140,2.6*pop(lt,0.3,0.4));PS(p,"vs",390,GY-340,pop(lt,0.5,0.3));Qm(p,360,GY-450,lt,t);sun12(p,lt,t)}});
// ---------- khung hình ----------
const cam=$("cam");SCN.forEach((f,k)=>{const g=document.createElementNS(NS,"g");g.id="sc"+k;g.style.display="none";const o=f("s"+k+"_");g.innerHTML=o.b();cam.appendChild(g);SCN[k]={a:o.a,p:"s"+k+"_"};});
function frame(t){
 let k=0;while(k<SC.length-1&&t>=SC[k+1][0])k++;
 const lt=t-SC[k][0],d=(k<SC.length-1?SC[k+1][0]:END)-SC[k][0];
 for(let i=0;i<SC.length;i++)$("sc"+i).style.display=i===k?"":"none";
 const z=1+0.035*clamp(lt/d)+0.03*Math.exp(-lt*12);
 cam.setAttribute("transform",`translate(360,640) scale(${z}) translate(-360,-640)`);
 SCN[k].a(lt,d,t);
 // tiêu đề
 const b=SC[k],tt=$("titletext");tt.textContent=b[1];tt.setAttribute("fill",b[2]);tt.setAttribute("stroke",b[3]);
 const fit=Math.min(1,640/tt.getBBox().width),ts=pop(lt,0.0,0.35);
 $("title").setAttribute("transform",`translate(360,${140-(1-Math.min(1,ts))*24}) scale(${Math.max(0.01,ts*fit)})`);
 // phụ đề
 let sub=null;for(const x of SUBS){if(t>=x[0]&&t<x[1])sub=x;}
 const st=$("subtext");if(sub){st.textContent=sub[2];const pp=pop(t,sub[0],0.22);$("subg").setAttribute("transform",`translate(360,1150) scale(${0.75+0.25*Math.min(pp,1.2)})`);st.style.display="";}else st.style.display="none";
 let fo=0;if(t>=FOLLOW)fo=Math.min(1,(t-FOLLOW)/0.3);$("follow").style.display=fo>0?"":"none";$("follow").setAttribute("opacity",fo);
}
</script></body></html>"""


def build():
    h = HTML.replace("<__POSES_DEFS__/>", poses_markup())
    rep = {
        "__W__": str(W), "__H__": str(H), "__GY__": str(GROUND), "__END__": str(END), "__FOLLOW__": str(s("T16", 0.3)),
        "__SC__": json.dumps([[a, b, *c] for a, b, c in SC], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap38.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap38_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20270109 - Đậu phụ bã đậu nuôi heo")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap38.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
