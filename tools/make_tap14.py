#!/usr/bin/env python3
"""Tập 14 "Nếp Nhà Xưa": ao, chuồng, vườn nuôi nhau (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap14.py          → docs/scenes/tap14/tap14.mp4 (+ tap14.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap14.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap14/voice/T1..T20.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap14")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ('T1', ["Ông bà mình đào ao", "không phải để nuôi cá,", "mà vì cần đất", "đắp nền nhà cho cao"]),
    ('T2', ["Đắp xong cái nhà,", "còn lại cái hố,", "mưa xuống", "hố đầy nước"]),
    ('T3', ["Thôi thì thả", "vài con cá mè,", "nhưng nuôi cá mè", "thì tốn tiền cám"]),
    ('T4', ["Nhìn sang chuồng lợn", "phân đầy ra đó.", "Ông đem đi ủ", "rồi bón xuống ao"]),
    ('T5', ["Cá mè không ăn", "phân đâu,", "phân nuôi tảo,", "tảo nuôi", "sinh vật li ti,", "cá mè há miệng", "đớp hết"]),
    ('T6', ["Thấy ổn,", "ông đổ thêm", "cả xe phân.", "Sáng hôm sau", "cá ngoi đầu", "lên lớp không khí"]),
    ('T7', ["Vì ban ngày", "tảo nhả oxy,", "nhưng ban đêm", "nó cũng phải thở"]),
    ('T8', ["Thêm phân thối rửa", "nên gần sáng", "là ao cạn hơi"]),
    ('T9', ["Ông ngừng bỏ phân", "vào ao,", "bơm nước mới vào.", "Từ nay mỗi lần", "chỉ bỏ một ít"]),
    ('T10', ["Vậy nên phân thừa,", "chất đống", "hôi cả xóm,", "ông cho nó", "xuống hầm kín"]),
    ('T11', ["Vi khuẩn ăn phân", "nhả ra khí đốt,", "dẫn thẳng", "lên bếp nấu cơm"]),
    ('T12', ["Nước phân", "từ hầm chảy ra,", "xả ra mương", "sẽ làm bẩn mương,", "nên ông pha loãng", "đem tưới ngô"]),
    ('T13', ["Ông dặn", "đừng tưới rau", "ăn sống nhé"]),
    ('T14', ["Vườn tốt", "thì cỏ cũng tốt.", "Ông cắt cỏ", "ném xuống ao", "làm thức ăn", "cho cá trắm,", "phân cá trắm", "lại nuôi tảo", "cho cá mè"]),
    ('T15', ["Mỗi năm", "tát ao một lần,", "dưới đáy là", "lớp bùn béo ngậy,", "ông vét lên", "đắp vào gốc", "cây chuối"]),
    ('T16', ["Chuối phát triển,", "thân chuối,", "dây khoai,", "rau già", "lại đem cho lợn"]),
    ('T17', ["Vườn nuôi chuồng,", "chuồng nuôi ao,", "ao lại nuôi vườn"]),
    ('T18', ["Nhưng nó", "không tự chạy đâu,", "ông vẫn phải", "canh ao mỗi sáng"]),
    ('T19', ["Và lợn mà", "dính dịch", "thì cả vòng", "khựng lại"]),
    ('T20', ["Cả cơ ngơi này,", "bắt đầu", "từ một cái hố", "mà hồi đó,"]),
]
GAPS = {}  # khoảng nghỉ trước câu (mặc định 0.55)

D = {i: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                              os.path.join(VDIR, f"{i}.wav")], capture_output=True, text=True).stdout) for i, _ in LINES}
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


def ch(prefix, d=0.0):
    """Giây bắt đầu của cụm phụ đề mở đầu bằng prefix."""
    return round([a for a, b, c in SUBS if c.startswith(prefix)][0] + d, 3)


GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
# (giây bắt đầu, chữ tiêu đề, màu). Mỗi dòng là một cảnh, theo thứ tự SCN[] trong JS.
SC = [
    (0.0, "ĐÀO AO LẤY ĐẤT", GOLD),
    (ch("mà vì cần", -0.05), "ĐẮP NỀN NHÀ", ORG),
    (s("T2", -0.05), "CÒN LẠI CÁI HỐ", BLUE),
    (ch("mưa xuống", -0.05), "HỐ ĐẦY NƯỚC", BLUE),
    (s("T3", -0.05), "THẢ CÁ MÈ", GRN),
    (ch("nhưng nuôi", -0.05), "CÁ MÈ TỐN CÁM", RED),
    (s("T4", -0.05), "PHÂN CHUỒNG", GOLD),
    (ch("Ông đem", -0.05), "Ủ RỒI BÓN XUỐNG AO", ORG),
    (s("T5", -0.05), "CÁ MÈ KHÔNG ĂN PHÂN", RED),
    (ch("phân nuôi", -0.05), "PHÂN NUÔI TẢO", GRN),
    (ch("sinh vật", -0.05), "TẢO NUÔI SINH VẬT LI TI", BLUE),
    (ch("cá mè há", -0.05), "CÁ MÈ ĐỚP HẾT", ORG),
    (s("T6", -0.05), "ĐỔ CẢ XE PHÂN", RED),
    (ch("Sáng hôm", -0.05), "CÁ NGOI ĐẦU", RED),
    (s("T7", -0.05), "BAN NGÀY TẢO NHẢ OXY", GRN),
    (ch("nhưng ban đêm", -0.05), "ĐÊM TẢO CŨNG THỞ", BLUE),
    (s("T8", -0.05), "PHÂN THỐI RỬA", RED),
    (ch("nên gần sáng", -0.05), "GẦN SÁNG AO CẠN HƠI", RED),
    (s("T9", -0.05), "NGỪNG BỎ PHÂN", GRN),
    (ch("Từ nay", -0.05), "MỖI LẦN MỘT ÍT", GOLD),
    (s("T10", -0.05), "PHÂN THỪA HÔI CẢ XÓM", ORG),
    (ch("ông cho nó", -0.05), "XUỐNG HẦM KÍN", BLUE),
    (s("T11", -0.05), "VI KHUẨN ĂN PHÂN", GRN),
    (ch("dẫn thẳng", -0.05), "KHÍ ĐỐT LÊN BẾP", ORG),
    (s("T12", -0.05), "NƯỚC PHÂN TỪ HẦM", BLUE),
    (ch("nên ông pha", -0.05), "PHA LOÃNG TƯỚI NGÔ", GRN),
    (s("T13", -0.05), "RAU ĂN SỐNG: ĐỪNG", RED),
    (s("T14", -0.05), "VƯỜN TỐT, CỎ TỐT", GRN),
    (ch("làm thức ăn", -0.05), "CỎ CHO CÁ TRẮM", GOLD),
    (ch("phân cá trắm", -0.05), "TRẮM NUÔI TẢO, MÈ ĂN", BLUE),
    (s("T15", -0.05), "TÁT AO MỖI NĂM", BLUE),
    (ch("ông vét", -0.05), "BÙN ĐẮP GỐC CHUỐI", ORG),
    (s("T16", -0.05), "CHUỐI, KHOAI CHO LỢN", GRN),
    (s("T17", -0.05), "MỘT VÒNG KHÉP KÍN", GOLD),
    (s("T18", -0.05), "PHẢI CANH AO", ORG),
    (s("T19", -0.05), "DỊCH LỢN: KHỰNG", RED),
    (s("T20", -0.05), "BẮT ĐẦU TỪ MỘT CÁI HỐ", GOLD),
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

// ---------- 37 cảnh ----------
const SCN=[];
// 0 ĐÀO AO LẤY ĐẤT
SCN[0]=p=>({b:()=>meadow(p,"day",true)+`<ellipse cx="170" cy="${GY+50}" rx="140" ry="34" fill="#3a2616" ${ST}/><g id="${p}mn">${clayHeap()}</g>`+Array.from({length:5},(_,i)=>`<circle id="${p}dt${i}" r="10" fill="${CLAYD}" ${ST} stroke-width="3"/>`).join("")+char(p,"ong")+`<g id="${p}sv">${shovelS()}</g>`,
 a:(lt,d,t)=>{TF(p,"mn",`translate(600,${GY+40}) scale(${1+0.9*clamp(lt/d)})`);ONG(p,"dung",390,idle(t)-Math.abs(Math.sin(t*5))*3);TF(p,"sv",`translate(${300},${GY-70+Math.sin(t*5)*10}) rotate(${-25+Math.sin(t*5)*18}) scale(1.5)`);for(let i=0;i<5;i++){const ph=((t*1.4+i/5)%1);TF(p,"dt"+i,`translate(${300+ph*290},${GY-60-Math.sin(ph*Math.PI)*170})`)}sun12(p,lt,t)}});
// 1 ĐẮP NỀN NHÀ
SCN[1]=p=>({b:()=>meadow(p,"day",true)+`<rect id="${p}pf" x="130" y="${GY+10}" width="460" height="0" fill="${CLAY}" ${ST}/><g id="${p}h"><g transform="translate(-125,0)">${mudHouse()}</g></g><g id="${p}ar"><path d="M0 40V-40M-26 -14L0 -42L26 -14" stroke="#ff7a2e" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>`,
 a:(lt,d,t)=>{const lift=ease(lt/(d*0.8))*80;$(p+"pf").setAttribute("y",GY+10-lift);$(p+"pf").setAttribute("height",lift+0.01);TF(p,"h",`translate(360,${GY+10-lift}) scale(1.6)`);TF(p,"ar",`translate(650,${GY-90-Math.abs(Math.sin(t*4))*14})`);sun12(p,lt,t)}});
// 2 CÒN LẠI CÁI HỐ
SCN[2]=p=>({b:()=>meadow(p,"day",true)+`<rect x="40" y="${GY-50}" width="330" height="60" fill="${CLAY}" ${ST}/><g transform="translate(70,${GY-50}) scale(1.1)">${mudHouse()}</g><ellipse cx="540" cy="${GY+60}" rx="150" ry="38" fill="#3a2616" ${ST}/><ellipse cx="540" cy="${GY+70}" rx="120" ry="24" fill="#241508"/>`+txt(p+"q",540,GY-20,150,"#fff","?",12),
 a:(lt,d,t)=>{OP(p,"q",clamp((lt-0.4)/0.2));TF(p,"q",`translate(0,${Math.sin(t*4)*6})`);sun12(p,lt,t)}});
// 3 HỐ ĐẦY NƯỚC
SCN[3]=p=>({b:()=>meadow(p,"rain",false)+`<rect x="40" y="${GY-50}" width="330" height="60" fill="${CLAY}" ${ST}/><g transform="translate(70,${GY-50}) scale(1.1)">${mudHouse()}</g><ellipse cx="540" cy="${GY+60}" rx="150" ry="38" fill="#3a2616" ${ST}/><ellipse id="${p}wt" cx="540" cy="${GY+66}" rx="10" ry="3" fill="#5cc0ea"/><g id="${p}cd">${stormS()}</g>`+rainS(p,22),
 a:(lt,d,t)=>{const u=clamp((lt-0.2)/(d-0.4));$(p+"wt").setAttribute("rx",10+u*128);$(p+"wt").setAttribute("ry",3+u*26);TF(p,"cd",`translate(${300+Math.sin(t)*14},400)`);rainA(p,22,t)}});
// 4 THẢ CÁ MÈ
SCN[4]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+fishG(p,3,MERGE[0])+`<g id="${p}bk">${bucketS()}</g>`+char(p,"ong")+dropsS(p,6),
 a:(lt,d,t)=>{ONG(p,"chi_tay",120,idle(t));TF(p,"bk",`translate(260,${GY-110}) rotate(${-35*ease((lt-0.2)/0.4)}) scale(1.4)`);for(let i=0;i<3;i++){const u=clamp((lt-0.5-i*0.3)/0.5),sw=lt>0.5+i*0.3+0.5;const x=sw?330+i*110+Math.sin(t*1.5+i)*40:270+i*20+u*(60+i*70),y=sw?PYT+120+i*70+Math.sin(t*2+i)*10:GY-100+u*(PYT+120+i*70-GY+100);FS(p,"fi"+i,x,y,lt<0.5+i*0.3?0.001:1.5,1,sw?Math.sin(t*3+i)*6:30*u)}dropsA(p,6,lt,0.9,330,PYT);shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 5 CÁ MÈ TỐN CÁM
SCN[5]=p=>({b:()=>plain(p,"cream")+`<g id="${p}sk">${sackS()}${txt(p+"ct",0,30,52,"#fff","CÁM",9)}</g><g id="${p}fi0">${fishS(MERGE[0])}</g>`+Array.from({length:5},(_,i)=>`<g id="${p}cn${i}"><circle r="30" fill="#ffd84a" ${ST}/><circle r="19" fill="none" stroke="#e0a030" stroke-width="5"/></g>`).join(""),
 a:(lt,d,t)=>{TF(p,"sk",`translate(190,830) scale(${2.2*pop(lt,0.1,0.4)})`);FS(p,"fi0",510,760+Math.sin(t*3)*10,3.2*pop(lt,0,0.4),1,0);for(let i=0;i<5;i++){const ph=clamp((lt-0.5-i*0.25)/0.9);TF(p,"cn"+i,`translate(${620-ph*400},${620-Math.sin(ph*Math.PI)*160+ph*200}) scale(${ph>0&&ph<1?1.2:0.001})`)}TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 6 PHÂN CHUỒNG
SCN[6]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(0,${GY+60})"><path d="M0 -50H720M0 -10H720" stroke="#a8743a" stroke-width="12" stroke-linecap="round"/>${[40,160,280,400,520,640].map(x=>`<rect x="${x-9}" y="-90" width="18" height="110" rx="7" fill="#a8743a" ${ST}/>`).join("")}</g><g id="${p}pg0">${pigS()}</g><g id="${p}pg1">${pigS()}</g><g id="${p}pp">${poopS()}</g>`+smell(p,3),
 a:(lt,d,t)=>{TF(p,"pg0",`translate(120,${GY+170+Math.sin(t*3)*3}) scale(1.3)`);TF(p,"pg1",`translate(610,${GY+210}) scale(-1.4,1.4)`);TF(p,"pp",`translate(365,${GY+150}) scale(${2.2*pop(lt,0.2,0.4)})`);for(let i=0;i<3;i++){const ph=((t*0.7+i/3)%1);TF(p,"sm"+i,`translate(${290+i*50},${GY+50-ph*130})`);OP(p,"sm"+i,(1-ph)*clamp((lt-0.5)/0.2))}sun12(p,lt,t)}});
// 7 Ủ RỒI BÓN XUỐNG AO
SCN[7]=p=>({b:()=>meadow(p,"day",true)+pondTop(520,GY+110,260,70)+char(p,"ong")+`<g id="${p}bk">${bucketS("#7a4a28")}</g><path id="${p}ps" d="M0 0V0" stroke="#7a4a28" stroke-width="12" stroke-linecap="round" fill="none"/>`,
 a:(lt,d,t)=>{const x=80+ease(lt/(d*0.6))*220,pour=clamp((lt-d*0.6)/0.4);ONG(p,"dung",x,idle(t)-Math.abs(Math.sin(t*5))*3);TF(p,"bk",`translate(${x+90},${GY-120}) rotate(${-40*pour}) scale(1.5)`);const el=$(p+"ps");el.setAttribute("d",`M${x+120} ${GY-110}V${GY+110}`);el.setAttribute("opacity",pour>0.2?1:0);sun12(p,lt,t)}});
// 8 CÁ MÈ KHÔNG ĂN PHÂN
SCN[8]=p=>({b:()=>plain(p,"cream")+`<g id="${p}pp">${poopS()}</g><g id="${p}fi0">${fishS(MERGE[0])}</g><g id="${p}x">${XS}</g>`+sparkles(p,2),
 a:(lt,d,t)=>{TF(p,"pp",`translate(530,880) scale(${2.8*pop(lt,0.1,0.4)})`);FS(p,"fi0",230,780+Math.sin(t*3)*10,3.2,-1,Math.sin(t*9)*(lt>0.6?8:0));TF(p,"x",scl(530,780,pop(lt,0.7,0.35)*2.1,0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 9 PHÂN NUÔI TẢO
SCN[9]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+gnOv(p,0)+Array.from({length:5},(_,i)=>`<g id="${p}pp${i}">${poopS()}</g>`).join("")+Array.from({length:8},(_,i)=>`<ellipse id="${p}al${i}" rx="26" ry="16" fill="#4f9a36" ${ST} stroke-width="3"/>`).join(""),
 a:(lt,d,t)=>{for(let i=0;i<5;i++){const u=clamp((lt-0.1-i*0.2)/0.9);TF(p,"pp"+i,`translate(${150+i*110},${PYT+(PYB-PYT-120)*u}) scale(${0.5*(1-u*0.6)+0.001})`)}$(p+"gn").setAttribute("opacity",0.45*clamp((lt-0.8)/(d-1.0)));for(let i=0;i<8;i++){const o=pop(lt,0.9+i*0.12,0.3);TF(p,"al"+i,`translate(${100+i*80},${PYT+60+(i%3)*40+Math.sin(t*2+i)*6}) scale(${o*(1+0.2*Math.sin(t*3+i))})`)}shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 10 TẢO NUÔI SINH VẬT LI TI
SCN[10]=p=>({b:()=>plain(p,"cream")+`<g id="${p}mg"><circle r="250" fill="#8fd0e0" ${ST} stroke-width="12"/>${[[-120,-80],[60,-130],[130,40],[-60,60],[0,-20],[-150,100],[100,130]].map(([x,y],i)=>`<ellipse cx="${x}" cy="${y}" rx="${34+i%2*10}" ry="22" fill="#4f9a36" ${ST} stroke-width="3"/>`).join("")}${Array.from({length:9},(_,i)=>`<g id="${p}cr${i}">${critS()}</g>`).join("")}<rect x="170" y="-26" width="150" height="52" rx="22" fill="#8a5a3c" ${ST} transform="rotate(45) translate(70,0)"/></g>`+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"mg",`translate(330,720) scale(${pop(lt,0,0.45)})`);for(let i=0;i<9;i++)TF(p,"cr"+i,`translate(${Math.cos(t*0.9+i*2.1)*(60+i*14)},${Math.sin(t*1.1+i*1.7)*(50+i*11)}) scale(${1.6*pop(lt,0.4+i*0.1,0.3)}) rotate(${Math.sin(t*3+i)*20})`);spark(p,3,lt,t,1.4,[[640,480],[110,520],[620,960]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 11 CÁ MÈ ĐỚP HẾT
SCN[11]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+gnOv(p,0.4)+`<g id="${p}fi0">${fishS(MERGE[0])}</g>`+Array.from({length:14},(_,i)=>`<circle id="${p}dtt${i}" r="7" fill="#e8b0c8" ${ST} stroke-width="2.5"/>`).join(""),
 a:(lt,d,t)=>{const fx=300+Math.sin(t*1.5)*20,fy=1010;FS(p,"fi0",fx,fy,3.4,1,Math.sin(t*3)*3);for(let i=0;i<14;i++){const ph=((t*0.9+i/14)%1),sx=120+(i*97)%520,sy=PYT+80+(i*53)%280;TF(p,"dtt"+i,`translate(${sx+(fx+130-sx)*ph*ph},${sy+(fy-sy)*ph*ph}) scale(${1-ph*0.5})`)}shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 12 ĐỔ CẢ XE PHÂN
SCN[12]=p=>({b:()=>meadow(p,"day",true)+pondTop(520,GY+110,260,70)+char(p,"ong")+`<g id="${p}ct">${cartS()}<g transform="translate(0,-60)">${poopS()}</g></g>`+Array.from({length:6},(_,i)=>`<circle id="${p}bl${i}" r="14" fill="#7a4a28" ${ST} stroke-width="3"/>`).join("")+`<ellipse id="${p}rp0" fill="none" stroke="#e9fbff" stroke-width="5"/>`,
 a:(lt,d,t)=>{const x=90+ease(lt/(d*0.5))*190,pour=clamp((lt-d*0.5)/0.5);ONG(p,"dung",x,idle(t));TF(p,"ct",`translate(${x+190},${GY-40}) rotate(${-48*pour},0,0) scale(1.5)`);for(let i=0;i<6;i++){const u=clamp((pour*1.4-i*0.12));TF(p,"bl"+i,`translate(${x+330+u*40+i*6},${GY-20+u*(130)}) scale(${u>0&&u<1?1:0.001})`)}const r=$(p+"rp0"),v=clamp((lt-d*0.7)/0.8);r.setAttribute("cx",x+370);r.setAttribute("cy",GY+114);r.setAttribute("rx",20+v*120);r.setAttribute("ry",5+v*24);r.setAttribute("opacity",v>0?1-v:0);sun12(p,lt,t)}});
// 13 CÁ NGOI ĐẦU
SCN[13]=p=>({b:()=>meadow(p,"warm",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+`<rect x="${PX0+3}" y="${PYT+2}" width="${PX1-PX0-3}" height="${PYB-PYT-42}" fill="#6a7a3a" opacity=".55"/>`+fishG(p,5,i=>MERGE[i%3])+bubS(p,10),
 a:(lt,d,t)=>{for(let i=0;i<5;i++)FS(p,"fi"+i,110+i*125,PYT+36+(i%2)*26+Math.sin(t*3+i)*4,1.4,i%2?-1:1,i%2?35:-35);bubA(p,10,lt,360,PYT+30,250,40,0);shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 14 BAN NGÀY TẢO NHẢ OXY
SCN[14]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+gnOv(p,0.35)+Array.from({length:7},(_,i)=>`<ellipse cx="${100+i*85}" cy="${PYB-80+(i%2)*10}" rx="30" ry="20" fill="#4f9a36" ${ST} stroke-width="3"/>`).join("")+bubS(p,12)+txt(p+"o2",360,GY-90,120,"#bff0ff","O₂",12),
 a:(lt,d,t)=>{bubA(p,12,lt,360,PYB-100,280,300,0);OP(p,"o2",clamp((lt-0.3)/0.2));TF(p,"o2",`translate(0,${Math.sin(t*3)*8})`);shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 15 ĐÊM TẢO CŨNG THỞ
SCN[15]=p=>({b:()=>meadow(p,"dark",false)+`<circle cx="600" cy="250" r="60" fill="#fff6c8" ${ST}/><circle cx="584" cy="236" r="10" fill="#e6dca0"/><circle cx="620" cy="268" r="7" fill="#e6dca0"/>`+pondShape(p,PX0,PX1,PYT,PYB,true)+Array.from({length:7},(_,i)=>`<ellipse cx="${100+i*85}" cy="${PYB-80+(i%2)*10}" rx="30" ry="20" fill="#2f6a26" ${ST} stroke-width="3"/>`).join("")+Array.from({length:10},(_,i)=>`<circle id="${p}bd${i}" r="9" fill="#bff0ff" fill-opacity=".5" stroke="#bff0ff" stroke-width="3"/>`).join("")+txt(p+"o2",360,GY-90,120,"#7aa0b0","O₂",12)+sparkles(p,3),
 a:(lt,d,t)=>{for(let i=0;i<10;i++){const ph=((t*0.35+i/10)%1);TF(p,"bd"+i,`translate(${110+i*55+Math.sin(ph*6+i)*14},${PYT+30+ph*(PYB-PYT-130)})`);OP(p,"bd"+i,(1-ph)*0.9)}TF(p,"o2",`translate(0,${Math.sin(t*3)*8})`);spark(p,3,lt,t,0.4,[[140,300],[330,200],[470,420]]);shim(p,PX0,PX1,PYT,t)}});
// 16 PHÂN THỐI RỬA
SCN[16]=p=>({b:()=>meadow(p,"dark",false)+pondShape(p,PX0,PX1,PYT,PYB,true)+`<g transform="translate(360,${PYB-60}) scale(3.4)">${poopS()}</g>`+smell(p,3)+Array.from({length:10},(_,i)=>`<circle id="${p}bd${i}" r="9" fill="#bff0ff" fill-opacity=".5" stroke="#bff0ff" stroke-width="3"/>`).join("")+fishG(p,2,MERGE[0])+Array.from({length:2},(_,i)=>`<g id="${p}st${i}">${star(14,"#ffe36b")}</g>`).join(""),
 a:(lt,d,t)=>{for(let i=0;i<10;i++){const ph=((t*0.5+i/10)%1);TF(p,"bd"+i,`translate(${110+i*55},${PYT+30+ph*(PYB-PYT-130)})`);OP(p,"bd"+i,(1-ph)*0.9)}for(let i=0;i<3;i++){const ph=((t*0.7+i/3)%1);TF(p,"sm"+i,`translate(${300+i*60},${PYB-190-ph*130})`);OP(p,"sm"+i,(1-ph)*0.9)}[0,1].forEach(i=>{FS(p,"fi"+i,200+i*260,PYT+80+i*30,1.5,i?-1:1,Math.sin(t*5+i)*10);TF(p,"st"+i,`translate(${200+i*260},${PYT+20+i*30}) rotate(${t*80})`)});shim(p,PX0,PX1,PYT,t)}});
// 17 GẦN SÁNG AO CẠN HƠI
SCN[17]=p=>({b:()=>plain(p,"warm")+`<rect x="280" y="420" width="160" height="520" rx="30" fill="#fffbe8" ${ST}/><rect id="${p}mt" x="296" y="440" width="128" height="480" rx="20" fill="#ff4a3a"/>`+txt(p+"o2",360,380,110,"#d94b3a","O₂",12)+`<g id="${p}fi0">${fishS(MERGE[0])}</g><g id="${p}ex">${txt(p+"exc",0,0,120,"#d94b3a","!",12)}</g>`,
 a:(lt,d,t)=>{const u=clamp(lt/(d*0.85)),h=480*(0.9-0.84*u);$(p+"mt").setAttribute("y",920-h);$(p+"mt").setAttribute("height",h);FS(p,"fi0",580,840+Math.sin(t*3)*10,2.6,-1,28+Math.sin(t*8)*6);TF(p,"ex",`translate(140,640) scale(${pop(lt,0.6,0.35)})`);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 18 NGỪNG BỎ PHÂN
SCN[18]=p=>({b:()=>meadow(p,"day",true)+pondTop(540,GY+110,240,64)+`<path d="M-20 ${GY-170}H330V${GY+20}" stroke="#8a8a94" stroke-width="26" fill="none" stroke-linejoin="round"/><path id="${p}wf" d="M330 ${GY+20}V${GY+100}" stroke="#5cc0ea" stroke-width="14" stroke-linecap="round" stroke-dasharray="26 18" fill="none"/>`+char(p,"ong")+`<g id="${p}bk" transform="translate(500,${GY-10}) scale(1.3)">${bucketS("#7a4a28")}</g><g id="${p}x">${XS}</g>`,
 a:(lt,d,t)=>{ONG(p,"chi_tay",110,idle(t));$(p+"wf").setAttribute("stroke-dashoffset",-t*120);TF(p,"x",scl(500,GY-20,pop(lt,0.4,0.35)*1.4,0));sun12(p,lt,t)}});
// 19 MỖI LẦN MỘT ÍT
SCN[19]=p=>({b:()=>plain(p,"cream")+`<g id="${p}bk">${bucketS("#7a4a28")}</g><g id="${p}pp"><g transform="scale(0.45)">${poopS()}</g></g><g id="${p}ct">${cartS()}</g><g id="${p}x">${XS}</g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"bk",`translate(490,900) scale(${3*pop(lt,0.1,0.4)})`);TF(p,"pp",`translate(490,${790-Math.abs(Math.sin(t*4))*4}) scale(${3*pop(lt,0.5,0.4)})`);TF(p,"ct",`translate(180,880) scale(${1.9*pop(lt,0.2,0.4)}) rotate(-6)`);TF(p,"x",scl(180,850,pop(lt,0.9,0.35)*1.9,0));TF(p,"sh",`translate(520,560) scale(${pop(lt,1.2,0.4)*1.4})`);spark(p,3,lt,t,1.5,[[120,620],[330,700],[640,780]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 20 PHÂN THỪA HÔI CẢ XÓM
SCN[20]=p=>({b:()=>meadow(p,"warm",true)+`<g transform="translate(10,${GY+10}) scale(0.8)">${mudHouse()}</g><g transform="translate(470,${GY+10}) scale(0.8)">${mudHouse()}</g><g id="${p}pp">${poopS()}</g>`+smell(p,3)+Array.from({length:4},(_,i)=>`<circle id="${p}fl${i}" r="6" fill="#3b2a20"/>`).join(""),
 a:(lt,d,t)=>{TF(p,"pp",`translate(360,${GY+80}) scale(${4*pop(lt,0.1,0.45)})`);for(let i=0;i<3;i++){const ph=((t*0.6+i/3)%1);TF(p,"sm"+i,`translate(${[300,360,420][i]},${GY-60-ph*150}) rotate(${(i-1)*18})`);OP(p,"sm"+i,(1-ph)*clamp((lt-0.3)/0.2))}for(let i=0;i<4;i++)TF(p,"fl"+i,`translate(${360+Math.cos(t*5+i*1.6)*90},${GY-30+Math.sin(t*6+i*2)*50})`);sun12(p,lt,t)}});
// 21 XUỐNG HẦM KÍN
SCN[21]=p=>({b:()=>meadow(p,"day",true)+`<path d="M130 ${GY+340}Q130 ${GY+170} 360 ${GY+170}Q590 ${GY+170} 590 ${GY+340}Z" fill="#b8b8c0" ${ST}/><path d="M170 ${GY+330}Q170 ${GY+220} 360 ${GY+220}Q550 ${GY+220} 550 ${GY+330}Z" fill="#7a4a28"/><rect x="334" y="${GY-6}" width="52" height="${GY*0+184}" fill="#8a8a94" ${ST}/><rect x="320" y="${GY-26}" width="80" height="24" rx="8" fill="#a8a8b4" ${ST}/>`+Array.from({length:4},(_,i)=>`<circle id="${p}bl${i}" r="13" fill="#7a4a28" ${ST} stroke-width="3"/>`).join("")+char(p,"ong")+`<g id="${p}bk">${bucketS("#7a4a28")}</g>`,
 a:(lt,d,t)=>{ONG(p,"dung",200,idle(t));TF(p,"bk",`translate(290,${GY-90}) rotate(${-40*ease((lt-0.2)/0.4)}) scale(1.4)`);for(let i=0;i<4;i++){const ph=((t*1.0+i/4)%1);TF(p,"bl"+i,`translate(360,${GY-20+ph*210}) scale(${lt>0.4?1:0.001})`)}sun12(p,lt,t)}});
// 22 VI KHUẨN ĂN PHÂN
SCN[22]=p=>({b:()=>plain(p,"cream")+`<g id="${p}mg"><circle r="270" fill="#7a4a28" ${ST} stroke-width="12"/>${[[-130,-90],[80,-140],[140,60],[-70,90],[0,-10]].map(([x,y],i)=>`<ellipse cx="${x}" cy="${y}" rx="${38+i%2*10}" ry="24" fill="#5a3418" ${ST} stroke-width="3"/>`).join("")}${Array.from({length:8},(_,i)=>`<g id="${p}cr${i}"><g transform="scale(1.1)">${critS().replace(/#ffd0e0/,"#8be07a")}</g></g>`).join("")}</g>`+bubS(p,8),
 a:(lt,d,t)=>{TF(p,"mg",`translate(360,740) scale(${pop(lt,0,0.45)})`);for(let i=0;i<8;i++)TF(p,"cr"+i,`translate(${Math.cos(t*0.8+i*2.4)*(70+i*12)},${Math.sin(t*1.0+i*1.9)*(60+i*10)}) scale(${(1.8+0.35*Math.sin(t*9+i))*pop(lt,0.3+i*0.1,0.3)})`);bubA(p,8,lt,360,900,220,260,0.6);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 23 KHÍ ĐỐT LÊN BẾP
SCN[23]=p=>({b:()=>plain(p,"cream")+`<rect x="100" y="960" width="520" height="40" rx="10" fill="#a8743a" ${ST}/><rect x="150" y="1000" width="30" height="240" fill="#a8743a" ${ST}/><rect x="540" y="1000" width="30" height="240" fill="#a8743a" ${ST}/><path d="M100 1250V930H350" stroke="#8a8a94" stroke-width="22" fill="none" stroke-linejoin="round"/>`+Array.from({length:6},(_,i)=>`<circle id="${p}gs${i}" r="9" fill="#ffe36b" ${ST} stroke-width="3"/>`).join("")+`<g id="${p}fl"><path d="M0 0Q-34 -40 0 -90Q34 -40 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -6Q-16 -28 0 -54Q16 -28 0 -6Z" fill="#ffe36b"/></g><g id="${p}pt" transform="translate(440,880) scale(1.5)">${potS()}</g>`+smell(p,0)+Array.from({length:3},(_,i)=>`<path id="${p}sm${i}" d="M0 0q-14 -20 0 -40q14 -20 0 -40" stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>`).join(""),
 a:(lt,d,t)=>{for(let i=0;i<6;i++){const ph=((t*0.5+i/6)%1),L=320+250,dd=ph*L;TF(p,"gs"+i,dd<320?`translate(100,${1250-dd})`:`translate(${100+dd-320},930)`)}TF(p,"fl",`translate(440,${970}) scale(${(0.8+0.15*Math.sin(t*14))*pop(lt,0.6,0.3)},${(1+0.2*Math.sin(t*11))*pop(lt,0.6,0.3)})`);for(let i=0;i<3;i++){const ph=((t*0.7+i/3)%1);TF(p,"sm"+i,`translate(${400+i*40},${700-ph*120})`);OP(p,"sm"+i,(1-ph)*clamp((lt-1)/0.3))}TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 24 NƯỚC PHÂN TỪ HẦM
SCN[24]=p=>({b:()=>meadow(p,"day",true)+`<path d="M20 ${GY+340}Q20 ${GY+170} 190 ${GY+170}Q360 ${GY+170} 360 ${GY+340}Z" fill="#b8b8c0" ${ST}/><path d="M60 ${GY+330}Q60 ${GY+220} 190 ${GY+220}Q320 ${GY+220} 320 ${GY+330}Z" fill="#7a4a28"/><path d="M360 ${GY+290}H600V${GY+20}" stroke="#8a8a94" stroke-width="24" fill="none" stroke-linejoin="round"/><path id="${p}fw" d="M360 ${GY+290}H600V${GY+30}" stroke="#7a4a28" stroke-width="12" fill="none" stroke-linejoin="round" stroke-dasharray="30 20"/><rect x="420" y="${GY-6}" width="300" height="34" fill="#7a4a28" ${ST}/><path id="${p}dw" d="M430 ${GY+11}H720" stroke="#a8683a" stroke-width="8" stroke-dasharray="26 22" stroke-linecap="round"/>`+char(p,"ong"),
 a:(lt,d,t)=>{$(p+"fw").setAttribute("stroke-dashoffset",-t*90);$(p+"dw").setAttribute("stroke-dashoffset",-t*100);ONG(p,"suy_nghi",110,idle(t));sun12(p,lt,t)}});
// 25 PHA LOÃNG TƯỚI NGÔ
SCN[25]=p=>({b:()=>meadow(p,"day",true)+[0,1,2,3].map(i=>`<g transform="translate(${420+i*80},${GY+60+(i%2)*40})">${cornS(250)}</g>`).join("")+char(p,"ong")+`<g id="${p}cn">${canS()}</g>`+Array.from({length:8},(_,i)=>`<path id="${p}dp${i}" d="M0 0l-3 14" stroke="#6aa8d8" stroke-width="6" stroke-linecap="round"/>`).join(""),
 a:(lt,d,t)=>{ONG(p,"dung",220,idle(t));TF(p,"cn",`translate(350,${GY-150}) rotate(${-14+Math.sin(t*3)*4}) scale(1.5)`);for(let i=0;i<8;i++){const ph=((t*1.3+i/8)%1);TF(p,"dp"+i,`translate(${470+i*14+ph*20},${GY-190+ph*330})`);OP(p,"dp"+i,1-ph*0.6)}sun12(p,lt,t)}});
// 26 RAU ĂN SỐNG: ĐỪNG
SCN[26]=p=>({b:()=>plain(p,"cream")+`<g id="${p}lt">${[-50,-25,0,25,50].map((r,i)=>`<g transform="rotate(${r})">${leafS(i%2?"#8bd06a":"#6fb34a")}</g>`).join("")}</g><g id="${p}cn">${canS()}</g><g id="${p}no">${noS}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{TF(p,"lt",`translate(450,960) scale(${3.2*pop(lt,0.1,0.4)})`);TF(p,"cn",`translate(300,560) rotate(${-14+Math.sin(t*3)*4}) scale(1.6)`);TF(p,"no",scl(450,720,pop(lt,0.6,0.35)*1.8,Math.sin(t*5)*4));ONG(p,"chi_tay",120,idle(t));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 27 VƯỜN TỐT, CỎ TỐT
SCN[27]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(560,${GY+50})">${bananaS()}</g>`+[0,1].map(i=>`<g transform="translate(${430+i*70},${GY+90})">${cornS(200)}</g>`).join("")+`<g id="${p}gr" transform="translate(130,${GY+120})">${grassS()}</g>`+char(p,"ong")+`<g id="${p}sk"><path d="M0 0Q40 -10 52 -44" stroke="#c8d0d8" stroke-width="9" fill="none" stroke-linecap="round"/><rect x="-10" y="-6" width="26" height="9" rx="4" fill="#8a5a3c" ${ST}/></g>`,
 a:(lt,d,t)=>{ONG(p,"dung",270,idle(t));TF(p,"sk",`translate(230,${GY-110}) rotate(${Math.sin(t*7)*22}) scale(1.4)`);TF(p,"gr",`translate(130,${GY+120}) scale(${1+0.2*Math.sin(t*2)},1)`);sun12(p,lt,t)}});
// 28 CỎ CHO CÁ TRẮM
SCN[28]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+fishG(p,1,"#8a9aa8")+`<g id="${p}gr0"><g transform="scale(1.4)">${grassS()}</g></g><g id="${p}gr1"><g transform="scale(1.4)">${grassS()}</g></g>`+char(p,"ong"),
 a:(lt,d,t)=>{ONG(p,"chi_tay",110,idle(t));for(let i=0;i<2;i++){const u=clamp((lt-0.3-i*0.5)/0.8);TF(p,"gr"+i,`translate(${200+u*220},${GY-100+u*(PYT+40-GY+100)}) rotate(${u*160}) scale(${u<1?1:0.001})`)}FS(p,"fi0",400+Math.sin(t*1.2)*60,PYT+150+Math.sin(t*2)*10,2.6,1,Math.sin(t*3)*4);shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 29 TRẮM NUÔI TẢO, MÈ ĂN
SCN[29]=p=>({b:()=>plain(p,"cream")+`<g id="${p}f1">${fishS("#8a9aa8")}</g><g id="${p}al"><ellipse rx="64" ry="42" fill="#4f9a36" ${ST}/><ellipse cx="-20" cy="-8" rx="18" ry="10" fill="#7cc254"/></g><g id="${p}f2">${fishS(MERGE[0])}</g>`+[0,1].map(i=>`<path id="${p}ar${i}" d="M0 0H70M52 -16L74 0L52 16" stroke="#ff7a2e" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`).join(""),
 a:(lt,d,t)=>{FS(p,"f1",130,820+Math.sin(t*3)*6,2.0*pop(lt,0.1,0.35),1,0);TF(p,"al",`translate(360,820) scale(${pop(lt,0.6,0.35)*(1+0.06*Math.sin(t*4))})`);FS(p,"f2",600,820+Math.sin(t*3+1)*6,2.0*pop(lt,1.1,0.35),-1,0);[0,1].forEach(i=>{TF(p,"ar"+i,`translate(${i?455:225+0},${640+i*0}) scale(${pop(lt,0.4+i*0.5,0.3)})`)});TF(p,"ar0",`translate(210,700) scale(${pop(lt,0.4,0.3)})`);TF(p,"ar1",`translate(450,700) scale(${pop(lt,0.9,0.3)})`);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 30 TÁT AO MỖI NĂM
SCN[30]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,PX0,PX1,PYT,PYB,false)+`<rect id="${p}dr" x="${PX0+3}" y="${PYT+2}" width="${PX1-PX0-3}" height="0" fill="#6b4a32"/>`+fishG(p,3,MERGE[0])+char(p,"ong")+`<g id="${p}bk">${bucketS()}</g>`,
 a:(lt,d,t)=>{const u=ease((lt-0.2)/(d-0.5)),h=(PYB-PYT-42)*0.75*u;$(p+"dr").setAttribute("height",h);ONG(p,"chi_tay",110,idle(t));TF(p,"bk",`translate(250,${GY-20}) scale(1.6)`);for(let i=0;i<3;i++)FS(p,"fi"+i,200+i*150,Math.max(PYT+80+i*40,PYT+h-10+i*10)+Math.sin(t*5+i)*6,1.4,i%2?-1:1,Math.sin(t*6+i)*14);shim(p,PX0,PX1,PYT,t);sun12(p,lt,t)}});
// 31 BÙN ĐẮP GỐC CHUỐI
SCN[31]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(540,${GY+50})">${bananaS()}</g><g id="${p}mu"><path d="M-130 0Q-110 -70 0 -80Q110 -70 130 0Z" fill="#5a4030" ${ST}/></g>`+Array.from({length:4},(_,i)=>`<circle id="${p}dt${i}" r="11" fill="#5a4030" ${ST} stroke-width="3"/>`).join("")+char(p,"ong")+`<g id="${p}sv">${shovelS()}</g>`,
 a:(lt,d,t)=>{ONG(p,"dung",160,idle(t)-Math.abs(Math.sin(t*5))*2);TF(p,"sv",`translate(240,${GY-70+Math.sin(t*5)*10}) rotate(${-25+Math.sin(t*5)*18}) scale(1.5)`);TF(p,"mu",`translate(540,${GY+56}) scale(${0.5+0.7*clamp(lt/d)})`);for(let i=0;i<4;i++){const ph=((t*1.2+i/4)%1);TF(p,"dt"+i,`translate(${240+ph*280},${GY-70-Math.sin(ph*Math.PI)*150})`)}sun12(p,lt,t)}});
// 32 CHUỐI, KHOAI CHO LỢN
SCN[32]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}pg0">${pigS()}</g><rect x="380" y="${GY+160}" width="280" height="40" rx="10" fill="#a8743a" ${ST}/>`+Array.from({length:4},(_,i)=>`<g id="${p}it${i}"><rect x="-28" y="-12" width="56" height="24" rx="10" fill="#c4ee9c" ${ST}/><path d="M-10 -12V12M10 -12V12" stroke="#3b2a20" stroke-width="3"/></g>`).join("")+char(p,"ong"),
 a:(lt,d,t)=>{ONG(p,"chi_tay",110,idle(t));TF(p,"pg0",`translate(560,${GY+110+Math.abs(Math.sin(t*5))*4}) scale(-1.8,1.8)`);for(let i=0;i<4;i++){const u=clamp((lt-0.2-i*0.35)/0.6);TF(p,"it"+i,`translate(${200+u*270+i*8},${GY-110+u*(GY+150-GY+110)}) rotate(${u*120+i*20}) scale(${u<1&&lt>0.2+i*0.35?1.2:0.001})`)}sun12(p,lt,t)}});
// 33 MỘT VÒNG KHÉP KÍN
SCN[33]=p=>({b:()=>plain(p,"cream")+`<circle id="${p}rg" cx="360" cy="780" r="250" fill="none" stroke="#ff7a2e" stroke-width="14" stroke-dasharray="44 30" stroke-linecap="round"/><g id="${p}ah"><path d="M250 0L214 -26V26Z" fill="#ff7a2e" ${ST}/></g>`+[0,1,2].map(i=>{const a=-Math.PI/2+i*2*Math.PI/3,x=360+Math.cos(a)*250,y=780+Math.sin(a)*250;return `<g id="${p}nd${i}" data-x="${x}" data-y="${y}"><circle r="96" fill="#fffbe8" ${ST} stroke-width="6"/>${["<g transform=\"translate(-34,22) scale(.8)\">"+pigS()+"</g>","<g transform=\"scale(1.6)\">"+fishS(MERGE[0])+"</g>","<g transform=\"translate(0,40) scale(.34)\">"+bananaS()+"</g>"][i]}</g>`}).join(""),
 a:(lt,d,t)=>{$(p+"rg").setAttribute("stroke-dashoffset",-t*40);TF(p,"ah",`translate(360,780) rotate(${t*40})`);for(let i=0;i<3;i++){const e=$(p+"nd"+i);TF(p,"nd"+i,`translate(${e.dataset.x},${e.dataset.y}) scale(${pop(lt,0.1+i*0.35,0.35)})`)}TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 34 PHẢI CANH AO
SCN[34]=p=>({b:()=>meadow(p,"warm",true)+pondTop(520,GY+110,260,70)+char(p,"ong")+`<ellipse id="${p}rp0" fill="none" stroke="#e9fbff" stroke-width="4"/><ellipse id="${p}rp1" fill="none" stroke="#e9fbff" stroke-width="4"/>`,
 a:(lt,d,t)=>{ONG(p,"suy_nghi",200,idle(t));[0,1].forEach(j=>{const v=((t*0.5+j*0.5)%1),r=$(p+"rp"+j);r.setAttribute("cx",500);r.setAttribute("cy",GY+110);r.setAttribute("rx",20+v*150);r.setAttribute("ry",5+v*34);r.setAttribute("opacity",1-v)});sun12(p,lt,t)}});
// 35 DỊCH LỢN: KHỰNG
SCN[35]=p=>({b:()=>plain(p,"cream")+`<circle cx="360" cy="520" r="190" fill="none" stroke="#ff7a2e" stroke-width="14" stroke-dasharray="44 30" stroke-linecap="round"/><g id="${p}x">${XS}</g><g id="${p}pg">${pigS(true)}</g><g id="${p}th"><rect x="-6" y="-70" width="12" height="90" rx="6" fill="#fff" ${ST}/><circle cy="30" r="14" fill="#ff4a3a" ${ST}/><rect x="-3" y="-60" width="6" height="86" fill="#ff4a3a"/></g>`+Array.from({length:3},(_,i)=>`<path id="${p}sw${i}" d="M0 0Q-9 14 0 22Q9 14 0 0Z" fill="#8fd4ff" ${ST} stroke-width="3"/>`).join(""),
 a:(lt,d,t)=>{TF(p,"x",scl(360,520,pop(lt,0.3,0.35)*1.9,0));TF(p,"pg",`translate(330,${930+Math.sin(t*6)*3}) scale(${2.4*pop(lt,0,0.4)})`);TF(p,"th",`translate(510,800) rotate(30) scale(2)`);for(let i=0;i<3;i++){const ph=((t*1.2+i/3)%1);TF(p,"sw"+i,`translate(${290+i*60},${850+ph*80})`);OP(p,"sw"+i,1-ph)}TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 36 BẮT ĐẦU TỪ MỘT CÁI HỐ
SCN[36]=p=>({b:()=>meadow(p,"warm",true)+`<rect x="10" y="${GY-40}" width="290" height="50" fill="${CLAY}" ${ST}/><g transform="translate(30,${GY-40}) scale(1)">${mudHouse(true)}</g>`+pondTop(500,GY+110,220,60)+`<g transform="translate(660,${GY+50}) scale(0.7)">${bananaS()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{ONG(p,"chi_tay",340,idle(t));sun12(p,lt,t)}});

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
        "__W__": str(W), "__H__": str(H), "__GY__": str(GROUND), "__END__": str(END), "__FOLLOW__": str(s("T20", 0.3)),
        "__SC__": json.dumps([[a, b, *c] for a, b, c in SC], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap14.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap14_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Ao chuồng vườn nuôi nhau")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap14.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
