#!/usr/bin/env python3
"""Tập 41 "Nếp Nhà Xưa": ông Tư lạc rừng, lọc nước bằng ống tre (giọng Hải Đăng) (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap41.py          → docs/scenes/tap41/tap41.mp4 (+ tap41.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap41.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap41/voice/T1..T15.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap41")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Bà Hai", "tắt bếp từ chiều,", "bỏ nguyên nồi đậu", "vào thúng rơm.", "Vậy mà", "tối mở ra,", "nồi vẫn nóng hổi,", "đậu nhừ tơi."]),
    ("T2", ["Cu Tí hỏi:", "Bà ơi,", "tắt lửa rồi", "sao nồi", "còn chín?"]),
    ("T3", ["Bà Hai nói:", "Lửa tắt,", "nhưng nhiệt", "vẫn còn", "trong nồi.", "Nồi sôi", "sùng sục", "là đã tích đầy nhiệt,", "chỉ cần giữ", "cho nó", "đừng chạy", "ra ngoài."]),
    ("T4", ["Ông Tư nói:", "Rơm khô", "có vô số", "khe rỗng nhỏ,", "bên trong", "toàn không khí.", "Không khí", "đứng yên", "thì dẫn nhiệt", "rất kém.", "Cái thúng rơm", "như chiếc áo bông", "cho nồi."]),
    ("T5", ["Nhiều nhà", "làm thế này:", "nấu cho sôi", "thật kỹ,", "đậy vung kín,", "đặt vào", "thúng lót", "rơm dày,", "phủ rơm", "lên trên", "rồi đậy nắp."]),
    ("T6", ["Món hầm lâu", "như đậu,", "cháo,", "chân giò", "hợp nhất.", "Chín từ từ", "nên mềm nhừ,", "lại đỡ", "cả buổi củi."]),
    ("T7", ["Tí tò mò,", "mở nắp", "xem một chút,", "rồi lại", "một chút nữa.", "Tối ra,", "nồi đậu", "còn sượng."]),
    ("T8", ["Ông Tư nói:", "Mỗi lần", "mở nắp", "là mở cửa", "cho nhiệt", "chạy mất.", "Muốn nồi chín", "thì đừng ngó."]),
    ("T9", ["Còn một lỗi", "nặng hơn.", "Nồi chưa sôi kỹ", "mà đã ủ,", "hoặc ủ", "quá lâu,", "nồi nguội dần", "xuống ấm ấm.", "Chỗ ấm ấm ấy", "là nơi", "vi khuẩn", "thích nhất."]),
    ("T10", ["Bà Hai nói:", "Nên ủ", "trong buổi,", "ăn trong buổi.", "Nồi nào", "mở ra", "chỉ còn ấm", "thì phải", "đun sôi lại,", "đừng tiếc."]),
    ("T11", ["Ông Tư nói:", "Cái rơm này", "cũng không bỏ.", "Ủ nhiều lần", "thì rơm", "ẩm và mục,", "ông đem", "lót chuồng,", "tủ gốc cây."]),
    ("T12", ["Rồi rơm", "lại về ruộng", "làm phân.", "Lúa cho hạt,", "rơm ủ nồi,", "rơm cũ", "nuôi đất,", "mùa sau", "lúa lại lên.", "Vòng này", "khép lại."]),
    ("T13", ["Tí nói:", "Giờ có", "nồi cơm điện,", "bấm một cái", "ấm cả ngày,", "ủ rơm", "làm gì", "cho mệt?"]),
    ("T14", ["Ông Tư cười:", "Nồi điện", "tiện thật,", "nhưng cắm điện", "cả buổi.", "Thúng rơm", "không tốn điện,", "chỉ tốn công", "nhặt rơm", "và chờ."]),
    ("T15", ["Ông Tư hỏi:", "Tiện", "của nồi điện,", "hay cái khéo", "của thúng rơm,", "bạn chọn", "bên nào?", "Bạn thấy sao?"]),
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
    (0.0, "TẮT BẾP, NỒI VẪN CHÍN", BLUE),
    (ch("Vậy mà", -0.05), "TỐI VẪN NÓNG HỔI", ORG),
    (s("T2", -0.05), "CU TÍ HỎI", GOLD),
    (s("T3", -0.05), "NHIỆT VẪN CÒN TRONG NỒI", RED),
    (ch("chỉ cần giữ", -0.05), "GIỮ CHO NHIỆT ĐỪNG CHẠY", BLUE),
    (s("T4", -0.05), "RƠM KHÔ: NHIỀU KHE RỖNG", GRN),
    (ch("Không khí", -0.05), "KHÔNG KHÍ ĐỨNG YÊN", BLUE),
    (ch("Cái thúng rơm", -0.05), "THÚNG RƠM = ÁO BÔNG", GOLD),
    (s("T5", -0.05), "CÁCH Ủ NHIỀU NHÀ LÀM", ORG),
    (ch("đặt vào", -0.05), "VÀO THÚNG LÓT RƠM DÀY", GRN),
    (ch("phủ rơm", -0.05), "PHỦ RƠM, ĐẬY NẮP", BLUE),
    (s("T6", -0.05), "MÓN HẦM LÂU HỢP NHẤT", GOLD),
    (ch("Chín từ từ", -0.05), "CHÍN TỪ TỪ, ĐỠ CỦI", GRN),
    (s("T7", -0.05), "TÍ MỞ NẮP XEM", ORG),
    (ch("Tối ra", -0.05), "TỐI RA: NỒI CÒN SƯỢNG", RED),
    (s("T8", -0.05), "MỞ NẮP LÀ MỞ CỬA", BLUE),
    (ch("Muốn nồi chín", -0.05), "ĐỪNG NGÓ", ORG),
    (s("T9", -0.05), "LỖI NẶNG HƠN", RED),
    (ch("nồi nguội dần", -0.05), "NGUỘI XUỐNG ẤM ẤM", ORG),
    (ch("vi khuẩn", -0.05), "VI KHUẨN THÍCH NHẤT", RED),
    (s("T10", -0.05), "Ủ TRONG BUỔI, ĂN TRONG BUỔI", GRN),
    (ch("chỉ còn ấm", -0.05), "CHỈ CÒN ẤM: ĐUN SÔI LẠI", RED),
    (s("T11", -0.05), "RƠM CŨ CŨNG KHÔNG BỎ", GOLD),
    (ch("ông đem", -0.05), "LÓT CHUỒNG, TỦ GỐC CÂY", GRN),
    (s("T12", -0.05), "RƠM VỀ RUỘNG LÀM PHÂN", ORG),
    (ch("Lúa cho hạt", -0.05), "VÒNG NÀY KHÉP LẠI", GRN),
    (s("T13", -0.05), "NỒI ĐIỆN: ẤM CẢ NGÀY", BLUE),
    (s("T14", -0.05), "NHƯNG CẮM ĐIỆN CẢ BUỔI", ORG),
    (ch("Thúng rơm", -0.05), "THÚNG RƠM: TỐN CÔNG", GRN),
    (s("T15", -0.05), "TIỆN HAY KHÉO?", GOLD),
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

// ---------- đồ vật ủ rơm ----------
const TI=(p,pose,x,bob,fl)=>setCh(p,"ti","ti",pose,x,fl||1,bob);
const many=(p,id,n,m)=>Array.from({length:n},(_,i)=>`<g id="${p}${id}${i}">${typeof m==="function"?m(i):m}</g>`).join("");
const bigX=()=>`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#e84a3a" stroke-width="22" stroke-linecap="round"/>`;
const okS=()=>`<circle r="52" fill="#2e9a3a" ${ST}/><path d="M-22 0L-6 18L24 -18" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const arrS=c=>`<path d="M-30 -20H10V-40L50 0L10 40V20H-30Z" fill="${c}" ${ST}/>`;
const Qm=(p,x,y,lt,t)=>TF(p,"q",scl(x,y,pop(lt,0.3,0.35),Math.sin(t*5)*8));
const PS=(p,id,x,y,s,r)=>TF(p,id,`translate(${x},${y}) rotate(${r||0}) scale(${s})`);
const bubbleZ=(p,id,inner)=>`<g id="${p}${id}"><circle r="88" fill="#fff" ${ST}/><circle cx="-60" cy="84" r="14" fill="#fff" ${ST}/><circle cx="-84" cy="112" r="8" fill="#fff" ${ST}/>${inner}</g>`;
const dotZ=()=>`<circle r="10" fill="#ff9a2e" ${ST} stroke-width="3"/>`;
const blobZ=()=>`<circle r="17" fill="#ff9a2e" ${ST} stroke-width="3"/><circle cx="-6" cy="-3" r="5" fill="#fff"/><circle cx="7" cy="-3" r="5" fill="#fff"/><circle cx="-5" cy="-3" r="2" fill="#3b2a20"/><circle cx="8" cy="-3" r="2" fill="#3b2a20"/><path d="M-6 8Q0 4 6 8" stroke="#3b2a20" stroke-width="3" fill="none" stroke-linecap="round"/>`;
const bactZ=()=>`<g stroke="#3b2a20" stroke-width="3" stroke-linecap="round"><path d="M-14 12L-20 24M0 14V26M14 12L20 24M-20 -6L-32 -8M20 -6L32 -8"/></g><ellipse rx="24" ry="18" fill="#9a5ad0" ${ST} stroke-width="3"/><circle cx="-8" cy="-4" r="6" fill="#fff"/><circle cx="8" cy="-4" r="6" fill="#fff"/><circle cx="-7" cy="-4" r="2.5" fill="#3b2a20"/><circle cx="9" cy="-4" r="2.5" fill="#3b2a20"/><path d="M-8 6Q0 13 8 6" stroke="#3b2a20" stroke-width="3" fill="none" stroke-linecap="round"/>`;
const beanZ=c=>`<ellipse rx="14" ry="9" fill="${c}" ${ST} stroke-width="3"/>`;
const logZ=()=>`<rect x="-60" y="-24" width="120" height="48" rx="10" fill="#8a5a3c" ${ST}/><circle cx="-60" cy="0" r="24" fill="#d6a468" ${ST}/><circle cx="-60" cy="0" r="10" fill="#b8844a"/>`;
const boltZ=()=>`<path d="M10 -44L-22 4H-2L-12 44L26 -8H4Z" fill="#ffd84a" ${ST}/>`;
const clockZ=p=>`<circle r="58" fill="#fff" ${ST}/><path id="${p}hh" d="M0 0V-30" stroke="#3b2a20" stroke-width="8" stroke-linecap="round"/><path id="${p}mh" d="M0 0V-44" stroke="#3b2a20" stroke-width="5" stroke-linecap="round"/><circle r="6" fill="#3b2a20"/>`;
const thermZ=p=>`<rect x="-24" y="-310" width="48" height="270" rx="24" fill="#fff" ${ST}/><rect id="${p}tl" x="-13" y="-300" width="26" height="250" rx="12" fill="#e84a3a"/><circle cy="-6" r="42" fill="#e84a3a" ${ST}/>`;
const treeZ=()=>`<rect x="-16" y="-170" width="32" height="170" fill="#8a5a3c" ${ST}/><circle cy="-220" r="92" fill="#6fb34a" ${ST}/><circle cx="-62" cy="-176" r="58" fill="#7cc254" ${ST}/><circle cx="62" cy="-176" r="58" fill="#7cc254" ${ST}/>`;
const eyeZ=()=>`<path d="M-64 0Q0 -56 64 0Q0 56 -64 0Z" fill="#fff" ${ST}/><circle r="22" fill="#4a8ad0" ${ST} stroke-width="4"/><circle r="9" fill="#3b2a20"/>`;
const cookZ=p=>`<path d="M-100 0Q-120 -110 -78 -190Q0 -230 78 -190Q120 -110 100 0Z" fill="#f3f3f0" ${ST}/><path d="M-84 -190Q0 -262 84 -190Q0 -170 -84 -190Z" fill="#d9503f" ${ST}/><circle cy="-248" r="12" fill="#3b2a20"/><rect x="-36" y="-120" width="72" height="44" rx="10" fill="#d9d9d4" ${ST}/><circle id="${p}lt" cx="0" cy="-98" r="10" fill="#4cd04c"/>`;
const bkB=()=>`<ellipse cy="-150" rx="150" ry="26" fill="#6a4a2a" ${ST}/><ellipse cy="-150" rx="132" ry="18" fill="#e6c25a"/>`;
const bkF=()=>`<path d="M-150 -150Q-160 -60 -118 0H118Q160 -60 150 -150Q0 -112 -150 -150Z" fill="#c8964a" ${ST}/>`+[-90,-45,0,45,90].map(x=>`<path d="M${x*1.05} -128V-6" stroke="#8a5a2c" stroke-width="4" opacity=".55"/>`).join("")+[-100,-60,-24].map(y=>`<path d="M${-146-y*0.15} ${y}Q0 ${y+34} ${146+y*0.15} ${y}" fill="none" stroke="#8a5a2c" stroke-width="4" opacity=".55"/>`).join("");
const capZ=()=>`<path d="M-146 -146Q-110 -250 0 -258Q110 -250 146 -146Q0 -110 -146 -146Z" fill="#f1d98a" ${ST}/>`+[[-90,-190,-60,-230],[-30,-210,-10,-248],[40,-212,20,-250],[90,-186,70,-228],[0,-170,24,-200],[-60,-170,-40,-196]].map(([a,b,c,d])=>`<path d="M${a} ${b}L${c} ${d}" stroke="#d9a830" stroke-width="5" stroke-linecap="round"/>`).join("");
const lidB=()=>`<path d="M-156 -146Q0 -330 156 -146Q0 -100 -156 -146Z" fill="#b8843a" ${ST}/><path d="M-100 -170Q0 -270 100 -170M-60 -152Q0 -230 60 -152" fill="none" stroke="#8a5a2c" stroke-width="4" opacity=".6"/><circle cy="-262" r="14" fill="#8a5a2c" ${ST}/>`;
const bkSet=(p,x,y,k)=>{PS(p,"bkB",x,y,k);PS(p,"bkF",x,y,k);PS(p,"pt",x,y-85*k,k)};
const bkMk=p=>`<g id="${p}bkB">${bkB()}</g><g id="${p}pt">${potS()}</g><g id="${p}bkF">${bkF()}</g>`;
const gapPts=[[-110,-60],[-60,-20],[-20,-40],[50,-26],[100,-70],[120,-20],[-120,-10],[-90,-120],[110,-120],[80,-150],[-70,-150],[0,-8],[-30,-170],[30,-176]];
const cutZ=p=>`<path d="M-152 -190V-40Q-152 16 -100 16H100Q152 16 152 -40V-190Z" fill="#f1d98a"/>`+gapPts.map(([x,y],i)=>`<ellipse id="${p}gp${i}" cx="${x}" cy="${y}" rx="${9+(i%3)*3}" ry="${7+(i%3)*2}" fill="#d8f0fb" ${ST} stroke-width="2.5"/>`).join("")+`<g id="${p}pt" transform="translate(0,-96) scale(.78)">${potS()}</g><path d="M-160 -196V-40Q-160 24 -100 24H100Q160 24 160 -40V-196" fill="none" stroke="#8a5a2c" stroke-width="16" stroke-linecap="round"/>`;
const heatOut=(p,n,t,cx,cy,r0,r1,on)=>{for(let i=0;i<n;i++){const a=i*Math.PI*2/n+0.3,u=Math.abs(Math.sin(t*1.8+i*0.7)),r=r0+(r1-r0)*u;PS(p,"hd"+i,cx+Math.cos(a)*r,cy+Math.sin(a)*r,1);OP(p,"hd"+i,on)}};
const lensZ=p=>`<clipPath id="${p}lcp"><circle r="232"/></clipPath><circle r="244" fill="#fff8d8" ${ST}/><g clip-path="url(#${p}lcp)">`+Array.from({length:14},(_,i)=>`<rect x="-120" y="-9" width="240" height="18" rx="9" transform="translate(${((i*97)%300)-150},${((i*61)%400)-200}) rotate(${(i*47)%180})" fill="#e6b830" ${ST} stroke-width="3"/>`).join("")+Array.from({length:9},(_,i)=>`<ellipse id="${p}ar${i}" cx="${((i*131)%380)-190}" cy="${((i*89)%380)-190}" rx="26" ry="20" fill="#d8f0fb" ${ST} stroke-width="3"/>`).join("")+`</g><circle r="244" fill="none" stroke="#8a5a2c" stroke-width="18"/><rect x="196" y="196" width="26" height="150" rx="10" transform="rotate(-45 209 209)" fill="#8a5a3c" ${ST}/>`;
const luaZ=c=>`<path d="M0 0Q-8 -60 6 -110" stroke="${c}" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M6 -110q12 -16 26 -8q-10 16 -26 8z" fill="#e6b830" ${ST} stroke-width="3"/>`;
const NODE4=[[360,470],[570,650],[360,830],[150,650]];
const SCN=[];
// 0 TẮT BẾP, NỒI VẪN CHÍN
SCN[0]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}sv">${stoveS(p)}</g>`+bkMk(p)+puffs(p,3)+char(p,"ba")+`<g id="${p}ar">${arrS("#2e7ad0")}</g>`,
 a:(lt,d,t)=>{PS(p,"sv",560,GY,1.3);OP(p,"fl",0);bkSet(p,190,GY,1.0);PS(p,"pt",190,GY-85,1.0);puffA(p,3,t,560,GY-250,120,0.6);BA(p,"chi_tay",360,idle(t));PS(p,"ar",370,GY-420+Math.sin(t*5)*8,1.2,180)}});
// 1 TỐI VẪN NÓNG HỔI
SCN[1]=p=>({b:()=>kitchen(p,"dark")+`<circle id="${p}gl" r="230" fill="#ffd98a" opacity=".3"/>`+bkMk(p)+puffs(p,6)+char(p,"ba")+sparks(p,4),
 a:(lt,d,t)=>{PS(p,"gl",330,GY-250,1+0.05*Math.sin(t*4));bkSet(p,330,GY,1.5);BA(p,"ngac_nhien",90,idle(t)*2);puffA(p,6,t,330,GY-330,330,1);sparkA(p,4,lt,t,0.6,sparkPts)}});
// 2 CU TÍ HỎI
SCN[2]=p=>({b:()=>kitchen(p,"day")+char(p,"ti")+bubbleZ(p,"bu",`<g transform="translate(0,22) scale(.62)">${potS()}</g><g transform="scale(.9)">${bigX()}</g>`)+txt(p+"q",0,0,150,"#ffe36b","?",14),
 a:(lt,d,t)=>{TI(p,"suy_nghi",190,idle(t));PS(p,"bu",270,GY-480,pop(lt,0.3,0.4));Qm(p,450,GY-450,lt,t)}});
// 3 NHIỆT VẪN CÒN TRONG NỒI
SCN[3]=p=>({b:()=>kitchen(p,"day")+`<circle r="220" fill="#ffb060" opacity=".28" id="${p}gl"/><g id="${p}pt">${potS()}</g>`+many(p,"hd",8,dotZ)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"gl",430,GY-300,1+0.05*Math.sin(t*4));PS(p,"pt",430,GY-240,2.3);for(let i=0;i<8;i++){PS(p,"hd"+i,430-90+((i*53)%180)+Math.sin(t*3+i)*12,GY-330+((i*37)%90)+Math.cos(t*2.6+i)*10,1)}BA(p,"chi_tay",90,idle(t))}});
// 4 GIỮ CHO NHIỆT ĐỪNG CHẠY
SCN[4]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}pt">${potS()}</g>`+many(p,"hd",8,dotZ)+`<circle id="${p}rg" r="200" fill="none" stroke="#6fb34a" stroke-width="12" stroke-dasharray="28 14"/>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"pt",430,GY-260,1.6);PS(p,"rg",430,GY-290,1,t*8);heatOut(p,8,t,430,GY-290,110,185,1);BA(p,"chi_tay",90,idle(t))}});
// 5 RƠM KHÔ: NHIỀU KHE RỖNG
SCN[5]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}ln">${lensZ(p)}</g>`+txt(p+"lb",0,0,64,"#fff","KHÔNG KHÍ",9)+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"ln",410,GY-330,0.95);for(let i=0;i<9;i++){const e=$(p+"ar"+i);if(e)e.setAttribute("opacity",0.55+0.45*Math.abs(Math.sin(t*2+i)))}TF(p,"lb",scl(410,GY-60,pop(lt,0.5,0.4),0));ONG(p,"chi_tay",70,idle(t))}});
// 6 KHÔNG KHÍ ĐỨNG YÊN
SCN[6]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}ln">${lensZ(p)}</g><g id="${p}hd0">${blobZ()}</g><g id="${p}x">${bigX()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"ln",410,GY-330,0.95);const u=Math.min(1,(lt*0.5))*0.5,w=Math.sin(t*3)*0.02;PS(p,"hd0",270+u*250,GY-330+Math.sin(t*5)*6,1.5+w);PS(p,"x",560,GY-330,pop(lt,1.2,0.3)*0.9);ONG(p,"dung",70,idle(t))}});
// 7 THÚNG RƠM = ÁO BÔNG
SCN[7]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}ct">${cutZ(p)}</g>`+many(p,"hd",5,dotZ)+txt(p+"lb",0,0,72,"#ffe36b","ÁO BÔNG",10)+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"ct",450,GY,1.6);for(let i=0;i<5;i++)PS(p,"hd"+i,450-50+i*26+Math.sin(t*3+i)*6,GY-180-((i*29)%40)+Math.cos(t*3+i)*6,1);TF(p,"lb",scl(450,GY-480,pop(lt,0.4,0.4),Math.sin(t*3)*3));ONG(p,"chi_tay",70,idle(t))}});
// 8 CÁCH Ủ: NẤU SÔI KỸ
SCN[8]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}sv">${stoveS(p)}</g>`+puffs(p,5)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"sv",470,GY,1.5);flameA(p,t,1);puffA(p,5,t,470,GY-360,180,1);BA(p,"chi_tay",120,idle(t))}});
// 9 ĐẶT VÀO THÚNG LÓT RƠM DÀY
SCN[9]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}bkB">${bkB()}</g><g id="${p}pt">${potS()}</g><g id="${p}bkF">${bkF()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{const u=ease(clamp((lt-0.2)/(d*0.7)));PS(p,"bkB",450,GY,1.7);PS(p,"bkF",450,GY,1.7);PS(p,"pt",450,GY-85*1.7-300*(1-u),1.7);BA(p,"chi_tay",130,idle(t))}});
// 10 PHỦ RƠM, ĐẬY NẮP
SCN[10]=p=>({b:()=>kitchen(p,"day")+bkMk(p)+`<g id="${p}cp">${capZ()}</g><g id="${p}ld">${lidB()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{bkSet(p,450,GY,1.7);const u=ease(clamp((lt-0.2)/(d*0.4))),v=ease(clamp((lt-d*0.55)/(d*0.35)));PS(p,"cp",450,GY-260*(1-u),1.7);OP(p,"cp",u>0?1:0);PS(p,"ld",450,GY-300*(1-v),1.7);OP(p,"ld",v>0?1:0);BA(p,"chi_tay",130,idle(t))}});
// 11 MÓN HẦM LÂU HỢP NHẤT
SCN[11]=p=>({b:()=>kitchen(p,"day")+many(p,"pp",3,potS)+`<g id="${p}i0">${beanZ("#6fb34a")}${`<g transform="translate(24,-12)">${beanZ("#6fb34a")}</g><g transform="translate(-24,-12)">${beanZ("#6fb34a")}</g>`}</g><g id="${p}i1"><ellipse rx="50" ry="18" fill="#fffbe8" ${ST}/><path d="M-50 0Q-40 40 0 42Q40 40 50 0Z" fill="#d9503f" ${ST}/></g><g id="${p}i2"><ellipse rx="44" ry="30" fill="#e89a8a" ${ST}/><rect x="36" y="-8" width="40" height="16" rx="8" fill="#fffbe8" ${ST}/></g>`+char(p,"ba"),
 a:(lt,d,t)=>{for(let i=0;i<3;i++){const k=pop(lt,0.2+i*0.5,0.4);PS(p,"pp"+i,270+i*160,GY-30,1.0);PS(p,"i"+i,270+i*160,GY-290-Math.sin(t*3+i)*6,1.4*k)}BA(p,"chi_tay",60,idle(t))}});
// 12 CHÍN TỪ TỪ, ĐỠ CỦI
SCN[12]=p=>({b:()=>kitchen(p,"day")+many(p,"lg",3,logZ)+`<g id="${p}ok">${okS()}</g><g id="${p}bn">${beanZ("#4a8a3a")}</g><g id="${p}ar">${arrS("#2e7ad0")}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"lg0",190,GY-24,1.0);PS(p,"lg1",250,GY-72,1.0,-6);PS(p,"lg2",150,GY-72,1.0,6);PS(p,"ok",200,GY-300,pop(lt,1.0,0.3));const u=ease(clamp(lt/(d*0.85)));PS(p,"bn",520,GY-300,3.2+u*2.2);$(p+"bn").firstChild.setAttribute("fill",lerpC("#4a8a3a","#d8e8a0",u));PS(p,"ar",520,GY-470,0.001+pop(lt,0.3,0.3)*0.9,90);BA(p,"chi_tay",370,idle(t))}});
// 13 TÍ MỞ NẮP XEM
SCN[13]=p=>({b:()=>kitchen(p,"day")+bkMk(p)+`<g id="${p}ld">${lidB()}</g>`+many(p,"hd",6,blobZ)+char(p,"ti"),
 a:(lt,d,t)=>{bkSet(p,470,GY,1.6);const u=Math.abs(Math.sin(t*1.8));PS(p,"ld",470+30*u,GY-70*u-12,1.6,-10*u);for(let i=0;i<6;i++){const ph=((t*0.55+i/6)%1);PS(p,"hd"+i,470+Math.sin(ph*5+i)*60,GY-330-ph*300,1);OP(p,"hd"+i,Math.sin(ph*Math.PI))}TI(p,"suy_nghi",180,idle(t))}});
// 14 TỐI RA: NỒI CÒN SƯỢNG
SCN[14]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}pt">${potS()}</g>`+many(p,"bn",7,()=>beanZ("#3f6f33"))+char(p,"ti")+char(p,"ba")+txt(p+"q",0,0,150,"#ff6a55","!",14),
 a:(lt,d,t)=>{PS(p,"pt",420,GY-170,2.4);for(let i=0;i<7;i++)PS(p,"bn"+i,420-80+(i%4)*52+((i>>2)*20),GY-330+(i>>2)*20,1.5);TI(p,"ngac_nhien",110,idle(t)*2);BA(p,"suy_nghi",650,idle(t),-1);TF(p,"q",scl(420,GY-560,pop(lt,0.5,0.3),Math.sin(t*9)*6))}});
// 15 MỞ NẮP LÀ MỞ CỬA
SCN[15]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}ct">${cutZ(p)}</g><g id="${p}ld">${lidB()}</g>`+many(p,"hd",7,blobZ)+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"ct",420,GY,1.7);PS(p,"ld",420+180,GY-300,1.0,40);for(let i=0;i<7;i++){const ph=((t*0.5+i/7)%1);PS(p,"hd"+i,420-40+i*14+Math.sin(ph*5+i)*30,GY-380-ph*380,1);OP(p,"hd"+i,Math.sin(ph*Math.PI))}ONG(p,"chi_tay",70,idle(t))}});
// 16 ĐỪNG NGÓ
SCN[16]=p=>({b:()=>kitchen(p,"day")+bkMk(p)+`<g id="${p}cp">${capZ()}</g><g id="${p}ld">${lidB()}</g><g id="${p}ey">${eyeZ()}</g><g id="${p}x">${bigX()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{bkSet(p,440,GY,1.5);OP(p,"pt",0);PS(p,"cp",440,GY,1.5);PS(p,"ld",440,GY,1.5);PS(p,"ey",440,GY-470,1.4*pop(lt,0.3,0.35));PS(p,"x",440,GY-470,pop(lt,0.9,0.3)*1.7);ONG(p,"dung",90,idle(t))}});
// 17 LỖI NẶNG HƠN
SCN[17]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}pt">${potS()}</g><g id="${p}wn"><path d="M0 -90L88 60H-88Z" fill="#ffd84a" ${ST}/>${txt(p+"ex",0,42,96,"#3b2a20","!",1)}</g>`+many(p,"bc",3,bactZ)+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"pt",430,GY-200,2.2);PS(p,"wn",430,GY-520,pop(lt,0.3,0.4)*(1+0.05*Math.sin(t*8)));for(let i=0;i<3;i++)PS(p,"bc"+i,380+i*50,GY-330+Math.sin(t*4+i)*6,pop(lt,0.8+i*0.3,0.3)*1.2);BA(p,"suy_nghi",100,idle(t))}});
// 18 NGUỘI XUỐNG ẤM ẤM
SCN[18]=p=>({b:()=>kitchen(p,"day")+`<rect x="440" y="${GY-250}" width="180" height="100" fill="#ffe36b" opacity=".5"/><g id="${p}th">${thermZ(p)}</g><g id="${p}pt">${potS()}</g>`+many(p,"bc",2,bactZ)+txt(p+"lb",0,0,56,"#fff","ẤM ẤM",9),
 a:(lt,d,t)=>{PS(p,"th",530,GY,1.3);const u=ease(clamp(lt/(d*0.85))),h=250*(1-0.78*u);const tl=$(p+"tl");tl.setAttribute("y",-50-h);tl.setAttribute("height",h);tl.setAttribute("fill",lerpC("#e84a3a","#ffb840",u));PS(p,"pt",200,GY-60,1.6);for(let i=0;i<2;i++)PS(p,"bc"+i,640-i*34,GY-210+Math.sin(t*4+i)*6,pop(lt,d*0.7+i*0.2,0.3));TF(p,"lb",scl(380,GY-340,pop(lt,d*0.5,0.4),Math.sin(t*3)*3))}});
// 19 VI KHUẨN THÍCH NHẤT
SCN[19]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}pt">${potS()}</g>`+many(p,"bc",9,bactZ),
 a:(lt,d,t)=>{PS(p,"pt",360,GY-250,2.4);for(let i=0;i<9;i++){const k=pop(lt,0.2+i*0.35,0.3);PS(p,"bc"+i,360-110+(i%3)*110,GY-410+Math.floor(i/3)*60+Math.sin(t*4+i)*6,k*1.4)}}});
// 20 Ủ TRONG BUỔI, ĂN TRONG BUỔI
SCN[20]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}ck">${clockZ(p)}</g>`+bkMk(p)+`<g id="${p}ok">${okS()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"ck",200,GY-440,1.6);TF(p,"hh",`rotate(${90+lt*60})`);TF(p,"mh",`rotate(${lt*360})`);bkSet(p,520,GY,1.3);PS(p,"ok",520,GY-380,pop(lt,d*0.7,0.3));BA(p,"chi_tay",250,idle(t))}});
// 21 CHỈ CÒN ẤM: ĐUN SÔI LẠI
SCN[21]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}sv">${stoveS(p)}</g>`+puffs(p,5)+char(p,"ba")+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{PS(p,"sv",480,GY,1.5);flameA(p,t,1);puffA(p,5,t,480,GY-360,180,clamp((lt-0.5)/0.6));BA(p,"chi_tay",120,idle(t));PS(p,"ar",480,GY-540+Math.sin(t*5)*8,1.1,90)}});
// 22 RƠM CŨ CŨNG KHÔNG BỎ
SCN[22]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hp">${heapS("#b89a4a")}</g><g id="${p}hq">${heapS("#c8aa5a")}</g>`+many(p,"dr",4,()=>`<path d="M0 -20Q-14 0 -11 10Q-8 20 0 20Q8 20 11 10Q14 0 0 -20Z" fill="#5cc0ea" ${ST} stroke-width="3"/>`)+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"hp",440,GY,2.0);PS(p,"hq",600,GY,1.2);for(let i=0;i<4;i++){const ph=((t*0.6+i/4)%1);PS(p,"dr"+i,370+i*60,GY-240+ph*200,0.9);OP(p,"dr"+i,Math.sin(ph*Math.PI))}ONG(p,"chi_tay",100,idle(t));sun12(p,lt,t)}});
// 23 LÓT CHUỒNG, TỦ GỐC CÂY
SCN[23]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hp">${heapS("#f1d98a")}</g><g id="${p}pg">${pigS(false)}</g><g id="${p}tr">${treeZ()}</g><ellipse id="${p}rg" rx="80" ry="18" fill="#d9a830" ${ST}/>`+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"hp",160,GY,1.3);PS(p,"pg",160,GY-58+Math.sin(t*4)*3,1.2);PS(p,"tr",560,GY,1.0);PS(p,"rg",560,GY+2,1.0);ONG(p,"chi_tay",360,idle(t));sun12(p,lt,t)}});
// 24 RƠM VỀ RUỘNG LÀM PHÂN
SCN[24]=p=>({b:()=>meadow(p,"day",true)+`<rect x="0" y="${GY-26}" width="720" height="26" fill="#8a6a4a"/>`+many(p,"sd",10,()=>`<rect x="-24" y="-5" width="48" height="10" rx="5" fill="#e6b830" ${ST} stroke-width="3"/>`)+char(p,"ong"),
 a:(lt,d,t)=>{for(let i=0;i<10;i++){const ph=((t*0.35+i/10)%1);PS(p,"sd"+i,120+((i*71)%540),GY-340+ph*320,1,ph*300+i*40);OP(p,"sd"+i,ph<0.9?1:0)}ONG(p,"chi_tay",90,idle(t));sun12(p,lt,t)}});
// 25 VÒNG KHÉP LẠI
SCN[25]=p=>({b:()=>meadow(p,"day",true)+Array.from({length:4},(_,i)=>{const a=NODE4[i],b=NODE4[(i+1)%4],ang=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI;return `<g id="${p}ar${i}" transform="translate(${(a[0]+b[0])/2},${(a[1]+b[1])/2}) rotate(${ang})"><path d="M-16 -16L16 0L-16 16Z" fill="#3a8ce8" ${ST}/></g>`}).join("")+[()=>`<g transform="translate(-30,40) scale(.7)">${luaZ("#e6b830")}</g><g transform="translate(10,40) scale(.7)">${luaZ("#e6b830")}</g>`,()=>`<g transform="translate(0,34) scale(.7)">${potS()}</g>`,()=>`<g transform="translate(0,30) scale(.5)">${heapS("#b89a4a")}</g>`,()=>`<g transform="translate(0,30) scale(.55)">${clayHeap()}</g>`].map((f,i)=>`<g id="${p}nd${i}"><circle r="78" fill="#fff" ${ST}/>${f()}</g>`).join(""),
 a:(lt,d,t)=>{const act=Math.floor(clamp(lt/d)*4.2)%4;for(let i=0;i<4;i++){PS(p,"nd"+i,NODE4[i][0],NODE4[i][1],pop(lt,i*d/5,0.3)*(i===act?1.12+0.05*Math.sin(t*10):1));OP(p,"ar"+i,clamp((lt-(i+0.5)*d/5)/0.2))}sun12(p,lt,t)}});
// 26 NỒI ĐIỆN: ẤM CẢ NGÀY
SCN[26]=p=>({b:()=>kitchen(p,"day")+char(p,"ti")+bubbleZ(p,"bu",`<g transform="translate(0,30) scale(.6)">${bundleS()}</g>`)+txt(p+"q",0,0,150,"#ffe36b","?",14)+`<g id="${p}ck">${cookZ(p)}</g>`,
 a:(lt,d,t)=>{TI(p,"suy_nghi",150,idle(t));PS(p,"bu",250,GY-470,pop(lt,0.3,0.4));Qm(p,430,GY-480,lt,t);PS(p,"ck",540,GY,1.25);$(p+"lt").setAttribute("opacity",0.6+0.4*Math.abs(Math.sin(t*2)))}});
// 27 NHƯNG CẮM ĐIỆN CẢ BUỔI
SCN[27]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}ck">${cookZ(p)}</g><path d="M400 ${GY-60}Q640 ${GY-20} 650 ${GY-250}" fill="none" stroke="#3b2a20" stroke-width="8" stroke-linecap="round"/><rect x="620" y="${GY-300}" width="60" height="80" rx="10" fill="#f3f3f0" ${ST}/><g id="${p}mt"><rect x="-70" y="-60" width="140" height="120" rx="14" fill="#c8d0d8" ${ST}/><circle r="38" fill="#fff" ${ST}/><path id="${p}mh" d="M0 0V-30" stroke="#d9503f" stroke-width="7" stroke-linecap="round"/></g>`+many(p,"bt",5,boltZ)+char(p,"ong"),
 a:(lt,d,t)=>{PS(p,"ck",300,GY,1.25);PS(p,"mt",520,GY-560,1.1);TF(p,"mh",`rotate(${t*200})`);for(let i=0;i<5;i++){const ph=((t*0.7+i/5)%1);PS(p,"bt"+i,230+i*90+Math.sin(ph*5+i)*14,GY-300-ph*220,0.9);OP(p,"bt"+i,Math.sin(ph*Math.PI))}ONG(p,"chi_tay",90,idle(t))}});
// 28 THÚNG RƠM: TỐN CÔNG, KHÔNG TỐN ĐIỆN
SCN[28]=p=>({b:()=>kitchen(p,"day")+bkMk(p)+`<g id="${p}ld">${lidB()}</g><g id="${p}bd">${bundleS()}</g><g id="${p}ck">${clockZ(p)}</g><g id="${p}bt">${boltZ()}</g><g id="${p}x">${bigX()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{bkSet(p,290,GY,1.4);OP(p,"pt",0);PS(p,"ld",290,GY,1.4);PS(p,"bd",560,GY,1.9*pop(lt,0.3,0.4));PS(p,"ck",580,GY-520,1.2*pop(lt,0.6,0.4));TF(p,"hh",`rotate(${lt*40})`);TF(p,"mh",`rotate(${lt*300})`);PS(p,"bt",180,GY-480,1.5);PS(p,"x",180,GY-480,pop(lt,1.0,0.3)*1.2);ONG(p,"chi_tay",440,idle(t))}});
// 29 TIỆN HAY KHÉO?
SCN[29]=p=>({b:()=>kitchen(p,"day")+`<g id="${p}ck">${cookZ(p)}</g><g id="${p}bkB">${bkB()}</g><g id="${p}bkF">${bkF()}</g><g id="${p}ld">${lidB()}</g><g id="${p}vs">${txt(p+"vst",0,16,64,"#fff","HAY",9)}</g>`+txt(p+"q",0,0,160,"#ffe36b","?",14),
 a:(lt,d,t)=>{PS(p,"ck",160,GY,1.3*pop(lt,0.2,0.4));PS(p,"bkB",570,GY,1.15*pop(lt,0.5,0.4));PS(p,"bkF",570,GY,1.15*pop(lt,0.5,0.4));PS(p,"ld",570,GY,1.15*pop(lt,0.5,0.4));PS(p,"vs",360,GY-260,pop(lt,0.7,0.3));Qm(p,360,GY-520,lt,t);$(p+"lt").setAttribute("opacity",0.6+0.4*Math.abs(Math.sin(t*2)))}});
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
        "__W__": str(W), "__H__": str(H), "__GY__": str(GROUND), "__END__": str(END), "__FOLLOW__": str(s("T15", 0.3)),
        "__SC__": json.dumps([[a, b, *c] for a, b, c in SC], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap41.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap41_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20270112 - Ủ rơm giữ nhiệt")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap41.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
