#!/usr/bin/env python3
"""Tập 18 "Nếp Nhà Xưa": nước mắm ủ chượp (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap18.py          → docs/scenes/tap18/tap18.mp4 (+ tap18.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap18.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap18/voice/T1..T16.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap18")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Bà Hai", "đem cá đi muối,", "ông Tư", "bịt mũi chạy"]),
    ("T2", ["Ghe vô bến,", "cá cơm đầy khoang,", "ăn một bữa", "sao cho hết"]),
    ("T3", ["Để tới chiều", "là ươn,", "mà bỏ đi", "thì tiếc"]),
    ("T4", ["Bà trộn cá", "với muối,", "thường là", "ba phần cá", "một phần muối"]),
    ("T5", ["Cho vô lu,", "gài vỉ tre,", "dằn đá", "lên trên"]),
    ("T6", ["Muối giữ cho cá", "không thúi,", "còn trong ruột cá", "có sẵn chất", "làm thịt rã ra"]),
    ("T7", ["Ngày nắng", "phơi lu,", "tối đậy nắp,", "mưa là phải", "vác lu chạy"]),
    ("T8", ["Qua một tháng,", "ông tò mò", "giở ra xem thử,", "mùi xộc lên", "tận óc"]),
    ("T9", ["Bà biểu", "đậy lại,", "mắm này", "phải đợi", "gần một năm"]),
    ("T10", ["Tới khi", "nước trong,", "màu cánh gián,", "thơm chứ", "hỏng còn tanh nữa"]),
    ("T11", ["Mở lù", "dưới đáy,", "từng giọt", "nước đầu", "chảy ra,", "gọi là", "nước mắm nhĩ"]),
    ("T12", ["Hết nước đầu,", "bà châm thêm", "nước muối,", "rút ra nước hai,", "để kho cá"]),
    ("T13", ["Còn xác mắm,", "bà đem ủ", "cho bớt mặn", "rồi mới", "bón gốc dừa"]),
    ("T14", ["Ông giờ ăn cơm,", "thiếu chén mắm", "là nhìn quanh"]),
    ("T15", ["Cả năm", "chờ đợi,", "được mấy lu,", "biếu xóm giềng", "mỗi nhà", "một chai"]),
    ("T16", ["Rồi tới mùa cá,", "ghe lại vô bến,", "ông Tư", "dẫn bà Hai", "đi chợ mua cá"]),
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
    (0.0, "BÀ HAI ĐEM CÁ ĐI MUỐI", GOLD),
    (ch("ông Tư", -0.05), "ÔNG TƯ BỊT MŨI CHẠY", RED),
    (s("T2", -0.05), "GHE VÔ BẾN", BLUE),
    (ch("ăn một", -0.05), "ĂN SAO CHO HẾT", ORG),
    (s("T3", -0.05), "ĐỂ TỚI CHIỀU LÀ ƯƠN", RED),
    (ch("mà bỏ", -0.05), "BỎ ĐI THÌ TIẾC", ORG),
    (s("T4", -0.05), "TRỘN CÁ VỚI MUỐI", GRN),
    (ch("ba phần", -0.05), "3 PHẦN CÁ, 1 PHẦN MUỐI", GOLD),
    (s("T5", -0.05), "CHO VÔ LU", ORG),
    (ch("gài vỉ", -0.05), "GÀI VỈ TRE, DẰN ĐÁ", BLUE),
    (s("T6", -0.05), "MUỐI GIỮ CÁ KHỎI THÚI", GRN),
    (ch("còn trong", -0.05), "RUỘT CÁ LÀM RÃ THỊT", ORG),
    (s("T7", -0.05), "NẮNG THÌ PHƠI LU", GOLD),
    (ch("tối đậy", -0.05), "TỐI ĐẬY NẮP", BLUE),
    (ch("mưa là", -0.05), "MƯA LÀ VÁC LU CHẠY", RED),
    (s("T8", -0.05), "ÔNG TÒ MÒ GIỞ RA", ORG),
    (ch("mùi xộc", -0.05), "MÙI XỘC TẬN ÓC", RED),
    (s("T9", -0.05), "BÀ BIỂU ĐẬY LẠI", GRN),
    (ch("phải đợi", -0.05), "ĐỢI GẦN MỘT NĂM", GOLD),
    (s("T10", -0.05), "NƯỚC TRONG, MÀU CÁNH GIÁN", ORG),
    (ch("thơm chứ", -0.05), "THƠM, HẾT TANH", GRN),
    (s("T11", -0.05), "MỞ LÙ DƯỚI ĐÁY", BLUE),
    (ch("gọi là", -0.05), "NƯỚC MẮM NHĨ", GOLD),
    (s("T12", -0.05), "CHÂM THÊM NƯỚC MUỐI", BLUE),
    (ch("rút ra", -0.05), "NƯỚC HAI ĐỂ KHO CÁ", ORG),
    (s("T13", -0.05), "XÁC MẮM Ủ CHO BỚT MẶN", GRN),
    (ch("bón gốc", -0.05), "BÓN GỐC DỪA", GRN),
    (s("T14", -0.05), "THIẾU MẮM LÀ NHÌN QUANH", ORG),
    (s("T15", -0.05), "ĐƯỢC MẤY LU", GOLD),
    (ch("biếu xóm", -0.05), "BIẾU MỖI NHÀ MỘT CHAI", ORG),
    (s("T16", -0.05), "GHE LẠI VÔ BẾN", BLUE),
    (ch("dẫn bà", -0.05), "ĐI CHỢ MUA CÁ", GOLD),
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

// ---------- đồ vật làm nước mắm ----------
const AMB="#b8651e";
function fishP(c){return `<g ${ST} stroke-width="3"><path d="M-40 0Q-10 -26 30 -6Q40 0 30 8Q-10 26 -40 0Z" fill="${c||"#c4d8e6"}"/><path d="M-40 0L-62 -18V18Z" fill="${c||"#c4d8e6"}"/><circle cx="20" cy="-3" r="4" fill="#fff"/><circle cx="21" cy="-3" r="2" fill="#3b2a20" stroke="none"/></g>`}
function fishes(p,n,pre){return Array.from({length:n},(_,i)=>`<g id="${p}${pre||"f"}${i}">${fishP(i%2?"#d8e8f0":"#b8ccdc")}</g>`).join("")}
function jarS(c){return `<g ${ST}><path d="M-60 -170Q-104 -90 -84 -20Q-66 20 0 20Q66 20 84 -20Q104 -90 60 -170Z" fill="${c||"#a8683a"}"/><ellipse cy="-170" rx="60" ry="14" fill="#7a4a28"/><path d="M-94 -70Q0 -48 94 -70" fill="none" stroke="#7a4a28" stroke-width="5"/></g>`}
function cutJarS(){return `<g ${ST}><path d="M-190 -380Q-260 -180 -200 -30Q-150 40 0 40Q150 40 200 -30Q260 -180 190 -380Z" fill="#a8683a"/><path d="M-165 -370Q-225 -180 -172 -42Q-130 12 0 12Q130 12 172 -42Q225 -180 165 -370Z" fill="#e8c9a0"/></g>`}
function viS(){return `<g stroke="#8a6a2a" stroke-width="9" stroke-linecap="round">${[-150,-100,-50,0,50,100,150].map(x=>`<path d="M${x} -14L${x} 14"/>`).join("")}<path d="M-165 -8H165M-165 8H165"/></g>`}
function rockS(){return `<path d="M-70 10Q-80 -40 -20 -46Q40 -62 70 -20Q84 16 40 24H-40Z" fill="#9a9aa4" ${ST}/>`}
function saltS(){return `<rect x="-7" y="-7" width="14" height="14" rx="3" fill="#fff" ${ST} stroke-width="2.5"/>`}
function saltD(p,n){return Array.from({length:n},(_,i)=>`<g id="${p}sa${i}">${saltS()}</g>`).join("")}
function basinS(){return `<g ${ST}><path d="M-170 -60Q-150 40 0 44Q150 40 170 -60Z" fill="#a8743a"/><ellipse cy="-60" rx="170" ry="36" fill="#d8b878"/></g>`}
function basketS(){return `<g ${ST}><path d="M-120 -30Q-100 60 0 62Q100 60 120 -30Z" fill="#d6a64a"/><path d="M-100 0H100M-82 30H82" stroke="#a8743a" stroke-width="5" fill="none"/></g>`}
function flyS(){return `<g ${ST} stroke-width="2"><ellipse cx="-7" cy="-7" rx="9" ry="6" fill="#e9fbff"/><ellipse cx="7" cy="-7" rx="9" ry="6" fill="#e9fbff"/><ellipse rx="9" ry="7" fill="#3b2a20"/></g>`}
function boatS(){return `<g ${ST}><path d="M-230 -30Q-190 70 0 74Q190 70 260 -52L150 -30Z" fill="#a8743a"/><path d="M-200 -28H180" stroke="#7a4a28" stroke-width="8" fill="none"/><rect x="-130" y="-120" width="90" height="90" rx="10" fill="#8a9aa8"/><path d="M-150 -118Q-85 -170 -20 -118Z" fill="#d6a64a"/></g>`}
function river(p,kind){return `<rect width="720" height="1280" fill="url(#g_${kind||"day"})"/><g id="${p}sun" transform="translate(620,230)"><g id="${p}rays">${rays(10,62,92,8)}</g><circle r="46" fill="#ffe36b" ${ST}/></g><g id="${p}cl">${cloud(110,320)}${cloud(470,440)}</g><path d="M0 660Q180 620 360 660T720 650V720H0Z" fill="#7cc254" ${ST}/><rect y="710" width="720" height="570" fill="#4aa8d8" ${ST}/><g id="${p}wv">${[0,1,2,3,4].map(i=>`<path d="M${i*180-60} ${760+i*70}q25 -16 50 0t50 0t50 0" stroke="#e9fbff" stroke-width="6" fill="none" stroke-linecap="round"/>`).join("")}</g>`}
function riverA(p,t){TF(p,"wv",`translate(${Math.sin(t*1.3)*22},0)`);sun12(p,0,t)}
function bottleS(){return `<g ${ST}><path d="M-26 0V-90Q-26 -114 -10 -128V-168H10V-128Q26 -114 26 -90V0Z" fill="#e9f7ff"/><path d="M-22 -4V-88Q-22 -104 -8 -118H8Q22 -104 22 -88V-4Z" fill="${AMB}" stroke="none"/><rect x="-12" y="-186" width="24" height="20" rx="4" fill="#a8743a"/></g>`}
function chenS(c){return `<g ${ST}><path d="M-46 -30Q-40 20 0 20Q40 20 46 -30Z" fill="#fff"/><ellipse cy="-30" rx="46" ry="12" fill="${c||AMB}"/></g>`}
function coconutS(){return `<g ${ST}><path d="M-14 0Q-30 -190 30 -340L52 -334Q10 -190 18 0Z" fill="#a8844a"/>`+[-160,-120,-70,-20,20].map(r=>`<path d="M40 -340Q120 -420 220 -360Q130 -380 50 -326Z" fill="#4fb05a" transform="rotate(${r} 40 -340)"/>`).join("")+`<circle cx="24" cy="-322" r="22" fill="#8a6a2a"/><circle cx="62" cy="-316" r="22" fill="#8a6a2a"/></g>`}
function houseS(c){return `<g ${ST}><rect x="-70" y="-90" width="140" height="90" fill="#fff4de"/><polygon points="-90,-86 0,-160 90,-86" fill="${c||"#d96a4a"}"/><rect x="-18" y="-60" width="36" height="60" fill="#8a5a3c"/></g>`}
const flyA=(p,n,t,cx,cy,r)=>{for(let i=0;i<n;i++)TF(p,"fy"+i,`translate(${cx+Math.cos(t*(3+i%3)+i*2)*(r+i*18)},${cy+Math.sin(t*(4+i%2)+i)*r*0.5})`)};
const flys=(p,n)=>Array.from({length:n},(_,i)=>`<g id="${p}fy${i}">${flyS()}</g>`).join("");

// ---------- 32 cảnh ----------
const SCN=[];
// 0 BÀ HAI ĐI MUỐI CÁ
SCN[0]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}jr">${jarS()}</g>`+fishes(p,5)+char(p,"ba")+char(p,"ong")+`<g id="${p}bk">${bucketS("#8a96a0")}</g>`,
 a:(lt,d,t)=>{TF(p,"jr",`translate(360,${GY+40}) scale(1.3)`);BA(p,"dung",190,idle(t));ONG(p,"ngac_nhien",590,idle(t)*1.5);TF(p,"bk",`translate(285,${GY-210}) rotate(${55*ease((lt-0.2)/0.4)}) scale(1.3)`);for(let i=0;i<5;i++){const ph=((t*1.5+i/5)%1);TF(p,"f"+i,`translate(${320+ph*50},${GY-230+ph*140}) rotate(${60+ph*40}) scale(.8)`)}sun12(p,lt,t)}});
// 1 ÔNG TƯ BỊT MŨI CHẠY
SCN[1]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}jr">${jarS()}</g>`+char(p,"ong")+smell(p,4)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"jr",`translate(200,${GY+40}) scale(1.2)`);BA(p,"dung",80,idle(t));const x=380+ease(lt/d)*280;ONG(p,"ngac_nhien",x,-Math.abs(Math.sin(t*10))*14);for(let i=0;i<4;i++){const ph=((t*0.8+i/4)%1);TF(p,"sm"+i,`translate(${260+ph*200},${GY-230-i*40+Math.sin(ph*7)*10})`);OP(p,"sm"+i,Math.sin(ph*Math.PI))}sun12(p,lt,t)}});
// 2 GHE VÔ BẾN, CÁ ĐẦY KHOANG
SCN[2]=p=>({b:()=>river(p)+`<g id="${p}gh">${boatS()}${fishes(p,8)}</g>`,
 a:(lt,d,t)=>{riverA(p,t);const x=lerp(-200,360,ease(lt/(d*0.8)));TF(p,"gh",`translate(${x},${GY+90+Math.sin(t*3)*8})`);for(let i=0;i<8;i++)TF(p,"f"+i,`translate(${-10+(i%4)*55},${-46-Math.floor(i/4)*30-Math.abs(Math.sin(t*7+i))*8}) rotate(${Math.sin(t*9+i)*20}) scale(.8)`)}});
// 3 ĂN SAO CHO HẾT
SCN[3]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}bs">${basketS()}</g>`+fishes(p,14)+char(p,"ong")+txt(p+"q",0,0,110,"#ffe36b","?",10),
 a:(lt,d,t)=>{ONG(p,"suy_nghi",120,idle(t));TF(p,"bs",`translate(460,${GY+30}) scale(1.4)`);for(let i=0;i<14;i++){const r=Math.floor(i/5);TF(p,"f"+i,`translate(${340+(i%5)*62+r*20},${GY-30-r*44}) rotate(${(i*37)%40-20}) scale(${pop(lt,i*0.04,0.25)})`)}TF(p,"q",scl(170,GY-440,pop(lt,0.4,0.3),Math.sin(t*5)*8));sun12(p,lt,t)}});
// 4 ĐỂ TỚI CHIỀU LÀ ƯƠN
SCN[4]=p=>({b:()=>meadow(p,"warm",false)+`<g id="${p}hs"><g id="${p}hr">${rays(14,100,170,14)}</g><circle r="80" fill="#ff9a2e" ${ST}/></g><g id="${p}bs">${basketS()}</g>`+fishes(p,8)+flys(p,5),
 a:(lt,d,t)=>{TF(p,"hs",`translate(360,${380+ease(lt/d)*40})`);TF(p,"hr",`rotate(${t*30})`);TF(p,"bs",`translate(360,${GY+80}) scale(1.6)`);for(let i=0;i<8;i++)TF(p,"f"+i,`translate(${230+(i%4)*85},${GY-20-Math.floor(i/4)*42}) rotate(${(i*53)%60-30}) scale(1.1)`);flyA(p,5,t,360,GY-130,90)}});
// 5 BỎ ĐI THÌ TIẾC
SCN[5]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}bs">${basketS()}</g>`+fishes(p,6)+char(p,"ba")+`<g id="${p}no">${noS}</g>`,
 a:(lt,d,t)=>{BA(p,"suy_nghi",150,idle(t));TF(p,"bs",`translate(470,${GY+60}) scale(1.3)`);for(let i=0;i<6;i++)TF(p,"f"+i,`translate(${380+(i%3)*85},${GY-20-Math.floor(i/3)*38}) rotate(${(i*47)%50-25})`);TF(p,"no",scl(470,GY-270,pop(lt,0.4,0.35)*1.3,Math.sin(t*6)*5));sun12(p,lt,t)}});
// 6 TRỘN CÁ VỚI MUỐI
SCN[6]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}bn">${basinS()}</g>`+fishes(p,9)+saltD(p,12)+char(p,"ba")+`<g id="${p}sp"><rect x="-7" y="-160" width="14" height="170" rx="6" fill="#8a5a3c" ${ST}/><ellipse cy="14" rx="30" ry="16" fill="#8a5a3c" ${ST}/></g>`,
 a:(lt,d,t)=>{BA(p,"dung",110,idle(t));TF(p,"bn",`translate(440,${GY+90}) scale(1.4)`);for(let i=0;i<9;i++)TF(p,"f"+i,`translate(${440+Math.cos(t*3+i*0.7)*(60+i*14)},${GY+6+Math.sin(t*3+i*0.7)*22}) rotate(${Math.sin(t*3+i)*30}) scale(.9)`);for(let i=0;i<12;i++){const ph=((t*1.4+i/12)%1);TF(p,"sa"+i,`translate(${320+(i*53)%240},${GY-300+ph*290}) rotate(${ph*200})`)}TF(p,"sp",`translate(${440+Math.cos(t*5)*70},${GY-10}) rotate(${Math.cos(t*5)*20})`);sun12(p,lt,t)}});
// 7 BA PHẦN CÁ, MỘT PHẦN MUỐI
SCN[7]=p=>({b:()=>plain(p,"cream")+[0,1,2].map(i=>`<g id="${p}b${i}">${basketS()}<g transform="translate(-20,-48)">${fishP()}</g><g transform="translate(26,-70) rotate(15)">${fishP("#d8e8f0")}</g></g>`).join("")+`<g id="${p}m">${basketS()}<path d="M-100 -32Q0 -130 100 -32Z" fill="#fff" ${ST}/></g>`+txt(p+"n3",0,0,100,"#3b2a20","3",0)+txt(p+"n1",0,0,100,"#3b2a20","1",0),
 a:(lt,d,t)=>{[0,1,2].forEach(i=>TF(p,"b"+i,`translate(${130+i*175},${GY-190}) scale(${0.68*pop(lt,i*0.2,0.3)})`));TF(p,"m",`translate(360,${GY+120}) scale(${0.9*pop(lt,0.8,0.35)})`);TF(p,"n3",scl(360,GY-310,pop(lt,0.6,0.3),0));TF(p,"n1",scl(560,GY+130,pop(lt,1.0,0.3),0))}});
// 8 CHO VÔ LU
SCN[8]=p=>({b:()=>plain(p,"warm")+`<g id="${p}cj">${cutJarS()}</g>`+fishes(p,18)+saltD(p,10),
 a:(lt,d,t)=>{TF(p,"cj",`translate(360,${GY+150}) scale(1.25)`);for(let i=0;i<18;i++){const r=Math.floor(i/3),u=ease(clamp((lt-i*0.05)/0.45));TF(p,"f"+i,`translate(${270+(i%3)*90+(r%2)*14},${lerp(GY-520,GY+130-r*56,u)}) rotate(${(i%2?180:0)+(i*29)%16-8}) scale(1)`)}for(let i=0;i<10;i++){const u=clamp((lt-0.3-i*0.08)/0.5);TF(p,"sa"+i,`translate(${240+(i*71)%240},${lerp(GY-500,GY+100-(i%5)*56,u)})`)}}});
// 9 GÀI VỈ TRE, DẰN ĐÁ
SCN[9]=p=>({b:()=>plain(p,"warm")+`<g id="${p}cj">${cutJarS()}</g>`+fishes(p,12)+`<g id="${p}vi">${viS()}</g><g id="${p}rk">${rockS()}</g>`,
 a:(lt,d,t)=>{TF(p,"cj",`translate(360,${GY+150}) scale(1.25)`);for(let i=0;i<12;i++){const r=Math.floor(i/3);TF(p,"f"+i,`translate(${270+(i%3)*90+(r%2)*14},${GY+130-r*56}) rotate(${i%2?180:0})`)}TF(p,"vi",`translate(360,${lerp(GY-480,GY-110,ease(lt/0.6))}) scale(1.2)`);TF(p,"rk",`translate(360,${lerp(GY-620,GY-150,ease((lt-0.6)/0.4))}) scale(1.5)`)}});
// 10 MUỐI GIỮ CÁ KHÔNG THÚI
SCN[10]=p=>({b:()=>plain(p,"cream")+`<g id="${p}fb">${fishP()}</g>`+saltD(p,14)+`<g id="${p}sh">${shieldS(p)}</g>`,
 a:(lt,d,t)=>{TF(p,"fb",`translate(360,${GY-40+Math.sin(t*3)*6}) scale(3.6)`);for(let i=0;i<14;i++){const a=t*1.2+i*Math.PI*2/14;TF(p,"sa"+i,`translate(${360+Math.cos(a)*240},${GY-40+Math.sin(a)*150}) scale(${1.6*pop(lt,i*0.04,0.3)}) rotate(${a*60})`)}TF(p,"sh",`translate(360,${GY-330}) scale(${pop(lt,0.7,0.4)})`)}});
// 11 TRONG RUỘT CÁ CÓ CHẤT LÀM RÃ THỊT
SCN[11]=p=>({b:()=>plain(p,"warm")+`<circle cx="360" cy="${GY-80}" r="270" fill="#fffbe8" ${ST} stroke-width="14"/><path d="M550 ${GY+110}L660 ${GY+240}" stroke="#8a5a3c" stroke-width="46" stroke-linecap="round"/><g id="${p}fb">${fishP()}</g><ellipse id="${p}in" rx="40" ry="24" fill="#ffd84a" ${ST}/>`+Array.from({length:8},(_,i)=>`<circle id="${p}dp${i}" r="12" fill="${AMB}" ${ST} stroke-width="3"/>`).join(""),
 a:(lt,d,t)=>{const u=ease(lt/d);TF(p,"fb",`translate(360,${GY-130}) scale(${4.2-u*0.9},${4.2-u*1.8})`);TF(p,"in",`translate(350,${GY-124}) scale(${pop(lt,0.3,0.4)*(1+0.12*Math.sin(t*7))})`);for(let i=0;i<8;i++){const ph=((t*0.8+i/8)%1);TF(p,"dp"+i,`translate(${260+i*28},${GY-80+ph*140})`);OP(p,"dp"+i,clamp((lt-0.8)/0.4)*(1-ph))}}});
// 12 NGÀY NẮNG PHƠI LU
SCN[12]=p=>({b:()=>meadow(p,"warm",true)+[0,1,2].map(i=>`<g id="${p}j${i}">${jarS()}</g>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{[0,1,2].forEach(i=>TF(p,"j"+i,`translate(${290+i*165},${GY+40}) scale(.85)`));BA(p,"chi_tay",110,idle(t));sun12(p,lt,t)}});
// 13 TỐI ĐẬY NẮP
SCN[13]=p=>({b:()=>meadow(p,"dark",false)+`<circle cx="560" cy="300" r="56" fill="#fff6c8" ${ST}/>`+[0,1,2].map(i=>`<g id="${p}j${i}">${jarS()}</g><g id="${p}l${i}">${lidS()}</g>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{[0,1,2].forEach(i=>{TF(p,"j"+i,`translate(${290+i*165},${GY+40}) scale(.85)`);TF(p,"l"+i,`translate(${290+i*165},${lerp(GY-360,GY-110,ease((lt-i*0.15)/0.4))}) scale(.85)`)});BA(p,"dung",110,idle(t))}});
// 14 MƯA LÀ VÁC LU CHẠY
SCN[14]=p=>({b:()=>meadow(p,"rain",false)+`<g id="${p}st">${stormS()}</g>`+rainS(p,26)+char(p,"ong")+`<g id="${p}j">${jarS()}</g>`,
 a:(lt,d,t)=>{TF(p,"st",`translate(${360+Math.sin(t)*14},300) scale(1.8)`);rainA(p,26,t);const x=600-ease(lt/d)*420,bb=-Math.abs(Math.sin(t*11))*16;ONG(p,"ngac_nhien",x,bb,-1);TF(p,"j",`translate(${x-85},${GY-15+bb}) rotate(${Math.sin(t*11)*7}) scale(.7)`)}});
// 15 QUA MỘT THÁNG, ÔNG GIỞ RA
SCN[15]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}j">${jarS()}</g><g id="${p}l">${lidS()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{TF(p,"j",`translate(460,${GY+40}) scale(1.4)`);const u=ease((lt-0.6)/0.7);ONG(p,"chi_tay",lerp(100,240,ease(lt/0.8)),idle(t));TF(p,"l",`translate(${460+u*90},${GY-200-u*110}) rotate(${u*35}) scale(1.4)`);sun12(p,lt,t)}});
// 16 MÙI XỘC LÊN TẬN ÓC
SCN[16]=p=>({b:()=>meadow(p,"warm",false)+`<g id="${p}j">${jarS()}</g>`+smell(p,6)+char(p,"ong")+flys(p,4)+txt(p+"ex",0,0,110,"#ff4a3a","!!",10),
 a:(lt,d,t)=>{TF(p,"j",`translate(480,${GY+40}) scale(1.4)`);for(let i=0;i<6;i++){const ph=((t*0.9+i/6)%1);TF(p,"sm"+i,`translate(${500-ph*280+Math.sin(ph*9+i)*20},${GY-230-ph*230}) scale(${1+ph})`);OP(p,"sm"+i,(1-ph*0.6))}ONG(p,"ngac_nhien",170,idle(t)*2,1);flyA(p,4,t,480,GY-310,60);TF(p,"ex",scl(170,GY-460,pop(lt,0.2,0.3),Math.sin(t*12)*7))}});
// 17 BÀ BIỂU ĐẬY LẠI
SCN[17]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}j">${jarS()}</g><g id="${p}l">${lidS()}</g>`+char(p,"ba")+char(p,"ong"),
 a:(lt,d,t)=>{TF(p,"j",`translate(360,${GY+40}) scale(1.3)`);TF(p,"l",`translate(360,${lerp(GY-420,GY-182,ease(lt/0.5))}) scale(1.3)`);BA(p,"chi_tay",120,idle(t));ONG(p,"ngu_gat",610,idle(t));sun12(p,lt,t)}});
// 18 PHẢI ĐỢI GẦN MỘT NĂM
SCN[18]=p=>({b:()=>plain(p,"cream")+`<g id="${p}cl"><rect x="-130" y="-150" width="260" height="300" rx="18" fill="#fff" ${ST}/><rect x="-130" y="-150" width="260" height="60" rx="18" fill="#e84a3a" ${ST}/>${txt(p+"n",0,60,130,"#3b2a20","1",0)}${txt(p+"u",0,118,38,"#3b2a20","THÁNG",0)}</g>`+sparks(p,5),
 a:(lt,d,t)=>{TF(p,"cl",`translate(360,${GY-100}) scale(${1.5*pop(lt,0,0.35)}) rotate(${Math.sin(t*14)*2})`);$(p+"n").textContent=String(Math.min(12,1+Math.floor(clamp(lt/(d*0.8))*11)));sparkA(p,5,lt,t,0.3,sparkPts)}});
// 19 NƯỚC TRONG, MÀU CÁNH GIÁN
SCN[19]=p=>({b:()=>plain(p,"cream")+`<g id="${p}bt">${bottleS()}</g>`+sparks(p,5),
 a:(lt,d,t)=>{TF(p,"bt",`translate(360,${GY+120}) rotate(${Math.sin(t*2)*4}) scale(${3.4*pop(lt,0,0.45)})`);sparkA(p,5,lt,t,0.3,sparkPts)}});
// 20 THƠM, HẾT TANH
SCN[20]=p=>({b:()=>meadow(p,"warm",true)+`<g id="${p}ch">${chenS()}</g>`+Array.from({length:4},(_,i)=>`<path id="${p}sw${i}" d="M0 0q-24 14 -48 0q-24 -14 -48 0" stroke="#ffcf6a" stroke-width="10" fill="none" stroke-linecap="round"/>`).join("")+char(p,"ong")+sparks(p,5),
 a:(lt,d,t)=>{TF(p,"ch",`translate(500,${GY-20}) scale(2.2)`);for(let i=0;i<4;i++){const ph=((t*0.6+i/4)%1);TF(p,"sw"+i,`translate(${480-ph*240},${GY-130-ph*150+Math.sin(ph*8)*14}) scale(-1,1)`);OP(p,"sw"+i,Math.sin(ph*Math.PI))}ONG(p,"chi_tay",170,idle(t));sparkA(p,5,lt,t,0.4,sparkPts);sun12(p,lt,t)}});
// 21 MỞ LÙ DƯỚI ĐÁY
SCN[21]=p=>({b:()=>meadow(p,"day",true)+`<rect x="180" y="${GY-90}" width="240" height="30" rx="8" fill="#a8743a" ${ST}/><rect x="200" y="${GY-64}" width="24" height="110" fill="#a8743a" ${ST}/><rect x="376" y="${GY-64}" width="24" height="110" fill="#a8743a" ${ST}/><g id="${p}j">${jarS()}</g><path d="M372 ${GY-140}H470V${GY-116}" stroke="#c9b45a" stroke-width="24" fill="none" stroke-linejoin="round"/><g id="${p}ch">${chenS()}</g>`+dropS(p,3),
 a:(lt,d,t)=>{TF(p,"j",`translate(300,${GY-110}) scale(1.6)`);TF(p,"ch",`translate(470,${GY+30}) scale(1.4)`);for(let i=0;i<3;i++){const ph=((t*1.2+i/3)%1);TF(p,"dp"+i,`translate(470,${GY-104+ph*92}) scale(1.6)`);$(p+"dp"+i).setAttribute("fill",AMB);OP(p,"dp"+i,lt>0.4?1:0)}sun12(p,lt,t)}});
// 22 NƯỚC MẮM NHĨ
SCN[22]=p=>({b:()=>plain(p,"cream")+[0,1,2].map(i=>`<g id="${p}bt${i}">${bottleS()}</g>`).join("")+sparks(p,5),
 a:(lt,d,t)=>{[0,1,2].forEach(i=>TF(p,"bt"+i,`translate(${190+i*170},${GY+60}) scale(${2.0*pop(lt,i*0.15,0.35)})`));sparkA(p,5,lt,t,0.4,sparkPts)}});
// 23 CHÂM THÊM NƯỚC MUỐI
SCN[23]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}j">${jarS()}</g>`+char(p,"ba")+`<g id="${p}bk">${bucketS("#bfeaff")}</g><path id="${p}ps" d="M0 0V0" stroke="#bfeaff" stroke-width="16" stroke-linecap="round" fill="none"/>`+saltD(p,8),
 a:(lt,d,t)=>{TF(p,"j",`translate(470,${GY+40}) scale(1.4)`);BA(p,"dung",170,idle(t));const pour=ease((lt-0.2)/0.4);TF(p,"bk",`translate(330,${GY-270}) rotate(${60*pour}) scale(1.4)`);const el=$(p+"ps");el.setAttribute("d",`M375 ${GY-260}Q450 ${GY-290} 460 ${GY-200}`);el.setAttribute("opacity",pour>0.5?1:0);for(let i=0;i<8;i++){const ph=((t*1.3+i/8)%1);TF(p,"sa"+i,`translate(${400+(i*37)%120},${GY-330+ph*120}) scale(${pour>0.5?0.8:0.001})`)}sun12(p,lt,t)}});
// 24 NƯỚC HAI ĐỂ KHO CÁ
SCN[24]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(360,${GY+30})"><g transform="scale(1.9)">${stoveS(p)}</g></g>`+puffs(p,5)+fishes(p,3)+`<g id="${p}bt">${bottleS()}</g>`,
 a:(lt,d,t)=>{flameA(p,t,1.2);puffA(p,5,t,360,GY-380,280,1);for(let i=0;i<3;i++)TF(p,"f"+i,`translate(${300+i*60},${GY-425+Math.sin(t*9+i)*5}) rotate(${i*14-14}) scale(.8)`);TF(p,"bt",`translate(590,${GY+40}) scale(${1.4*pop(lt,0.3,0.35)})`);sun12(p,lt,t)}});
// 25 XÁC MẮM Ủ CHO BỚT MẶN
SCN[25]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hp"><path d="M-150 0Q-130 -130 0 -140Q130 -130 150 0Z" fill="#8a5a3a" ${ST}/><path d="M-80 -50h20M10 -90h24M50 -40h20M-30 -20h26" stroke="#c8a07a" stroke-width="7" stroke-linecap="round"/></g>`+char(p,"ba")+`<g id="${p}sv">${shovelS()}</g>`+dropS(p,5),
 a:(lt,d,t)=>{TF(p,"hp",`translate(470,${GY+40}) scale(1.3)`);BA(p,"dung",130,idle(t));TF(p,"sv",`translate(280,${GY-60+Math.sin(t*5)*10}) rotate(${-30+Math.sin(t*5)*18}) scale(1.6)`);for(let i=0;i<5;i++){const ph=((t*1.2+i/5)%1);TF(p,"dp"+i,`translate(${380+i*45},${GY-330+ph*220}) scale(1.3)`)}sun12(p,lt,t)}});
// 26 BÓN GỐC DỪA
SCN[26]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}cc">${coconutS()}</g>`+Array.from({length:7},(_,i)=>`<ellipse id="${p}dg${i}" rx="24" ry="12" fill="#8a5a3a" ${ST} stroke-width="3"/>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"cc",`translate(440,${GY+30}) scale(1.25) rotate(${Math.sin(t*1.4)*1})`);BA(p,"chi_tay",150,idle(t));for(let i=0;i<7;i++){const u=clamp((lt-i*0.12)/0.5);TF(p,"dg"+i,`translate(${lerp(230,360+i*28,u)},${lerp(GY-140,GY+30+(i%2)*14,u)-Math.sin(u*Math.PI)*90}) scale(${u>0?1:0.001})`)}sun12(p,lt,t)}});
// 27 THIẾU CHÉN MẮM LÀ NHÌN QUANH
SCN[27]=p=>({b:()=>meadow(p,"day",true)+char(p,"ong")+char(p,"ba")+`<g><rect x="180" y="${GY-80}" width="360" height="34" rx="10" fill="#a8743a" ${ST}/><rect x="210" y="${GY-50}" width="24" height="90" fill="#8a5a3c" ${ST}/><rect x="486" y="${GY-50}" width="24" height="90" fill="#8a5a3c" ${ST}/></g><g transform="translate(270,${GY-100})">${chenS("#fffbe8")}</g><g id="${p}ch">${chenS()}</g>`+txt(p+"q",0,0,100,"#ffe36b","?",10),
 a:(lt,d,t)=>{ONG(p,"suy_nghi",130,idle(t),lt<1.0&&Math.sin(t*9)<0?-1:1);BA(p,"chi_tay",600,idle(t),-1);const u=ease((lt-1.0)/0.5);TF(p,"ch",`translate(${lerp(500,360,u)},${GY-100})`);TF(p,"q",scl(150,GY-460,pop(lt,0.2,0.3)*(lt<1.2?1:0.001),Math.sin(t*6)*8));sun12(p,lt,t)}});
// 28 CẢ NĂM ĐỢI, ĐƯỢC MẤY LU
SCN[28]=p=>({b:()=>meadow(p,"warm",true)+[0,1,2,3].map(i=>`<g id="${p}j${i}">${jarS()}</g>`).join("")+sparks(p,5),
 a:(lt,d,t)=>{[0,1,2,3].forEach(i=>TF(p,"j"+i,`translate(${105+i*170},${GY+40+(i%2)*26}) scale(${0.8*pop(lt,i*0.2,0.35)})`));sparkA(p,5,lt,t,0.5,sparkPts);sun12(p,lt,t)}});
// 29 BIẾU MỖI NHÀ MỘT CHAI
SCN[29]=p=>({b:()=>meadow(p,"day",true)+["#d96a4a","#5a8ac8","#6aa84a"].map((c,i)=>`<g id="${p}h${i}">${houseS(c)}</g>`).join("")+[0,1,2].map(i=>`<g id="${p}bt${i}">${bottleS()}</g>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{[0,1,2].forEach(i=>{const x=230+i*200;TF(p,"h"+i,`translate(${x},${GY-30}) scale(1.05)`);const u=ease(clamp((lt-0.2-i*0.3)/0.5));TF(p,"bt"+i,`translate(${lerp(120,x,u)},${lerp(GY-100,GY+100,u)-Math.sin(u*Math.PI)*190}) scale(${u>0?0.8:0.001}) rotate(${(1-u)*200})`)});BA(p,"chi_tay",80,idle(t));sun12(p,lt,t)}});
// 30 MÙA CÁ, GHE LẠI VÔ BẾN
SCN[30]=p=>({b:()=>river(p,"warm")+[0,1].map(i=>`<g id="${p}gh${i}">${boatS()}</g>`).join("")+fishes(p,6),
 a:(lt,d,t)=>{riverA(p,t);const u=ease(lt/(d*0.9));TF(p,"gh0",`translate(${lerp(-280,300,u)},${GY+180+Math.sin(t*3)*8})`);TF(p,"gh1",`translate(${lerp(980,540,u)},${GY-30+Math.sin(t*3+1)*6}) scale(-.6,.6)`);for(let i=0;i<6;i++){const ph=((t*0.7+i/6)%1);TF(p,"f"+i,`translate(${100+i*110},${GY+350-Math.sin(ph*Math.PI)*90}) rotate(${-50+ph*100}) scale(${ph<0.95?1:0.001})`)}}});
// 31 ÔNG TƯ DẪN BÀ HAI ĐI CHỢ MUA CÁ
SCN[31]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}st"><rect x="-150" y="-60" width="300" height="50" rx="8" fill="#a8743a" ${ST}/><rect x="-140" y="-10" width="20" height="60" fill="#8a5a3c" ${ST}/><rect x="120" y="-10" width="20" height="60" fill="#8a5a3c" ${ST}/><rect x="-150" y="-300" width="12" height="250" fill="#8a5a3c" ${ST}/><rect x="138" y="-300" width="12" height="250" fill="#8a5a3c" ${ST}/><polygon points="-180,-290 0,-370 180,-290" fill="#d96a4a" ${ST}/></g>`+fishes(p,6)+char(p,"ong")+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"st",`translate(530,${GY+10})`);for(let i=0;i<6;i++)TF(p,"f"+i,`translate(${440+(i%3)*85},${GY-64-Math.floor(i/3)*30}) scale(.9)`);const u=ease(lt/(d*0.8)),x=lerp(20,200,u),bb=u<1?-Math.abs(Math.sin(t*9))*8:idle(t);BA(p,"dung",x,bb);ONG(p,"chi_tay",x+150,bb);sun12(p,lt,t)}});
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
    html_path = os.path.abspath(os.path.join(OUT, "tap18.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap18_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261220 - Nước mắm ủ chượp")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap18.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
