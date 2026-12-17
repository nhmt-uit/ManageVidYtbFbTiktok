#!/usr/bin/env python3
"""Tập 10 "Nếp Nhà Xưa": hũ gạo bỏ tép tỏi, trái ớt khô (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap10.py          → docs/scenes/tap10/tap10.mp4 (+ tap10.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap10.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap10/voice/T1..T13.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap10")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, nhiều nhà", "cất gạo trong", "hũ sành,", "rồi bỏ vào đó", "cả tép tỏi,", "trái ớt khô"]),
    ("T2", ["Tí thắc mắc:", "Bà ơi, sao bà", "bỏ tỏi với ớt", "vào hũ gạo,", "nấu cơm có", "bị hăng không?"]),
    ("T3", ["Bà cười:", "Đó là mẹo", "ông bà mình", "truyền lại,", "để gạo", "lâu bị mọt"]),
    ("T4", ["Mọt thích gạo ẩm,", "hay rủ nhau", "đục khoét", "hạt gạo"]),
    ("T5", ["Nghe nói", "mùi tỏi, mùi ớt", "hăng cay,", "nên mọt thấy", "là ngại ghé"]),
    ("T6", ["Có nhà còn rải", "thêm lá xoan khô,", "hoặc lá sả,", "mỗi nhà", "một kiểu"]),
    ("T7", ["Nhưng bà dặn,", "mẹo hay mấy", "cũng cần hũ", "phải thật khô"]),
    ("T8", ["Hũ rửa sạch,", "phơi nắng cho ráo,", "rồi mới", "đổ gạo vào"]),
    ("T9", ["Đổ xong", "thì đậy nắp kín,", "để chỗ", "thoáng mát"]),
    ("T10", ["Gạo cũ ăn trước,", "gạo mới đổ sau,", "không để", "dưới đáy mãi"]),
    ("T11", ["Tí gật gù:", "Thì ra giữ gạo", "là giữ cho khô,", "tỏi ớt chỉ là phụ"]),
    ("T12", ["Ở chỗ bạn ở,", "nhà bạn có mẹo", "gì để giữ gạo?"]),
    ("T13", ["Nhớ ngày..."]),
]
GAPS = {"T2": 0.45, "T13": 0.2}  # khoảng nghỉ trước câu (mặc định 0.55)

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
    (0.0, "TỎI, ỚT TRONG HŨ", GOLD),
    (ch("rồi bỏ", -0.05), "TỎI + ỚT KHÔ", ORG),
    (s("T2", -0.05), "SAO BỎ TỎI, ỚT?", RED),
    (ch("nấu cơm", -0.05), "CƠM CÓ HĂNG?", RED),
    (s("T3", -0.05), "MẸO ÔNG BÀ", GRN),
    (ch("để gạo", -0.05), "GIỮ GẠO LÂU", BLUE),
    (s("T4", -0.05), "MỌT ĐẾN!", ORG),
    (ch("đục khoét", -0.05), "ĐỤC KHOÉT", RED),
    (s("T5", -0.05), "MÙI HĂNG, MỌT NGẠI", BLUE),
    (s("T6", -0.05), "MỖI NHÀ MỘT KIỂU", GOLD),
    (s("T7", -0.05), "BÀ DẶN", ORG),
    (ch("phải thật", -0.05), "HŨ PHẢI THẬT KHÔ", BLUE),
    (s("T8", -0.05), "PHƠI HŨ CHO RÁO", GOLD),
    (ch("rồi mới", -0.05), "ĐỔ GẠO VÀO", GRN),
    (s("T9", -0.05), "ĐẬY NẮP KÍN", BLUE),
    (s("T10", -0.05), "GẠO CŨ ĂN TRƯỚC", ORG),
    (ch("không để", -0.05), "ĐỪNG ĐỂ DƯỚI ĐÁY", RED),
    (s("T11", -0.05), "KHÔ RÁO LÀ CHÍNH", GRN),
    (ch("tỏi ớt chỉ", -0.05), "TỎI ỚT CHỈ LÀ PHỤ", GOLD),
    (s("T12", -0.05), "NHÀ BẠN CÓ MẸO GÌ?", GOLD),
]


def poses_markup():
    parts = []
    for key, draw in (("ba", dc.ba_hai), ("ti", dc.be_ti)):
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

// ---------- 20 cảnh ----------
const SCN=[];
// 0 TỎI, ỚT TRONG HŨ
SCN[0]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}</g><g id="${p}gl">${garlicS()}</g><g id="${p}ch">${chiliS()}</g>`+sparkles(p,3)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"jar",`translate(500,${GY+70}) scale(${1.2*pop(lt,0,0.5)})`);TF(p,"gl",`translate(462,478) scale(${1.4*pop(lt,0.6,0.4)})`);TF(p,"ch",`translate(548,484) rotate(18) scale(${1.3*pop(lt,0.9,0.4)})`);
  spark(p,3,lt,t,1.3,[[400,420],[610,430],[500,370]]);setCh(p,"ba","ba",lt<1.0?"chi_tay":"dung",130,1,idle(t))}});
// 1 TỎI + ỚT (zoom)
SCN[1]=p=>({b:()=>plain(p,"cream")+`<g id="${p}gl">${garlicS()}</g><g id="${p}ch">${chiliS()}</g>`+Array.from({length:12},(_,i)=>`<g id="${p}gr${i}">${grainS()}</g>`).join("")+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"gl",`translate(230,${700+Math.sin(t*3)*6}) scale(${6*pop(lt,0.1,0.45)})`);TF(p,"ch",`translate(490,${780+Math.sin(t*3+1)*6}) rotate(-10) scale(${5*pop(lt,0.5,0.4)})`);
  for(let i=0;i<12;i++)TF(p,"gr"+i,`translate(${60+(i*57)%600},${980+(i%3)*45}) rotate(${i*40}) scale(${2.2*pop(lt,0.7+i*0.05,0.3)})`);
  spark(p,3,lt,t,1.0,[[110,500],[610,520],[360,480]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 2 TÍ HỎI
SCN[2]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}</g><g id="${p}gl">${garlicS()}</g><g id="${p}ch">${chiliS()}</g>`+char(p,"ti")+txt(p+"q1",150,430,110,"#ffcf40","?",12)+txt(p+"q2",270,380,86,"#ff9a55","?",10),
 a:(lt,d,t)=>{TF(p,"jar",`translate(540,${GY+70}) scale(1)`);TF(p,"gl",`translate(330,${600+Math.sin(t*3)*6}) scale(1.7)`);TF(p,"ch",`translate(300,${700+Math.sin(t*3+1)*6}) rotate(-20) scale(1.6)`);
  setCh(p,"ti","ti",lt<1.6?"ngac_nhien":"suy_nghi",130,1,idle(t));
  [1,2].forEach(i=>{const o=clamp((lt-(i==1?0.5:1.0))/0.2);OP(p,"q"+i,o);TF(p,"q"+i,`translate(0,${(1-o)*20+Math.sin(t*5+i)*5})`)})}});
// 3 CƠM CÓ HĂNG?
SCN[3]=p=>({b:()=>kitchen(p)+`<g id="${p}pot" transform="translate(520,${GY+40}) scale(1.4)">${potS()}</g>`+smell(p,3)+char(p,"ti")+txt(p+"q1",150,430,120,"#ff6a55","?",12),
 a:(lt,d,t)=>{TF(p,"pot",`translate(520,${GY+40}) scale(1.4)`);for(let i=0;i<3;i++){const ph=((t*0.7+i/3)%1);TF(p,"sm"+i,`translate(${560-i*50-ph*30},${700-ph*110}) rotate(90)`);OP(p,"sm"+i,lt>0.4?(1-ph)*0.9:0)}
  setCh(p,"ti","ti",lt<1.2?"ngac_nhien":"suy_nghi",150,1,idle(t));const o=clamp((lt-0.3)/0.2);OP(p,"q1",o);TF(p,"q1",`translate(${Math.sin(t*14)*3},${(1-o)*20})`)}});
// 4 MẸO ÔNG BÀ
SCN[4]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}</g><g transform="translate(${JX-92},${GY-62}) scale(1.4)">${garlicS()}</g><g transform="translate(${JX-8},${GY-58}) rotate(18) scale(1.3)">${chiliS()}</g>`+sparkles(p,5)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"jar",`translate(500,${GY+70}) scale(1.2)`);setCh(p,"ba","ba",lt<1.2?"chi_tay":"dung",150,1,idle(t)-Math.abs(Math.sin(t*5))*4);
  spark(p,5,lt,t,0.5,[[330,560],[400,470],[250,480],[620,380],[680,640]])}});
// 5 GIỮ GẠO LÂU
SCN[5]=p=>({b:()=>plain(p,"cream")+`<g id="${p}jar" transform="translate(360,1150) scale(1.5)">${jarS("lid")}</g><g id="${p}bd"><rect x="-170" y="-50" width="340" height="100" rx="50" fill="#ff8a65" ${ST}/>${txt(p+"bt",0,16,48,"#fff","NHIỀU THÁNG",8)}</g>`+sparkles(p,4),
 a:(lt,d,t)=>{TF(p,"jar",`translate(360,${1150+Math.sin(t*2)*3}) scale(${1.5*pop(lt,0,0.5)})`);TF(p,"bd",scl(360,440,pop(lt,0.7,0.4),-4));spark(p,4,lt,t,1.0,[[130,520],[600,500],[110,880],[620,860]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 6 MỌT ĐẾN
SCN[6]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("lid")}</g>`+[0,1,2].map(i=>`<g id="${p}bt${i}">${beetle(true)}</g>`).join("")+txt(p+"q",200,560,110,"#ff6a55","!",12),
 a:(lt,d,t)=>{TF(p,"jar",`translate(520,${GY+70}) scale(1.2)`);for(let i=0;i<3;i++){const run=-80+lt*150-i*120,stop=270-i*110,x=Math.min(run,stop),mv=run<stop;TF(p,"bt"+i,`translate(${x},${GY+98+(mv?Math.sin(t*14+i)*3:-Math.abs(Math.sin(t*7+i))*8)}) scale(0.75)`)}
  const o=clamp((lt-0.9)/0.2);OP(p,"q",o);TF(p,"q",`translate(${Math.sin(t*20)*4},${(1-o)*20})`)}});
// 7 ĐỤC KHOÉT
SCN[7]=p=>({b:()=>plain(p,"cream")+`<g transform="translate(410,760)"><ellipse rx="190" ry="100" fill="#fffbe8" ${ST} stroke-width="6"/><path d="M-120 -30Q0 -70 120 -30" fill="none" stroke="#e8dcb0" stroke-width="8" stroke-linecap="round"/></g>`
  +[[340,730,16],[430,790,20],[480,720,14],[390,830,12]].map(([x,y,r],i)=>`<circle id="${p}hl${i}" cx="${x}" cy="${y}" r="${r}" fill="#3b2a20" opacity="0"/>`).join("")
  +`<g id="${p}bt">${beetle(false)}</g>`+Array.from({length:5},(_,i)=>`<circle id="${p}cp${i}" r="6" fill="#fffbe8" ${ST} stroke-width="2.5" opacity="0"/>`).join(""),
 a:(lt,d,t)=>{TF(p,"bt",`translate(170,${770+Math.sin(t*12)*3}) rotate(${Math.sin(t*14)*5}) scale(1.7)`);[0,1,2,3].forEach(i=>OP(p,"hl"+i,lt>0.5+i*0.4?1:0));
  for(let i=0;i<5;i++){const u=((t*1.2+i/5)%1);const el=$(p+"cp"+i);el.setAttribute("opacity",lt>0.4?(1-u):0);el.setAttribute("transform",`translate(${300+u*60+i*10},${760-u*70+u*u*150})`)}
  TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 8 MÙI HĂNG, MỌT NGẠI
SCN[8]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}</g><g transform="translate(${JX-72},${GY-62}) scale(1.3)">${garlicS()}</g><g transform="translate(${JX+12},${GY-58}) rotate(18) scale(1.2)">${chiliS()}</g>`+smell(p,3)
  +[0,1].map(i=>`<g id="${p}bt${i}">${beetle(false)}</g>`).join("")+txt(p+"q",220,600,110,"#ff6a55","!",12),
 a:(lt,d,t)=>{TF(p,"jar",`translate(${JX+20},${GY+70}) scale(1.15)`);
  for(let i=0;i<3;i++){const ph=((t*0.8+i/3)%1);TF(p,"sm"+i,`translate(${440-ph*160},${600+i*26-ph*20})`);OP(p,"sm"+i,(1-ph)*0.9*clamp(lt/0.3))}
  for(let i=0;i<2;i++){const base=140-i*40;const x=lt<0.5?base+lt/0.5*110:(lt<0.7?base+110:base+110-ease((lt-0.7)/1.0)*460);const fl=lt>=0.6?-1:1;
   TF(p,"bt"+i,`translate(${x},${GY+98+Math.sin(t*14+i)*3}) scale(${0.75*fl},0.75)`)}
  const o=clamp((lt-0.5)/0.2)*(lt<1.5?1:0);OP(p,"q",o);TF(p,"q",`translate(${Math.sin(t*20)*4},${(1-clamp((lt-0.5)/0.2))*20})`)}});
// 9 MỖI NHÀ MỘT KIỂU
SCN[9]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}</g><g transform="translate(660,${GY+70}) rotate(14)"><path d="M0 0Q30 -100 6 -230Q-26 -110 0 0Z" fill="#7cc254" ${ST}/></g><g transform="translate(690,${GY+70}) rotate(30)"><path d="M0 0Q30 -90 6 -200Q-26 -100 0 0Z" fill="#8bd06a" ${ST}/></g>`
  +Array.from({length:8},(_,i)=>`<g id="${p}lf${i}">${leafS(i%2?"#7cc254":"#8bd06a")}</g>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"jar",`translate(540,${GY+70}) scale(1.1)`);
  for(let i=0;i<8;i++){const u=((lt*0.7+i/8)%1);TF(p,"lf"+i,`translate(${470+(i%4)*40+Math.sin(u*6+i)*14},${230+u*250}) rotate(${t*140+i*45}) scale(1.1)`);OP(p,"lf"+i,u>0.9?(1-u)*10:1)}
  setCh(p,"ba","ba","chi_tay",150,1,idle(t)-Math.abs(Math.sin(t*5))*3)}});
// 10 BÀ DẶN
SCN[10]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("lid")}</g>`+sparkles(p,3)+char(p,"ba")+txt(p+"q",330,520,130,"#ff9a55","!",12),
 a:(lt,d,t)=>{TF(p,"jar",`translate(540,${GY+70}) scale(1.1)`);setCh(p,"ba","ba","chi_tay",210,1,idle(t)-Math.abs(Math.sin(t*5))*5);
  const o=clamp((lt-0.5)/0.2);OP(p,"q",o);TF(p,"q",`translate(${Math.sin(t*9)*4},${(1-o)*20})`);spark(p,3,lt,t,0.9,[[400,420],[680,420],[330,640]])}});
// 11 HŨ PHẢI THẬT KHÔ
SCN[11]=p=>({b:()=>meadow(p,"warm",true)+`<g id="${p}jar">${jarS("empty")}</g>`+Array.from({length:8},(_,i)=>`<circle id="${p}dp${i}" r="9" fill="#bfeaff" ${ST} stroke-width="3" opacity="0"/>`).join("")
  +`<g id="${p}sh"><path d="M0 -70Q60 -60 60 0Q60 70 0 100Q-60 70 -60 0Q-60 -60 0 -70Z" fill="#8be07a" ${ST}/>${txt(p+"ck",0,22,66,"#fff","✓",8)}</g>`,
 a:(lt,d,t)=>{TF(p,"jar",`translate(360,${GY+50}) scale(${1.3*pop(lt,0,0.5)})`);
  for(let i=0;i<8;i++){const u=((t*0.5+i/8)%1);const el=$(p+"dp"+i);el.setAttribute("cx",330+(i%4)*24+Math.sin(u*6+i)*10);el.setAttribute("cy",560-u*240);el.setAttribute("opacity",lt>0.3?(1-u)*0.9:0)}
  TF(p,"sh",`translate(130,400) scale(${pop(lt,1.0,0.4)})`);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 12 PHƠI HŨ CHO RÁO
SCN[12]=p=>({b:()=>meadow(p,"warm",true)+`<g stroke="#b8844a" stroke-width="16" stroke-linecap="round"><path d="M250 ${GY}V770"/><path d="M470 ${GY}V770"/><path d="M230 770H490"/></g>`
  +`<g id="${p}jar">${jarS("empty")}</g>`+Array.from({length:6},(_,i)=>`<circle id="${p}dp${i}" r="8" fill="#bfeaff" ${ST} stroke-width="3" opacity="0"/>`).join("")+Array.from({length:4},(_,i)=>`<path id="${p}hz${i}" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".6"/>`).join(""),
 a:(lt,d,t)=>{TF(p,"jar",`translate(360,600) rotate(180) translate(0,159) scale(1)`);
  for(let i=0;i<6;i++){const u=((t*0.9+i/6)%1);const el=$(p+"dp"+i);el.setAttribute("cx",325+(i%3)*30);el.setAttribute("cy",770+u*u*(GY-770));el.setAttribute("opacity",lt>0.2?(1-u*0.5):0)}
  for(let i=0;i<4;i++){const x=560+i*34,ph=t*3+i;$(p+"hz"+i).setAttribute("d",`M${x} ${GY-30}q8 -30 0 -60q-8 -30 0 -60q8 -26 0 -50`);$(p+"hz"+i).setAttribute("transform",`translate(${Math.sin(ph)*6},0)`)}
  TF(p,"rays",`rotate(${t*30})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 13 ĐỔ GẠO VÀO
SCN[13]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}</g><g id="${p}sk"><path d="M-50 -60Q-60 20 -40 50H40Q60 20 50 -60Z" fill="#d8b878" ${ST}/><path d="M-50 -60Q0 -42 50 -60" fill="none" stroke="#3b2a20" stroke-width="4"/></g>`
  +Array.from({length:10},(_,i)=>`<g id="${p}gr${i}">${grainS()}</g>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"jar",`translate(570,${GY+70}) scale(1.2)`);TF(p,"sk",`translate(400,330) rotate(${110-Math.sin(t*3)*4}) scale(1.4)`);
  for(let i=0;i<10;i++){const u=((lt*1.3+i/10)%1);TF(p,"gr"+i,`translate(${462+u*70+Math.sin(i*3)*8},${352+u*u*130}) rotate(${u*300})`);OP(p,"gr"+i,lt>0.3?1:0)}
  setCh(p,"ba","ba","chi_tay",150,1,idle(t))}});
// 14 ĐẬY NẮP KÍN
SCN[14]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("rice")}<g id="${p}lid">${lidS()}</g></g>`+windL(p,[470,540,610])+sparkles(p,3)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"jar",`translate(520,${GY+70}) scale(1.2)`);const u=clamp((lt-0.2)/0.6),drop=(1-ease(u))*300+Math.exp(-(lt-0.8)*9)*Math.sin((lt-0.8)*30)*14*(lt>0.8?1:0);
  TF(p,"lid",`translate(0,${-318-drop})`);[0,1,2].forEach(i=>{const w=$(p+"wd"+i);w.setAttribute("stroke-dashoffset",-(t*320+i*50));w.setAttribute("opacity",clamp((lt-1.0-i*0.1)/0.2)*0.8)});
  setCh(p,"ba","ba",lt<1.0?"chi_tay":"dung",130,1,idle(t));spark(p,3,lt,t,1.0,[[400,380],[640,400],[520,330]])}});
// 15 GẠO CŨ ĂN TRƯỚC
SCN[15]=p=>({b:()=>plain(p,"cream")+`<g id="${p}h1">${heapS("#f0d9a0")}</g><g id="${p}h2">${heapS("#fffbe8")}</g>`
  +`<g id="${p}b1"><circle r="46" fill="#ffb86b" ${ST}/>${txt(p+"n1",0,18,56,"#fff","1",0)}</g><g id="${p}b2"><circle r="46" fill="#7cc7ee" ${ST}/>${txt(p+"n2",0,18,56,"#fff","2",0)}</g>`
  +txt(p+"l1",190,1030,68,"#ffcf40","CŨ",10)+txt(p+"l2",530,1030,68,"#fff","MỚI",10),
 a:(lt,d,t)=>{TF(p,"h1",`translate(190,950) scale(${1.4*pop(lt,0.1,0.45)})`);TF(p,"h2",`translate(530,950) scale(${1.4*pop(lt,0.9,0.45)})`);
  TF(p,"b1",scl(190,640+Math.sin(t*3)*5,pop(lt,0.5,0.35),0));TF(p,"b2",scl(530,640+Math.sin(t*3+1)*5,pop(lt,1.3,0.35),0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 16 ĐỪNG ĐỂ DƯỚI ĐÁY
SCN[16]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("cut")}<g transform="translate(-34,-90) scale(.4)">${beetle(false)}</g><g transform="translate(44,-64) scale(.35)">${beetle(false)}</g></g>`
  +`<path id="${p}ar" d="M0 -250V-120M-26 -146L0 -112L26 -146" stroke="#ff4a3a" stroke-width="16" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`+txt(p+"q",580,560,130,"#ff6a55","!",12),
 a:(lt,d,t)=>{TF(p,"jar",`translate(360,1130) scale(${1.7*pop(lt,0,0.5)})`);const o=clamp((lt-0.5)/0.3);OP(p,"ar",o);TF(p,"ar",`translate(360,${1130+Math.sin(t*6)*8}) scale(1.7)`);
  const q=clamp((lt-0.9)/0.2);OP(p,"q",q);TF(p,"q",`translate(${Math.sin(t*16)*3},${(1-q)*20})`)}});
// 17 KHÔ RÁO LÀ CHÍNH
SCN[17]=p=>({b:()=>plain(p,"warm")+`<circle id="${p}gl" cx="360" cy="800" r="330" fill="url(#g_glow)"/><g id="${p}jar">${jarS("lid")}</g>`+sparkles(p,6),
 a:(lt,d,t)=>{const sx=lt<0.7?Math.cos(ease(lt/0.7)*Math.PI*2):1,k=1+0.03*Math.sin(t*5)*clamp(lt-0.7);TF(p,"jar",`translate(360,1130) scale(${1.7*sx*k},${1.7*k})`);
  OP(p,"gl",0.55+0.35*Math.sin(t*4));spark(p,6,lt,t,0.8,[[120,560],[610,540],[90,860],[640,880],[200,420],[540,400]]);TF(p,"bigr",`translate(360,800) rotate(${t*12})`)}});
// 18 TỎI ỚT CHỈ LÀ PHỤ
SCN[18]=p=>({b:()=>kitchen(p)+`<g id="${p}jar">${jarS("lid")}</g><g id="${p}gl">${garlicS()}</g><g id="${p}ch">${chiliS()}</g>`+`<g id="${p}tg"><rect x="-80" y="-36" width="160" height="72" rx="36" fill="#9ec5ff" ${ST}/>${txt(p+"tt",0,16,44,"#fff","PHỤ",8)}</g>`+sparkles(p,3)+char(p,"ti"),
 a:(lt,d,t)=>{TF(p,"jar",`translate(540,${GY+70}) scale(1.1)`);TF(p,"gl",`translate(290,${660+Math.sin(t*3)*6}) scale(${1.4*pop(lt,0.3,0.4)})`);TF(p,"ch",`translate(390,${620+Math.sin(t*3+1)*6}) rotate(-15) scale(${1.3*pop(lt,0.5,0.4)})`);
  TF(p,"tg",scl(340,540,pop(lt,0.9,0.35),-6));const nod=lt>0.4?Math.abs(Math.sin((lt-0.4)*7))*(lt<1.8?1:0)*10:0;setCh(p,"ti","ti","dung",110,1,idle(t,2)+nod);spark(p,3,lt,t,1.2,[[220,520],[470,470],[660,430]])}});
// 19 BÌNH CHỌN
SCN[19]=p=>({b:()=>plain(p,"cream")
  +`<g id="${p}L" transform="translate(190,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#ffb86b" ${ST} stroke-width="6"/><g transform="translate(-34,90) scale(2.4)">${garlicS()}</g><g transform="translate(42,110) rotate(-12) scale(2.2)">${chiliS()}</g>${txt(p+"lt",0,-90,52,"#fff","TỎI, ỚT",9)}</g>`
  +`<g id="${p}R" transform="translate(530,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#8be07a" ${ST} stroke-width="6"/>${[-60,0,60].map((x,i)=>`<g transform="translate(${x},${150}) rotate(${(i-1)*28}) scale(2.2)">${leafS(i%2?"#5fb04a":"#a6e07a")}</g>`).join("")}${txt(p+"rt",0,-90,52,"#fff","LÁ XOAN",9)}</g>`
  +`<g id="${p}vs" transform="translate(360,690)"><circle r="42" fill="#fffbe8" ${ST}/>${txt(p+"vt",0,14,38,"#d94b3a","VS",0)}</g>`,
 a:(lt,d,t)=>{TF(p,"L",scl(190,690,pop(lt,0.3,0.4),-3));TF(p,"R",scl(530,690,pop(lt,1.0,0.4),3));TF(p,"vs",scl(360,690,pop(lt,1.5,0.3),0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});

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
        "__W__": str(W), "__H__": str(H), "__GY__": str(GROUND), "__END__": str(END), "__FOLLOW__": str(s("T12", 0.6)),
        "__SC__": json.dumps([[a, b, *c] for a, b, c in SC], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap10.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap10_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Hũ gạo bỏ tép tỏi, trái ớt khô")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap10.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
