#!/usr/bin/env python3
"""Tập 65 "Nếp Nhà Xưa": ông Tư lạc rừng, lọc nước bằng ống tre (giọng Hải Đăng) (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap65.py          → docs/scenes/tap65/tap65.mp4 (+ tap65.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap65.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap65/voice/T1..T15.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap65")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Bà Hai muốn", "giàn bầu sai trái,", "vậy mà lại", "bấm bỏ", "cái đọt", "đang xanh mướt."]),
    ("T2", ["Đất vườn", "ít,", "bà bắc giàn", "ngang mương,", "cho dây bò", "ở trên,", "khỏi tốn thêm đất."]),
    ("T3", ["Cu Tí hỏi:", "Đọt đang ngon lành,", "sao bà bấm?"]),
    ("T4", ["Bà nói:", "Nhiều nhà kể,", "để nguyên", "nó chạy một đường,", "bấm đọt", "mới bung nhánh."]),
    ("T5", ["Gốc trồng", "trên mô cao", "sát bờ,", "vì bầu ưa nước", "mà sợ úng."]),
    ("T6", ["Trụ giàn", "đóng sâu,", "cây ngang", "buộc chặt,", "vì trái nặng", "là dễ sập."]),
    ("T7", ["Mặt giàn", "cao chừng", "hai thước,", "chui vô", "vừa tầm", "đưa tay hái."]),
    ("T8", ["Dây leo", "vừa tới mặt giàn,", "bà mới bấm", "cái đọt chính."]),
    ("T9", ["Ít bữa sau,", "nhánh con", "bung ra,", "bà gỡ rải đều", "phủ mặt giàn."]),
    ("T10", ["Tới lúc ra bông,", "bông nào", "có trái nhỏ", "dưới cuống,", "đó là", "bông cái."]),
    ("T11", ["Bầu nở bông trắng", "lúc chiều tối,", "nên bà", "thắp đèn", "ra giàn", "thụ phấn."]),
    ("T12", ["Đậu trái rồi,", "bà gỡ cho trái", "lọt xuống", "dưới giàn,", "nên trái", "dài thẳng."]),
    ("T13", ["Còn giàn ông Chín Lanh", "chưa bấm đọt,", "cọc ốm nhom,", "trái nặng", "một cái", "là sụp xuống mương."]),
    ("T14", ["Giàn bà Hai", "đứng vững,", "đưa tay lên", "là đụng trái.", "Trái vừa ăn", "là hái liền,", "đừng để già", "nặng giàn."]),
    ("T15", ["Bấm đọt", "cho bung nhánh,", "hay để dây", "chạy thoải mái,", "theo bạn", "đằng nào", "sai trái hơn?", "Bạn thấy sao?"]),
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
    (0.0, "BÀ HAI MUỐN GIÀN SAI TRÁI", GOLD),
    (ch("cái đọt", -0.05), "MÀ LẠI BẤM BỎ CÁI ĐỌT", RED),
    (s("T2", -0.05), "ĐẤT VƯỜN ÍT", GOLD),
    (ch("ngang mương", -0.05), "BẮC GIÀN NGANG MƯƠNG", BLUE),
    (s("T3", -0.05), "TÍ HỎI: SAO BÀ BẤM?", ORG),
    (s("T4", -0.05), "BÀ NÓI: NHIỀU NHÀ KỂ", GOLD),
    (ch("bấm đọt", -0.05), "BẤM ĐỌT MỚI BUNG NHÁNH", GRN),
    (s("T5", -0.05), "GỐC TRỒNG TRÊN MÔ CAO", GOLD),
    (ch("vì bầu", -0.05), "BẦU ƯA NƯỚC, SỢ ÚNG", BLUE),
    (s("T6", -0.05), "TRỤ GIÀN ĐÓNG SÂU", ORG),
    (ch("vì trái nặng", -0.05), "TRÁI NẶNG DỄ SẬP", RED),
    (s("T7", -0.05), "MẶT GIÀN CAO HAI THƯỚC", GOLD),
    (ch("chui vô", -0.05), "VỪA TẦM ĐƯA TAY HÁI", GRN),
    (s("T8", -0.05), "DÂY LEO TỚI MẶT GIÀN", GRN),
    (ch("bà mới bấm", -0.05), "BÀ MỚI BẤM ĐỌT CHÍNH", RED),
    (s("T9", -0.05), "ÍT BỮA SAU NHÁNH BUNG RA", GRN),
    (ch("bà gỡ rải", -0.05), "GỠ RẢI ĐỀU PHỦ MẶT GIÀN", GOLD),
    (s("T10", -0.05), "TỚI LÚC RA BÔNG", GOLD),
    (ch("đó là", -0.05), "BÔNG CÓ TRÁI NHỎ LÀ BÔNG CÁI", ORG),
    (s("T11", -0.05), "BẦU NỞ BÔNG TRẮNG CHIỀU TỐI", BLUE),
    (ch("thắp đèn", -0.05), "THẮP ĐÈN RA THỤ PHẤN", GOLD),
    (s("T12", -0.05), "ĐẬU TRÁI RỒI", GRN),
    (ch("nên trái", -0.05), "CHO TRÁI LỌT XUỐNG DÀI THẲNG", GRN),
    (s("T13", -0.05), "GIÀN ÔNG CHÍN LANH CHƯA BẤM", RED),
    (ch("trái nặng", -0.05), "TRÁI NẶNG MỘT CÁI LÀ SỤP", RED),
    (s("T14", -0.05), "GIÀN BÀ HAI ĐỨNG VỮNG", GRN),
    (ch("Trái vừa ăn", -0.05), "TRÁI VỪA ĂN LÀ HÁI LIỀN", ORG),
    (s("T15", -0.05), "BẤM ĐỌT CHO BUNG NHÁNH?", GOLD),
    (ch("hay để dây", -0.05), "HAY ĐỂ DÂY CHẠY THOẢI MÁI?", ORG),
    (ch("theo bạn", -0.05), "ĐẰNG NÀO SAI TRÁI HƠN?", BLUE),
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

// ---------- đồ vật chung ----------
const TI=(p,pose,x,bob,fl)=>setCh(p,"ti","ti",pose,x,fl||1,bob);
const many=(p,id,n,m)=>Array.from({length:n},(_,i)=>`<g id="${p}${id}${i}">${typeof m==="function"?m(i):m}</g>`).join("");
const bigX=()=>`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#e84a3a" stroke-width="22" stroke-linecap="round"/>`;
const okS=()=>`<circle r="52" fill="#2e9a3a" ${ST}/><path d="M-22 0L-6 18L24 -18" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const arrS=c=>`<path d="M-30 -20H10V-40L50 0L10 40V20H-30Z" fill="${c}" ${ST}/>`;
const Qm=(p,x,y,lt,t)=>TF(p,"q",scl(x,y,pop(lt,0.3,0.35),Math.sin(t*5)*8));
const PS=(p,id,x,y,s,r)=>TF(p,id,`translate(${x},${y}) rotate(${r||0}) scale(${s})`);
const bubbleZ=(p,id,inner)=>`<g id="${p}${id}"><circle r="88" fill="#fff" ${ST}/><circle cx="-60" cy="84" r="14" fill="#fff" ${ST}/><circle cx="-84" cy="112" r="8" fill="#fff" ${ST}/>${inner}</g>`;
const bob=(t,i,k)=>Math.abs(Math.sin(t*k+i*1.7));
const moonZ=()=>`<circle r="46" fill="#fff6c8" ${ST}/><circle cx="-14" cy="-10" r="8" fill="#e8dca0"/><circle cx="12" cy="14" r="6" fill="#e8dca0"/>`;
const sunB=()=>`<circle r="46" fill="#ffe36b" ${ST}/>`+Array.from({length:8},(_,i)=>`<path d="M${Math.cos(i*Math.PI/4)*58} ${Math.sin(i*Math.PI/4)*58}L${Math.cos(i*Math.PI/4)*80} ${Math.sin(i*Math.PI/4)*80}" stroke="#ffd84a" stroke-width="8" stroke-linecap="round"/>`).join("");
const clockZ=p=>`<circle r="58" fill="#fff" ${ST}/><g id="${p}hh"><path d="M0 0V-30" stroke="#3b2a20" stroke-width="8" stroke-linecap="round"/></g><g id="${p}mh"><path d="M0 0V-44" stroke="#3b2a20" stroke-width="5" stroke-linecap="round"/></g><circle r="6" fill="#3b2a20"/>`;
const dropB=(c)=>`<path d="M0 -20Q-14 0 -11 10Q-8 20 0 20Q8 20 11 10Q14 0 0 -20Z" fill="${c||"#5cc0ea"}" ${ST} stroke-width="3"/>`;
const NODE4=[[360,470],[570,650],[360,830],[150,650]];
const loopS=(p,fns)=>meadow(p,"day",true)+Array.from({length:4},(_,i)=>{const a=NODE4[i],b=NODE4[(i+1)%4],ang=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI;return `<g id="${p}ar${i}" transform="translate(${(a[0]+b[0])/2},${(a[1]+b[1])/2}) rotate(${ang})"><path d="M-16 -16L16 0L-16 16Z" fill="#3a8ce8" ${ST}/></g>`}).join("")+fns.map((f,i)=>`<g id="${p}nd${i}"><circle r="78" fill="#fff" ${ST}/>${f()}</g>`).join("");
const loopA=(p,lt,d,t)=>{const act=Math.floor(clamp(lt/d)*4.2)%4;for(let i=0;i<4;i++){PS(p,"nd"+i,NODE4[i][0],NODE4[i][1],pop(lt,i*d/5,0.3)*(i===act?1.12+0.05*Math.sin(t*10):1));OP(p,"ar"+i,clamp((lt-(i+0.5)*d/5)/0.2))}sun12(p,lt,t)};
// ---------- đồ vật giàn bầu ----------
const leafV=()=>`<g ${ST} stroke-width="3"><path d="M0 0Q-34 -30 -52 0Q-34 34 0 14Q34 34 52 0Q34 -30 0 0Z" fill="#4f9a36"/><path d="M0 0V14" stroke="#2a6a28" stroke-width="3" fill="none"/></g>`;
const bauV=()=>`<g ${ST} stroke-width="3.5"><path d="M-8 -40V0" stroke="#4f9a36" stroke-width="6" fill="none"/><path d="M0 0Q-18 4 -18 24Q-18 40 -30 62Q-42 98 0 104Q42 98 30 62Q18 40 18 24Q18 4 0 0Z" fill="#b8d890"/></g>`;
const bongV=()=>`<g ${ST} stroke-width="3">${[0,72,144,216,288].map(a=>`<ellipse cy="-22" rx="14" ry="24" fill="#fff" transform="rotate(${a})"/>`).join("")}<circle r="9" fill="#ffe36b"/></g>`;
const bongC=()=>bongV()+`<path d="M0 30Q-6 48 0 62Q6 48 0 30Z" fill="#b8d890" ${ST}/>`;
const dotV=()=>`<g ${ST} stroke-width="3"><path d="M0 0Q-10 -40 6 -80Q14 -100 8 -130" stroke="#7ab04a" stroke-width="9" fill="none"/><path d="M6 -80Q40 -92 54 -70Q24 -66 6 -72Z" fill="#4f9a36"/><path d="M8 -128Q-20 -150 -30 -130Q-8 -124 8 -126Z" fill="#6ab84a"/></g>`;
const pinchV=()=>`<g ${ST}><ellipse cx="-14" rx="26" ry="12" fill="#f1c39a" transform="rotate(-18)"/><ellipse cx="14" rx="26" ry="12" fill="#f1c39a" transform="rotate(18)"/></g>`;
const lampG=()=>`<g ${ST}><rect x="-14" y="-14" width="28" height="42" rx="6" fill="#d8bc5a"/><path d="M-20 -14H20L10 -30H-10Z" fill="#a8743a"/><circle cy="4" r="9" fill="#ffe36b"/></g>`;
const moV=()=>`<g ${ST}><path d="M-110 0Q-70 -70 0 -74Q70 -70 110 0Z" fill="#8a5a3c"/><path d="M0 -70Q-4 -110 0 -150" stroke="#7ab04a" stroke-width="10" fill="none"/><path d="M0 -130Q-40 -146 -56 -120Q-24 -122 0 -118Z" fill="#4f9a36"/><path d="M0 -130Q40 -146 56 -120Q24 -122 0 -118Z" fill="#4f9a36"/></g>`;
const GN=380;
const GIAN=(p,mode)=>meadow(p,mode||"day",true)+`<rect x="40" y="${GY+8}" width="640" height="110" fill="url(#g_water)" ${ST}/>`+[120,360,600].map(x=>`<rect x="${x-14}" y="${GY-GN}" width="28" height="${GN+120}" fill="#a8743a" ${ST}/>`).join("")+`<rect x="60" y="${GY-GN-10}" width="600" height="20" rx="6" fill="#8a5a3c" ${ST}/><path d="M80 ${GY-GN+8}V${GY-GN+40}M200 ${GY-GN+8}V${GY-GN+40}M280 ${GY-GN+8}V${GY-GN+40}M440 ${GY-GN+8}V${GY-GN+40}M520 ${GY-GN+8}V${GY-GN+40}" stroke="#8a5a3c" stroke-width="6"/>`;
const LV=(p,n)=>many(p,"lf",n,leafV);
const lvA=(p,n,t,k)=>{for(let i=0;i<n;i++)PS(p,"lf"+i,90+(i*(560/Math.max(1,n-1))),GY-GN-24-(i%2)*16+Math.sin(t*1.5+i)*3,(0.8+0.15*(i%3))*k,Math.sin(t+i)*8)};
const mallS=()=>`<g ${ST}><rect x="-5" y="-10" width="10" height="100" rx="4" fill="#8a5a3c"/><rect x="-34" y="-34" width="68" height="34" rx="6" fill="#6a6f78"/></g>`;
const postL=()=>`<rect x="-14" y="${-GN}" width="28" height="${GN+120}" fill="#a8743a" ${ST}/>`;
const beamG=()=>`<rect x="-250" y="${-GN-10}" width="500" height="20" rx="6" fill="#8a5a3c" ${ST}/>`;
const SCN=[];
// 0 BÀ HAI MUỐN GIÀN BẦU SAI TRÁI
SCN[0]=p=>({b:()=>GIAN(p)+LV(p,10)+many(p,"bu",3,bauV)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,10,t,1);for(let i=0;i<3;i++)PS(p,"bu"+i,200+i*160,GY-GN+20,0.9,Math.sin(t*1.5+i)*3);BA(p,"chi_tay",250,idle(t));sun12(p,lt,t)}});
// 1 BẤM BỎ CÁI ĐỌT ĐANG XANH MƯỚT
SCN[1]=p=>({b:()=>plain(p,"cream")+`<g id="${p}dt">${dotV()}</g><g id="${p}pc">${pinchV()}</g>`,
 a:(lt,d,t)=>{PS(p,"dt",360,900,3.8,Math.sin(t*1.6)*3);const c=0.5+0.5*Math.sin(t*3);PS(p,"pc",410,420,2.6,-90+c*0)}});
// 2 ĐẤT VƯỜN ÍT
SCN[2]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}ar">${arrS("#e84a3a")}</g>`+txt(p+"it",0,0,64,"#fff","đất vườn ít",9)+char(p,"ba"),
 a:(lt,d,t)=>{BA(p,"chi_tay",210,idle(t));TF(p,"it",scl(450,GY-300,pop(lt,0.3,0.3),Math.sin(t*3)*3));PS(p,"ar",450,GY-140+Math.sin(t*5)*6,1.0,90);sun12(p,lt,t)}});
// 3 BÀ BẮC GIÀN NGANG MƯƠNG
SCN[3]=p=>({b:()=>GIAN(p)+LV(p,8)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,8,t,pop(lt,0.4,0.5));BA(p,"chi_tay",250,idle(t));sun12(p,lt,t)}});
// 4 CU TÍ HỎI
SCN[4]=p=>({b:()=>GIAN(p)+LV(p,8)+char(p,"ti")+char(p,"ba")+txt(p+"q",0,0,170,"#ffe36b","?",14),
 a:(lt,d,t)=>{lvA(p,8,t,1);TI(p,"suy_nghi",150,idle(t));BA(p,"chi_tay",560,idle(t),-1);Qm(p,150,GY-420,lt,t);sun12(p,lt,t)}});
// 5 BÀ NÓI: NHIỀU NHÀ KỂ
SCN[5]=p=>({b:()=>GIAN(p)+LV(p,8)+char(p,"ba")+char(p,"ti"),
 a:(lt,d,t)=>{lvA(p,8,t,1);BA(p,"chi_tay",230,idle(t));TI(p,"ngac_nhien",520,idle(t)*2,-1);sun12(p,lt,t)}});
// 6 BẤM ĐỌT MỚI BUNG NHÁNH
SCN[6]=p=>({b:()=>plain(p,"cream")+`<g id="${p}dt">${dotV()}</g>`+many(p,"nh",3,leafV)+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{PS(p,"dt",360,900,3.4,Math.sin(t*1.6)*3);for(let i=0;i<3;i++){const u=pop(lt,0.3+i*0.35,0.4);PS(p,"nh"+i,[260,470,360][i],[700,620,520][i],1.6*u,[-30,30,0][i])}PS(p,"ar",360,300+Math.sin(t*5)*8,0.9,90)}});
// 7 GỐC TRỒNG TRÊN MÔ CAO SÁT BỜ
SCN[7]=p=>({b:()=>GIAN(p)+`<g id="${p}mo">${moV()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"mo",250,GY+20,1.7*pop(lt,0.2,0.4));BA(p,"chi_tay",530,idle(t),-1);sun12(p,lt,t)}});
// 8 BẦU ƯA NƯỚC MÀ SỢ ÚNG
SCN[8]=p=>({b:()=>GIAN(p)+`<g id="${p}mo">${moV()}</g>`+txt(p+"un",0,0,60,"#fff","ưa nước, sợ úng",9),
 a:(lt,d,t)=>{PS(p,"mo",250,GY+20,1.7);TF(p,"un",scl(420,GY-300,pop(lt,0.3,0.3),Math.sin(t*3)*3));sun12(p,lt,t)}});
// 9 TRỤ GIÀN ĐÓNG SÂU
SCN[9]=p=>({b:()=>GIAN(p)+LV(p,8)+char(p,"ba")+`<g id="${p}mr">${mallS()}</g>`,
 a:(lt,d,t)=>{lvA(p,8,t,1);BA(p,"chi_tay",250,idle(t));PS(p,"mr",190,GY-120+Math.abs(Math.sin(t*5))*50,1.1,-20);sun12(p,lt,t)}});
// 10 TRÁI NẶNG LÀ DỄ SẬP
SCN[10]=p=>({b:()=>GIAN(p)+LV(p,8)+many(p,"bu",4,bauV)+txt(p+"ns",0,0,56,"#fff","trái nặng dễ sập",9),
 a:(lt,d,t)=>{lvA(p,8,t,1);for(let i=0;i<4;i++)PS(p,"bu"+i,150+i*140,GY-GN+22,1.3*pop(lt,0.2+i*0.2,0.35),Math.sin(t*1.5+i)*3);TF(p,"ns",scl(360,GY-130,pop(lt,0.6,0.3),0));sun12(p,lt,t)}});
// 11 MẶT GIÀN CAO CHỪNG HAI THƯỚC
SCN[11]=p=>({b:()=>GIAN(p)+LV(p,8)+char(p,"ba")+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{lvA(p,8,t,1);BA(p,"chi_tay",250,idle(t));PS(p,"ar",540,GY-GN/2+Math.sin(t*5)*8,1.0,-90);sun12(p,lt,t)}});
// 12 CHUI VÔ VỪA TẦM ĐƯA TAY HÁI
SCN[12]=p=>({b:()=>GIAN(p)+LV(p,8)+many(p,"bu",2,bauV)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,8,t,1);for(let i=0;i<2;i++)PS(p,"bu"+i,400+i*130,GY-GN+22,1.3);BA(p,"chi_tay",300,idle(t));sun12(p,lt,t)}});
// 13 DÂY LEO VỪA TỚI MẶT GIÀN
SCN[13]=p=>({b:()=>GIAN(p)+`<path id="${p}vn" d="M120 ${GY} V${GY}" stroke="#7ab04a" stroke-width="9" fill="none"/>`+char(p,"ba"),
 a:(lt,d,t)=>{const u=ease(clamp(lt/d));$(p+"vn").setAttribute("d",`M120 ${GY}Q150 ${GY-GN*u*0.5} 120 ${GY-GN*u}`);BA(p,"chi_tay",420,idle(t));sun12(p,lt,t)}});
// 14 BÀ MỚI BẤM CÁI ĐỌT CHÍNH
SCN[14]=p=>({b:()=>GIAN(p)+`<g id="${p}dt">${dotV()}</g><g id="${p}pc">${pinchV()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{PS(p,"dt",120,GY-GN+130,1.4);PS(p,"pc",150,GY-GN-30,1.3,-80+Math.sin(t*6)*10);BA(p,"chi_tay",300,idle(t));sun12(p,lt,t)}});
// 15 ÍT BỮA SAU NHÁNH CON BUNG RA
SCN[15]=p=>({b:()=>GIAN(p)+LV(p,3)+many(p,"nr",5,()=>`<path d="M0 0Q30 -20 60 -10" stroke="#7ab04a" stroke-width="7" fill="none"/>`),
 a:(lt,d,t)=>{for(let i=0;i<5;i++){const u=ease(clamp((lt-0.12*i)/0.9));PS(p,"nr"+i,120+i*30,GY-GN-6+i*0,u*2.4+0.001,-10+i*16)}lvA(p,3,t,0.001+pop(lt,0.5,0.5));sun12(p,lt,t)}});
// 16 BÀ GỠ RẢI ĐỀU PHỦ MẶT GIÀN
SCN[16]=p=>({b:()=>GIAN(p)+LV(p,12)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,12,t,0.3+0.8*ease(clamp(lt/d)));BA(p,"chi_tay",300,idle(t));sun12(p,lt,t)}});
// 17 TỚI LÚC RA BÔNG
SCN[17]=p=>({b:()=>GIAN(p)+LV(p,10)+many(p,"bg",4,bongV),
 a:(lt,d,t)=>{lvA(p,10,t,1);for(let i=0;i<4;i++)PS(p,"bg"+i,170+i*130,GY-GN+60,1.0*pop(lt,0.2+i*0.2,0.35),Math.sin(t*2+i)*5);sun12(p,lt,t)}});
// 18 BÔNG CÓ TRÁI NHỎ DƯỚI CUỐNG LÀ BÔNG CÁI
SCN[18]=p=>({b:()=>plain(p,"cream")+`<g id="${p}bc">${bongC()}</g>`+txt(p+"bcai",0,0,70,"#fff","bông cái",10)+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{PS(p,"bc",360,640,4.2*pop(lt,0.1,0.45),Math.sin(t*1.5)*3);TF(p,"bcai",scl(360,1040,pop(lt,0.5,0.3),0));PS(p,"ar",470,900+Math.sin(t*5)*8,1.0,-135)}});
// 19 BẦU NỞ BÔNG TRẮNG LÚC CHIỀU TỐI
SCN[19]=p=>({b:()=>GIAN(p,"dark")+LV(p,10)+many(p,"bg",3,bongV),
 a:(lt,d,t)=>{lvA(p,10,t,1);for(let i=0;i<3;i++)PS(p,"bg"+i,200+i*160,GY-GN+60,1.2*pop(lt,0.2+i*0.25,0.35),Math.sin(t*2+i)*5);sun12(p,lt,t)}});
// 20 BÀ THẮP ĐÈN RA GIÀN THỤ PHẤN
SCN[20]=p=>({b:()=>GIAN(p,"dark")+LV(p,10)+many(p,"bg",3,bongV)+char(p,"ba")+`<g id="${p}lm">${lampG()}</g><path id="${p}cone" d="M300 ${GY-250}L200 ${GY-GN}H520Z" fill="#ffe9a0" opacity=".3"/>`,
 a:(lt,d,t)=>{lvA(p,10,t,1);for(let i=0;i<3;i++)PS(p,"bg"+i,200+i*160,GY-GN+60,1.2,0);BA(p,"chi_tay",230,idle(t));PS(p,"lm",330,GY-240,1.5,0);OP(p,"cone",0.25+0.08*Math.sin(t*8))}});
// 21 ĐẬU TRÁI RỒI
SCN[21]=p=>({b:()=>GIAN(p)+LV(p,8)+many(p,"bu",3,bauV)+`<g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{lvA(p,8,t,1);for(let i=0;i<3;i++)PS(p,"bu"+i,200+i*160,GY-GN+22,0.4+0.7*ease(clamp((lt-0.2*i)/1.2)),Math.sin(t*1.5+i)*3);PS(p,"ok",620,GY-GN-120,0.8*pop(lt,0.9,0.35));sun12(p,lt,t)}});
// 22 TRÁI LỌT XUỐNG DƯỚI GIÀN NÊN DÀI THẲNG
SCN[22]=p=>({b:()=>GIAN(p)+LV(p,8)+many(p,"bu",3,bauV)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,8,t,1);for(let i=0;i<3;i++)PS(p,"bu"+i,200+i*160,GY-GN+22,1.5*(1+0.3*ease(clamp(lt/d))),Math.sin(t*1.5+i)*2);BA(p,"chi_tay",620,idle(t),-1);sun12(p,lt,t)}});
// 23 GIÀN ÔNG CHÍN LANH CHƯA BẤM ĐỌT
SCN[23]=p=>({b:()=>meadow(p,"day",true)+`<rect x="40" y="${GY+8}" width="640" height="110" fill="url(#g_water)" ${ST}/>`+char(p,"ong")+`<g id="${p}pl">${postL()}</g>`+`<g id="${p}pr">${postL()}</g>`+`<rect id="${p}bm" x="-250" y="-10" width="500" height="20" rx="6" fill="#8a5a3c" ${ST}/>`+txt(p+"cl2",0,0,52,"#fff","giàn ông Chín Lanh",8),
 a:(lt,d,t)=>{ONG(p,"ngac_nhien",110,idle(t)*2);PS(p,"pl",300,GY,1.0);PS(p,"pr",640,GY,1.0);PS(p,"bm",470,GY-GN,1.0);TF(p,"cl2",scl(470,GY-460,pop(lt,0.2,0.3),0));sun12(p,lt,t)}});
// 24 TRÁI NẶNG MỘT CÁI LÀ SỤP XUỐNG MƯƠNG
SCN[24]=p=>({b:()=>meadow(p,"day",true)+`<rect x="40" y="${GY+8}" width="640" height="110" fill="url(#g_water)" ${ST}/><g id="${p}pl">${postL()}</g><g id="${p}pr">${postL()}</g><g id="${p}gp">${beamG()}</g>`+many(p,"bu",3,bauV)+txt(p+"ps",0,0,90,"#ffe36b","rầm!",12),
 a:(lt,d,t)=>{const u=ease(clamp((lt-0.5)/0.9));PS(p,"pl",260,GY-10*u,1.0,-u*18);PS(p,"pr",640,GY,1.0,u*8);PS(p,"gp",460,GY+u*(GN-10),1.0,u*10);for(let i=0;i<3;i++)PS(p,"bu"+i,320+i*130,GY-GN+22+u*(GN-10),1.3,0);TF(p,"ps",scl(460,GY-440,pop(lt,0.7,0.2),Math.sin(t*12)*8));sun12(p,lt,t)}});
// 25 GIÀN BÀ HAI ĐỨNG VỮNG
SCN[25]=p=>({b:()=>GIAN(p)+LV(p,10)+many(p,"bu",3,bauV)+char(p,"ba")+`<g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{lvA(p,10,t,1);for(let i=0;i<3;i++)PS(p,"bu"+i,200+i*160,GY-GN+22,1.2,Math.sin(t*1.5+i)*3);BA(p,"chi_tay",250,idle(t));PS(p,"ok",620,GY-GN-120,0.8*pop(lt,0.4,0.35));sun12(p,lt,t)}});
// 26 TRÁI VỪA ĂN LÀ HÁI LIỀN
SCN[26]=p=>({b:()=>GIAN(p)+LV(p,8)+many(p,"bu",3,bauV)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,8,t,1);for(let i=0;i<3;i++){const u=i==1?ease(clamp((lt-0.5)/0.8)):0;PS(p,"bu"+i,200+i*160+u*(250-360+i*0),GY-GN+22+u*220,1.4,u*20)}BA(p,"chi_tay",250,idle(t));sun12(p,lt,t)}});
// 27 BẤM ĐỌT CHO BUNG NHÁNH
SCN[27]=p=>({b:()=>GIAN(p)+LV(p,12)+char(p,"ba"),
 a:(lt,d,t)=>{lvA(p,12,t,1);BA(p,"chi_tay",250,idle(t));sun12(p,lt,t)}});
// 28 HAY ĐỂ DÂY CHẠY THOẢI MÁI
SCN[28]=p=>({b:()=>meadow(p,"day",true)+`<path id="${p}vn" d="M120 ${GY} V${GY}" stroke="#7ab04a" stroke-width="9" fill="none"/>`+many(p,"lf",4,leafV),
 a:(lt,d,t)=>{const u=ease(clamp(lt/d));$(p+"vn").setAttribute("d",`M120 ${GY}Q300 ${GY-300*u} 360 ${GY-100*u}T${120+560*u} ${GY-260*u}`);for(let i=0;i<4;i++)PS(p,"lf"+i,200+i*130,GY-80-(i%2)*80,0.9*u+0.001,Math.sin(t+i)*10);sun12(p,lt,t)}});
// 29 THEO BẠN ĐẰNG NÀO SAI TRÁI HƠN
SCN[29]=p=>({b:()=>GIAN(p)+LV(p,10)+many(p,"bu",3,bauV)+char(p,"ba")+txt(p+"q",0,0,170,"#ffe36b","?",14),
 a:(lt,d,t)=>{lvA(p,10,t,1);for(let i=0;i<3;i++)PS(p,"bu"+i,200+i*160,GY-GN+22,1.1,Math.sin(t*1.5+i)*3);BA(p,"suy_nghi",250,idle(t));Qm(p,560,GY-440,lt,t);sun12(p,lt,t)}});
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
    html_path = os.path.abspath(os.path.join(OUT, "tap65.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap65_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20270205 - Giàn bầu bấm đọt cho bung nhánh")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap65.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
