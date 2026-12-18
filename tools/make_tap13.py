#!/usr/bin/env python3
"""Tập 13 "Nếp Nhà Xưa": vách đất trộn rơm (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap13.py          → docs/scenes/tap13/tap13.mp4 (+ tap13.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap13.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap13/voice/T1..T13.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap13")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, nhà không xây gạch,", "không đổ xi măng,", "vậy mà vẫn chắc chắn.", "Mùa hè vẫn mát,", "mùa đông vẫn ấm"]),
    ("T2", ["Khung tre dựng xong,", "nhìn trống hoác,", "mà túi tiền", "cũng trống hoác"]),
    ("T3", ["Vậy là ông bà", "lấy đất làm vách,", "trộn thêm rơm,", "làm ngay trong sân nhà"]),
    ("T4", ["Đất sét nhào với nước,", "trộn rơm băm nhỏ,", "rồi ủ vài ngày", "cho nhuyễn"]),
    ("T5", ["Ông bà nói,", "rơm sợi nhỏ,", "nhưng giữ cho đất", "khỏi nứt khi khô"]),
    ("T6", ["Rồi trét lên khung tre,", "từng lớp mỏng,", "lớp này khô", "mới trét lớp sau"]),
    ("T7", ["Vách đất dày,", "nắng ngoài khó lọt vào,", "gió lạnh khó lùa vô,", "nên trong nhà dễ chịu"]),
    ("T8", ["Bà chỉ dặn", "đúng một điều:", "trét mỏng,", "chờ khô,", "rồi mới trét tiếp"]),
    ("T9", ["Ham nhanh", "mà trét dày một lần,", "vách khô sẽ nứt toác"]),
    ("T10", ["Trời sắp mưa mà trét,", "đất chưa khô", "gặp nước là trôi"]),
    ("T11", ["Chừng vài tuần,", "vách khô cứng,", "quét thêm lớp vôi", "cho sáng nhà,", "chân vách kê đá cao", "cho đỡ ẩm"]),
    ("T12", ["Ở quê bạn,", "còn ai ở", "nhà vách đất không?"]),
    ("T13", ["Căn nhà trét xong,", "bà dắt Tí", "đi xem xung quanh,", "kể cho nó"]),
]
GAPS = {"T2": 0.45}  # khoảng nghỉ trước câu (mặc định 0.55)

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
    (0.0, "NHÀ KHÔNG GẠCH", GOLD),
    (ch("vậy mà", -0.05), "VẪN CHẮC CHẮN", GRN),
    (ch("Mùa hè", -0.05), "MÙA HÈ VẪN MÁT", BLUE),
    (ch("mùa đông", -0.05), "MÙA ĐÔNG VẪN ẤM", ORG),
    (s("T2", -0.05), "KHUNG TRE TRỐNG", RED),
    (ch("mà túi", -0.05), "TÚI TIỀN TRỐNG", RED),
    (s("T3", -0.05), "LẤY ĐẤT LÀM VÁCH", GOLD),
    (ch("trộn thêm", -0.05), "TRỘN THÊM RƠM", ORG),
    (s("T4", -0.05), "NHÀO ĐẤT SÉT", BLUE),
    (ch("rồi ủ", -0.05), "Ủ VÀI NGÀY", GRN),
    (s("T5", -0.05), "RƠM SỢI NHỎ", GOLD),
    (ch("nhưng giữ", -0.05), "ĐẤT KHỎI NỨT", GRN),
    (s("T6", -0.05), "TRÉT LÊN KHUNG TRE", BLUE),
    (ch("lớp này", -0.05), "KHÔ MỚI TRÉT TIẾP", ORG),
    (s("T7", -0.05), "VÁCH ĐẤT DÀY", GOLD),
    (ch("gió lạnh", -0.05), "GIÓ LẠNH KHÓ LỌT", BLUE),
    (s("T8", -0.05), "MỘT ĐIỀU BÀ DẶN", GOLD),
    (ch("trét mỏng", -0.05), "TRÉT MỎNG", GRN),
    (ch("chờ khô", -0.05), "CHỜ KHÔ", ORG),
    (ch("rồi mới", -0.05), "RỒI MỚI TRÉT TIẾP", BLUE),
    (s("T9", -0.05), "TRÉT DÀY MỘT LẦN", RED),
    (ch("vách khô sẽ", -0.05), "NỨT TOÁC", RED),
    (s("T10", -0.05), "SẮP MƯA: ĐỪNG TRÉT", RED),
    (ch("gặp nước", -0.05), "GẶP NƯỚC LÀ TRÔI", RED),
    (s("T11", -0.05), "VÀI TUẦN", BLUE),
    (ch("quét thêm", -0.05), "QUÉT VÔI", GOLD),
    (ch("chân vách", -0.05), "KÊ ĐÁ CAO", ORG),
    (s("T12", -0.05), "QUÊ BẠN CÒN NHÀ ĐẤT?", GOLD),
    (s("T13", -0.05), "ĐI XEM NHÀ MỚI", GRN),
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

// ---------- 29 cảnh ----------
const SCN=[];
// 0 NHÀ KHÔNG GẠCH
SCN[0]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}h"><g transform="translate(-125,0)">${mudHouse()}</g></g><g id="${p}br"><rect x="-50" y="-26" width="100" height="52" rx="6" fill="#d9654a" ${ST}/><path d="M-50 0H50M0 -26V0M-25 0V26M25 0V26" stroke="#3b2a20" stroke-width="3" fill="none"/></g><g id="${p}x">${XS}</g>`+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"h",`translate(360,${GY+10}) scale(${2.2*pop(lt,0,0.4)})`);TF(p,"br",`translate(160,330) rotate(-8) scale(${pop(lt,0.3,0.4)*1.2})`);TF(p,"x",scl(160,330,pop(lt,0.9,0.35)*1.5,0));spark(p,3,lt,t,1.4,[[560,420],[640,520],[100,560]]);sun12(p,lt,t)}});
// 1 VẪN CHẮC CHẮN
SCN[1]=p=>({b:()=>plain(p,"cream")+`<g id="${p}h"><g transform="translate(-125,0)">${mudHouse()}</g></g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,4),
 a:(lt,d,t)=>{TF(p,"h",`translate(360,1020) scale(2.4)`);TF(p,"sh",`translate(580,520) scale(${pop(lt,0.4,0.4)*1.5})`);spark(p,4,lt,t,0.9,[[140,560],[300,420],[640,740],[110,860]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 2 MÙA HÈ VẪN MÁT
SCN[2]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(110,${GY+10}) scale(2)">${mudHouse()}</g>`+windL(p,[470,560,650])+txt(p+"m",190,330,96,"#9ae0ff","mát",12)+sparkles(p,3),
 a:(lt,d,t)=>{for(let i=0;i<3;i++){const el=$(p+"wd"+i);el.setAttribute("stroke-dashoffset",-t*160-i*40);el.setAttribute("opacity",0.9*clamp((lt-0.2-i*0.15)/0.2))}OP(p,"m",clamp((lt-0.3)/0.2));TF(p,"m",`translate(0,${Math.sin(t*4)*6})`);spark(p,3,lt,t,0.9,[[90,760],[650,700],[330,260]]);sun12(p,lt,t)}});
// 3 MÙA ĐÔNG VẪN ẤM
SCN[3]=p=>({b:()=>plain(p,"dark")+`<rect y="${GY}" width="720" height="460" fill="#e8f0f8"/><rect y="${GY-6}" width="720" height="14" fill="#fff" ${ST}/><circle id="${p}gl" r="170" fill="url(#g_glow)"/><g transform="translate(110,${GY+10}) scale(2)">${mudHouse(false,true)}</g>`+Array.from({length:16},(_,i)=>`<circle id="${p}sn${i}" r="${5+i%3*2}" fill="#fff"/>`).join("")+sparkles(p,2),
 a:(lt,d,t)=>{TF(p,"gl",`translate(${110+37*2},${GY+10-91*2}) scale(${1+0.06*Math.sin(t*5)})`);for(let i=0;i<16;i++){const ph=((t*0.35+i*0.0625)%1);TF(p,"sn"+i,`translate(${(i*131)%720+Math.sin(t*2+i)*20},${ph*1200})`)}spark(p,2,lt,t,0.8,[[300,GY-110],[470,GY-70]])}});
// 4 KHUNG TRE TRỐNG
SCN[4]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}fr"><g transform="translate(-125,0)">${frameS()}${roofS()}</g></g>`,
 a:(lt,d,t)=>{TF(p,"fr",`translate(360,${GY+10}) scale(${2.1*pop(lt,0,0.4)})`);sun12(p,lt,t)}});
// 5 TÚI TIỀN TRỐNG
SCN[5]=p=>({b:()=>plain(p,"cream")+`<g id="${p}pu"><path d="M-90 -40Q-124 90 -60 122Q0 142 60 122Q124 90 90 -40Z" fill="#d94b3a" ${ST}/><path d="M-62 -48Q0 -96 62 -48" fill="#c23a2a" ${ST}/><path d="M-70 -46Q0 -20 70 -46" fill="none" stroke="#3b2a20" stroke-width="6"/>${txt(p+"zr",0,92,104,"#fff","0",9)}</g>`+[0,1,2].map(i=>`<ellipse id="${p}pf${i}" rx="20" ry="12" fill="#fffbe8" ${ST} stroke-width="3" opacity="0"/>`).join(""),
 a:(lt,d,t)=>{TF(p,"pu",`translate(360,780) rotate(${Math.sin(t*3)*5}) scale(${2.2*pop(lt,0,0.4)})`);for(let i=0;i<3;i++){const ph=((t*0.7+i/3)%1);TF(p,"pf"+i,`translate(${200+i*160},${700-ph*160})`);OP(p,"pf"+i,(1-ph)*clamp((lt-0.5)/0.2))}TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 6 LẤY ĐẤT LÀM VÁCH
SCN[6]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hp">${clayHeap()}<g transform="rotate(20)"><rect x="-6" y="-210" width="12" height="150" rx="5" fill="#8a5a3c" ${ST}/><path d="M-30 -60H30L22 -20H-22Z" fill="#c8d0d8" ${ST}/></g></g>`+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"hp",`translate(500,${GY+60}) scale(${2.6*pop(lt,0.1,0.4)})`);setCh(p,"ba","ba",lt<1.0?"chi_tay":"dung",170,1,idle(t));sun12(p,lt,t)}});
// 7 TRỘN THÊM RƠM
SCN[7]=p=>({b:()=>plain(p,"cream")+`<g id="${p}hp">${clayHeap()}</g><g id="${p}bd">${bundleS()}</g>`+Array.from({length:12},(_,i)=>`<path id="${p}sw${i}" d="M-32 0Q0 ${i%2?-9:9} 32 0" stroke="#e6b830" stroke-width="7" fill="none" stroke-linecap="round" opacity="0"/>`).join("")+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"hp",`translate(360,1040) scale(3.2)`);TF(p,"bd",`translate(600,820) scale(${1.9*pop(lt,0,0.4)}) rotate(14)`);for(let i=0;i<12;i++){const u=ease((lt-0.2-i*0.1)/0.6),fx=520-i*10,tx=250+(i*53)%220,ty=900+(i*37)%100;TF(p,"sw"+i,`translate(${fx+(tx-fx)*u},${560+(ty-560)*u+Math.sin(u*Math.PI)*-60}) rotate(${i*41+u*120})`);OP(p,"sw"+i,lt>0.2+i*0.1?1:0)}spark(p,3,lt,t,1.5,[[140,620],[330,540],[620,620]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 8 NHÀO ĐẤT SÉT
SCN[8]=p=>({b:()=>meadow(p,"day",true)+`<ellipse cx="360" cy="${GY+70}" rx="260" ry="72" fill="${CLAYD}" ${ST}/>`+Array.from({length:6},(_,i)=>`<path id="${p}ys${i}" d="M-26 0Q0 ${i%2?-9:9} 26 0" stroke="#e6b830" stroke-width="6" fill="none" stroke-linecap="round"/>`).join("")+char(p,"ti")+`<path d="M100 ${GY+70}A260 72 0 0 0 620 ${GY+70}Z" fill="${CLAY}" ${ST}/>`+Array.from({length:5},(_,i)=>`<circle id="${p}sp${i}" r="${8+i%3*3}" fill="${CLAYD}" ${ST} stroke-width="3"/>`).join(""),
 a:(lt,d,t)=>{for(let i=0;i<6;i++)TF(p,"ys"+i,`translate(${200+i*60},${GY+60+(i%2)*24+Math.sin(t*2+i)*4}) rotate(${i*30+t*20})`);setCh(p,"ti","ti","dung",360,1,110-Math.abs(Math.sin(t*5))*22);for(let i=0;i<5;i++){const ph=((t*1.3+i/5)%1);TF(p,"sp"+i,`translate(${260+i*50},${GY+50-Math.sin(ph*Math.PI)*70})`)}sun12(p,lt,t)}});
// 9 Ủ VÀI NGÀY
SCN[9]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}hp"><g>${clayHeap()}</g><path d="M-130 -2Q-110 -100 0 -112Q110 -100 130 -2Q66 -26 0 -22Q-66 -26 -130 -2Z" fill="#7a9ab8" ${ST}/><path d="M-60 -60Q-30 -34 -20 -24M20 -64Q40 -40 52 -26" stroke="#4e6e8e" stroke-width="4" fill="none"/></g>`+txt(p+"z",470,GY-120,80,"#fff","Zz",9)+`<rect id="${p}nt" width="720" height="1280" fill="#0d1a3d" opacity="0"/>`,
 a:(lt,d,t)=>{TF(p,"hp",`translate(360,${GY+110}) scale(${2.8*pop(lt,0.1,0.4)})`);OP(p,"nt",0.5*Math.abs(Math.sin(lt/d*Math.PI*3)));TF(p,"z",`translate(${Math.sin(t*3)*8},${-Math.abs(Math.sin(t*2))*24})`);sun12(p,lt,t)}});
// 10 RƠM SỢI NHỎ
SCN[10]=p=>({b:()=>plain(p,"cream")+`<g id="${p}mg"><circle r="250" fill="${CLAY}" ${ST} stroke-width="12"/>${Array.from({length:14},(_,i)=>{const r=40+((i*71)%170),a=i*2.4,cx=Math.round(r*Math.cos(a)),cy=Math.round(r*Math.sin(a));return `<path id="${p}fb${i}" d="M-38 0Q0 ${i%2?-16:16} 38 0" transform="translate(${cx},${cy}) rotate(${(i*53)%180})" stroke="#e6b830" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>`}).join("")}<rect x="170" y="-26" width="150" height="52" rx="22" fill="#8a5a3c" ${ST} transform="rotate(45) translate(70,0)"/></g>`+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"mg",`translate(330,720) scale(${pop(lt,0,0.45)}) rotate(${Math.sin(t*2)*2})`);for(let i=0;i<14;i++)OP(p,"fb"+i,clamp((lt-0.35-i*0.07)/0.15));spark(p,3,lt,t,1.4,[[640,480],[110,520],[620,960]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 11 ĐẤT KHỎI NỨT
SCN[11]=p=>({b:()=>plain(p,"cream")+`<g id="${p}L"><rect x="-140" y="-130" width="280" height="260" rx="22" fill="${CLAY}" ${ST}/><path d="M10 -130l-34 66l44 52l-40 62l30 60" stroke="#3b2a20" stroke-width="9" fill="none" stroke-linejoin="round"/></g><g id="${p}R"><rect x="-140" y="-130" width="280" height="260" rx="22" fill="${CLAY}" ${ST}/>${[[-80,-70,10],[20,-90,-30],[70,-20,40],[-60,20,-20],[10,50,15],[-90,80,30],[80,80,-10]].map(([x,y,r])=>`<path d="M-30 0Q0 -12 30 0" transform="translate(${x},${y}) rotate(${r})" stroke="#e6b830" stroke-width="9" fill="none" stroke-linecap="round"/>`).join("")}</g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"L",scl(190,860,pop(lt,0.1,0.4)*0.92,-3));TF(p,"R",scl(530,860,pop(lt,0.5,0.4)*0.92,3));TF(p,"sh",`translate(530,560) scale(${pop(lt,1.1,0.4)*1.4})`);spark(p,3,lt,t,1.5,[[640,740],[420,1040],[120,620]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 12 TRÉT LÊN KHUNG TRE
SCN[12]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}fr"><g transform="translate(-125,0)">${frameS()}<rect id="${p}mr" x="-6" y="-150" width="0" height="150" fill="${CLAY}" ${ST}/>${roofS()}<g id="${p}tw">${trowelS()}</g></g></g>`,
 a:(lt,d,t)=>{const u=ease((lt-0.2)/(d-0.4));TF(p,"fr",`translate(360,${GY+10}) scale(2.1)`);$(p+"mr").setAttribute("width",Math.max(0.01,262*u));TF(p,"tw",`translate(${262*u-6},${-80+Math.sin(t*9)*14}) rotate(${Math.sin(t*9)*10})`);sun12(p,lt,t)}});
// 13 KHÔ MỚI TRÉT TIẾP
SCN[13]=p=>({b:()=>plain(p,"cream")+[0,1,2].map(i=>`<rect id="${p}ly${i}" x="-210" y="-34" width="420" height="68" rx="10" fill="${["#b87a47","#c98a55","#d9a070"][i]}" ${ST}/>`).join("")+`<g id="${p}sn"><circle r="62" fill="#ffe36b" ${ST}/>${rays(10,78,108,8)}</g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,3),
 a:(lt,d,t)=>{[0,1,2].forEach(i=>TF(p,"ly"+i,`translate(360,${950-i*74}) scale(1,${pop(lt,0.2+i*0.8,0.3)})`));TF(p,"sn",`translate(360,560) rotate(${t*30}) scale(${pop(lt,0.5,0.4)})`);TF(p,"sh",`translate(600,780) scale(${pop(lt,2.0,0.4)*1.2})`);spark(p,3,lt,t,2.0,[[130,760],[620,520],[120,980]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 14 VÁCH ĐẤT DÀY
SCN[14]=p=>({b:()=>plain(p,"cream")+`<g id="${p}sn"><circle r="62" fill="#ff9a2e" ${ST}/>${rays(10,78,108,8)}</g>`+wallBox(300,420,130,600,CLAY,true)+Array.from({length:5},(_,i)=>`<path id="${p}ar${i}" d="M0 0H70M52 -14L72 0L52 14" stroke="#ff7a2e" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`).join("")+char(p,"ti"),
 a:(lt,d,t)=>{TF(p,"sn",`translate(120,420) rotate(${t*30}) scale(${pop(lt,0,0.4)})`);for(let i=0;i<5;i++){const ph=((t*0.9+i/5)%1);TF(p,"ar"+i,`translate(${170+ph*100},${500+i*90})`);OP(p,"ar"+i,ph<0.85?clamp(lt/0.4):0)}setCh(p,"ti","ti","dung",560,1,idle(t));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 15 GIÓ LẠNH KHÓ LỌT
SCN[15]=p=>({b:()=>plain(p,"dark")+wallBox(300,420,130,600,CLAY,true)+Array.from({length:4},(_,i)=>`<path id="${p}wd${i}" d="M20 ${520+i*110}C90 ${490+i*110} 160 ${550+i*110} 280 ${520+i*110}" stroke="#e6f6ff" stroke-width="11" fill="none" stroke-linecap="round" stroke-dasharray="90 70"/>`).join("")+`<circle id="${p}gl" r="190" fill="url(#g_glow)"/>`+char(p,"ti")+Array.from({length:5},(_,i)=>`<g id="${p}fl${i}">${star(14,"#fff")}</g>`).join(""),
 a:(lt,d,t)=>{for(let i=0;i<4;i++){const el=$(p+"wd"+i);el.setAttribute("stroke-dashoffset",-t*150-i*30);el.setAttribute("opacity",clamp(lt/0.3))}TF(p,"gl","translate(560,800)");setCh(p,"ti","ti","dung",560,1,idle(t));for(let i=0;i<5;i++)TF(p,"fl"+i,`translate(${60+i*50+Math.sin(t*3+i)*14},${((t*160+i*210)%900)+250}) rotate(${t*60})`)}});
// 16 MỘT ĐIỀU BÀ DẶN
SCN[16]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(340,${GY+10}) scale(1.4)">${mudHouse()}</g>`+txt(p+"n",180,470,230,"#ffcf40","1",16)+sparkles(p,3)+char(p,"ba"),
 a:(lt,d,t)=>{setCh(p,"ba","ba","chi_tay",190,1,idle(t)-Math.abs(Math.sin(t*5))*3);OP(p,"n",clamp((lt-0.3)/0.2));spark(p,3,lt,t,0.8,[[60,540],[320,500],[300,720]]);sun12(p,lt,t)}});
// 17 TRÉT MỎNG
SCN[17]=p=>({b:()=>plain(p,"cream")+`<rect x="100" y="900" width="520" height="22" rx="8" fill="#e0cc72" ${ST}/><rect id="${p}mr" x="100" y="860" width="0" height="40" rx="6" fill="${CLAY}" ${ST}/><g id="${p}tw">${trowelS()}</g><g id="${p}ar"><path d="M0 -20V20M-12 -8L0 -22L12 -8M-12 8L0 22L12 8" stroke="#3b2a20" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,3),
 a:(lt,d,t)=>{const u=ease((lt-0.1)/(d-0.3));$(p+"mr").setAttribute("width",Math.max(0.01,520*u));TF(p,"tw",`translate(${100+520*u},${780+Math.sin(t*9)*12}) scale(2.2) rotate(${Math.sin(t*9)*8})`);TF(p,"ar",`translate(660,880) scale(${pop(lt,0.5,0.4)*1.6})`);TF(p,"sh",`translate(360,560) scale(${pop(lt,0.9,0.4)*1.5})`);spark(p,3,lt,t,1.2,[[140,680],[620,640],[360,720]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 18 CHỜ KHÔ
SCN[18]=p=>({b:()=>plain(p,"cream")+`<rect id="${p}sl" x="150" y="860" width="420" height="64" rx="10" fill="#8a5a3a" ${ST}/><g id="${p}sn"><circle r="80" fill="#ffe36b" ${ST}/>${rays(12,96,130,9)}</g><g id="${p}ck"><circle r="56" fill="#fffbe8" ${ST}/><path id="${p}ch" d="M0 0V-34" stroke="#3b2a20" stroke-width="7" stroke-linecap="round"/><circle r="6" fill="#3b2a20"/></g>`+[0,1,2].map(i=>`<path id="${p}st${i}" d="M0 0q-14 -20 0 -40q14 -20 0 -40" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round" opacity="0"/>`).join(""),
 a:(lt,d,t)=>{$(p+"sl").setAttribute("fill",lerpC("#8a5a3a","#d9a878",clamp(lt/d)));TF(p,"sn",`translate(360,540) rotate(${t*25}) scale(${pop(lt,0,0.4)})`);TF(p,"ck",`translate(130,700) scale(${pop(lt,0.2,0.4)*1.2})`);$(p+"ch").setAttribute("transform",`rotate(${lt*260})`);for(let i=0;i<3;i++){const ph=((t*0.6+i/3)%1);TF(p,"st"+i,`translate(${240+i*120},${850-ph*130})`);OP(p,"st"+i,(1-ph)*0.9)}}});
// 19 RỒI MỚI TRÉT TIẾP
SCN[19]=p=>({b:()=>plain(p,"cream")+`<rect x="100" y="900" width="520" height="22" rx="8" fill="#e0cc72" ${ST}/><rect x="100" y="830" width="520" height="70" rx="8" fill="#d9a878" ${ST}/><rect id="${p}mr" x="100" y="760" width="0" height="70" rx="6" fill="${CLAY}" ${ST}/><g id="${p}tw">${trowelS()}</g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,3),
 a:(lt,d,t)=>{const u=ease((lt-0.1)/(d-0.4));$(p+"mr").setAttribute("width",Math.max(0.01,520*u));TF(p,"tw",`translate(${100+520*u},${690+Math.sin(t*9)*12}) scale(2.2) rotate(${Math.sin(t*9)*8})`);TF(p,"sh",`translate(360,520) scale(${pop(lt,d-0.9,0.4)*1.5})`);spark(p,3,lt,t,d-0.9,[[140,640],[620,600],[360,640]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 20 TRÉT DÀY MỘT LẦN
SCN[20]=p=>({b:()=>plain(p,"cream")+`<g id="${p}bl"><path d="M-220 0Q-250 -150 -200 -330Q0 -380 200 -330Q250 -150 220 0Z" fill="${CLAY}" ${ST}/><g transform="translate(-200,-300)">${clayTex(400,280,30)}</g></g><g id="${p}tw">${trowelS()}</g><g id="${p}x">${XS}</g>`+Array.from({length:3},(_,i)=>`<path id="${p}sw${i}" d="M0 0Q-10 14 0 22Q10 14 0 0Z" fill="#8fd4ff" ${ST} stroke-width="3"/>`).join(""),
 a:(lt,d,t)=>{TF(p,"bl",`translate(360,1000) scale(1,${0.4+0.6*ease(lt/0.7)})`);TF(p,"tw",`translate(${180+Math.sin(t*5)*30},${620+Math.sin(t*9)*8}) scale(2.4)`);TF(p,"x",scl(550,480,pop(lt,0.9,0.35)*1.8,0));for(let i=0;i<3;i++){const ph=((t*1.2+i/3)%1);TF(p,"sw"+i,`translate(${250+i*110},${520+ph*70})`)}TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 21 NỨT TOÁC
SCN[21]=p=>({b:()=>plain(p,"cream")+`<g id="${p}bl"><path d="M-220 0Q-250 -150 -200 -330Q0 -380 200 -330Q250 -150 220 0Z" fill="#d9a878" ${ST}/><path id="${p}c0" d="M-20 -350l30 70l-40 60l50 80l-30 70l20 70" stroke="#3b2a20" stroke-width="10" fill="none" stroke-linejoin="round" stroke-linecap="round"/><path id="${p}c1" d="M10 -240l90 20l30 60l70 10" stroke="#3b2a20" stroke-width="8" fill="none" stroke-linejoin="round" stroke-linecap="round"/><path id="${p}c2" d="M-30 -150l-80 -10l-40 50l-50 -4" stroke="#3b2a20" stroke-width="8" fill="none" stroke-linejoin="round" stroke-linecap="round"/></g>`+Array.from({length:6},(_,i)=>`<rect id="${p}ch${i}" x="-10" y="-8" width="20" height="14" rx="4" fill="#d9a878" ${ST} stroke-width="3"/>`).join("")+`<g id="${p}x">${XS}</g>`,
 a:(lt,d,t)=>{const sh=lt>0.5?Math.sin(t*40)*4*Math.exp(-(lt-0.5)*2):0;TF(p,"bl",`translate(${360+sh},1000)`);["c0","c1","c2"].forEach((c,i)=>{const el=$(p+c),L=el.getTotalLength(),u=clamp((lt-0.2-i*0.3)/0.5);el.setAttribute("stroke-dasharray",L);el.setAttribute("stroke-dashoffset",L*(1-u))});for(let i=0;i<6;i++){const u=clamp((lt-0.8-i*0.1)/0.8);TF(p,"ch"+i,`translate(${300+i*30},${760+u*u*260}) rotate(${u*200+i*40})`);OP(p,"ch"+i,u>0?1-u*0.5:0)}TF(p,"x",scl(580,480,pop(lt,1.2,0.35)*1.7,0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 22 SẮP MƯA: ĐỪNG TRÉT
SCN[22]=p=>({b:()=>meadow(p,"rain",false)+wallBox(150,640,420,GY-640+10,CLAY,true)+`<g id="${p}cd"><ellipse cx="-130" cy="10" rx="130" ry="70" fill="#4e5a68" ${ST}/><ellipse cx="40" cy="-20" rx="160" ry="90" fill="#5a6676" ${ST}/><ellipse cx="190" cy="14" rx="120" ry="64" fill="#4e5a68" ${ST}/></g>`+rainS(p,22)+`<g id="${p}no">${noS}</g>`,
 a:(lt,d,t)=>{TF(p,"cd",`translate(${300+Math.sin(t)*14},400)`);rainA(p,22,t);TF(p,"no",scl(600,GY-40,pop(lt,0.6,0.35)*1.7,Math.sin(t*5)*4))}});
// 23 GẶP NƯỚC LÀ TRÔI
SCN[23]=p=>({b:()=>meadow(p,"rain",false)+`<g id="${p}wl">`+wallBox(150,640,420,GY-640+10,CLAY,true)+`</g>`+Array.from({length:6},(_,i)=>`<rect id="${p}dr${i}" x="${190+i*66}" y="640" width="26" height="0" rx="12" fill="#7a4a28"/>`).join("")+`<ellipse id="${p}pd" cx="360" cy="${GY+50}" rx="10" ry="4" fill="#7a4a28" ${ST}/><g id="${p}cd"><ellipse cx="-130" cy="10" rx="130" ry="70" fill="#4e5a68" ${ST}/><ellipse cx="40" cy="-20" rx="160" ry="90" fill="#5a6676" ${ST}/><ellipse cx="190" cy="14" rx="120" ry="64" fill="#4e5a68" ${ST}/></g>`+rainS(p,22),
 a:(lt,d,t)=>{TF(p,"cd",`translate(${300+Math.sin(t)*14},400)`);rainA(p,22,t);for(let i=0;i<6;i++){const h=(GY-640)*clamp((lt-0.2-i*0.12)/0.9)*(0.5+(i%3)*0.25);$(p+"dr"+i).setAttribute("height",h)}const u=clamp((lt-0.3)/1.2);$(p+"pd").setAttribute("rx",10+u*330);$(p+"pd").setAttribute("ry",4+u*50);TF(p,"wl",`translate(0,${u*30}) `)}});
// 24 VÀI TUẦN
SCN[24]=p=>({b:()=>plain(p,"cream")+`<g id="${p}cal"><rect x="-170" y="-110" width="340" height="230" rx="22" fill="#fffbe8" ${ST}/><path d="M-170 -88Q-170 -110 -148 -110H148Q170 -110 170 -88V-50H-170Z" fill="#d94b3a" ${ST}/><circle cx="-90" cy="-118" r="10" fill="#3b2a20"/><circle cx="90" cy="-118" r="10" fill="#3b2a20"/>${txt(p+"cl1",0,-68,34,"#fff","TUẦN",7)}${txt(p+"cn",0,72,100,"#3b2a20","1",0)}</g><rect id="${p}sl" x="150" y="860" width="420" height="120" rx="12" fill="#8a5a3a" ${ST}/>`,
 a:(lt,d,t)=>{const i=Math.min(2,Math.floor(lt/(d/3)));$(p+"cn").textContent=String(i+1);const lp=(lt/(d/3))%1;TF(p,"cal",`translate(360,470) scale(${1.2+0.08*Math.exp(-lp*7)})`);$(p+"sl").setAttribute("fill",lerpC("#8a5a3a","#e0b890",clamp(lt/(d*0.9))));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 25 QUÉT VÔI
SCN[25]=p=>({b:()=>meadow(p,"warm",true)+wallBox(110,560,500,GY-560+10,CLAY,true)+`<rect id="${p}wh" x="110" y="560" width="0" height="${GY-560+10}" fill="#fff4de" ${ST}/><g id="${p}bs"><rect x="-10" y="-120" width="20" height="90" rx="8" fill="#8a5a3c" ${ST}/><rect x="-34" y="-34" width="68" height="30" rx="6" fill="#c8d0d8" ${ST}/><path d="M-34 -4H34L28 40H-28Z" fill="#fff" ${ST}/></g>`+sparkles(p,3),
 a:(lt,d,t)=>{const u=ease((lt-0.1)/(d-0.4));$(p+"wh").setAttribute("width",Math.max(0.01,500*u));TF(p,"bs",`translate(${110+500*u},${800+Math.sin(t*7)*60}) rotate(${Math.sin(t*7)*8})`);spark(p,3,lt,t,d-0.8,[[160,540],[560,520],[360,480]]);sun12(p,lt,t)}});
// 26 KÊ ĐÁ CAO
SCN[26]=p=>({b:()=>meadow(p,"day",true)+`<ellipse id="${p}pd" cx="130" cy="${GY+50}" rx="10" ry="4" fill="#5cc0ea" ${ST}/><ellipse id="${p}pe" cx="600" cy="${GY+50}" rx="10" ry="4" fill="#5cc0ea" ${ST}/>`+wallBox(150,GY-410,420,340,"#fff4de",false)+`<g transform="translate(150,${GY-410})"></g>`+[0,1,2,3,4,5].map(i=>`<ellipse cx="${178+i*72}" cy="${GY-36}" rx="44" ry="34" fill="#9a9aa4" ${ST}/>`).join("")+Array.from({length:3},(_,i)=>`<path id="${p}dp${i}" d="M0 0Q-9 14 0 22Q9 14 0 0Z" fill="#8fd4ff" ${ST} stroke-width="3"/>`).join("")+`<g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,2),
 a:(lt,d,t)=>{const u=clamp((lt-0.2)/1.4);$(p+"pd").setAttribute("rx",10+u*120);$(p+"pd").setAttribute("ry",4+u*22);$(p+"pe").setAttribute("rx",10+u*100);$(p+"pe").setAttribute("ry",4+u*20);for(let i=0;i<3;i++){const ph=((t*1.1+i/3)%1);TF(p,"dp"+i,`translate(${90+i*220},${400+ph*(GY-340)})`)}TF(p,"sh",`translate(360,${GY-250}) scale(${pop(lt,0.8,0.4)*1.4})`);spark(p,2,lt,t,1.2,[[110,GY-300],[620,GY-320]]);sun12(p,lt,t)}});
// 27 QUÊ BẠN CÒN NHÀ ĐẤT?
SCN[27]=p=>({b:()=>plain(p,"cream")
  +`<g id="${p}L" transform="translate(190,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#ffb86b" ${ST} stroke-width="6"/><g transform="translate(-106,120) scale(.85)">${mudHouse()}</g>${txt(p+"lt",0,-110,34,"#fff","CÒN Ở NHÀ ĐẤT",8)}</g>`
  +`<g id="${p}R" transform="translate(530,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#7cc7ee" ${ST} stroke-width="6"/>${txt(p+"qq",0,110,170,"#fff","?",12)}${txt(p+"rt",0,-110,40,"#fff","KHÔNG CÒN",9)}</g>`
  +`<g id="${p}vs" transform="translate(360,690)"><circle r="42" fill="#fffbe8" ${ST}/>${txt(p+"vt",0,14,38,"#d94b3a","VS",0)}</g>`,
 a:(lt,d,t)=>{TF(p,"L",scl(190,690,pop(lt,0.3,0.4),-3));TF(p,"R",scl(530,690,pop(lt,1.0,0.4),3));TF(p,"vs",scl(360,690,pop(lt,1.5,0.3),0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`);TF(p,"qq",`translate(0,${Math.sin(t*4)*6})`)}});
// 28 ĐI XEM NHÀ MỚI
SCN[28]=p=>({b:()=>meadow(p,"warm",true)+`<g transform="translate(260,${GY+10}) scale(1.6)">${mudHouse(true)}</g>`+char(p,"ba")+char(p,"ti"),
 a:(lt,d,t)=>{const x=90+lt*60;setCh(p,"ba","ba","chi_tay",x+110,1,50+idle(t)-Math.abs(Math.sin(t*5))*3);setCh(p,"ti","ti","dung",x,1,50+idle(t,2)-Math.abs(Math.sin(t*5+1))*3);sun12(p,lt,t)}});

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
        "__W__": str(W), "__H__": str(H), "__GY__": str(GROUND), "__END__": str(END), "__FOLLOW__": str(s("T13", 0.5)),
        "__SC__": json.dumps([[a, b, *c] for a, b, c in SC], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap13.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap13_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Vách đất trộn rơm")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap13.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
