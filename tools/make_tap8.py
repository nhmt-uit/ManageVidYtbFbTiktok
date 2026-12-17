#!/usr/bin/env python3
"""Tập 8 "Nếp Nhà Xưa": ngâm tre dưới bùn (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap8.py          → docs/scenes/tap8/tap8.mp4 (+ tap8.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap8.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap8/voice/T1..T13.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap8")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, nhiều nhà", "chặt tre xong,", "lại đem dìm", "xuống ao bùn"]),
    ("T2", ["Tí ngơ ngác:", "Bà ơi, sao bà", "dìm tre xuống ao,", "để hỏng mất", "thì sao?"]),
    ("T3", ["Bà cười:", "Đó là cách", "ông bà mình", "làm cho tre bền,", "để dùng cất nhà,", "làm giàn"]),
    ("T4", ["Tre tươi còn", "nhiều chất ngọt,", "mà con mọt", "thì rất mê", "chất ngọt"]),
    ("T5", ["Người ta kể,", "ngâm lâu", "thì chất ngọt", "tan dần vào nước"]),
    ("T6", ["Tre được dằn đá", "cho chìm hẳn,", "ngâm vài tuần,", "có nhà ngâm", "cả vài tháng"]),
    ("T7", ["Rồi vớt lên,", "rửa sạch,", "phơi cho", "thật khô"]),
    ("T8", ["Nghe nói tre", "như vậy", "ít bị mọt ăn,", "dùng được", "nhiều năm"]),
    ("T9", ["Nhờ vậy,", "mái nhà, giàn mướp,", "hàng rào", "cứ vững qua", "bao mùa mưa nắng"]),
    ("T10", ["Nhìn bó tre", "nằm im dưới bùn,", "ai ngờ nó", "đang tự thay", "áo mới"]),
    ("T11", ["Tí gật gù:", "Thì ra tre cũng", "phải tắm qua ao", "mới bền"]),
    ("T12", ["Ở chỗ bạn ở,", "nhà bạn chọn", "ngâm bùn,", "hay phơi nắng?"]),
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
    (0.0, "CHẶT TRE", GOLD),
    (ch("lại đem", -0.05), "DÌM XUỐNG AO!", BLUE),
    (s("T2", -0.05), "SAO DÌM TRE?", RED),
    (ch("để hỏng", -0.05), "HỎNG MẤT?", RED),
    (s("T3", -0.05), "TRE BỀN HƠN", GRN),
    (ch("để dùng", -0.05), "CẤT NHÀ, LÀM GIÀN", ORG),
    (s("T4", -0.05), "TRE TƯƠI NGỌT", GOLD),
    (ch("mà con mọt", -0.05), "MỌT MÊ!", ORG),
    (s("T5", -0.05), "TAN DẦN", BLUE),
    (s("T6", -0.05), "DẰN ĐÁ", GOLD),
    (ch("ngâm vài tuần", -0.05), "VÀI TUẦN, VÀI THÁNG", BLUE),
    (s("T7", -0.05), "VỚT LÊN!", GRN),
    (ch("phơi cho", -0.05), "PHƠI KHÔ", ORG),
    (s("T8", -0.05), "ÍT MỌT!", RED),
    (ch("dùng được", -0.05), "BỀN NHIỀU NĂM", GOLD),
    (s("T9", -0.05), "NHÀ, GIÀN, RÀO", GRN),
    (ch("cứ vững", -0.05), "QUA MƯA NẮNG", BLUE),
    (s("T10", -0.05), "NẰM IM DƯỚI BÙN", BLUE),
    (ch("ai ngờ", -0.05), "THAY ÁO MỚI", GOLD),
    (s("T11", -0.05), "TẮM AO MỚI BỀN", GRN),
    (s("T12", -0.05), "NHÀ BẠN CHỌN GÌ?", GOLD),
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

// ---------- 21 cảnh ----------
const SCN=[];
// 0 CHẶT TRE
SCN[0]=p=>({b:()=>meadow(p,"day",true)
  +[[470,500],[560,470],[650,520]].map(([x,l])=>`<g transform="translate(${x},${GY-4})">${stalkS(l,22,null,true)}</g>`).join("")
  +`<g id="${p}fall">${stalkS(330,24,null,true)}</g>`+`<g id="${p}chip">${[0,1,2,3,4].map(i=>`<rect id="${p}c${i}" width="16" height="8" rx="3" fill="#c4ee9c" ${ST} stroke-width="3" opacity="0"/>`).join("")}</g>`
  +`<g id="${p}puff">${[0,1,2].map(i=>`<circle id="${p}pf${i}" r="20" fill="#e8d5b0" ${ST} stroke-width="3" opacity="0"/>`).join("")}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{const ang=ease((lt-0.9)/0.9)*82;TF(p,"fall",`translate(290,${GY-4}) rotate(${ang})`);
  for(let i=0;i<5;i++){const u=lt-0.75,el=$(p+"c"+i);if(u<0||u>0.8){el.setAttribute("opacity",0);continue}el.setAttribute("opacity",1-u/0.8);el.setAttribute("transform",`translate(${290+(i-2)*46*u+60*u},${GY-70-(160*u-420*u*u)}) rotate(${u*400+i*60})`)}
  for(let i=0;i<3;i++){const u=lt-1.75,el=$(p+"pf"+i);if(u<0||u>0.7){el.setAttribute("opacity",0);continue}el.setAttribute("opacity",0.8*(1-u/0.7));el.setAttribute("transform",`translate(${540+i*38+u*40},${GY-24-u*40}) scale(${0.5+u*1.4})`)}
  setCh(p,"ba","ba",lt<0.9?"chi_tay":"dung",130,1,idle(t));$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`);TF(p,"rays",`rotate(${t*20})`);}});
// 1 DÌM XUỐNG AO
SCN[1]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,250,740,GY-2,1090)+`<g id="${p}bun">${bundleH(250,4,18)}</g>`+waterOv(250,740,GY-2,1090,0.3)+dropsS(p,8)+bubS(p,8)+char(p,"ba"),
 a:(lt,d,t)=>{const u=ease((lt-0.2)/1.0);const y=560+u*(960-560),x=470+u*30;TF(p,"bun",`translate(${x},${y}) rotate(${-14+u*14})`);
  dropsA(p,8,lt,1.0,470,GY-2);bubA(p,8,lt,500,1000,34,220,1.1);shim(p,250,740,GY-2,t);
  setCh(p,"ba","ba",lt<1.2?"chi_tay":"dung",120,1,idle(t));TF(p,"rays",`rotate(${t*20})`)}});
// 2 TÍ HỎI
SCN[2]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,360,740,GY-2,1090)+`<g id="${p}bun" transform="translate(560,950)">${bundleH(210,4,18)}</g>`+waterOv(360,740,GY-2,1090,0.3)+bubS(p,6)
  +char(p,"ba")+char(p,"ti")+txt(p+"q1",150,430,110,"#ffcf40","?",12)+txt(p+"q2",260,380,86,"#ff9a55","?",10),
 a:(lt,d,t)=>{setCh(p,"ba","ba","dung",250,1,idle(t,1));setCh(p,"ti","ti",lt<1.6?"ngac_nhien":"suy_nghi",120,1,idle(t));
  [1,2].forEach(i=>{const o=clamp((lt-(i==1?0.5:1.0))/0.2);OP(p,"q"+i,o);TF(p,"q"+i,`translate(0,${(1-o)*20+Math.sin(t*5+i)*5})`)});
  TF(p,"bun",`translate(560,${950+Math.sin(t*3)*6}) rotate(${Math.sin(t*2)*2})`);bubA(p,6,lt,560,990,30,160,0);shim(p,360,740,GY-2,t);TF(p,"rays",`rotate(${t*20})`)}});
// 3 HỎNG MẤT?
SCN[3]=p=>({b:()=>`<rect width="720" height="1280" fill="url(#g_rain)"/><g id="${p}cl">${cloud(120,300)}${cloud(500,380)}</g><rect y="${GY}" width="720" height="460" fill="#6b5240"/><rect y="${GY-12}" width="720" height="24" fill="#6aa04a" ${ST}/>`
  +pondShape(p,30,700,GY-2,1130,true)+`<g id="${p}bun" transform="translate(360,980)">${bundleH(300,4,22)}${[0,1,2,3,4].map(i=>`<circle id="${p}mo${i}" cx="${-90+i*50}" cy="${(i%2?-12:10)}" r="9" fill="#6a7a3a" ${ST} stroke-width="3" opacity="0"/>`).join("")}</g>`
  +waterOv(30,700,GY-2,1130,0.25)+bubS(p,6)+txt(p+"q1",250,900,120,"#ffcf40","?",12)+txt(p+"q2",470,860,90,"#ff6a55","?",10)+txt(p+"q3",360,780,70,"#fff","?",9),
 a:(lt,d,t)=>{TF(p,"bun",`translate(${360+Math.sin(t*14)*3*clamp(lt-0.3)},${980+Math.sin(t*3)*5}) rotate(${Math.sin(t*9)*1.5})`);
  for(let i=0;i<5;i++)OP(p,"mo"+i,clamp((lt-0.8-i*0.25)/0.2));
  [1,2,3].forEach((i,k)=>{const o=clamp((lt-0.35-k*0.4)/0.2);OP(p,"q"+i,o);$(p+"q"+i).setAttribute("transform",`translate(0,${-(1-o)*-20+Math.sin(t*4+k)*6})`)});
  bubA(p,6,lt,360,1060,70,200,0);shim(p,30,700,GY-2,t);$(p+"cl").setAttribute("transform",`translate(${t*6%40},0)`)}});
// 4 TRE BỀN HƠN
SCN[4]=p=>({b:()=>meadow(p,"warm",true)+`<circle id="${p}glow" cx="590" cy="${GY-170}" r="210" fill="url(#g_glow)"/><g id="${p}bnd" transform="translate(590,${GY-6})">${bundleV(5,330,22)}</g>`
  +[0,1,2,3,4,5].map(i=>`<g id="${p}st${i}">${star(16+(i%3)*6)}</g>`).join("")+char(p,"ba")+char(p,"ti"),
 a:(lt,d,t)=>{setCh(p,"ba","ba","chi_tay",190,1,idle(t));setCh(p,"ti","ti","dung",400,-1,idle(t,2)+(lt>1.2?-Math.abs(Math.sin(t*8))*8*Math.exp(-(lt-1.2)):0));
  TF(p,"bnd",`translate(590,${GY-6}) scale(${1+0.04*Math.sin(t*5)*clamp(lt-0.4)})`);
  for(let i=0;i<6;i++){const o=pop(lt,0.4+i*0.16,0.3);TF(p,"st"+i,`translate(${[520,660,500,680,590,590][i]},${[560,520,420,430,330,620][i]}) rotate(${t*60+i*30}) scale(${o*(1+0.2*Math.sin(t*6+i))})`)}
  OP(p,"glow",0.6+0.3*Math.sin(t*4));TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 5 CẤT NHÀ, LÀM GIÀN
SCN[5]=p=>({b:()=>meadow(p,"day",true)
  +`<g id="${p}p1" transform="translate(120,${GY-4})">${stalkS(360,26)}</g><g id="${p}p2" transform="translate(600,${GY-4})">${stalkS(360,26)}</g>`
  +`<g id="${p}bm" transform="translate(360,${GY-364})"><g transform="rotate(90)">${stalkS(0,0)}</g><rect x="-270" y="-13" width="540" height="26" rx="9" fill="#7cc254" ${ST}/></g>`
  +`<g id="${p}bm2" transform="translate(360,${GY-190})"><rect x="-480" y="-12" width="480" height="24" rx="9" fill="#7cc254" ${ST} transform="translate(210,0)"/></g>`
  +`<g id="${p}lat" transform="translate(360,${GY-4})"><path d="M-240 0L-100 -340M-100 0L-240 -340M240 0L100 -340M100 0L240 -340" stroke="#7cc254" stroke-width="16" stroke-linecap="round" opacity=".95"/><path d="M-240 0L-100 -340M-100 0L-240 -340M240 0L100 -340M100 0L240 -340" stroke="#3b2a20" stroke-width="3" opacity=".3" fill="none"/></g>`+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"p1",scl(120,GY-4,1)+`scale(1,${pop(lt,0.2,0.5)})`);TF(p,"p2",scl(600,GY-4,1)+`scale(1,${pop(lt,0.5,0.5)})`);
  TF(p,"bm",`translate(360,${GY-364}) scale(${pop(lt,0.9,0.4)},1)`);TF(p,"bm2",`translate(150,${GY-190}) scale(${pop(lt,1.2,0.4)},1)`);OP(p,"lat",clamp((lt-1.5)/0.3));
  setCh(p,"ba","ba",lt<1.9?"chi_tay":"dung",360,1,idle(t));TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 6 TRE TƯƠI NGỌT (cắt ngang)
SCN[6]=p=>({b:()=>plain(p,"cream")+`<g id="${p}cs" transform="translate(360,680)"><circle r="196" fill="#6fb34a" ${ST} stroke-width="6"/><circle r="168" fill="#e9f2b8" ${ST}/><circle r="86" fill="#fff8dc" ${ST}/>`
  +Array.from({length:14},(_,i)=>{const a=i*Math.PI*2/14;return `<circle id="${p}sw${i}" cx="${Math.cos(a)*128}" cy="${Math.sin(a)*128}" r="14" fill="#ffcf40" ${ST} stroke-width="3"/>`}).join("")+`</g>`
  +`<g id="${p}tag" transform="translate(560,470)"><rect x="-120" y="-40" width="240" height="80" rx="40" fill="#ff8a65" ${ST}/>${txt(p+"tg",0,16,46,"#fff","NGỌT!",8)}</g>`+Array.from({length:5},(_,i)=>`<g id="${p}sp${i}">${star(18)}</g>`).join(""),
 a:(lt,d,t)=>{TF(p,"cs",`translate(360,${680+Math.sin(t*2)*4}) scale(${pop(lt,0.1,0.5)}) rotate(${Math.sin(t*1.3)*2})`);
  for(let i=0;i<14;i++)$(p+"sw"+i).setAttribute("r",14+3*Math.sin(t*6+i));TF(p,"tag",scl(560,470,pop(lt,0.9,0.35),-6));
  for(let i=0;i<5;i++)TF(p,"sp"+i,`translate(${[200,520,150,590,360][i]},${[420,860,820,640,950][i]}) rotate(${t*50}) scale(${pop(lt,0.6+i*0.15,0.3)*(1+0.25*Math.sin(t*7+i))})`);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 7 MỌT MÊ
SCN[7]=p=>({b:()=>plain(p,"cream")+`<g transform="translate(520,740)"><circle r="120" fill="#6fb34a" ${ST}/><circle r="100" fill="#e9f2b8" ${ST}/><circle r="50" fill="#fff8dc" ${ST}/>`+Array.from({length:10},(_,i)=>{const a=i*Math.PI*2/10;return `<circle cx="${Math.cos(a)*76}" cy="${Math.sin(a)*76}" r="9" fill="#ffcf40" ${ST} stroke-width="2.5"/>`}).join("")+`</g>`
  +`<g id="${p}bt">${beetle(true)}</g><circle id="${p}dl" r="7" fill="#bfeaff" ${ST} stroke-width="3"/>`+Array.from({length:4},(_,i)=>`<path id="${p}ht${i}" d="M0 9C-15 -4 -11 -17 0 -9C11 -17 15 -4 0 9Z" fill="#ff5a7a" ${ST} stroke-width="3"/>`).join("")
  +`<rect width="720" height="1280" fill="#a87a3c" opacity=".3" style="mix-blend-mode:multiply"/><rect width="720" height="1280" fill="url(#g_vig)"/>`,
 a:(lt,d,t)=>{const x=-120+ease(lt/1.1)*(250+130),w=Math.sin(t*12)*4;TF(p,"bt",`translate(${x},${780+w}) scale(2.2) rotate(${Math.sin(t*12)*3})`);
  const u=(t*1.4)%1;$(p+"dl").setAttribute("cx",x+130);$(p+"dl").setAttribute("cy",800+u*60);$(p+"dl").setAttribute("opacity",lt>0.6?1-u:0);
  for(let i=0;i<4;i++){const ph=((t*0.7+i/4)%1);TF(p,"ht"+i,`translate(${x+110+i*16},${700-ph*220}) scale(${(1.2+0.6*ph)*(lt>0.5?1:0.001)}) rotate(${Math.sin(ph*6+i)*14})`);OP(p,"ht"+i,lt>0.5?1-ph:0)}
  TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 8 TAN DẦN
SCN[8]=p=>({b:()=>`<rect width="720" height="1280" fill="url(#g_day)"/><g id="${p}cl">${cloud(110,300)}${cloud(470,420)}</g><rect y="${GY}" width="720" height="460" fill="#8a6a4a"/><rect y="${GY-12}" width="720" height="24" fill="#7fc25a" ${ST}/>`
  +pondShape(p,30,700,GY-2,1130)+`<g id="${p}bun" transform="translate(360,990)">${bundleH(300,4,22)}</g>`+waterOv(30,700,GY-2,1130,0.28)
  +Array.from({length:18},(_,i)=>`<circle id="${p}gd${i}" r="11" fill="#ffcf40" ${ST} stroke-width="3" opacity="0"/>`).join("")+bubS(p,6),
 a:(lt,d,t)=>{TF(p,"bun",`translate(360,${990+Math.sin(t*2)*4})`);
  for(let i=0;i<18;i++){const ph=((lt*0.45+i/18)%1),el=$(p+"gd"+i),sx=((i*53)%260)-130;el.setAttribute("cx",360+sx+Math.sin(ph*5+i)*26+ph*(i%2?90:-90));el.setAttribute("cy",990-10-ph*(150+(i%4)*40));el.setAttribute("r",11*(1-ph*0.55));el.setAttribute("opacity",lt>0.15?Math.min(1,ph*8)*(1-ph)*1.05:0)}
  bubA(p,6,lt,360,1070,90,160,0);shim(p,30,700,GY-2,t);$(p+"cl").setAttribute("transform",`translate(${t*6%40},0)`)}});
// 9 DẰN ĐÁ
SCN[9]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,250,740,GY-2,1090)+`<g id="${p}bun">${bundleH(260,4,18)}</g>`+waterOv(250,740,GY-2,1090,0.3)
  +`<g id="${p}rock"><path d="M-70 20Q-84 -30 -30 -50Q30 -64 66 -26Q86 6 60 28Q0 40 -70 20Z" fill="#9aa1a8" ${ST}/><path d="M-34 -22Q-10 -36 20 -28M10 6Q30 0 44 8" stroke="#6d747b" stroke-width="5" fill="none" stroke-linecap="round"/></g>`+dropsS(p,8)+bubS(p,8)+char(p,"ba"),
 a:(lt,d,t)=>{const fall=ease((lt-0.35)/0.45),sink=ease((lt-1.0)/0.9);const by=GY-8+sink*140;TF(p,"bun",`translate(490,${by}) rotate(${-4+sink*4})`);
  TF(p,"rock",`translate(490,${lt<0.35?-100:-100+fall*(by-48+100)})`);
  dropsA(p,8,lt,0.8,490,GY-2);bubA(p,8,lt,500,1000,30,200,1.2);shim(p,250,740,GY-2,t);
  setCh(p,"ba","ba",lt<0.4?"chi_tay":"dung",120,1,idle(t));TF(p,"rays",`rotate(${t*20})`)}});
// 10 VÀI TUẦN, VÀI THÁNG
SCN[10]=p=>({b:()=>`<rect width="720" height="1280" fill="url(#g_day)"/><rect id="${p}nt" width="720" height="${GY}" fill="#0d1a3d" opacity="0"/>`
  +`<g id="${p}sun"><circle r="50" fill="#ffe36b" ${ST}/></g><g id="${p}cl">${cloud(110,520)}${cloud(470,620)}</g><rect y="${GY}" width="720" height="460" fill="#8a6a4a"/><rect y="${GY-12}" width="720" height="24" fill="#7fc25a" ${ST}/>`
  +pondShape(p,30,700,GY-2,1130)+`<g transform="translate(360,990)">${bundleH(300,4,22)}</g>`+waterOv(30,700,GY-2,1130,0.28)+bubS(p,8)
  +`<g id="${p}cal" transform="translate(360,420)"><rect x="-170" y="-110" width="340" height="230" rx="22" fill="#fffbe8" ${ST}/><path d="M-170 -88Q-170 -110 -148 -110H148Q170 -110 170 -88V-50H-170Z" fill="#d94b3a" ${ST}/><circle cx="-90" cy="-118" r="10" fill="#3b2a20"/><circle cx="90" cy="-118" r="10" fill="#3b2a20"/>${txt(p+"cl1",0,-68,34,"#fff","TUẦN",7)}${txt(p+"cn",0,72,100,"#3b2a20","1",0).replace('stroke-width="0"','stroke-width="0"')}</g>`,
 a:(lt,d,t)=>{const labs=[["TUẦN","1"],["TUẦN","2"],["TUẦN","3"],["THÁNG","1"],["THÁNG","2"],["THÁNG","3"]];const i=Math.min(5,Math.floor(lt/(d/6)));
  $(p+"cl1").textContent=labs[i][0];$(p+"cn").textContent=labs[i][1];const lp=(lt/(d/6))%1;
  TF(p,"cal",`translate(360,${420+Math.sin(t*3)*2}) scale(${1+0.08*Math.exp(-lp*7)})`);
  const ang=(lt/d*6)*Math.PI;TF(p,"sun",`translate(${360-Math.cos(ang)*270},${360-Math.abs(Math.sin(ang))*140})`);OP(p,"nt",0.5*Math.abs(Math.sin(ang/2*1)));
  bubA(p,8,lt,360,1060,80,200,0);shim(p,30,700,GY-2,t);$(p+"cl").setAttribute("transform",`translate(${t*6%40},0)`)}});
// 11 VỚT LÊN
SCN[11]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,330,740,GY-2,1090)+`<g id="${p}bun">${bundleH(250,4,18)}</g>`+waterOv(330,740,GY-2,1090,0.3)
  +`<path id="${p}rope" fill="none" stroke="#b8844a" stroke-width="7" stroke-linecap="round"/>`+Array.from({length:7},(_,i)=>`<circle id="${p}dp${i}" r="6" fill="#bfeaff" ${ST} stroke-width="3" opacity="0"/>`).join("")+bubS(p,6)+char(p,"ba")+char(p,"ti"),
 a:(lt,d,t)=>{const u=ease(lt/1.5),x=560-u*130,y=980-u*(980-700);TF(p,"bun",`translate(${x},${y}) rotate(${-10*u+Math.sin(t*9)*2*u})`);
  $(p+"rope").setAttribute("d",`M${x-50} ${y-6}Q${(x+190)/2} ${(y+640)/2+30} 190 640`);
  for(let i=0;i<7;i++){const ph=((lt*1.4+i/7)%1),el=$(p+"dp"+i);const on=y<GY+20&&lt>0.7;el.setAttribute("cx",x-100+i*34);el.setAttribute("cy",y+14+ph*(GY+120-y));el.setAttribute("opacity",on?1-ph:0)}
  bubA(p,6,lt,560,1000,40,160,0);shim(p,330,740,GY-2,t);
  setCh(p,"ba","ba","chi_tay",140,1,idle(t)-Math.abs(Math.sin(t*5))*5);setCh(p,"ti","ti","dung",70,1,idle(t,1)-Math.abs(Math.sin(t*5+1))*5);TF(p,"rays",`rotate(${t*20})`)}});
// 12 PHƠI KHÔ
SCN[12]=p=>({b:()=>meadow(p,"warm",true)+`<circle cx="620" cy="260" r="160" fill="url(#g_glow)" opacity=".7"/>`
  +`<g transform="translate(200,${GY-4})"><path d="M0 0V-260" stroke="#b8844a" stroke-width="16" stroke-linecap="round"/></g><g transform="translate(520,${GY-4})"><path d="M0 0V-260" stroke="#b8844a" stroke-width="16" stroke-linecap="round"/></g><path d="M170 ${GY-262}H550" stroke="#b8844a" stroke-width="16" stroke-linecap="round"/>`
  +[[240,-10],[290,-4],[345,0],[400,5],[460,12]].map(([x,r],i)=>`<g transform="translate(${x},${GY-4}) rotate(${r})">${stalkS(280,20)}</g>`).join("")
  +Array.from({length:6},(_,i)=>`<path id="${p}hz${i}" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".6"/>`).join("")
  +Array.from({length:7},(_,i)=>`<circle id="${p}ev${i}" r="7" fill="#bfeaff" ${ST} stroke-width="3" opacity="0"/>`).join("")+char(p,"ba"),
 a:(lt,d,t)=>{for(let i=0;i<6;i++){const x=240+i*52,ph=t*3+i;$(p+"hz"+i).setAttribute("d",`M${x} ${GY-30}q8 -30 0 -60q-8 -30 0 -60q8 -26 0 -50`);$(p+"hz"+i).setAttribute("transform",`translate(${Math.sin(ph)*6},0)`)}
  for(let i=0;i<7;i++){const ph=((t*0.6+i/7)%1),el=$(p+"ev"+i);el.setAttribute("cx",250+i*40+Math.sin(ph*6+i)*10);el.setAttribute("cy",GY-120-ph*220);el.setAttribute("opacity",lt>0.3?(1-ph)*0.9:0)}
  setCh(p,"ba","ba",lt<1.0?"chi_tay":"dung",640,-1,idle(t));TF(p,"rays",`rotate(${t*30})`);$(p+"sun").setAttribute("transform",`translate(620,${260+Math.sin(t*2)*4}) scale(${1+0.06*Math.sin(t*4)})`)}});
// 13 ÍT MỌT
SCN[13]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(560,${GY-4})">${bundleV(3,330,24)}</g><g id="${p}sh" transform="translate(560,${GY-260})"><path d="M0 -70Q60 -60 60 0Q60 70 0 100Q-60 70 -60 0Q-60 -60 0 -70Z" fill="#8be07a" ${ST}/>${txt(p+"ck",0,22,66,"#fff","✓",8)}</g>`
  +`<g id="${p}bt"><g id="${p}bti">${beetle(false)}</g></g>`+txt(p+"qm",0,0,86,"#ffcf40","?!",11),
 a:(lt,d,t)=>{const walk=Math.sin(t*14)*3;let x,fl=1,face=0;
  if(lt<1.0){x=40+ease(lt/1.0)*300}else if(lt<1.45){x=340;face=1}else{x=340-ease((lt-1.45)/1.2)*460;fl=-1}
  TF(p,"bt",`translate(${x},${GY-44+walk}) scale(${fl*1.5},1.5)`);
  const q=lt>1.0&&lt<1.7;$(p+"qm").setAttribute("opacity",q?1:0);$(p+"qm").setAttribute("transform",`translate(${x+20},${GY-190}) scale(${pop(lt,1.0,0.3)})`);
  TF(p,"sh",`translate(560,${GY-250}) scale(${pop(lt,1.1,0.4)})`);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 14 BỀN NHIỀU NĂM
SCN[14]=p=>({b:()=>meadow(p,"warm",true)+`<g id="${p}bnd" transform="translate(470,${GY-6})">${bundleV(5,380,24)}</g>`
  +`<g id="${p}yr" transform="translate(360,390)"><rect x="-150" y="-70" width="300" height="140" rx="30" fill="#fffbe8" ${ST} stroke-width="6"/>${txt(p+"yn",0,28,92,"#d94b3a","1 NĂM",8)}</g>`
  +Array.from({length:6},(_,i)=>`<g id="${p}cf${i}">${star(14)}</g>`).join("")+char(p,"ti"),
 a:(lt,d,t)=>{const n=Math.min(5,1+Math.floor(lt/(d/5)));const lp=(lt/(d/5))%1;$(p+"yn").textContent=n+" NĂM";$(p+"yn").setAttribute("font-size",n>=10?70:92);
  TF(p,"yr",`translate(360,${400+Math.sin(t*3)*3}) scale(${1+0.12*Math.exp(-lp*8)})`);
  for(let i=0;i<6;i++){const ph=((t*0.8+i/6)%1);TF(p,"cf"+i,`translate(${[150,260,570,640,200,520][i]},${[330,260,300,420,500,520][i]-ph*30}) rotate(${t*90+i*40}) scale(${(1-ph)*(1+0.2*Math.sin(t*6+i))})`)}
  setCh(p,"ti","ti","dung",180,1,idle(t));TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 15 NHÀ, GIÀN, RÀO
SCN[15]=p=>({b:()=>meadow(p,"day",true)+houseSet(p,true)+char(p,"ti"),
 a:(lt,d,t)=>{TF(p,"house",`translate(120,${GY}) scale(1,${pop(lt,0.1,0.5)})`);TF(p,"gian",`translate(500,${GY}) scale(1,${pop(lt,0.6,0.5)})`);TF(p,"fence",`translate(0,${GY+34}) scale(1,${pop(lt,1.1,0.4)})`);
  [0,1,2].forEach(i=>TF(p,"mg"+i,`translate(${[40,100,140][i]},-246) rotate(${Math.sin(t*3+i)*5*clamp(lt-1.0)})`));
  setCh(p,"ti","ti","chi_tay",600,-1,idle(t)-Math.abs(Math.sin(t*6))*3);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 16 QUA MƯA NẮNG
SCN[16]=p=>({b:()=>meadow(p,"day",true)+houseSet(p,false)+`<rect id="${p}dk" width="720" height="${GY}" fill="#3a4856" opacity="0"/><g id="${p}rc">${cloud(200,230)}${cloud(480,200)}</g>`
  +Array.from({length:26},(_,i)=>`<path id="${p}rn${i}" d="M0 0l-6 22" stroke="#7fb8e6" stroke-width="5" stroke-linecap="round" opacity="0"/>`).join(""),
 a:(lt,d,t)=>{const rain=lt<d*0.5;OP(p,"dk",rain?0.45:0);$(p+"sun").style.display=rain?"none":"";$(p+"rc").style.display=rain?"":"none";
  for(let i=0;i<26;i++){const ph=((t*1.8+i*0.137)%1),x=(i*97)%740,el=$(p+"rn"+i);el.setAttribute("transform",`translate(${x},${280+ph*(GY-280)})`);el.setAttribute("opacity",rain?0.9:0)}
  TF(p,"rays",`rotate(${t*30})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`);[0,1,2].forEach(i=>TF(p,"mg"+i,`translate(${[40,100,140][i]},-246) rotate(${Math.sin(t*3+i)*(rain?9:4)})`))}});
// 17 NẰM IM DƯỚI BÙN
SCN[17]=p=>({b:()=>`<rect width="720" height="1280" fill="url(#g_dark)"/><g fill="#fff8d0" opacity=".7">${Array.from({length:14},(_,i)=>`<circle cx="${(i*131)%700+10}" cy="${(i*83)%520+50}" r="${2+i%3}"/>`).join("")}</g><circle cx="590" cy="250" r="44" fill="#fff6c8" ${ST}/>`
  +`<rect y="${GY}" width="720" height="460" fill="#4a3a2c"/><rect y="${GY-12}" width="720" height="24" fill="#4f7a3a" ${ST}/>`+pondShape(p,30,700,GY-2,1130,true)
  +`<g id="${p}bun" transform="translate(360,1000)">${bundleH(320,4,22,"#5f8a46")}</g>`+waterOv(30,700,GY-2,1130,0.15)+bubS(p,6)
  +`<g id="${p}fish" ${ST}><ellipse rx="34" ry="16" fill="#ffb15a"/><path d="M30 0L52 -14V14Z" fill="#ffb15a"/><circle cx="-18" cy="-4" r="4" fill="#fff"/></g>`
  +[0,1,2].map(i=>txt(p+"z"+i,0,0,[60,48,38][i],"#fff","z",8)).join(""),
 a:(lt,d,t)=>{TF(p,"bun",`translate(360,${1000+Math.sin(t*1.5)*3})`);const fx=((t*60)%900)-100;TF(p,"fish",`translate(${fx},${920+Math.sin(t*3)*14}) scale(-1,1)`);
  [0,1,2].forEach(i=>{const ph=((t*0.35+i/3)%1);$(p+"z"+i).setAttribute("transform",`translate(${400+i*40+Math.sin(ph*5)*10},${950-ph*160})`);$(p+"z"+i).setAttribute("opacity",1-ph)});
  bubA(p,6,lt,360,1070,80,170,0);shim(p,30,700,GY-2,t)}});
// 18 THAY ÁO MỚI
SCN[18]=p=>({b:()=>`<rect width="720" height="1280" fill="url(#g_warm)"/><g id="${p}bigr" transform="translate(360,900)" opacity=".4">${rays(14,60,900,30)}</g>`
  +`<rect y="${GY}" width="720" height="460" fill="#8a6a4a"/><rect y="${GY-12}" width="720" height="24" fill="#7fc25a" ${ST}/>`+pondShape(p,30,700,GY-2,1130)
  +`<circle id="${p}gl" cx="360" cy="990" r="250" fill="url(#g_glow)"/><g id="${p}bun" transform="translate(360,990)"><g id="${p}old">${bundleH(320,4,24,"#6a8a4a")}</g><g id="${p}new" opacity="0">${bundleH(320,4,24,"#8be07a")}</g></g>`+waterOv(30,700,GY-2,1130,0.18)+bubS(p,6)
  +Array.from({length:7},(_,i)=>`<g id="${p}sp${i}">${star(20)}</g>`).join(""),
 a:(lt,d,t)=>{const k=ease((lt-0.5)/0.9);OP(p,"new",k);OP(p,"old",1-k);TF(p,"bun",`translate(360,${990+Math.sin(t*2)*3}) scale(${1+0.08*Math.sin(clamp((lt-0.5)/0.9)*Math.PI)})`);
  OP(p,"gl",0.3+0.7*k*(0.8+0.2*Math.sin(t*8)));
  for(let i=0;i<7;i++)TF(p,"sp"+i,`translate(${[190,300,420,540,250,480,360][i]},${[900,860,880,920,1010,1030,830][i]}) rotate(${t*70+i*20}) scale(${pop(lt,0.7+i*0.14,0.3)*(1+0.3*Math.sin(t*8+i))})`);
  TF(p,"bigr",`translate(360,900) rotate(${t*10})`);bubA(p,6,lt,360,1070,80,170,0);shim(p,30,700,GY-2,t)}});
// 19 TẮM AO MỚI BỀN
SCN[19]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,330,740,GY-2,1090)+`<g id="${p}bun" transform="translate(540,960)">${bundleH(230,4,18)}</g>`+waterOv(330,740,GY-2,1090,0.28)
  +`<g id="${p}duck" ${ST}><ellipse rx="34" ry="22" fill="#ffd84a"/><circle cx="24" cy="-22" r="18" fill="#ffd84a"/><path d="M40 -22l20 6l-20 6Z" fill="#ff9a2e"/><circle cx="30" cy="-26" r="3.5" fill="#3b2a20" stroke="none"/></g>`
  +Array.from({length:9},(_,i)=>`<circle id="${p}sb${i}" fill="#fff" fill-opacity=".6" stroke="#cfeaff" stroke-width="3"/>`).join("")+bubS(p,6)+char(p,"ba")+char(p,"ti"),
 a:(lt,d,t)=>{TF(p,"duck",`translate(${430+Math.sin(t*1.6)*40},${GY-14+Math.sin(t*4)*3})`);
  for(let i=0;i<9;i++){const ph=((t*0.35+i/9)%1),el=$(p+"sb"+i);el.setAttribute("cx",450+(i%5)*50+Math.sin(ph*6+i)*12);el.setAttribute("cy",GY-10-ph*110);el.setAttribute("r",8+(i%3)*5);el.setAttribute("opacity",lt>0.2?(1-ph):0)}
  const nod=lt>0.5?Math.abs(Math.sin((lt-0.5)*7))*(lt<2.0?1:0)*10:0;
  setCh(p,"ba","ba","chi_tay",230,1,idle(t));setCh(p,"ti","ti","dung",110,1,idle(t,2)+nod);
  TF(p,"bun",`translate(540,${960+Math.sin(t*2)*4})`);bubA(p,6,lt,540,1000,40,160,0);shim(p,330,740,GY-2,t);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 20 BÌNH CHỌN
SCN[20]=p=>({b:()=>plain(p,"cream")
  +`<g id="${p}L" transform="translate(190,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#7cc7ee" ${ST} stroke-width="6"/><rect x="-124" y="20" width="248" height="140" rx="20" fill="#2a7db5" ${ST}/><path d="M-124 40q31 -22 62 0t62 0t62 0t62 0" fill="none" stroke="#e9fbff" stroke-width="6"/>`
  +`<g transform="translate(0,60) scale(.6)">${bundleH(300,3,22)}</g>${txt(p+"lt",0,-90,48,"#fff","NGÂM BÙN",9)}</g>`
  +`<g id="${p}R" transform="translate(530,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#ffb86b" ${ST} stroke-width="6"/><g transform="translate(0,-10)"><g id="${p}rr">${rays(10,56,86,8)}</g><circle r="46" fill="#ffe36b" ${ST}/></g>`
  +`<g transform="translate(0,120)">${[-50,-18,14,46].map((x,i)=>`<g transform="translate(${x},0) rotate(${(i-1.5)*5})">${stalkS(80,16)}</g>`).join("")}</g>${txt(p+"rt",0,-90,48,"#fff","PHƠI NẮNG",9)}</g>`
  +`<g id="${p}vs" transform="translate(360,690)"><circle r="42" fill="#fffbe8" ${ST}/>${txt(p+"vt",0,14,38,"#d94b3a","VS",0)}</g>`,
 a:(lt,d,t)=>{TF(p,"L",scl(190,690,pop(lt,0.3,0.4),-3));TF(p,"R",scl(530,690,pop(lt,1.0,0.4),3));TF(p,"vs",scl(360,690,pop(lt,1.5,0.3),0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`);TF(p,"rr",`rotate(${t*40})`)}});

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
    html_path = os.path.abspath(os.path.join(OUT, "tap8.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap8_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Ngâm tre dưới bùn")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap8.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
