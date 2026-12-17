#!/usr/bin/env python3
"""Tập 11 "Nếp Nhà Xưa": phèn chua đánh nước trong lu (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap11.py          → docs/scenes/tap11/tap11.mp4 (+ tap11.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap11.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap11/voice/T1..T13.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap11")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, cả xóm", "xài chung cái ao,", "nhà nào khá hơn", "thì đào cái giếng"]),
    ("T2", ["Nước múc về", "đổ vô lu,", "tắm giặt,", "nấu ăn gì cũng nó.", "Mà nước", "đục ngầu"]),
    ("T3", ["Người ta,", "mới lấy cục đá", "bỏ vô,", "một lúc sau", "là nước trong veo"]),
    ("T4", ["Cu Tí thắc mắc:", "Cục đá gì", "mà hay quá", "vậy bà?"]),
    ("T5", ["Bà cười:", "Đó là phèn chua,", "không phải", "cục đá đâu.", "Người ta dùng", "để lắng cặn"]),
    ("T6", ["Nước đục vì có", "bùn đất, phù sa.", "Thả phèn chua vào,", "nó hoà tan", "tạo kết tủa,", "kéo các hạt bụi đất", "xuống dưới đáy lu"]),
    ("T7", ["Nước trong bên trên", "dùng cho", "sinh hoạt"]),
    ("T8", ["Người ta chỉ cần", "dùng một cục nhỏ,", "khoáy vài vòng", "rồi để yên,", "từ từ", "nước trong vắt"]),
    ("T9", ["Nhưng,", "khi dùng,", "múc nước nhẹ nhàng", "lớp trên thôi,", "không khuấy", "lớp bùn dưới đáy"]),
    ("T10", ["Nước trong", "chưa chắc đã sạch,", "nên muốn uống", "vẫn phải đun sôi"]),
    ("T11", ["Tí gật gù:", "Hoá ra là nhờ", "phèn chua,", "mới có nước", "trong mà dùng.", "Nhưng vẫn cần", "đun sôi để nguội", "mới uống,", "tránh đau bụng,", "giun sán"]),
    ("T12", ["Ngày xưa", "nhà bạn có dùng", "đến phèn chua không?", "Hay có cách khác", "để làm trong nước?"]),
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
    (0.0, "AO LÀNG", GOLD),
    (ch("nhà nào khá", -0.05), "NHÀ KHÁ ĐÀO GIẾNG", ORG),
    (s("T2", -0.05), "NƯỚC VỀ LU", BLUE),
    (ch("tắm giặt", -0.05), "TẮM, GIẶT, NẤU ĂN", GOLD),
    (ch("Mà nước", -0.05), "ĐỤC NGẦU!", RED),
    (s("T3", -0.05), "CỤC ĐÁ THẦN KỲ", GRN),
    (ch("một lúc sau", -0.05), "NƯỚC TRONG VEO", BLUE),
    (s("T4", -0.05), "CỤC ĐÁ GÌ VẬY?", RED),
    (s("T5", -0.05), "PHÈN CHUA", GRN),
    (ch("Người ta dùng", -0.05), "ĐỂ LẮNG CẶN", BLUE),
    (s("T6", -0.05), "BÙN ĐẤT, PHÙ SA", ORG),
    (ch("Thả phèn", -0.05), "THẢ PHÈN CHUA", GOLD),
    (ch("tạo kết", -0.05), "KẾT TỦA THÀNH BÔNG", BLUE),
    (ch("kéo các", -0.05), "LẮNG XUỐNG ĐÁY", GRN),
    (s("T7", -0.05), "NƯỚC TRONG DÙNG ĐƯỢC", BLUE),
    (s("T8", -0.05), "MỘT CỤC NHỎ THÔI", GOLD),
    (ch("rồi để", -0.05), "ĐỂ YÊN", ORG),
    (ch("múc nước", -0.05), "MÚC NHẸ LỚP TRÊN", GRN),
    (ch("không khuấy", -0.05), "ĐỪNG KHUẤY ĐÁY", RED),
    (s("T10", -0.05), "TRONG CHƯA LÀ SẠCH", BLUE),
    (ch("vẫn phải", -0.05), "ĐUN SÔI!", ORG),
    (s("T11", -0.05), "HOÁ RA NHỜ PHÈN", GRN),
    (ch("Nhưng vẫn", -0.05), "SÔI ĐỂ NGUỘI", BLUE),
    (ch("tránh đau", -0.05), "TRÁNH ĐAU BỤNG", RED),
    (s("T12", -0.05), "NHÀ BẠN DÙNG GÌ?", GOLD),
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

// ---------- đồ vật nước ----------
function luS(wcol,id){return `<path d="M-120 -30Q-170 -140 -120 -260Q-100 -300 -70 -308H70Q100 -300 120 -260Q170 -140 120 -30Q100 10 0 10Q-100 10 -120 -30Z" fill="#8a7a64" ${ST}/><path d="M-148 -170Q0 -140 148 -170" fill="none" stroke="#b8a888" stroke-width="8" stroke-linecap="round"/><path d="M-100 -230Q-90 -170 -96 -70" stroke="#a89878" stroke-width="10" fill="none" stroke-linecap="round" opacity=".6"/><rect x="-86" y="-326" width="172" height="30" rx="12" fill="#6e6050" ${ST}/><ellipse cy="-318" rx="76" ry="11" fill="${wcol}" id="${id||""}" ${ST} stroke-width="3"/>`}
function lumpS(){return `<path d="M-22 -14L8 -22L26 -2L14 20L-16 18Z" fill="#fffbe8" ${ST} stroke-width="3"/><path d="M-6 -12L4 4" stroke="#d8d0b0" stroke-width="3"/>`}
function gaoS(){return `<path d="M-34 0A34 34 0 0 0 34 0Z" fill="#8a5a30" ${ST}/><ellipse rx="34" ry="8" fill="#6a4020" ${ST}/><path d="M30 -2L110 -40" stroke="#a8743a" stroke-width="12" stroke-linecap="round"/>`}
function bucketS(){return `<rect x="-26" y="0" width="52" height="44" rx="8" fill="#c98b52" ${ST}/><path d="M-26 2Q0 -34 26 2" fill="none" ${ST}/><ellipse cy="2" rx="26" ry="6" fill="#5cc0ea" ${ST} stroke-width="3"/>`}
function wellS(){return `<rect x="-132" y="-330" width="18" height="230" fill="#b8844a" ${ST}/><rect x="114" y="-330" width="18" height="230" fill="#b8844a" ${ST}/><path d="M-160 -320L0 -420L160 -320Z" fill="#d6a64a" ${ST}/><rect x="-140" y="-334" width="280" height="16" rx="6" fill="#a8743a" ${ST}/><rect x="-120" y="-100" width="240" height="100" rx="18" fill="#9aa1a8" ${ST}/><path d="M-100 -60H100M-70 -100V-20M0 -100V-20M70 -100V-20" stroke="#6d747b" stroke-width="4"/><ellipse cy="-100" rx="120" ry="26" fill="#6d747b" ${ST}/><ellipse cy="-100" rx="98" ry="18" fill="#10222f"/>`}
function germS(){return `<g ${ST} stroke-width="3">`+[0,1,2,3,4,5,6,7].map(i=>`<path d="M0 -22V-33" transform="rotate(${i*45})"/>`).join("")+`<circle r="22" fill="#7bc85a"/><circle cx="-8" cy="-4" r="5" fill="#fff"/><circle cx="8" cy="-4" r="5" fill="#fff"/><circle cx="-8" cy="-4" r="2" fill="#3b2a20" stroke="none"/><circle cx="8" cy="-4" r="2" fill="#3b2a20" stroke="none"/><path d="M-9 11Q0 4 9 11" fill="none"/></g>`}
function flameS(){return `<path d="M-30 0Q-40 -50 -10 -80Q-10 -40 10 -30Q30 -60 20 -90Q60 -40 30 0Z" fill="#ff9a2e" ${ST}/><path d="M-14 0Q-18 -26 0 -44Q4 -20 14 -14Q18 -8 14 0Z" fill="#ffe36b"/>`}
const XS=`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#ff4a3a" stroke-width="22" stroke-linecap="round"/>`;
const shieldS=(p)=>`<path d="M0 -70Q60 -60 60 0Q60 70 0 100Q-60 70 -60 0Q-60 -60 0 -70Z" fill="#8be07a" ${ST}/>${txt(p+"ck",0,22,66,"#fff","✓",8)}`;
function steam(p,n){return Array.from({length:n},(_,i)=>`<path id="${p}stm${i}" d="M0 0q-18 -22 0 -44q18 -22 0 -44" stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>`).join("")}
const TX0=106,TX1=614,TY0=396,TY1=984,TN=30;
function tankB(p){let o=`<rect x="90" y="380" width="540" height="620" rx="40" fill="#8a5a30"/><rect x="${TX0}" y="${TY0}" width="${TX1-TX0}" height="${TY1-TY0}" fill="url(#g_water)"/><rect id="${p}tb" x="${TX0}" width="${TX1-TX0}" fill="#b99a62"/><rect id="${p}sd" x="${TX0}" width="${TX1-TX0}" fill="#7a5a32"/>`;
 for(let i=0;i<TN;i++)o+=`<circle id="${p}pt${i}" fill="#7a5a32" ${ST} stroke-width="1.5"/>`;
 return o+`<rect x="98" y="388" width="524" height="604" rx="34" fill="none" stroke="#8a5a30" stroke-width="18"/><rect x="90" y="380" width="540" height="620" rx="40" fill="none" ${ST} stroke-width="4"/>`}
function tankA(p,t,o){const c=o.c||0,sed=o.sed||0,cl=o.clump||0,sk=o.sink||0,top=TY0+c*(TY1-TY0-sed);
 const tb=$(p+"tb");tb.setAttribute("y",top);tb.setAttribute("height",Math.max(0,TY1-top));tb.setAttribute("opacity",o.tbo==null?0.6:o.tbo);
 const sd=$(p+"sd");sd.setAttribute("y",TY1-sed);sd.setAttribute("height",Math.max(0,sed));
 for(let i=0;i<TN;i++){const bx=TX0+30+((i*97)%448),by=TY0+30+((i*61)%520);let x=bx+Math.sin(t*1.3+i)*14,y=by+Math.cos(t*1.1+i*1.7)*14;
  const k=i%6,cx=TX0+90+k*(TX1-TX0-180)/5,cy=TY0+130+(k%3)*170;x+=(cx+((i%3)-1)*10-x)*cl;y+=(cy+(((i/3)|0)%3-1)*10-y)*cl;
  const so=clamp(sk*1.4-(i%7)*0.07),yb=TY1-10-(i%5)*5;y+=(yb-y)*ease(so);
  const el=$(p+"pt"+i);el.setAttribute("cx",x);el.setAttribute("cy",y);el.setAttribute("r",(5+(i%3)*2)*(1+cl*0.9));el.setAttribute("opacity",(c>0&&y<top-4)?0:1)}}
const TKP=(p,id)=>`<g id="${p}${id}">${lumpS()}</g>`;

// ---------- 25 cảnh ----------
const SCN=[];
// 0 AO LÀNG
SCN[0]=p=>({b:()=>meadow(p,"day",true)+pondShape(p,260,740,GY-2,1090)+waterOv(260,740,GY-2,1090,0.3)+`<g id="${p}duck" ${ST}><ellipse rx="34" ry="22" fill="#ffd84a"/><circle cx="24" cy="-22" r="18" fill="#ffd84a"/><path d="M40 -22l20 6l-20 6Z" fill="#ff9a2e"/><circle cx="30" cy="-26" r="3.5" fill="#3b2a20" stroke="none"/></g>`+bubS(p,6)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"duck",`translate(${430+Math.sin(t*1.6)*60},${GY-14+Math.sin(t*4)*3})`);bubA(p,6,lt,500,1000,40,160,0);shim(p,260,740,GY-2,t);setCh(p,"ba","ba",lt<1.0?"chi_tay":"dung",120,1,idle(t));TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 1 GIẾNG
SCN[1]=p=>({b:()=>meadow(p,"day",true)+`<g transform="translate(470,${GY+30}) scale(1.3)">${wellS()}<path id="${p}rp" stroke="#b8844a" stroke-width="6" fill="none"/><g id="${p}bk">${bucketS()}</g></g>`+char(p,"ba"),
 a:(lt,d,t)=>{const by=-250+(0.5-0.5*Math.cos(t*2.2))*140;TF(p,"bk",`translate(0,${by})`);$(p+"rp").setAttribute("d",`M0 -326V${by}`);setCh(p,"ba","ba","chi_tay",150,1,idle(t));TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 2 NƯỚC VỀ LU
SCN[2]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}lu">${luS("#b99a62")}</g><g id="${p}bk">${bucketS()}</g><path id="${p}sr" d="M400 478Q455 478 488 520" stroke="#5cc0ea" stroke-width="12" fill="none" stroke-linecap="round" stroke-dasharray="40 24"/>`+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"lu",`translate(540,${GY+60}) scale(1.2)`);TF(p,"bk",`translate(352,${440+Math.sin(t*3)*3}) rotate(${60+Math.sin(t*2)*3}) scale(1.6)`);$(p+"sr").setAttribute("stroke-dashoffset",-t*160);OP(p,"sr",clamp((lt-0.3)/0.2));
  setCh(p,"ba","ba",lt<0.4?"dung":"chi_tay",130,1,idle(t));TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 3 TẮM, GIẶT, NẤU ĂN
SCN[3]=p=>({b:()=>plain(p,"cream")+`<g id="${p}lu">${luS("#b99a62")}</g>`+[["TẮM","#7cc7ee"],["GIẶT","#8be07a"],["NẤU","#ff9a55"]].map(([w,c],i)=>`<g id="${p}b${i}"><circle r="84" fill="${c}" ${ST} stroke-width="6"/>${txt(p+"bt"+i,0,14,44,"#fff",w,8)}</g>`).join(""),
 a:(lt,d,t)=>{TF(p,"lu",`translate(360,1150) scale(1.5)`);[[150,560],[360,450],[570,560]].forEach(([x,y],i)=>TF(p,"b"+i,scl(x,y+Math.sin(t*3+i)*6,pop(lt,0.2+i*0.6,0.35),(i-1)*6)));TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 4 ĐỤC NGẦU
SCN[4]=p=>({b:()=>plain(p,"cream")+tankB(p),a:(lt,d,t)=>{tankA(p,t*2,{c:0});TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 5 CỤC ĐÁ THẦN KỲ
SCN[5]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}lu">${luS("#b99a62")}</g><ellipse id="${p}rp" fill="none" stroke="#e9fbff" stroke-width="5" opacity="0"/>`+TKP(p,"lp")+sparkles(p,3)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"lu",`translate(540,${GY+60}) scale(1.2)`);const u=clamp((lt-0.3)/0.9);const x=210+u*(540-210),y=GY-250+(-120*Math.sin(u*Math.PI))+u*(508-(GY-250));
  TF(p,"lp",`translate(${x},${u>=1?508:y}) rotate(${u*500}) scale(${u>=1?0.001:1.6})`);const v=clamp((lt-1.2)/0.8);const r=$(p+"rp");r.setAttribute("cx",540);r.setAttribute("cy",508);r.setAttribute("rx",30+v*70);r.setAttribute("ry",6+v*14);r.setAttribute("opacity",v>0&&v<1?1-v:0);
  setCh(p,"ba","ba",lt<0.5?"chi_tay":"dung",130,1,idle(t));spark(p,3,lt,t,1.3,[[430,420],[640,400],[540,340]]);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 6 NƯỚC TRONG VEO
SCN[6]=p=>({b:()=>plain(p,"cream")+`<g id="${p}lu">${luS("#b99a62")}<ellipse id="${p}cw" cy="-318" rx="76" ry="11" fill="#7cc7ee" ${ST} stroke-width="3" opacity="0"/></g>`+sparkles(p,6),
 a:(lt,d,t)=>{TF(p,"lu",`translate(360,1150) scale(1.5)`);OP(p,"cw",ease((lt-0.3)/1.2));spark(p,6,lt,t,1.2,[[170,700],[560,720],[130,950],[600,980],[290,590],[450,570]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 7 CỤC ĐÁ GÌ VẬY?
SCN[7]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}lu">${luS("#7cc7ee")}</g>`+TKP(p,"lp")+char(p,"ti")+txt(p+"q1",150,430,110,"#ffcf40","?",12)+txt(p+"q2",270,380,86,"#ff9a55","?",10),
 a:(lt,d,t)=>{TF(p,"lu",`translate(540,${GY+60}) scale(1.2)`);TF(p,"lp",`translate(340,${600+Math.sin(t*3)*8}) rotate(${Math.sin(t*2)*10}) scale(2.6)`);setCh(p,"ti","ti",lt<1.4?"ngac_nhien":"suy_nghi",130,1,idle(t));
  [1,2].forEach(i=>{const o=clamp((lt-(i==1?0.4:0.9))/0.2);OP(p,"q"+i,o);TF(p,"q"+i,`translate(0,${(1-o)*20+Math.sin(t*5+i)*5})`)});TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 8 PHÈN CHUA
SCN[8]=p=>({b:()=>plain(p,"cream")+TKP(p,"lp")+sparkles(p,4)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"lp",`translate(470,${700+Math.sin(t*3)*8}) rotate(${Math.sin(t*2)*6}) scale(${8*pop(lt,0.1,0.45)})`);setCh(p,"ba","ba",lt<1.0?"chi_tay":"dung",150,1,idle(t));spark(p,4,lt,t,0.7,[[330,520],[620,540],[640,900],[300,880]]);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 9 LẮNG CẶN
SCN[9]=p=>({b:()=>plain(p,"cream")+tankB(p)+`<g id="${p}ar"><path d="M0 -70V60M-36 20L0 66L36 20" stroke="#ff9a55" stroke-width="22" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>`+txt(p+"l1",360,300,0,"#fff","",0),
 a:(lt,d,t)=>{const k=ease(lt/1.2);tankA(p,t,{c:k,sed:110*k,sink:k,clump:1});TF(p,"ar",`translate(670,${660+Math.sin(t*5)*10}) scale(.9)`);TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 10 NƯỚC ĐỤC VÌ BÙN ĐẤT
SCN[10]=p=>({b:()=>plain(p,"cream")+tankB(p)+[["BÙN ĐẤT","#a8743a"],["PHÙ SA","#c98b52"]].map(([w,c],i)=>`<g id="${p}bd${i}"><rect x="-120" y="-34" width="240" height="68" rx="34" fill="${c}" ${ST}/>${txt(p+"bt"+i,0,14,38,"#fff",w,7)}</g>`).join(""),
 a:(lt,d,t)=>{tankA(p,t*1.5,{c:0});TF(p,"bd0",scl(190,330,pop(lt,0.3,0.35),-4));TF(p,"bd1",scl(530,330,pop(lt,1.0,0.35),4));TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 11 THẢ PHÈN CHUA
SCN[11]=p=>({b:()=>plain(p,"cream")+tankB(p)+`<ellipse id="${p}rp" fill="none" stroke="#e9fbff" stroke-width="5" opacity="0"/>`+TKP(p,"lp"),
 a:(lt,d,t)=>{tankA(p,t,{c:0,clump:ease((lt-1.2)/1.5)*0.35});const u=clamp((lt-0.3)/0.6);const y=250+u*u*150+ (lt>0.9?ease((lt-0.9)/1.4)*260:0);
  TF(p,"lp",`translate(360,${y}) rotate(${u*300}) scale(${2.4*(1-0.4*ease((lt-0.9)/1.4))})`);const v=clamp((lt-0.9)/0.8),r=$(p+"rp");r.setAttribute("cx",360);r.setAttribute("cy",TY0+6);r.setAttribute("rx",30+v*140);r.setAttribute("ry",6+v*20);r.setAttribute("opacity",v>0&&v<1?1-v:0);TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 12 KẾT TỦA THÀNH BÔNG
SCN[12]=p=>({b:()=>plain(p,"cream")+tankB(p),a:(lt,d,t)=>{tankA(p,t,{c:0,clump:0.35+0.65*ease(lt/1.8)});TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 13 LẮNG XUỐNG ĐÁY
SCN[13]=p=>({b:()=>plain(p,"cream")+tankB(p),a:(lt,d,t)=>{const k=ease(lt/(d*0.9));tankA(p,t,{c:k,sed:110*k,sink:k,clump:1});TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 14 NƯỚC TRONG DÙNG ĐƯỢC
SCN[14]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}lu">${luS("#7cc7ee")}</g><g id="${p}gao">${gaoS()}</g><g id="${p}sh">${shieldS(p)}</g>`+sparkles(p,3)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"lu",`translate(540,${GY+60}) scale(1.2)`);const u=0.5-0.5*Math.cos(t*2.2);TF(p,"gao",`translate(${330+u*130},${470+u*40}) rotate(${-10-u*8}) scale(1.4)`);
  TF(p,"sh",`translate(130,400) scale(${pop(lt,0.6,0.4)})`);setCh(p,"ba","ba","chi_tay",150,1,idle(t));spark(p,3,lt,t,0.9,[[300,380],[650,400],[420,330]]);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 15 MỘT CỤC NHỎ THÔI
SCN[15]=p=>({b:()=>plain(p,"cream")+tankB(p)+`<g id="${p}st"><rect x="-8" y="-380" width="16" height="400" rx="6" fill="#a8743a" ${ST}/></g>`+TKP(p,"lp"),
 a:(lt,d,t)=>{tankA(p,t*3.5,{c:0});const a=t*5;TF(p,"st",`translate(${360+Math.cos(a)*90},${600+Math.sin(a)*24}) rotate(${Math.cos(a)*12})`);TF(p,"lp",`translate(${360+Math.cos(a+2)*60},${TY0+60}) scale(1.2)`);TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 16 ĐỂ YÊN
SCN[16]=p=>({b:()=>plain(p,"cream")+tankB(p)+`<g id="${p}ck"><circle r="70" fill="#fffbe8" ${ST}/><path id="${p}hd" d="M0 0V-48" stroke="#3b2a20" stroke-width="8" stroke-linecap="round"/><path id="${p}hd2" d="M0 0V-32" stroke="#d94b3a" stroke-width="7" stroke-linecap="round"/></g>`,
 a:(lt,d,t)=>{const k=ease(lt/(d*1.3))*0.8;tankA(p,t,{c:k,sed:110*k,sink:k,clump:1});TF(p,"ck",`translate(580,300) scale(${pop(lt,0.1,0.35)*0.9})`);TF(p,"hd",`rotate(${lt*200})`);TF(p,"hd2",`rotate(${lt*40})`);TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 17 MÚC NHẸ LỚP TRÊN
SCN[17]=p=>({b:()=>plain(p,"cream")+tankB(p)+`<g id="${p}gao">${gaoS()}</g>`+`<g id="${p}sh">${shieldS(p)}</g>`,
 a:(lt,d,t)=>{tankA(p,t,{c:1,sed:110,sink:1,clump:1});const u=lt<0.8?ease(lt/0.8):1-ease((lt-1.2)/0.8)*0.9;TF(p,"gao",`translate(${660-u*250},${300+u*120}) rotate(${-12}) scale(1.8)`);TF(p,"sh",`translate(600,860) scale(${pop(lt,1.2,0.4)*0.9})`);TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 18 ĐỪNG KHUẤY ĐÁY
SCN[18]=p=>({b:()=>plain(p,"cream")+tankB(p)+`<g id="${p}gao">${gaoS()}</g><g id="${p}x">${XS}</g>`,
 a:(lt,d,t)=>{const k=ease((lt-0.5)/1.3);tankA(p,t*(1+k*3),{c:1-0.75*k,sed:110*(1-0.3*k),sink:1-k,clump:1-k*0.8});const u=ease(lt/0.6);TF(p,"gao",`translate(${520-Math.sin(t*6)*40*clamp(lt-0.6)},${340+u*500}) rotate(-12) scale(1.8)`);TF(p,"x",scl(360,690,pop(lt,1.0,0.35)*1.3,0));TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 19 TRONG CHƯA LÀ SẠCH
SCN[19]=p=>({b:()=>plain(p,"cream")+`<g id="${p}cup" transform="translate(360,920) scale(2.4)"><path d="M-86 -112L-68 -2H68L86 -112Z" fill="#9fdcf7"/><path d="M-90 -140L-70 0H70L90 -140Z" fill="#cfeaff" fill-opacity=".35" ${ST}/><g id="${p}gm0" ><g transform="scale(.7)">${germS()}</g></g><g id="${p}gm1"><g transform="scale(.6)">${germS()}</g></g><g id="${p}gm2"><g transform="scale(.65)">${germS()}</g></g></g>`+txt(p+"q",580,560,130,"#ff6a55","!",12),
 a:(lt,d,t)=>{[[-30,-70],[30,-50],[0,-95]].forEach(([x,y],i)=>TF(p,"gm"+i,`translate(${x+Math.sin(t*1.7+i*2)*14},${y+Math.cos(t*1.3+i)*10})`));TF(p,"cup",`translate(360,920) scale(${2.4*pop(lt,0,0.45)})`);
  const o=clamp((lt-0.7)/0.2);OP(p,"q",o);TF(p,"q",`translate(${Math.sin(t*16)*3},${(1-o)*20})`);TF(p,"bigr",`translate(360,640) rotate(${t*6})`)}});
// 20 ĐUN SÔI
SCN[20]=p=>({b:()=>kitchen(p)+`<g id="${p}fl0" >${flameS()}</g><g id="${p}fl1">${flameS()}</g><g id="${p}fl2">${flameS()}</g><g id="${p}pot">${potS()}</g>`+Array.from({length:6},(_,i)=>`<circle id="${p}bb${i}" fill="#e9fbff" fill-opacity=".5" stroke="#e9fbff" stroke-width="3"/>`).join("")+[0,1,2].map(i=>`<g id="${p}gm${i}">${germS()}</g>`).join("")+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"pot",`translate(360,${GY-100}) scale(1.7)`);[0,1,2].forEach(i=>TF(p,"fl"+i,`translate(${290+i*70},${GY+30}) scale(${1.3+0.25*Math.sin(t*12+i*2)},${1.3+0.35*Math.sin(t*10+i)})`));
  for(let i=0;i<6;i++){const ph=((t*0.9+i/6)%1);const el=$(p+"bb"+i);el.setAttribute("cx",300+(i%3)*60+Math.sin(ph*6+i)*8);el.setAttribute("cy",GY-250-ph*110);el.setAttribute("r",6+ph*8);el.setAttribute("opacity",1-ph)}
  [[300,480],[380,430],[450,500]].forEach(([x,y],i)=>{const k=ease((lt-0.5-i*0.3)/0.4);TF(p,"gm"+i,`translate(${x},${y+Math.sin(t*3+i)*6}) scale(${Math.max(0.001,1.2*(1-k))})`)});
  spark(p,3,lt,t,1.0,[[300,520],[380,470],[450,540]])}});
// 21 HOÁ RA LÀ NHỜ PHÈN
SCN[21]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}lu">${luS("#7cc7ee")}</g>`+sparkles(p,4)+char(p,"ti"),
 a:(lt,d,t)=>{TF(p,"lu",`translate(540,${GY+60}) scale(1.2)`);const nod=lt>0.4?Math.abs(Math.sin((lt-0.4)*7))*(lt<1.8?1:0)*10:0;setCh(p,"ti","ti","dung",130,1,idle(t,2)+nod);spark(p,4,lt,t,0.8,[[380,440],[640,420],[300,640],[460,330]]);TF(p,"rays",`rotate(${t*20})`);$(p+"cl").setAttribute("transform",`translate(${t*8%60},0)`)}});
// 22 SÔI ĐỂ NGUỘI
SCN[22]=p=>({b:()=>kitchen(p)+`<g id="${p}pot">${potS()}</g>`+steam(p,4)+`<path d="M330 700H430M410 676L434 700L410 724" stroke="#3b2a20" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round"/><g id="${p}cup"><path d="M-40 -64L-30 0H30L40 -64Z" fill="#cfeaff" fill-opacity=".5" ${ST}/><path d="M-37 -50L-29 -3H29L37 -50Z" fill="#9fdcf7"/></g>`+sparkles(p,3),
 a:(lt,d,t)=>{TF(p,"pot",`translate(200,${GY-10}) scale(1.3)`);for(let i=0;i<4;i++){const ph=((t*0.7+i/4)%1),k=1-clamp(lt/d*1.1);TF(p,"stm"+i,`translate(${150+i*34},${GY-180-ph*60})`);OP(p,"stm"+i,(1-ph)*0.9*k)}
  TF(p,"cup",`translate(560,${GY+10}) scale(${2.4*pop(lt,0.5,0.4)})`);spark(p,3,lt,t,1.2,[[500,540],[620,560],[560,470]])}});
// 23 TRÁNH ĐAU BỤNG
SCN[23]=p=>({b:()=>plain(p,"cream")+`<g id="${p}gm">${germS()}</g><path id="${p}wm" d="M-70 0q23 -34 46 0t46 0t46 0" stroke="#e8a0a0" stroke-width="26" fill="none" stroke-linecap="round"/><g id="${p}x1">${XS}</g><g id="${p}x2">${XS}</g><g id="${p}sh">${shieldS(p)}</g>`,
 a:(lt,d,t)=>{TF(p,"gm",`translate(190,${780+Math.sin(t*3)*8}) scale(${3.4*pop(lt,0.1,0.4)})`);TF(p,"wm",`translate(500,${780+Math.sin(t*3+1)*8}) scale(${1.4*pop(lt,0.3,0.4)})`);
  TF(p,"x1",scl(190,780,pop(lt,0.7,0.3)*1.2,0));TF(p,"x2",scl(510,780,pop(lt,1.2,0.3)*1.2,0));TF(p,"sh",`translate(360,470) scale(${pop(lt,1.7,0.4)})`);TF(p,"bigr",`translate(360,640) rotate(${t*8})`)}});
// 24 BÌNH CHỌN
SCN[24]=p=>({b:()=>plain(p,"cream")
  +`<g id="${p}L" transform="translate(190,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#ffb86b" ${ST} stroke-width="6"/><g transform="translate(0,90) scale(4.4)">${lumpS()}</g>${txt(p+"lt",0,-90,46,"#fff","PHÈN CHUA",9)}</g>`
  +`<g id="${p}R" transform="translate(530,690)"><rect x="-150" y="-190" width="300" height="380" rx="36" fill="#7cc7ee" ${ST} stroke-width="6"/>${txt(p+"qq",0,110,170,"#fff","?",12)}${txt(p+"rt",0,-90,46,"#fff","CÁCH KHÁC",9)}</g>`
  +`<g id="${p}vs" transform="translate(360,690)"><circle r="42" fill="#fffbe8" ${ST}/>${txt(p+"vt",0,14,38,"#d94b3a","VS",0)}</g>`,
 a:(lt,d,t)=>{TF(p,"L",scl(190,690,pop(lt,0.3,0.4),-3));TF(p,"R",scl(530,690,pop(lt,1.0,0.4),3));TF(p,"vs",scl(360,690,pop(lt,1.5,0.3),0));TF(p,"bigr",`translate(360,640) rotate(${t*8})`);TF(p,"qq",`translate(0,${Math.sin(t*4)*6})`)}});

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
    html_path = os.path.abspath(os.path.join(OUT, "tap11.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap11_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Phèn chua đánh nước trong lu")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap11.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
