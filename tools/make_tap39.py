#!/usr/bin/env python3
"""Tập 39 "Nếp Nhà Xưa": ông Tư lạc rừng, lọc nước bằng ống tre (giọng Hải Đăng) (~46 giây, 9:16, giọng Thiện Minh bản F).

Kiểu nhiều cảnh như video mẫu: mỗi cụm lời là MỘT CẢNH MỚI toàn khung (đổi nền, đổi góc, nhân vật làm động tác),
chỉ có chữ tiêu đề to + phụ đề, không có thẻ thông tin đè lên. Cắt thẳng giữa các cảnh.

Chạy: python3 tools/make_tap39.py          → docs/scenes/tap39/tap39.mp4 (+ tap39.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap39.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap39/voice/T1..T15.wav. Nhân vật lấy từ draw_characters.py.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap39")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Cả năm", "ông Tư", "không thả", "con cá nào", "xuống đìa.", "Vậy mà", "giáp Tết,", "tát lên", "đầy cá."]),
    ("T2", ["Cu Tí hỏi:", "Cá ở đâu", "ra vậy ông?"]),
    ("T3", ["Ông Tư nói:", "Đìa là", "cái ao sâu", "ông đào", "giữa ruộng.", "Mùa nước lên,", "cá theo nước", "vô ruộng", "ăn no nê."]),
    ("T4", ["Bà Hai nói:", "Tới mùa khô", "ruộng cạn dần,", "cá hết chỗ bơi,", "tự dồn xuống đìa.", "Mình khỏi đi", "rượt con nào."]),
    ("T5", ["Ông Tư nói:", "Nhưng đìa", "trống trơn", "thì cá sợ.", "Nhiều nhà", "thả nhánh cây,", "đục bình xuống", "làm chà", "cho cá", "chui vô núp."]),
    ("T6", ["Có cá", "thì phải giữ.", "Đêm nào", "ông cũng", "ra chòi", "ngủ canh đìa."]),
    ("T7", ["Giáp Tết,", "cả nhà", "rủ nhau", "tát đìa.", "Hồi xưa", "hai người", "một cây gàu,", "giờ có máy bơm,", "nửa ngày", "là cạn."]),
    ("T8", ["Nước cạn dần,", "cá quậy", "đùng đùng.", "Riêng cá lóc", "khôn lắm,", "nghe kể", "nó lủi xuống bùn", "trốn mất."]),
    ("T9", ["Ông cột", "bó rơm", "thiệt bự,", "lăn ngang đìa.", "Cá bị lùa", "dồn hết", "vô một góc."]),
    ("T10", ["Cá lớn", "thì chủ đìa", "bắt trước.", "Xong ông", "hô một tiếng,", "cả xóm", "ùa xuống bắt", "phần còn lại."]),
    ("T11", ["Cá lóc", "đem vùi rơm,", "nướng trui", "ngay trên bờ.", "Ăn không hết", "thì làm khô,", "làm mắm", "để dành", "qua Tết."]),
    ("T12", ["Bà Hai nhắc:", "Bắt hết thì", "năm sau", "lấy gì ăn?", "Ông chừa", "cá nhỏ lại,", "thả xuống đìa", "chờ nước lên."]),
    ("T13", ["Tí tính nhẩm:", "Vậy ông", "khỏi tốn đồng nào", "mua cá giống!", "Ông Tư cười:", "Không tốn tiền cá,", "nhưng tốn công", "đào đìa,", "thức đêm", "canh đìa,", "tốn xăng", "chạy máy bơm.", "Không có gì", "cho không", "đâu con."]),
    ("T14", ["Năm sau", "nước lại lên,", "cá lại", "theo nước", "vô ruộng,", "vòng này", "lại bắt đầu."]),
    ("T15", ["Chủ đìa", "bắt cá lớn trước,", "rồi cả xóm", "bắt phần còn lại.", "Bạn thấy vậy", "có công bằng không?"]),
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
    (0.0, "ĐÌA: KHÔNG THẢ CÁ", BLUE),
    (ch("Vậy mà", -0.05), "GIÁP TẾT ĐẦY CÁ", GRN),
    (s("T2", -0.05), "CU TÍ HỎI", GOLD),
    (s("T3", -0.05), "ĐÌA LÀ AO SÂU", BLUE),
    (ch("Mùa nước lên", -0.05), "CÁ THEO NƯỚC VÔ RUỘNG", GRN),
    (s("T4", -0.05), "MÙA KHÔ RUỘNG CẠN", ORG),
    (ch("tự dồn", -0.05), "CÁ DỒN XUỐNG ĐÌA", BLUE),
    (s("T5", -0.05), "ĐÌA TRỐNG: CÁ SỢ", RED),
    (ch("làm chà", -0.05), "THẢ CHÀ CHO CÁ NÚP", GRN),
    (s("T6", -0.05), "CÓ CÁ PHẢI GIỮ", GOLD),
    (ch("ra chòi", -0.05), "NGỦ CANH ĐÌA", BLUE),
    (s("T7", -0.05), "TÁT ĐÌA", ORG),
    (ch("giờ có", -0.05), "MÁY BƠM: NỬA NGÀY", GOLD),
    (s("T8", -0.05), "CÁ QUẬY ĐÙNG ĐÙNG", ORG),
    (ch("nó lủi", -0.05), "CÁ LÓC LỦI BÙN", RED),
    (s("T9", -0.05), "CỘT BÓ RƠM", GOLD),
    (ch("Cá bị lùa", -0.05), "LÙA CÁ VÀO GÓC", BLUE),
    (s("T10", -0.05), "CÁ LỚN: CHỦ ĐÌA BẮT", GRN),
    (ch("cả xóm", -0.05), "CẢ XÓM ÙA XUỐNG", ORG),
    (s("T11", -0.05), "NƯỚNG TRUI NGAY TRÊN BỜ", ORG),
    (ch("Ăn không hết", -0.05), "LÀM KHÔ, LÀM MẮM", GOLD),
    (s("T12", -0.05), "BẮT HẾT THÌ SAO?", RED),
    (ch("Ông chừa", -0.05), "CHỪA CÁ NHỎ LẠI", GRN),
    (s("T13", -0.05), "TÍ TÍNH NHẨM", GOLD),
    (ch("Ông Tư cười", -0.05), "ÔNG TƯ CƯỜI", BLUE),
    (ch("nhưng tốn", -0.05), "TỐN CÔNG, THỨC ĐÊM, TỐN XĂNG", RED),
    (ch("Không có gì", -0.05), "KHÔNG CÓ GÌ CHO KHÔNG", ORG),
    (s("T14", -0.05), "NĂM SAU, VÒNG LẠI BẮT ĐẦU", GRN),
    (s("T15", -0.05), "CÓ CÔNG BẰNG KHÔNG?", BLUE),
    (ch("Bạn thấy vậy", -0.05), "AI BẮT ĐƯỢC, NẤY ĂN?", GOLD),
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

// ---------- đồ vật tát đìa ----------
const TI=(p,pose,x,bob,fl)=>setCh(p,"ti","ti",pose,x,fl||1,bob);
const many=(p,id,n,m)=>Array.from({length:n},(_,i)=>`<g id="${p}${id}${i}">${typeof m==="function"?m(i):m}</g>`).join("");
const bigX=()=>`<path d="M-60 -60L60 60M60 -60L-60 60" stroke="#e84a3a" stroke-width="22" stroke-linecap="round"/>`;
const okS=()=>`<circle r="52" fill="#2e9a3a" ${ST}/><path d="M-22 0L-6 18L24 -18" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const arrS=c=>`<path d="M-30 -20H10V-40L50 0L10 40V20H-30Z" fill="${c}" ${ST}/>`;
const Qm=(p,x,y,lt,t)=>TF(p,"q",scl(x,y,pop(lt,0.3,0.35),Math.sin(t*5)*8));
const PS=(p,id,x,y,s,r)=>TF(p,id,`translate(${x},${y}) rotate(${r||0}) scale(${s})`);
const bubbleZ=(p,id,inner)=>`<g id="${p}${id}"><circle r="88" fill="#fff" ${ST}/><circle cx="-60" cy="84" r="14" fill="#fff" ${ST}/><circle cx="-84" cy="112" r="8" fill="#fff" ${ST}/>${inner}</g>`;
const sourZ=()=>`<circle r="50" fill="#ffe36b" ${ST}/><path d="M-26 -12L-10 -8M26 -12L10 -8" stroke="#3b2a20" stroke-width="5" stroke-linecap="round"/><path d="M-22 22Q-11 8 0 22Q11 8 22 22" stroke="#3b2a20" stroke-width="5" fill="none" stroke-linecap="round"/>`;
const DP=250,DPATH=`M170 0Q170 190 270 ${DP}H540Q670 190 670 0Z`;
const diaZ=p=>`<g transform="translate(0,${GY})"><clipPath id="${p}dcp"><path d="${DPATH}"/></clipPath><path d="${DPATH}" fill="#4a3220"/><g clip-path="url(#${p}dcp)"><rect id="${p}dm" x="160" y="${DP-34}" width="520" height="34" fill="#6a4a2a"/><rect id="${p}dw" x="160" y="0" width="520" height="${DP}" fill="#5cc0ea" opacity=".9"/><path id="${p}dwl" d="M160 0h520" stroke="#e9fbff" stroke-width="6"/></g><path d="${DPATH}" fill="none" stroke="#3b2a20" stroke-width="8" stroke-linecap="round"/></g>`;
const diaA=(p,lv)=>{const h=DP*lv;$(p+"dw").setAttribute("y",DP-h);$(p+"dw").setAttribute("height",Math.max(0.01,h));$(p+"dwl").setAttribute("d",`M160 ${DP-h}h520`);$(p+"dwl").setAttribute("opacity",lv>0.02?1:0)};
const swim=(p,n,t,x0,x1,y0,y1,s,sp)=>{for(let i=0;i<n;i++){const w=t*sp*(0.6+i*0.13)+i*2.1,x=x0+(x1-x0)*(0.5+0.5*Math.sin(w)),y=y0+(y1-y0)*(0.5+0.5*Math.sin(t*0.9+i*1.7));FS(p,"fi"+i,x,y,s,Math.cos(w)>=0?1:-1,Math.sin(w*2)*6)}};
const luaZ=c=>`<path d="M0 0Q-8 -60 6 -110" stroke="${c}" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M6 -110q12 -16 26 -8q-10 16 -26 8z" fill="#e6b830" ${ST} stroke-width="3"/>`;
const bomZ=()=>`<rect x="-60" y="-70" width="120" height="70" rx="10" fill="#d9503f" ${ST}/><rect x="-42" y="-102" width="42" height="32" rx="6" fill="#8a96a0" ${ST}/><circle cx="26" cy="-36" r="17" fill="#3b2a20"/><circle cx="26" cy="-36" r="6" fill="#8a96a0"/>`;
const chaZ=()=>`<g ${ST} stroke-width="5" fill="none"><path d="M0 0L-30 -110M0 0L10 -130M0 0L36 -100M0 0L-54 -70M0 0L58 -62" stroke="#7a4a2a" stroke-width="8"/><path d="M-30 -110L-48 -130M-30 -110L-14 -134M10 -130L-2 -156M36 -100L56 -120M58 -62L84 -78" stroke="#8a5a3a" stroke-width="6"/></g>`;
const bundleHZ=()=>`<g transform="rotate(90)">${bundleS()}</g>`;
const chonZ=()=>`<rect x="-110" y="-136" width="220" height="16" rx="4" fill="#a8743a" ${ST}/><rect x="-100" y="-120" width="14" height="120" fill="#a8743a" ${ST}/><rect x="86" y="-120" width="14" height="120" fill="#a8743a" ${ST}/><rect x="-100" y="-300" width="12" height="164" fill="#a8743a" ${ST}/><rect x="88" y="-300" width="12" height="164" fill="#a8743a" ${ST}/><polygon points="-150,-296 0,-390 150,-296" fill="#d6a64a" ${ST}/>`;
const fireZ=()=>`<path d="M-60 0Q-50 -36 -10 -34Q0 -60 14 -34Q50 -36 60 0Z" fill="#e6b830" ${ST}/><g id="__FP__fl"><path d="M0 0Q-50 -30 0 -100Q50 -30 0 0Z" fill="#ff9a2e" ${ST}/><path d="M0 -4Q-24 -24 0 -62Q24 -24 0 -4Z" fill="#ffe36b"/></g>`;
const stickFish=()=>`<path d="M-120 24L130 -30" stroke="#8a5a3c" stroke-width="9" stroke-linecap="round"/><g transform="translate(10,-4) rotate(-12) scale(1.1)">${fishS("#6a5a3a")}</g>`;
const moonZ=()=>`<circle r="46" fill="#fff6c8" ${ST}/><circle cx="-14" cy="-10" r="8" fill="#e8dca0"/><circle cx="12" cy="14" r="6" fill="#e8dca0"/>`;
const SCN=[];
// 0 ĐÌA: KHÔNG THẢ CÁ
SCN[0]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+`<g id="${p}fx">${fishS("#f4a14a")}</g><g id="${p}x">${bigX()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{diaA(p,1);ONG(p,"chi_tay",90,idle(t));PS(p,"fx",300,GY-330,1.9*pop(lt,0.3,0.3),Math.sin(t*3)*6);PS(p,"x",300,GY-330,pop(lt,0.9,0.3)*1.6);sun12(p,lt,t)}});
// 1 GIÁP TẾT ĐẦY CÁ
SCN[1]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+fishG(p,9,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+char(p,"ong")+sparks(p,4),
 a:(lt,d,t)=>{diaA(p,0.42);ONG(p,"ngac_nhien",90,idle(t)*2);swim(p,9,t,230,610,GY+160,GY+230,0.7,1.6);sparkA(p,4,lt,t,0.8,sparkPts);sun12(p,lt,t)}});
// 2 CU TÍ HỎI
SCN[2]=p=>({b:()=>meadow(p,"day",true)+char(p,"ti")+bubbleZ(p,"bu",`<g transform="scale(1.9)">${fishS("#f4a14a")}</g>`)+txt(p+"q",0,0,150,"#ffe36b","?",14),
 a:(lt,d,t)=>{TI(p,"suy_nghi",190,idle(t));PS(p,"bu",260,GY-480,pop(lt,0.3,0.4));Qm(p,430,GY-450,lt,t);sun12(p,lt,t)}});
// 3 ĐÌA LÀ AO SÂU
SCN[3]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+char(p,"ong")+`<g id="${p}ar">${arrS("#2e7ad0")}</g>`,
 a:(lt,d,t)=>{diaA(p,1);ONG(p,"chi_tay",90,idle(t));PS(p,"ar",420,GY+100+Math.sin(t*5)*10,1.5,90);sun12(p,lt,t)}});
// 4 MÙA NƯỚC LÊN
SCN[4]=p=>({b:()=>meadow(p,"rain",true)+many(p,"lu",9,()=>luaZ("#7cc254"))+`<rect id="${p}fw" x="0" y="${GY-70}" width="720" height="70" fill="#5cc0ea" opacity=".7"/>`+diaZ(p)+fishG(p,5,i=>["#f4a14a","#7ec8e3"][i%2])+rainS(p,14),
 a:(lt,d,t)=>{diaA(p,1);for(let i=0;i<9;i++)PS(p,"lu"+i,40+i*80,GY+6,1);const u=ease(clamp(lt/(d*0.7)));$(p+"fw").setAttribute("y",GY-20-50*u);$(p+"fw").setAttribute("height",20+50*u);swim(p,5,t,60,660,GY-52+(1-u)*30,GY-14,0.5,1.4);rainA(p,14,t);sun12(p,lt,t)}});
// 5 MÙA KHÔ RUỘNG CẠN
SCN[5]=p=>({b:()=>meadow(p,"warm",true)+many(p,"lu",9,()=>luaZ("#d8b84a"))+`<rect id="${p}fw" x="0" y="${GY-70}" width="720" height="70" fill="#5cc0ea" opacity=".7"/>`+diaZ(p)+fishG(p,4,"#f4a14a")+char(p,"ba"),
 a:(lt,d,t)=>{diaA(p,1);for(let i=0;i<9;i++)PS(p,"lu"+i,40+i*80,GY+6,1);const u=ease(clamp(lt/(d*0.9)));$(p+"fw").setAttribute("y",GY-70+62*u);$(p+"fw").setAttribute("height",70-62*u);swim(p,4,t,200,640,GY-50+40*u,GY-12,0.5,1.2);BA(p,"chi_tay",70,idle(t));sun12(p,lt,t)}});
// 6 CÁ DỒN XUỐNG ĐÌA
SCN[6]=p=>({b:()=>meadow(p,"warm",true)+diaZ(p)+fishG(p,6,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+char(p,"ba")+`<g id="${p}ar">${arrS("#e84a3a")}</g>`,
 a:(lt,d,t)=>{diaA(p,0.8);BA(p,"chi_tay",70,idle(t));for(let i=0;i<6;i++){const u=ease(clamp((lt-0.2-i*0.18)/1.1));const sx=190+i*34,sy=GY-26,ex=260+i*60,ey=GY+110+((i*37)%80);FS(p,"fi"+i,sx+(ex-sx)*u,sy+(ey-sy)*u-Math.sin(u*Math.PI)*50,0.55,1,u*25)}PS(p,"ar",420,GY-170+Math.sin(t*5)*8,1.2,90);sun12(p,lt,t)}});
// 7 ĐÌA TRỐNG CÁ SỢ
SCN[7]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+fishG(p,1,"#f4a14a")+char(p,"ong")+txt(p+"q",0,0,150,"#ff6a55","!",14),
 a:(lt,d,t)=>{diaA(p,1);ONG(p,"chi_tay",90,idle(t));FS(p,"fi0",330+Math.sin(t*2)*20,GY+195,0.7,1,Math.sin(t*3)*8);TF(p,"q",scl(330,GY+120,pop(lt,0.4,0.3),Math.sin(t*9)*8));sun12(p,lt,t)}});
// 8 LÀM CHÀ CHO CÁ NÚP
SCN[8]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+many(p,"ch",3,chaZ)+fishG(p,4,i=>["#f4a14a","#7ec8e3"][i%2])+char(p,"ong")+`<g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{diaA(p,1);ONG(p,"chi_tay",90,idle(t));for(let i=0;i<3;i++){const u=ease(clamp((lt-0.2-i*0.4)/0.7));PS(p,"ch"+i,300+i*130,GY-260+u*(DP-30+260-60),0.9+(i%2)*0.1)}for(let i=0;i<4;i++){const cx=300+(i%3)*130;FS(p,"fi"+i,cx-40+Math.sin(t*2+i)*30,GY+150+Math.sin(t*1.6+i)*30,0.5,Math.cos(t*2+i)>0?1:-1,0)}PS(p,"ok",600,GY-300,pop(lt,d*0.75,0.3));sun12(p,lt,t)}});
// 9 CÓ CÁ PHẢI GIỮ
SCN[9]=p=>({b:()=>meadow(p,"warm",true)+diaZ(p)+fishG(p,7,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+char(p,"ong")+`<g id="${p}sh">${shieldS(p)}</g>`,
 a:(lt,d,t)=>{diaA(p,0.85);ONG(p,"dung",90,idle(t));swim(p,7,t,230,620,GY+90,GY+200,0.6,1.5);PS(p,"sh",440,GY-300,1.5*pop(lt,0.4,0.4));sun12(p,lt,t)}});
// 10 NGỦ CANH ĐÌA
SCN[10]=p=>({b:()=>meadow(p,"dark",false)+`<g id="${p}mn">${moonZ()}</g>`+diaZ(p)+`<g id="${p}ch">${chonZ()}</g>`+char(p,"ong")+many(p,"zz",3,i=>`<text font-size="${54-i*8}" font-weight="900" fill="#fff" stroke="#3b2a20" stroke-width="6" paint-order="stroke">z</text>`),
 a:(lt,d,t)=>{diaA(p,1);PS(p,"mn",120,300,1.2);PS(p,"ch",150,GY,1.1);ONG(p,"ngu_gat",150,-150+idle(t)*0.5);for(let i=0;i<3;i++){const ph=((t*0.5+i/3)%1);PS(p,"zz"+i,190+i*26,GY-360-ph*120,1);OP(p,"zz"+i,Math.sin(ph*Math.PI))}}});
// 11 TÁT ĐÌA
SCN[11]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+char(p,"ong")+char(p,"ba")+many(p,"bk",2,()=>bucketS("#8a96a0"))+many(p,"dr",6,()=>`<circle r="7" fill="#5cc0ea" ${ST} stroke-width="3"/>`),
 a:(lt,d,t)=>{diaA(p,0.9-0.22*clamp(lt/d));ONG(p,"chi_tay",20,idle(t));BA(p,"chi_tay",200,idle(t,1),-1);for(let i=0;i<2;i++){const ph=((t*0.7+i*0.5)%1);PS(p,"bk"+i,380-ph*230,GY+30-Math.sin(ph*Math.PI)*210,1.6,-Math.sin(ph*Math.PI)*25*(ph>0.5?1:0.3))}for(let i=0;i<6;i++){const ph=((t*0.7+i/6)%1);PS(p,"dr"+i,150-ph*120,GY-130+ph*140,1);OP(p,"dr"+i,ph>0.45?Math.sin((ph-0.45)/0.55*Math.PI):0)}sun12(p,lt,t)}});
// 12 MÁY BƠM: NỬA NGÀY
SCN[12]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+`<g id="${p}bm">${bomZ()}</g><path d="M150 ${GY-30}Q220 ${GY-80} 330 ${GY+20}" fill="none" stroke="#2f6a8a" stroke-width="18" stroke-linecap="round"/>`+many(p,"dr",6,()=>`<circle r="8" fill="#5cc0ea" ${ST} stroke-width="3"/>`)+puffs(p,4)+txt(p+"hl",0,0,64,"#fff","NỬA NGÀY",9),
 a:(lt,d,t)=>{diaA(p,0.7-0.5*ease(clamp(lt/(d*0.9))));PS(p,"bm",130,GY,1.0,Math.sin(t*30)*0.8);for(let i=0;i<6;i++){const ph=((t*1.4+i/6)%1);PS(p,"dr"+i,30-ph*40,GY-24+ph*60,1);OP(p,"dr"+i,Math.sin(ph*Math.PI))}puffA(p,4,t,80,GY-110,120,0.8);TF(p,"hl",scl(480,GY-420,pop(lt,0.4,0.4),Math.sin(t*3)*3));sun12(p,lt,t)}});
// 13 CÁ QUẬY ĐÙNG ĐÙNG
SCN[13]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+fishG(p,9,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+many(p,"dr",8,()=>`<circle r="7" fill="#e9fbff" ${ST} stroke-width="3"/>`),
 a:(lt,d,t)=>{diaA(p,0.2);for(let i=0;i<9;i++){const x=240+((i*61)%380),y=GY+DP-90-Math.abs(Math.sin(t*7+i*1.3))*80;FS(p,"fi"+i,x+Math.sin(t*5+i)*14,y,0.62,i%2?1:-1,Math.sin(t*9+i)*30)}for(let i=0;i<8;i++){const ph=((t*1.8+i/8)%1);PS(p,"dr"+i,260+i*48,GY+DP-90-Math.sin(ph*Math.PI)*190,1);OP(p,"dr"+i,Math.sin(ph*Math.PI))}sun12(p,lt,t)}});
// 14 CÁ LÓC LỦI BÙN
SCN[14]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+fishG(p,4,i=>["#f4a14a","#7ec8e3"][i%2])+`<g id="${p}lc">${fishS("#6a5a3a")}</g>`+many(p,"bb",5,()=>`<circle r="8" fill="#e9fbff" fill-opacity=".6" stroke="#e9fbff" stroke-width="3"/>`),
 a:(lt,d,t)=>{diaA(p,0.16);const u=ease(clamp((lt-0.3)/(d*0.6)));const lx=470-u*40,ly=GY+DP-70+u*52;PS(p,"lc",lx,ly,1.5-0.5*u,25*u);OP(p,"lc",1-clamp((u-0.85)*6));for(let i=0;i<4;i++){FS(p,"fi"+i,260+i*90,GY+DP-60-Math.abs(Math.sin(t*6+i))*34,0.55,i%2?1:-1,Math.sin(t*8+i)*25)}for(let i=0;i<5;i++){const ph=((t*0.9+i/5)%1);PS(p,"bb"+i,lx+Math.sin(ph*7+i)*16,GY+DP-50-ph*90,1);OP(p,"bb"+i,u>0.7?Math.sin(ph*Math.PI):0)}sun12(p,lt,t)}});
// 15 ÔNG CỘT BÓ RƠM
SCN[15]=p=>({b:()=>meadow(p,"day",true)+char(p,"ong")+`<g id="${p}bd">${bundleS()}</g><path id="${p}rp" d="M-34 -52H34" stroke="#a8743a" stroke-width="10" stroke-linecap="round"/>`,
 a:(lt,d,t)=>{ONG(p,"chi_tay",150,idle(t));PS(p,"bd",440,GY,3.0*pop(lt,0.2,0.4));sun12(p,lt,t)}});
// 16 LÙA CÁ VÀO GÓC
SCN[16]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+fishG(p,7,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+`<g id="${p}bd">${bundleHZ()}</g>`,
 a:(lt,d,t)=>{diaA(p,0.2);const u=ease(clamp((lt-0.2)/(d*0.85)));const bx=640-u*400;PS(p,"bd",bx,GY+DP-72,1.15,u*-300);for(let i=0;i<7;i++){const home=300+((i*83)%320);const x=Math.max(240+i*14,Math.min(home,bx-60-i*8));FS(p,"fi"+i,x,GY+DP-60-Math.abs(Math.sin(t*6+i))*30,0.55,-1,Math.sin(t*8+i)*20)}sun12(p,lt,t)}});
// 17 CÁ LỚN: CHỦ ĐÌA BẮT TRƯỚC
SCN[17]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+`<g id="${p}fx">${fishS("#f4a14a")}</g><g id="${p}bk">${bucketS("#8a96a0")}</g>`+char(p,"ong")+sparks(p,4),
 a:(lt,d,t)=>{diaA(p,0.16);ONG(p,"chi_tay",70,idle(t));PS(p,"bk",230,GY-6,2.0);const ph=(t*0.5)%1;PS(p,"fx",430-ph*210,GY+DP-90-Math.sin(ph*Math.PI)*300,1.6,-ph*40+20);sparkA(p,4,lt,t,0.8,sparkPts);sun12(p,lt,t)}});
// 18 CẢ XÓM ÙA XUỐNG
SCN[18]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+many(p,"nb",4,i=>personS(["#c0392b","#2e7ad0","#8a4ab8","#e08a2e"][i],["#3f8f6f","#d9503f","#e6b830","#5a8ad0"][i],false))+char(p,"ong"),
 a:(lt,d,t)=>{diaA(p,0.12);ONG(p,"chi_tay",70,idle(t));for(let i=0;i<4;i++){const u=ease(clamp((lt-i*0.12)/0.9));PS(p,"nb"+i,860-u*(280-i*30)+0,GY+5-Math.abs(Math.sin(t*9+i))*16,0.95)}sun12(p,lt,t)}});
// 19 NƯỚNG TRUI
SCN[19]=p=>({b:()=>meadow(p,"warm",true)+`<g transform="translate(470,${GY})">${fireZ().replace("__FP__",p)}</g><g id="${p}sf">${stickFish()}</g>`+puffs(p,5)+char(p,"ba"),
 a:(lt,d,t)=>{TF(p,"fl",`scale(${1.4+0.15*Math.sin(t*14)},${1.4+0.22*Math.sin(t*11+1)})`);PS(p,"sf",470,GY-190,1.4);BA(p,"chi_tay",130,idle(t));puffA(p,5,t,470,GY-260,170,0.8);sun12(p,lt,t)}});
// 20 LÀM KHÔ, LÀM MẮM
SCN[20]=p=>({b:()=>meadow(p,"day",true)+`<path d="M40 ${GY-330}Q220 ${GY-300} 400 ${GY-330}" stroke="#a8743a" stroke-width="8" fill="none"/>`+many(p,"dy",4,()=>`<path d="M0 0V30" stroke="#a8743a" stroke-width="4"/><g transform="translate(0,64) rotate(90) scale(.9)">${fishS("#b8a070")}</g>`)+`<g id="${p}kh">${khapS()}</g>`+char(p,"ba"),
 a:(lt,d,t)=>{for(let i=0;i<4;i++)PS(p,"dy"+i,100+i*88,GY-322+Math.sin(i*1.3)*10+Math.sin(t*2+i)*2,1.0*pop(lt,0.2+i*0.25,0.3));PS(p,"kh",580,GY+10,1.3);BA(p,"chi_tay",80,idle(t));sun12(p,lt,t)}});
// 21 BẮT HẾT THÌ SAO
SCN[21]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+char(p,"ba")+txt(p+"q",0,0,160,"#ffe36b","?",14),
 a:(lt,d,t)=>{diaA(p,0.03);BA(p,"suy_nghi",90,idle(t));Qm(p,420,GY-200,lt,t);sun12(p,lt,t)}});
// 22 CHỪA CÁ NHỎ
SCN[22]=p=>({b:()=>meadow(p,"day",true)+diaZ(p)+char(p,"ong")+`<g id="${p}bk">${bucketS("#8a96a0")}</g>`+fishG(p,4,i=>["#f4a14a","#7ec8e3"][i%2])+`<g id="${p}ok">${okS()}</g>`,
 a:(lt,d,t)=>{diaA(p,0.1+0.45*ease(clamp((lt-0.8)/(d*0.6))));ONG(p,"chi_tay",70,idle(t));PS(p,"bk",330,GY-250,2.0,-65*ease(clamp(lt/0.6)));for(let i=0;i<4;i++){const u=ease(clamp((lt-0.5-i*0.25)/0.9));FS(p,"fi"+i,330-20+i*40,GY-210+u*(DP-70+210),0.38,1,u*70)}PS(p,"ok",620,GY-320,pop(lt,d*0.8,0.3));sun12(p,lt,t)}});
// 23 TÍ TÍNH NHẨM
SCN[23]=p=>({b:()=>meadow(p,"day",true)+char(p,"ti")+bubbleZ(p,"bu",`<g transform="scale(1.5)">${coinS(26)}</g>`)+`<g id="${p}x">${bigX()}</g>`,
 a:(lt,d,t)=>{TI(p,"suy_nghi",190,idle(t));PS(p,"bu",260,GY-480,pop(lt,0.3,0.4));PS(p,"x",260,GY-480,pop(lt,1.0,0.3)*1.3);sun12(p,lt,t)}});
// 24 ÔNG TƯ CƯỜI
SCN[24]=p=>({b:()=>meadow(p,"day",true)+char(p,"ong")+char(p,"ti")+`<g id="${p}ok">${okS()}</g>`+sparks(p,4),
 a:(lt,d,t)=>{ONG(p,"dung",430,idle(t));TI(p,"ngac_nhien",190,idle(t,1)*2);PS(p,"ok",330,GY-420,pop(lt,0.6,0.3));sparkA(p,4,lt,t,0.5,sparkPts);sun12(p,lt,t)}});
// 25 TỐN CÔNG, THỨC ĐÊM, TỐN XĂNG
SCN[25]=p=>({b:()=>meadow(p,"day",true)+`<g id="${p}i0">${shovelS()}</g><g id="${p}i1">${moonZ()}</g><g id="${p}i2">${canS()}</g>`+char(p,"ong"),
 a:(lt,d,t)=>{ONG(p,"suy_nghi",360,idle(t));PS(p,"i0",130,GY-300,2.1*pop(lt,0.2,0.4),Math.sin(t*4)*8);PS(p,"i1",360,GY-520,1.5*pop(lt,d*0.35,0.4));PS(p,"i2",600,GY-380,1.9*pop(lt,d*0.65,0.4),Math.sin(t*3)*6);sun12(p,lt,t)}});
// 26 KHÔNG CÓ GÌ CHO KHÔNG
SCN[26]=p=>({b:()=>meadow(p,"day",true)+many(p,"cn",5,()=>coinS(30))+char(p,"ong")+`<g id="${p}fr">${txt(p+"frt",0,20,86,"#fff","MIỄN PHÍ",11)}</g><g id="${p}x">${bigX()}</g>`,
 a:(lt,d,t)=>{ONG(p,"chi_tay",150,idle(t));for(let i=0;i<5;i++){const ph=((t*0.5+i/5)%1);PS(p,"cn"+i,250+ph*330,GY-130-Math.sin(ph*Math.PI)*200,1)}PS(p,"fr",440,GY-500,pop(lt,0.3,0.4));PS(p,"x",440,GY-500,pop(lt,0.9,0.3)*2.8);sun12(p,lt,t)}});
// 27 NĂM SAU: VÒNG LẠI BẮT ĐẦU
SCN[27]=p=>({b:()=>meadow(p,"rain",true)+many(p,"lu",9,()=>luaZ("#7cc254"))+`<rect id="${p}fw" x="0" y="${GY-70}" width="720" height="70" fill="#5cc0ea" opacity=".7"/>`+diaZ(p)+fishG(p,6,i=>["#f4a14a","#7ec8e3"][i%2])+rainS(p,14),
 a:(lt,d,t)=>{diaA(p,1);for(let i=0;i<9;i++)PS(p,"lu"+i,40+i*80,GY+6,1);swim(p,6,t,40,680,GY-52,GY-14,0.5,1.4);rainA(p,14,t);sun12(p,lt,t)}});
// 28 CÓ CÔNG BẰNG KHÔNG
SCN[28]=p=>({b:()=>meadow(p,"day",true)+char(p,"ong")+many(p,"nb",2,i=>personS(["#c0392b","#2e7ad0"][i],["#3f8f6f","#d9503f"][i],false))+fishG(p,9,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+txt(p+"q",0,0,150,"#ffe36b","?",14),
 a:(lt,d,t)=>{ONG(p,"chi_tay",90,idle(t));PS(p,"nb0",520,GY+5,0.95);PS(p,"nb1",620,GY+5,0.95);for(let i=0;i<9;i++){const big=i<6;const x=big?230+(i%3)*50:520+((i-6)*46)-20;const y=big?GY-14-Math.floor(i/3)*30:GY-14;FS(p,"fi"+i,x,y,big?0.55:0.4,1,big?0:-8)}Qm(p,360,GY-440,lt,t);sun12(p,lt,t)}});
// 29 AI BẮT ĐƯỢC NẤY ĂN?
SCN[29]=p=>({b:()=>meadow(p,"day",true)+char(p,"ong")+many(p,"nb",2,i=>personS(["#c0392b","#2e7ad0"][i],["#3f8f6f","#d9503f"][i],false))+fishG(p,9,i=>["#f4a14a","#7ec8e3","#f08a8a"][i%3])+`<g id="${p}a1">${arrS("#e84a3a")}</g><g id="${p}a2">${arrS("#e84a3a")}</g>`+txt(p+"q",0,0,170,"#ffe36b","?",14),
 a:(lt,d,t)=>{ONG(p,"chi_tay",90,idle(t));PS(p,"nb0",520,GY+5,0.95);PS(p,"nb1",620,GY+5,0.95);for(let i=0;i<9;i++){const big=i<6;const x=big?230+(i%3)*50:520+((i-6)*46)-20;const y=big?GY-14-Math.floor(i/3)*30:GY-14;FS(p,"fi"+i,x,y,big?0.55:0.4,1,big?0:-8)}const k=1+0.2*Math.sin(t*6);PS(p,"a1",230,GY-220,k*0.9,90);PS(p,"a2",560,GY-330,(2-k)*0.9,90);Qm(p,360,GY-460,lt,t);sun12(p,lt,t)}});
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
    html_path = os.path.abspath(os.path.join(OUT, "tap39.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap39_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20270110 - Tát đìa bắt cá ăn Tết")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap39.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
