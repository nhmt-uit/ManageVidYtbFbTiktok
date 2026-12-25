#!/usr/bin/env python3
"""Tập 36 "Nếp Nhà Xưa": ông Tư lạc rừng, lọc nước bằng ống tre (giọng Hải Đăng) (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap36.py          → docs/scenes/tap36/tap36.mp4 (+ tap36.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap36.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap36/voice/T1..T15.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap36")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Hai cái chum", "đặt cạnh nhau,", "cùng hứng nước mưa,", "mà nhà này", "không có muỗi,", "nhà bên", "thì muỗi bay đầy."]),
    ("T2", ["Muỗi nhà bác Ba", "không ở yên đâu,", "nó bay sang", "cắn cả nhà mình."]),
    ("T3", ["Cu Tí", "chạy sang", "soi chum nhà bác.", "Bác than:", "Tôi đậy nắp rồi mà,", "sao muỗi", "vẫn đầy?"]),
    ("T4", ["Tí nhìn kỹ,", "cái nắp", "đậy vênh,", "hở một khe", "to bằng ngón tay."]),
    ("T5", ["Bà Hai nói:", "Muỗi nhỏ xíu,", "khe nào", "cũng chui lọt.", "Nắp không khít", "thì cũng", "như không đậy."]),
    ("T6", ["Bác Ba", "chỉnh lại nắp,", "rồi đổ hết", "nước cũ,", "múc nước mới vào.", "Tưởng thế", "là sạch."]),
    ("T7", ["Ông Tư", "lấy tay", "quệt vào", "thành chum:", "Trứng muỗi", "bám ở thành chum,", "dính chặt,", "mắt thường", "khó thấy."]),
    ("T8", ["Trứng để khô", "cả mấy tháng", "vẫn sống,", "gặp nước", "là một hai ngày", "nở thành bọ gậy."]),
    ("T9", ["Ông bảo:", "Muốn hết muỗi,", "phải cọ", "thành chum", "bằng bàn chải,", "rồi mới", "đổ nước vào."]),
    ("T10", ["Chum nhà mình", "ông bà", "vẫn làm vậy,", "mỗi tuần", "cọ một lần,", "nắp khít,", "nên chẳng có", "bọ gậy."]),
    ("T11", ["Cái nào", "không đậy được", "thì phủ lưới,", "lỗ lưới", "phải nhỏ hơn", "con muỗi."]),
    ("T12", ["Bà Hai", "nói thêm:", "Ai ngại cọ", "thì thả", "mấy con cá", "vào chum,", "cá ăn bọ gậy", "thay mình.", "Cách này", "dành cho", "người lười."]),
    ("T13", ["Bác Ba", "làm theo cả hai,", "cọ chum,", "đậy nắp khít,", "thả thêm cá.", "Mấy hôm sau", "mặt nước", "trong veo,", "nhà bác", "hết muỗi,", "nhà mình", "cũng thôi bị cắn."]),
    ("T14", ["Tí hỏi:", "Vậy cọ chum", "với thả cá,", "nhà nào", "cũng làm được,", "sao còn muỗi?", "Ông bảo", "tại người ta", "lười cả hai."]),
    ("T15", ["Bà cười:", "Chum nhà bạn,", "cọ hay thả cá?"]),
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
    (0.0, "HAI CHUM CẠNH NHAU", BLUE),
    (ch("mà nhà này", -0.05), "NHÀ NÀY KHÔNG MUỖI", GRN),
    (ch("nhà bên", -0.05), "NHÀ BÊN MUỖI ĐẦY", RED),
    (s("T2", -0.05), "MUỖI BAY SANG", ORG),
    (ch("nó bay sang", -0.05), "CẮN CẢ NHÀ MÌNH", RED),
    (s("T3", -0.05), "CU TÍ SANG SOI CHUM", BLUE),
    (ch("Bác than", -0.05), "BÁC BA THAN", GOLD),
    (s("T4", -0.05), "TÍ NHÌN KỸ", BLUE),
    (ch("đậy vênh", -0.05), "NẮP ĐẬY VÊNH", RED),
    (ch("hở một khe", -0.05), "KHE HỞ BẰNG NGÓN TAY", ORG),
    (s("T5", -0.05), "BÀ HAI NÓI", GOLD),
    (ch("Nắp không khít", -0.05), "NẮP PHẢI KHÍT", GRN),
    (s("T6", -0.05), "BÁC BA CHỈNH NẮP", BLUE),
    (ch("rồi đổ hết", -0.05), "ĐỔ NƯỚC CŨ", ORG),
    (ch("Tưởng thế", -0.05), "TƯỞNG LÀ SẠCH", GOLD),
    (s("T7", -0.05), "ÔNG TƯ QUỆT THÀNH CHUM", BLUE),
    (ch("Trứng muỗi", -0.05), "TRỨNG MUỖI BÁM THÀNH", RED),
    (s("T8", -0.05), "TRỨNG SỐNG MẤY THÁNG", ORG),
    (ch("gặp nước", -0.05), "GẶP NƯỚC LÀ NỞ", BLUE),
    (s("T9", -0.05), "PHẢI CỌ THÀNH CHUM", GRN),
    (ch("rồi mới", -0.05), "RỒI MỚI ĐỔ NƯỚC", BLUE),
    (s("T10", -0.05), "NHÀ MÌNH CỌ MỖI TUẦN", GRN),
    (s("T11", -0.05), "PHỦ LƯỚI THAY NẮP", GOLD),
    (s("T12", -0.05), "NGẠI CỌ THÌ THẢ CÁ", ORG),
    (s("T13", -0.05), "BÁC BA LÀM THEO", BLUE),
    (ch("Mấy hôm", -0.05), "MẤY HÔM SAU", GOLD),
    (ch("nhà bác", -0.05), "HẾT MUỖI", GRN),
    (s("T14", -0.05), "TÍ HỎI", BLUE),
    (ch("tại người ta", -0.05), "TẠI LƯỜI CẢ HAI", RED),
    (s("T15", -0.05), "CÒN NHÀ BẠN?", GOLD),
]


def bac_ba(pose):
    la, ra, ex = dc.POSES[pose]
    toc = '<path d="M60 128 Q58 84 100 82 Q142 84 140 128 Q124 100 100 100 Q76 100 60 128Z" fill="#241a17" stroke="#3b2a20" stroke-width="3.5" stroke-linejoin="round"/>'
    khan = '<path d="M64 196 Q100 216 136 196" fill="none" stroke="#f4f4f4" stroke-width="9" stroke-linecap="round"/>'
    g = dc.base("#3f8f6f", "#4a3a2c", "#2a2420", la, ra, ex, brow="#241a17")
    out = g + toc + khan
    return out + dc.think_arm("#3f8f6f") if pose == "suy_nghi" else out


def poses_markup():
    parts = []
    for key, draw in (("ba", dc.ba_hai), ("ti", dc.be_ti), ("ong", dc.ong_tu), ("bb", bac_ba)):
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

// ---------- đồ vật chum nước muỗi ----------
const TI=(p,pose,x,bob,fl)=>setCh(p,"ti","ti",pose,x,fl||1,bob);
const BB=(p,pose,x,bob,fl)=>setCh(p,"bb","bb",pose,x,fl||1,bob);
const many=(p,id,n,m)=>Array.from({length:n},(_,i)=>`<g id="${p}${id}${i}">${typeof m==="function"?m(i):m}</g>`).join("");
const bigX=()=>`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#e84a3a" stroke-width="22" stroke-linecap="round"/>`;
const okS=()=>`<circle r="52" fill="#2e9a3a" ${ST}/><path d="M-22 0L-6 18L24 -18" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const arrS=c=>`<path d="M-30 -20H10V-40L50 0L10 40V20H-30Z" fill="${c}" ${ST}/>`;
const rnY=(p,n)=>Array.from({length:n},(_,i)=>`<path id="${p}rn${i}" d="M0 0l-8 30" stroke="#dff3ff" stroke-width="5" stroke-linecap="round" opacity=".9"/>`).join("");
const rnAY=(p,n,t)=>{for(let i=0;i<n;i++){const ph=((t*1.6+i*0.137)%1);TF(p,"rn"+i,`translate(${(i*97)%760-20+ph*-30},${300+ph*800})`)}};
const Qm=(p,x,y,lt,t)=>TF(p,"q",scl(x,y,pop(lt,0.3,0.35),Math.sin(t*5)*8));
const CHB="M-82 -252Q-126 -212 -130 -132Q-130 -34 -86 0H86Q130 -34 130 -132Q126 -212 82 -252Z";
const wZ=y=>{y=-y;return y<=34?86+44*y/34:(y<=132?130:130-48*(y-132)/120)};
const larvaZ=()=>`<path d="M0 0q7 -9 14 0t14 0" fill="none" stroke="#3a2a24" stroke-width="5" stroke-linecap="round"/><circle r="6" fill="#3a2a24"/>`;
const eggZ=()=>`<ellipse rx="3.8" ry="6.4" fill="#201a18"/>`;
const lidZ=()=>`<ellipse rx="106" ry="16" fill="#a55a2c" ${ST}/><ellipse cy="-8" rx="94" ry="11" fill="#c98b52" ${ST}/><circle cy="-26" r="12" fill="#a55a2c" ${ST}/>`;
const meshZ=()=>{let o=`<ellipse rx="110" ry="19" fill="#fff" fill-opacity=".45" ${ST}/>`;for(let x=-96;x<=96;x+=16){const h=19*Math.sqrt(1-(x/110)*(x/110));o+=`<path d="M${x} ${-h}V${h}" stroke="#3b2a20" stroke-width="2"/>`}for(let y=-12;y<=12;y+=8){const w=110*Math.sqrt(1-(y/19)*(y/19));o+=`<path d="M${-w} ${y}H${w}" stroke="#3b2a20" stroke-width="2"/>`}return o};
const brushZ=()=>`<rect x="-6" y="-150" width="12" height="118" rx="5" fill="#8a5a3c" ${ST}/><rect x="-26" y="-40" width="52" height="42" rx="8" fill="#e0b070" ${ST}/><path d="M-17 -2v-30M-6 -2v-30M6 -2v-30M17 -2v-30" stroke="#a8743a" stroke-width="3"/>`;
const lensZ=r=>`<circle r="${r}" fill="#dff3ff" fill-opacity=".3" stroke="#3b2a20" stroke-width="18"/><circle r="${r}" fill="none" stroke="#c98b52" stroke-width="10"/><path d="M${r*0.72} ${r*0.72}L${r*1.5} ${r*1.5}" stroke="#3b2a20" stroke-width="26" stroke-linecap="round"/><path d="M${r*0.72} ${r*0.72}L${r*1.5} ${r*1.5}" stroke="#8a5a3c" stroke-width="16" stroke-linecap="round"/>`;
const bitZ=()=>`<circle r="9" fill="#e8553f" ${ST} stroke-width="3"/>`;
const bktZ=()=>`<path d="M-44 -50L-34 40H34L44 -50Z" fill="#6aa8d8" ${ST}/><ellipse cy="-50" rx="44" ry="11" fill="#9ad0f0" ${ST}/><path d="M-40 -52Q0 -118 40 -52" fill="none" stroke="#3b2a20" stroke-width="6"/>`;
const calZ=p=>`<rect x="-80" y="-90" width="160" height="150" rx="14" fill="#fff" ${ST}/><path d="M-80 -48V-76Q-80 -90 -66 -90H66Q80 -90 80 -76V-48Z" fill="#e84a3a" ${ST}/>`+txt(p+"cn",0,36,76,"#3b2a20","1",2);
const zzZ=(p)=>txt(p+"zz",0,0,80,"#fff","Z",10);
const fgZ=(p,id)=>`<g id="${p}${id}">${fishS("#ff9a3c")}</g>`;
// chum: k = mã nhóm, o = {lv nước, v bọ gậy, e trứng, f cá, mesh}
const chumZ=(p,k,o)=>{o=o||{};const lv=o.lv==null?210:o.lv;let s=`<clipPath id="${p}${k}cp"><path d="${CHB}"/></clipPath><path d="${CHB}" fill="#f1fafd"/><rect id="${p}${k}w" x="-140" y="${-lv}" width="280" height="${Math.max(0.01,lv)}" fill="#7fcdea" opacity=".92" clip-path="url(#${p}${k}cp)"/><path id="${p}${k}wl" d="M-140 ${-lv}h280" stroke="#e9fbff" stroke-width="5" clip-path="url(#${p}${k}cp)"/>`;
 s+=many(p,k+"v",o.v||0,i=>larvaZ());
 s+=Array.from({length:o.e||0},(_,i)=>{const y=-18-(i*29)%214,sd=i%2?1:-1,x=sd*(wZ(y)-9);return `<g id="${p}${k}e${i}" transform="translate(${x},${y}) rotate(${sd*(10+i%4*6)})">${eggZ()}</g>`}).join("");
 s+=many(p,k+"f",o.f||0,i=>fishS(i%2?"#ff9a3c":"#ffcf4a"));
 s+=`<path d="${CHB}" fill="none" stroke="#3b2a20" stroke-width="14" stroke-linejoin="round"/><path d="${CHB}" fill="none" stroke="#c98b52" stroke-width="7" stroke-linejoin="round"/><path d="M-100 -170Q-108 -120 -96 -76" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity=".7" fill="none"/><rect x="-96" y="-278" width="192" height="32" rx="12" fill="#c98b52" ${ST}/>`;
 s+=`<g id="${p}${k}l" transform="translate(0,-420) scale(.001)">${lidZ()}</g>`;
 if(o.mesh)s+=`<g id="${p}${k}m" transform="translate(0,-420) scale(.001)">${meshZ()}</g>`;
 return s};
const cz=(p,k,o)=>`<g id="${p}${k}">${chumZ(p,k,o)}</g>`;
const PL=(p,k,x,y,s,fl)=>TF(p,k,`translate(${x},${y}) scale(${(fl||1)*s},${s})`);
const lidA=(p,k,mode,u)=>{u=u==null?1:u;const g=$(p+k+"l");if(mode==="none"){g.setAttribute("transform","translate(0,-420) scale(.001)");return}
 if(mode==="ok")g.setAttribute("transform",`translate(0,${-278-(1-u)*70}) rotate(0)`);else g.setAttribute("transform",`translate(${36*u},${-282-24*u}) rotate(${17*u})`)};
const meshA=(p,k,u)=>{$(p+k+"m").setAttribute("transform",`translate(0,${-262-(1-u)*140}) scale(${Math.max(0.001,u>0?1:0.001)})`)};
const wvA=(p,k,lv)=>{const w=$(p+k+"w"),l=$(p+k+"wl");w.setAttribute("y",-lv);w.setAttribute("height",Math.max(0.01,lv));l.setAttribute("d",`M-140 ${-lv}h280`);l.setAttribute("opacity",lv>2?1:0)};
const lvA=(p,k,n,t,cnt,lvmax)=>{for(let i=0;i<n;i++){const s=clamp(cnt-i);const x=((i*67)%150)-75+Math.sin(t*2+i)*8,y=-44-((i*41)%(lvmax||130))+Math.sin(t*5+i*1.3)*5;TF(p,k+"v"+i,`translate(${x-14},${y}) rotate(${Math.sin(t*6+i)*28}) scale(${s*1.1})`)}};
const eA=(p,k,n,cnt)=>{for(let i=0;i<n;i++)OP(p,k+"e"+i,clamp(cnt-i))};
const fA=(p,k,n,t,cnt)=>{for(let i=0;i<n;i++){const cx=Math.sin(t*1.1+i*2.4)*62,cy=-110-i*22+Math.cos(t*1.7+i)*20,dir=Math.cos(t*1.1+i*2.4)>0?1:-1;TF(p,k+"f"+i,`translate(${cx},${cy}) scale(${dir*0.62*clamp(cnt-i)},${0.62*clamp(cnt-i)})`)}};
const mqA=(p,n,t,cx,cy,r,on)=>{for(let i=0;i<n;i++){const a=t*2.4+i*2.1;const x=cx+Math.cos(a)*r*(0.55+0.45*Math.sin(i*1.7)),y=cy+Math.sin(a*1.3+i)*r*0.5;const dir=Math.sin(a)>0?-1:1;TF(p,"mq"+i,`translate(${x},${y}) scale(${dir*1.1*clamp(on==null?1:on-i*0.15)},${1.1*clamp(on==null?1:on-i*0.15)}) rotate(${Math.sin(t*9+i)*10})`)}};
const calA=(p,id,x,y,s,num)=>{TF(p,id,`translate(${x},${y}) scale(${s})`);$(p+"cn").textContent=num};
const SCN=[];
// 0 HAI CHUM CẠNH NHAU
SCN[0]=p=>({b:()=>meadow(p,"rain",false)+cz(p,"c1",{lv:120,v:0})+cz(p,"c2",{lv:120,v:0})+rnY(p,14),
 a:(lt,d,t)=>{const u=pop(lt,0.1,0.45),w=Math.min(190,60+lt*34);PL(p,"c1",190,GY+14,1.05*u);PL(p,"c2",530,GY+14,1.05*u);wvA(p,"c1",w);wvA(p,"c2",w);lidA(p,"c1","none");lidA(p,"c2","none");rnAY(p,14,t)}});
// 1 NHÀ NÀY KHÔNG MUỖI
SCN[1]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200})+char(p,"ba")+`<g id="${p}ok">${okS()}</g>`+sparks(p,4),
 a:(lt,d,t)=>{PL(p,"c1",240,GY+14,1.2);lidA(p,"c1","none");wvA(p,"c1",200+Math.sin(t*3)*2);BA(p,"dung",560,idle(t),-1);TF(p,"ok",`translate(240,${GY-420}) scale(${pop(lt,0.5,0.35)})`);sparkA(p,4,lt,t,0.6,sparkPts);sun12(p,lt,t)}});
// 2 NHÀ BÊN MUỖI ĐẦY
SCN[2]=p=>({b:()=>meadow(p,"warm",true)+cz(p,"c1",{lv:200,v:9})+char(p,"bb")+many(p,"mq",8,mosqS)+`<g id="${p}x">${bigX()}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",240,GY+14,1.2);lidA(p,"c1","none");lvA(p,"c1",9,t,lt*6+1);mqA(p,8,t,250,GY-380,170,lt*3);BB(p,"ngac_nhien",560,idle(t)*2,-1);TF(p,"x",`translate(560,${GY-430}) scale(${pop(lt,0.6,0.3)})`);sun12(p,lt,t)}});
// 3 MUỖI BAY SANG
SCN[3]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:9})+cz(p,"c2",{lv:200})+many(p,"mq",6,mosqS)+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",580,GY+14,0.85);PL(p,"c2",140,GY+14,0.85);lidA(p,"c1","none");lidA(p,"c2","none");lvA(p,"c1",9,t,9,100);for(let i=0;i<6;i++){const ph=((lt*0.45+i*0.17)%1),x=560-ph*420,y=GY-300-Math.sin(ph*Math.PI)*170+Math.sin(t*8+i)*14;TF(p,"mq"+i,`translate(${x},${y}) scale(-1.2,1.2) rotate(${Math.sin(t*9+i)*10})`)}TF(p,"ar",`translate(360,${GY-130}) rotate(180) scale(1.3)`);sun12(p,lt,t)}});
// 4 CẮN CẢ NHÀ MÌNH
SCN[4]=p=>({b:()=>meadow(p,"day",true)+char(p,"ti")+char(p,"ba")+many(p,"mq",7,mosqS)+many(p,"bt",5,bitZ)+txt(p+"q",0,0,140,"#ff6a55","!",12),
 a:(lt,d,t)=>{TI(p,"ngac_nhien",190,idle(t)*2);BA(p,"ngac_nhien",520,idle(t)*2,-1);mqA(p,7,t,360,GY-330,230);const bp=[[185,GY-215],[205,GY-150],[515,GY-270],[535,GY-205],[500,GY-150]];bp.forEach((q,i)=>TF(p,"bt"+i,`translate(${q[0]},${q[1]}) scale(${pop(lt,0.5+i*0.4,0.3)})`));Qm(p,360,GY-520,lt,t);sun12(p,lt,t)}});
// 5 CU TÍ SANG SOI CHUM
SCN[5]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:4})+char(p,"ti"),
 a:(lt,d,t)=>{PL(p,"c1",540,GY+14,1.15);lidA(p,"c1","tilt",1);lvA(p,"c1",4,t,4,100);const u=ease(clamp(lt/(d*0.85)));TI(p,"chi_tay",90+u*250,-Math.abs(Math.sin(t*9))*10);sun12(p,lt,t)}});
// 6 BÁC BA THAN
SCN[6]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:4})+char(p,"bb")+char(p,"ti")+txt(p+"q",0,0,170,"#ffe36b","?",14),
 a:(lt,d,t)=>{PL(p,"c1",560,GY+14,1.1);lidA(p,"c1","tilt",1);lvA(p,"c1",4,t,4,100);BB(p,"chi_tay",150,idle(t));TI(p,"suy_nghi",330,idle(t),-1);Qm(p,150,GY-420,lt,t);sun12(p,lt,t)}});
// 7 TÍ NHÌN KỸ
SCN[7]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:5})+char(p,"ti")+`<g id="${p}ln">${lensZ(60)}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",470,GY+14,1.4);lidA(p,"c1","tilt",1);lvA(p,"c1",5,t,5,100);TI(p,"suy_nghi",150,idle(t));const u=ease(clamp(lt/(d*0.8)));TF(p,"ln",`translate(${290+u*80},${GY-300-u*120+Math.sin(t*4)*5}) scale(1.1)`);sun12(p,lt,t)}});
// 8 NẮP ĐẬY VÊNH
SCN[8]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:5})+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",360,GY+60,1.9);lvA(p,"c1",5,t,5,100);lidA(p,"c1","ok",1);const u=ease(clamp((lt-0.4)/0.5));lidA(p,"c1","tilt",u);TF(p,"ar",`translate(120,${GY-560}) rotate(-45) scale(${1.4*pop(lt,0.9,0.3)})`);sun12(p,lt,t)}});
// 9 KHE HỞ BẰNG NGÓN TAY
SCN[9]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:5})+many(p,"mq",1,mosqS)+`<g id="${p}fg"><rect x="-16" y="-84" width="32" height="100" rx="16" fill="#f2c9a0" ${ST}/><path d="M-6 -56h12M-6 -40h12" stroke="#3b2a20" stroke-width="2.5" opacity=".5"/></g>`,
 a:(lt,d,t)=>{PL(p,"c1",420,GY+60,1.9);lvA(p,"c1",5,t,5,100);lidA(p,"c1","tilt",1);const f=ease(clamp(lt/0.6));TF(p,"fg",`translate(${40+f*120},${GY-460}) rotate(90) scale(1.25)`);const u=clamp((lt-0.9)/1.6),u1=ease(clamp(u/0.5)),u2=ease(clamp((u-0.5)/0.5));const x=u<0.5?520-u1*(520-300):300-u2*20,y=u<0.5?GY-760+u1*(760-455):GY-455+u2*170;TF(p,"mq0",`translate(${x},${y}) scale(1.4) rotate(${Math.sin(t*9)*8+u2*70})`);sun12(p,lt,t)}});
// 10 BÀ HAI NÓI
SCN[10]=p=>({b:()=>meadow(p,"day",true)+char(p,"ba")+`<g id="${p}pl"><rect x="-150" y="-230" width="130" height="230" fill="#c98b52" ${ST}/><rect x="20" y="-230" width="130" height="230" fill="#c98b52" ${ST}/></g>`+many(p,"mq",1,mosqS),
 a:(lt,d,t)=>{BA(p,"chi_tay",150,idle(t));TF(p,"pl",`translate(520,${GY})`);const u=(lt*0.5)%1;TF(p,"mq0",`translate(${300+u*270},${GY-130+Math.sin(u*9)*10}) scale(${1.6-ease(clamp((u-0.4)/0.3))*0.5},${1.6-ease(clamp((u-0.4)/0.3))*0.5}) rotate(${Math.sin(t*9)*6})`);sun12(p,lt,t)}});
// 11 NẮP PHẢI KHÍT
SCN[11]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:4})+cz(p,"c2",{lv:200})+`<g id="${p}x">${bigX()}</g><g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",190,GY+14,0.95);PL(p,"c2",530,GY+14,0.95);lidA(p,"c1","tilt",1);lidA(p,"c2","ok",1);lvA(p,"c1",4,t,4,100);TF(p,"x",`translate(190,${GY-420}) scale(${pop(lt,0.4,0.3)})`);TF(p,"ok",`translate(530,${GY-420}) scale(${pop(lt,1.1,0.3)})`);sun12(p,lt,t)}});
// 12 BÁC BA CHỈNH NẮP
SCN[12]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:4})+char(p,"bb"),
 a:(lt,d,t)=>{PL(p,"c1",520,GY+14,1.2);lvA(p,"c1",4,t,4,100);const u=ease(clamp((lt-0.5)/0.7));lidA(p,"c1","tilt",1-u);if(u>=1)lidA(p,"c1","ok",1);BB(p,"chi_tay",230,idle(t)+Math.sin(t*10)*(u<1?3:0));sun12(p,lt,t)}});
// 13 ĐỔ NƯỚC CŨ
SCN[13]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}cw">${cz(p,"c1",{lv:200,v:4})}</g>`+char(p,"bb")+`<path id="${p}st" d="M0 0V300" stroke="#7fcdea" stroke-width="20" stroke-linecap="round" stroke-dasharray="46 26"/>`,
 a:(lt,d,t)=>{lidA(p,"c1","none");const u=ease(clamp((lt-0.2)/0.8));TF(p,"cw",`translate(560,${GY+14}) rotate(${-u*58},-100,0) scale(1.15)`);TF(p,"c1","");wvA(p,"c1",200-u*200+0);lvA(p,"c1",4,t,4*(1-u),100);TF(p,"st",`translate(${560-100-Math.cos(u*58*Math.PI/180)*0-120-u*40},${GY-150})`);$(p+"st").setAttribute("stroke-dashoffset",-t*220);$(p+"st").setAttribute("opacity",u>0.1&&u<1?1:0);BB(p,"chi_tay",150,idle(t));sun12(p,lt,t)}});
// 14 TƯỞNG LÀ SẠCH
SCN[14]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200})+char(p,"bb")+`<g id="${p}ok">${okS()}</g>`+sparks(p,4),
 a:(lt,d,t)=>{PL(p,"c1",500,GY+14,1.25);lidA(p,"c1","ok",1);BB(p,"dung",180,idle(t));TF(p,"ok",`translate(180,${GY-420}) scale(${pop(lt,0.3,0.35)})`);sparkA(p,4,lt,t,0.4,sparkPts);sun12(p,lt,t)}});
// 15 ÔNG TƯ QUỆT THÀNH CHUM
SCN[15]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,e:22})+char(p,"ong")+`<g id="${p}hd"><circle r="20" fill="#f2c9a0" ${ST}/></g>`,
 a:(lt,d,t)=>{PL(p,"c1",490,GY+30,1.45);lidA(p,"c1","none");eA(p,"c1",22,lt*5-2);ONG(p,"chi_tay",150,idle(t));const u=((lt*0.7)%1),y=-60-u*160;TF(p,"hd",`translate(${490-(wZ(y)-14)*1.45},${GY+30+y*1.45})`);sun12(p,lt,t)}});
// 16 TRỨNG MUỖI BÁM THÀNH
SCN[16]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}lz"><circle r="230" fill="#e9c58a" ${ST} stroke-width="12"/>${many(p,"eg",16,i=>`<ellipse rx="15" ry="25" fill="#201a18" ${ST}/><ellipse cx="-4" cy="-8" rx="4" ry="7" fill="#fff" opacity=".4"/>`)}</g>`+`<g id="${p}gl">${lensZ(1)}</g>`,
 a:(lt,d,t)=>{TF(p,"lz",`translate(360,${GY-380}) scale(${pop(lt,0.05,0.4)})`);for(let i=0;i<16;i++){const x=((i*83)%380)-190,y=((i*61)%340)-170;TF(p,"eg"+i,`translate(${x},${y}) rotate(${(i%5-2)*14}) scale(${pop(lt,0.3+i*0.12,0.3)})`)}TF(p,"gl","translate(0,0) scale(0.001)");sun12(p,lt,t)}});
// 17 TRỨNG SỐNG MẤY THÁNG
SCN[17]=p=>({b:()=>meadow(p,"warm",true)+cz(p,"c1",{lv:0,e:22})+`<g id="${p}cal">${calZ(p)}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",360,GY+30,1.45);lidA(p,"c1","none");eA(p,"c1",22,30);const m=1+Math.floor(lt*1.1);calA(p,"cal",580,GY-560,1.1+Math.sin(t*10)*0.02,m>9?9:m);sun12(p,lt,t)}});
// 18 GẶP NƯỚC LÀ NỞ
SCN[18]=p=>({b:()=>meadow(p,"rain",false)+cz(p,"c1",{lv:0,e:22,v:10})+rnY(p,14),
 a:(lt,d,t)=>{PL(p,"c1",360,GY+30,1.45);lidA(p,"c1","none");const w=ease(clamp(lt/(d*0.7)))*205;wvA(p,"c1",w);eA(p,"c1",22,30*(1-ease(clamp((lt-d*0.45)/(d*0.4)))));lvA(p,"c1",10,t,clamp((lt-d*0.5)/(d*0.4))*10,110);rnAY(p,14,t)}});
// 19 PHẢI CỌ THÀNH CHUM
SCN[19]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:0,e:22})+char(p,"ong")+`<g id="${p}br">${brushZ()}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",490,GY+30,1.45);lidA(p,"c1","none");const k=(Math.sin(t*5)+1)/2,y=-60-k*150;eA(p,"c1",22,22-clamp((lt-0.4)/(d*0.8))*22);TF(p,"br",`translate(${490-(wZ(y)-30)*1.45},${GY+30+y*1.45}) rotate(${-30+k*8}) scale(1.3)`);ONG(p,"chi_tay",150,idle(t));sun12(p,lt,t)}});
// 20 RỒI MỚI ĐỔ NƯỚC
SCN[20]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:0})+`<g id="${p}bk">${bktZ()}</g><path id="${p}st" d="M0 0V200" stroke="#7fcdea" stroke-width="18" stroke-linecap="round" stroke-dasharray="40 22"/>`+`<g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",360,GY+30,1.45);lidA(p,"c1","none");const w=ease(clamp(lt/(d*0.8)))*205;wvA(p,"c1",w);TF(p,"bk",`translate(${470},${GY-570}) rotate(-50) scale(1.3)`);TF(p,"st",`translate(${402},${GY-520+(w>5?0:0)})`);$(p+"st").setAttribute("stroke-dasharray","40 22");$(p+"st").setAttribute("stroke-dashoffset",-t*200);$(p+"st").setAttribute("d",`M0 0V${Math.max(40,GY+30-w*1.45-(GY-520))}`);OP(p,"st",w<204?1:0);TF(p,"ok",`translate(120,${GY-320}) scale(${pop(lt,d*0.8,0.3)})`);sun12(p,lt,t)}});
// 21 NHÀ MÌNH CỌ MỖI TUẦN
SCN[21]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200})+char(p,"ba")+char(p,"ong")+`<g id="${p}cal">${calZ(p)}</g><g id="${p}br">${brushZ()}</g>`+`<g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",360,GY+14,1.2);lidA(p,"c1","ok",1);BA(p,"dung",120,idle(t));ONG(p,"chi_tay",600,idle(t),-1);const wk=1+Math.floor(lt*0.9);calA(p,"cal",130,GY-520,0.85+Math.sin(t*9)*0.02,"T"+(wk>4?4:wk));TF(p,"br",`translate(250,${GY-160+Math.sin(t*6)*20}) rotate(${Math.sin(t*6)*15}) scale(.9)`);TF(p,"ok",`translate(560,${GY-480}) scale(${pop(lt,1.0,0.3)})`);sun12(p,lt,t)}});
// 22 PHỦ LƯỚI THAY NẮP
SCN[22]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,mesh:true})+many(p,"mq",3,mosqS)+char(p,"ong"),
 a:(lt,d,t)=>{PL(p,"c1",470,GY+14,1.3);lidA(p,"c1","none");meshA(p,"c1",ease(clamp((lt-0.2)/0.8)));ONG(p,"chi_tay",140,idle(t));for(let i=0;i<3;i++){const ph=((lt*0.8+i*0.33)%1),bnc=Math.sin(ph*Math.PI);TF(p,"mq"+i,`translate(${470-140+i*140},${GY-560-bnc*80+Math.sin(t*9+i)*10}) scale(${i%2?-1.1:1.1},1.1) rotate(${Math.sin(t*9+i)*12})`)}sun12(p,lt,t)}});
// 23 NGẠI CỌ THÌ THẢ CÁ
SCN[23]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200,v:6,f:3})+char(p,"ba"),
 a:(lt,d,t)=>{PL(p,"c1",510,GY+14,1.3);lidA(p,"c1","none");lvA(p,"c1",6,t,6-clamp((lt-1.2)/(d*0.6))*6,110);fA(p,"c1",3,t,lt*1.5);BA(p,"chi_tay",170,idle(t));sun12(p,lt,t)}});
// 24 BÁC BA LÀM THEO
SCN[24]=p=>({b:()=>meadow(p,"day",true)+char(p,"bb")+cz(p,"c1",{lv:200,f:2})+`<g id="${p}i0"><circle r="56" fill="#fff" ${ST}/><g transform="translate(0,16) scale(.55)">${brushZ()}</g></g><g id="${p}i1"><circle r="56" fill="#fff" ${ST}/><g transform="translate(0,12) scale(.5)">${lidZ()}</g></g><g id="${p}i2"><circle r="56" fill="#fff" ${ST}/><g transform="scale(.9)">${fishS("#ff9a3c")}</g></g>`+many(p,"ok",3,()=>`<g transform="scale(.5)">${okS()}</g>`),
 a:(lt,d,t)=>{PL(p,"c1",540,GY+14,1.1);lidA(p,"c1","ok",1);fA(p,"c1",2,t,2);BB(p,"dung",170,idle(t));for(let i=0;i<3;i++){const u=pop(lt,0.3+i*0.9,0.35);TF(p,"i"+i,`translate(${130+i*150},${GY-500}) scale(${u})`);TF(p,"ok"+i,`translate(${160+i*150},${GY-540}) scale(${pop(lt,0.6+i*0.9,0.3)})`)}sun12(p,lt,t)}});
// 25 MẤY HÔM SAU
SCN[25]=p=>({b:()=>meadow(p,"warm",true)+cz(p,"c1",{lv:200})+`<g id="${p}cal">${calZ(p)}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",360,GY+14,1.3);lidA(p,"c1","ok",1);const dn=2+Math.floor(lt*1.4);calA(p,"cal",580,GY-560,1.1+Math.sin(t*10)*0.02,dn>6?6:dn);sun12(p,lt,t)}});
// 26 HẾT MUỖI
SCN[26]=p=>({b:()=>meadow(p,"day",true)+cz(p,"c1",{lv:200})+cz(p,"c2",{lv:200})+char(p,"bb")+`<g id="${p}ok1">${okS()}</g><g id="${p}ok2">${okS()}</g>`+sparks(p,4),
 a:(lt,d,t)=>{PL(p,"c1",160,GY+14,0.8);PL(p,"c2",620,GY+14,0.8);lidA(p,"c1","ok",1);lidA(p,"c2","ok",1);BB(p,"chi_tay",390,idle(t));TF(p,"ok1",`translate(160,${GY-350}) scale(${pop(lt,0.3,0.3)})`);TF(p,"ok2",`translate(620,${GY-350}) scale(${pop(lt,0.9,0.3)})`);sparkA(p,4,lt,t,0.5,sparkPts);sun12(p,lt,t)}});
// 27 TÍ HỎI
SCN[27]=p=>({b:()=>meadow(p,"day",true)+char(p,"ti")+char(p,"ong")+char(p,"ba")+txt(p+"q",0,0,170,"#ffe36b","?",14),
 a:(lt,d,t)=>{TI(p,"suy_nghi",150,idle(t));ONG(p,"dung",360,idle(t,1));BA(p,"dung",580,idle(t,2),-1);Qm(p,150,GY-380,lt,t);sun12(p,lt,t)}});
// 28 TẠI LƯỜI CẢ HAI
SCN[28]=p=>({b:()=>meadow(p,"warm",true)+cz(p,"c1",{lv:200,v:9})+`<g id="${p}lid">${lidZ()}</g><g id="${p}br">${brushZ()}</g>`+char(p,"bb")+many(p,"mq",5,mosqS)+`<g id="${p}z">${zzZ(p)}</g>`,
 a:(lt,d,t)=>{PL(p,"c1",520,GY+14,1.15);lidA(p,"c1","none");lvA(p,"c1",9,t,9,100);TF(p,"lid",`translate(330,${GY-10}) rotate(8) scale(.8)`);TF(p,"br",`translate(270,${GY-4}) rotate(80) scale(.9)`);BB(p,"ngu_gat",170,idle(t));mqA(p,5,t,420,GY-420,200);TF(p,"z",`translate(${200+Math.sin(t*2)*10},${GY-360-((t*40)%80)}) scale(${0.8+Math.sin(t*3)*0.1})`);sun12(p,lt,t)}});
// 29 CÒN NHÀ BẠN
SCN[29]=p=>({b:()=>meadow(p,"day",true)+char(p,"ba")+char(p,"ti")+`<g id="${p}i0"><circle r="90" fill="#fff" ${ST}/><g transform="translate(0,34) scale(.9)">${brushZ()}</g></g><g id="${p}i1"><circle r="90" fill="#fff" ${ST}/><g transform="scale(1.5)">${fishS("#ff9a3c")}</g></g>`+txt(p+"q",0,0,170,"#ffe36b","?",14),
 a:(lt,d,t)=>{BA(p,"chi_tay",120,idle(t));TI(p,"chi_tay",600,idle(t),-1);TF(p,"i0",`translate(250,${GY-560}) scale(${pop(lt,0.4,0.4)*(1+Math.sin(t*4)*0.04)})`);TF(p,"i1",`translate(470,${GY-560}) scale(${pop(lt,0.9,0.4)*(1+Math.sin(t*4+1.5)*0.04)})`);Qm(p,360,GY-330,lt,t);sun12(p,lt,t)}});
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
    html_path = os.path.abspath(os.path.join(OUT, "tap36.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap36_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20270107 - Chum nước và muỗi")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap36.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
