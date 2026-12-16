#!/usr/bin/env python3
"""Cảnh mẫu 2 "Bánh chưng luộc thâu đêm": tối bà + Tí canh nồi, nửa đêm ông ra thay, sáng bánh chín.

Chạy: python3 tools/make_scene_banh_chung_dem.py  → docs/scenes/banh_chung_dem.mp4 (+ .html)
         python3 tools/make_scene_banh_chung_dem.py 6.5  → chỉ xuất một khung ở giây 6.5 để xem thử
Khác bản 1: nhân vật có dòng thời gian riêng (đi vào/đi ra, đổi tư thế), cảnh tối/khuya/sáng
(trời đổi màu, trăng, sao, ánh lửa), không cần lúc nào cũng đủ 3 người.
Chữ chỉ là câu mẫu để duyệt, chưa kiểm chứng sự thật.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_characters as dc  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT_DIR = os.path.join(ROOT, "docs", "scenes")
W, H, FPS, DUR = 720, 1280, 30, 12.4
GROUND = 800

# (bắt đầu, tiêu đề, màu chữ, màu viền, nhãn huy hiệu, giờ trên huy hiệu)
BEATS = [
    (0.0, "LUỘC TỪ TỐI", "#ffcf40", "#5a3a1a", "TỐI", "19 GIỜ"),
    (4.2, "NỬA ĐÊM", "#9ec5ff", "#101a44", "KHUYA", "0 GIỜ"),
    (8.2, "SÁNG RA LÀ CHÍN", "#ff9a55", "#4a1f10", "SÁNG", "7 GIỜ"),
]
SUBS = [
    (0.3, 1.2, "Tối nhóm lửa"), (1.2, 2.3, "bà với Tí"), (2.3, 3.5, "ngồi canh nồi"), (3.5, 4.2, "mãi..."),
    (4.4, 5.3, "Khuya rồi"), (5.3, 6.4, "bà đi ngủ"), (6.4, 7.4, "ông ra thay"), (7.4, 8.2, "châm nước sôi"),
    (8.5, 9.4, "Trời sáng"), (9.4, 10.6, "bánh vừa chín"), (10.6, 12.4, "thơm lừng"),
]
# Dòng thời gian từng nhân vật: (giây, x, tư thế, hướng nhìn 1=phải/-1=trái, hiện?)
# Đang đi (x đổi) thì tự đảo hướng theo chiều đi và nhún bước.
CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (4.3, 230, "ngac_nhien", 1, 1), (5.4, 230, "dung", 1, 1), (7.0, -150, "dung", -1, 1), (7.01, -150, "dung", -1, 0)],
    "ti": [(0, 120, "dung", 1, 1), (3.0, 120, "suy_nghi", 1, 1), (4.3, 120, "dung", 1, 1), (5.5, 120, "dung", 1, 1), (7.0, -180, "dung", -1, 1), (7.01, -180, "dung", -1, 0)],
    "ong": [(0, 900, "dung", -1, 0), (5.5, 900, "dung", -1, 0), (5.51, 900, "dung", -1, 1), (6.9, 625, "dung", -1, 1), (7.0, 625, "chi_tay", -1, 1)],
}
# Trời (trên, dưới) theo giây
SKY = [
    (0, "#3c4f8f", "#f2a05c"), (3.5, "#1b2455", "#6b5a8c"), (4.6, "#0c1236", "#2b3a73"), (8.0, "#0c1236", "#2b3a73"),
    (10.0, "#6a7fc0", "#ffb27a"), (12.4, "#8fc8ee", "#fde0b0"),
]
NIGHT = [(0, 0.30), (3.5, 0.75), (4.8, 1.0), (8.0, 1.0), (10.0, 0.25), (12.4, 0.0)]  # độ tối 0..1
KETTLE = (7.2, 8.2)  # ấm nước rót vào nồi (bị đè bởi giờ giọng đọc nếu có voice/)

# --- Giọng đọc: mỗi câu một file (tools/vieneu_worker.py, Tu_KeChuyen_1), giờ cảnh co giãn theo giọng ---
VOICE_NAME = os.environ.get("VOICE", "")  # vd VOICE=thien_minh → docs/scenes/voice_thien_minh/
VOICE_DIR = os.path.join(OUT_DIR, "voice_" + VOICE_NAME if VOICE_NAME else "voice")
# (id, chữ đọc, mốc ngắt chia phụ đề theo giây trong file; None = chia theo số chữ)
LINES = [
    ("L1", "Tối nhóm lửa, bà với bé Tí ngồi canh nồi bánh.", [0.825, 1.936]),
    ("L2", "Khuya rồi, bà đi ngủ, ông ra thay bà.", [0.616, 1.429]),
    ("L3", "Ông châm thêm nước sôi vào nồi.", [1.15]),
    ("L4", "Sáng ra, bánh vừa chín, thơm lừng.", [0.646, 1.561]),
]
SUB_TEXT = {  # cụm chữ hiện cho từng câu (khớp mốc ngắt ở trên)
    "L1": ["Tối nhóm lửa", "bà với bé Tí", "ngồi canh nồi bánh"],
    "L2": ["Khuya rồi", "bà đi ngủ", "ông ra thay bà"],
    "L3": ["Ông châm thêm nước sôi", "vào nồi"],
    "L4": ["Sáng ra", "bánh vừa chín", "thơm lừng"],
}


def _auto_cuts(path, n_chunks, dur):
    """Mốc ngắt phụ đề = giữa các quãng im bên trong câu; không khớp số cụm thì chia theo số chữ."""
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "silencedetect=n=-38dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    du = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr)]
    mids = [a + b / 2 for a, b in zip(st, du) if a + b < dur - 0.05 and a > 0.2]
    return mids if len(mids) == n_chunks - 1 else None


def _dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


VOICE_AT = {}  # id → (giây bắt đầu, độ dài)
if all(os.path.exists(os.path.join(VOICE_DIR, f"{i}.wav")) for i, _, _ in LINES):
    d = {i: _dur(os.path.join(VOICE_DIR, f"{i}.wav")) for i, _, _ in LINES}
    s1 = 0.4
    s2 = s1 + d["L1"] + 0.45
    s3 = s2 + d["L2"] + 0.40
    s4 = s3 + d["L3"] + 0.35
    VOICE_AT = {"L1": (s1, d["L1"]), "L2": (s2, d["L2"]), "L3": (s3, d["L3"]), "L4": (s4, d["L4"])}
    old_dur = DUR
    DUR = round(s4 + d["L4"] + 1.4, 2)
    anchors = [(0, 0), (4.2, s2 - 0.25), (5.4, s2 + 1.1), (6.9, s2 + d["L2"] + 0.1), (7.2, s3 + 0.05),
               (8.2, s4 - 0.1), (old_dur, DUR)]

    def remap(t):
        for (a0, b0), (a1, b1) in zip(anchors, anchors[1:]):
            if t <= a1:
                return round(b0 + (t - a0) * (b1 - b0) / (a1 - a0), 3)
        return round(t + anchors[-1][1] - anchors[-1][0], 3)

    BEATS = [(remap(b[0]),) + tuple(b[1:]) for b in BEATS]
    CHARS = {k: [(remap(r[0]),) + tuple(r[1:]) for r in v] for k, v in CHARS.items()}
    SKY = [(remap(r[0]),) + tuple(r[1:]) for r in SKY]
    NIGHT = [(remap(r[0]), r[1]) for r in NIGHT]
    KETTLE = (round(s3 + 0.05, 2), round(s3 + d["L3"] + 0.1, 2))
    SUBS = []
    for lid, _, cuts in LINES:
        st, du = VOICE_AT[lid]
        auto = _auto_cuts(os.path.join(VOICE_DIR, f"{lid}.wav"), len(SUB_TEXT[lid]), du)
        if auto is None:   # chia theo số chữ khi không có quãng nghỉ khớp
            w = [len(t) for t in SUB_TEXT[lid]]
            auto = [du * sum(w[:k + 1]) / sum(w) for k in range(len(w) - 1)]
        edges = [0.0] + auto + [du]
        for n, txt in enumerate(SUB_TEXT[lid]):
            SUBS.append((round(st + edges[n], 3), round(st + edges[n + 1], 3), txt))


def poses_markup():
    parts = []
    for key, draw in (("ong", dc.ong_tu), ("ba", dc.ba_hai), ("ti", dc.be_ti)):
        for p in dc.POSES:
            parts.append(f'<g id="{key}_{p}" class="pose" style="display:none">{draw(p)}</g>')
    return "".join(parts)


HTML = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000}svg{display:block}
text{font-family:"Avenir Next","Helvetica Neue",Arial,sans-serif;font-weight:700}
.sub{font-family:"Avenir Next","Helvetica Neue",Arial,sans-serif;font-weight:700}
</style></head><body>
<svg id="s" xmlns="http://www.w3.org/2000/svg" width="__W__" height="__H__" viewBox="0 0 __W__ __H__">
<defs>
 <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop id="sk0" offset="0" stop-color="#8fc8ee"/><stop id="sk1" offset="1" stop-color="#d4ecf9"/></linearGradient>
 <radialGradient id="glow"><stop offset="0" stop-color="#ffb347" stop-opacity="1"/><stop offset=".45" stop-color="#ff7a1a" stop-opacity=".45"/><stop offset="1" stop-color="#ff7a1a" stop-opacity="0"/></radialGradient>
 <__POSES_DEFS__/>
</defs>
<rect width="__W__" height="__H__" fill="url(#sky)"/>
<g id="stars"></g>
<g id="sun"><circle r="46" fill="#ffe36b" stroke="#3b2a20" stroke-width="5"/></g>
<g id="moon"><circle r="44" fill="#fff6c8" stroke="#3b2a20" stroke-width="5"/><circle cx="-14" cy="-8" r="8" fill="#e8dc9c"/><circle cx="14" cy="14" r="6" fill="#e8dc9c"/></g>
<g id="clouds"></g>
<g transform="translate(470,630)">
 <rect x="0" y="60" width="210" height="110" fill="#f0dcb0" stroke="#3b2a20" stroke-width="5"/>
 <polygon points="-18,64 105,-10 228,64" fill="#c8553d" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <rect x="80" y="96" width="50" height="74" fill="#8a5a3c" stroke="#3b2a20" stroke-width="4"/>
 <rect x="20" y="86" width="34" height="34" id="win1" fill="#cfe8f7" stroke="#3b2a20" stroke-width="4"/>
 <rect x="156" y="86" width="34" height="34" id="win2" fill="#cfe8f7" stroke="#3b2a20" stroke-width="4"/>
</g>
<g transform="translate(40,610)" stroke="#3b2a20" stroke-width="4" stroke-linejoin="round">
 <rect x="-8" y="60" width="16" height="130" fill="#7a9a4a"/>
 <path d="M0 62 Q-70 20 -90 70 Q-40 52 0 70Z" fill="#6fb34a"/><path d="M0 62 Q70 20 92 70 Q40 52 0 70Z" fill="#6fb34a"/>
 <path d="M0 56 Q-20 -20 -4 -40 Q16 -10 8 56Z" fill="#7cc254"/>
</g>
<rect y="__G__" width="__W__" height="__GH__" fill="#8a6a4a"/>
<rect y="__GG__" width="__W__" height="22" fill="#8fc46a"/>
<g fill="#a98763" stroke="#3b2a20" stroke-width="3">
 <ellipse cx="90" cy="1010" rx="18" ry="11"/><ellipse cx="610" cy="1090" rx="22" ry="12"/><ellipse cx="300" cy="1180" rx="16" ry="9"/>
 <ellipse cx="520" cy="985" rx="12" ry="8"/><ellipse cx="170" cy="1130" rx="20" ry="11"/>
</g>
<g id="stove" transform="translate(430,__G__)">
 <path d="M-100 0 L-80 -90 L80 -90 L100 0Z" fill="#b8734a" stroke="#3b2a20" stroke-width="6" stroke-linejoin="round"/>
 <path d="M-34 0 L-26 -50 L26 -50 L34 0Z" fill="#2a1a14" stroke="#3b2a20" stroke-width="4"/>
 <g id="flame" transform="translate(0,-4)">
  <path d="M-18 0 Q-24 -26 -6 -46 Q-4 -22 8 -34 Q26 -14 18 0Z" fill="#ff9a2e" stroke="#3b2a20" stroke-width="3"/>
  <path d="M-8 0 Q-10 -14 0 -26 Q10 -14 8 0Z" fill="#ffe36b"/>
 </g>
 <g id="pot" transform="translate(0,-90)">
  <rect x="-112" y="-132" width="224" height="132" rx="16" fill="#6b7480" stroke="#3b2a20" stroke-width="6"/>
  <rect x="-112" y="-132" width="224" height="26" rx="12" fill="#8c95a1" stroke="#3b2a20" stroke-width="6"/>
  <circle cx="-126" cy="-82" r="14" fill="none" stroke="#3b2a20" stroke-width="8"/><circle cx="126" cy="-82" r="14" fill="none" stroke="#3b2a20" stroke-width="8"/>
  <path d="M-92 -112 L-92 -30" stroke="#a9b2bd" stroke-width="8" stroke-linecap="round" opacity=".6"/>
  <g id="lid"><path d="M-118 -132 Q0 -176 118 -132Z" fill="#8c95a1" stroke="#3b2a20" stroke-width="6" stroke-linejoin="round"/><circle cx="0" cy="-160" r="10" fill="#3b2a20"/></g>
 </g>
 <g id="steam"></g>
</g>
<g id="chars"></g>
<g id="kettle" transform="translate(540,420)">
 <path d="M-46 0 Q-50 -52 0 -56 Q50 -52 46 0Z" fill="#c8cdd4" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <path d="M46 -18 L82 -48 L90 -40 L52 0Z" fill="#c8cdd4" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <path d="M-44 -34 Q-86 -60 -50 -10" fill="none" stroke="#3b2a20" stroke-width="7" stroke-linecap="round"/>
 <ellipse cx="0" cy="-58" rx="20" ry="7" fill="#9aa1ab" stroke="#3b2a20" stroke-width="4"/>
</g>
<path id="stream" d="M444 448 Q436 500 440 566" fill="none" stroke="#5ab8f0" stroke-width="10" stroke-linecap="round" stroke-dasharray="14 10"/>
<!-- trời tối: phủ màu lên cả cảnh, rồi ánh lửa sáng lên -->
<rect id="tint" width="__W__" height="__H__" fill="#0a1030" opacity="0"/>
<circle id="glowc" cx="430" cy="690" r="380" fill="url(#glow)" style="mix-blend-mode:screen" opacity="0"/>
<g id="badge" transform="translate(120,250)">
 <rect x="-82" y="-50" width="164" height="110" rx="14" fill="#fffbe8" stroke="#3b2a20" stroke-width="5"/>
 <path d="M-82 -36 Q-82 -50 -68 -50 H68 Q82 -50 82 -36 V-18 H-82Z" fill="#d94b3a" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <text id="blabel" x="0" y="-26" text-anchor="middle" font-size="22" fill="#fff" font-weight="900">TỐI</text>
 <text id="bbig" x="0" y="40" text-anchor="middle" font-size="36" fill="#3b2a20" font-weight="900">19 GIỜ</text>
</g>
<g id="title" transform="translate(360,140)">
 <text id="titletext" text-anchor="middle" font-size="82" font-weight="800" letter-spacing="2" stroke-linejoin="round" paint-order="stroke" stroke-width="9"></text>
</g>
<g id="subg" transform="translate(360,930)">
 <text id="subtext" class="sub" text-anchor="middle" font-size="62" fill="#fff" stroke="#3b2a20" stroke-width="12" stroke-linejoin="round" paint-order="stroke"></text>
</g>
</svg>
<script>
const BEATS=__BEATS__, SUBS=__SUBS__, CHARS=__CHARS__, SKY=__SKY__, NIGHT=__NIGHT__, KET=__KETTLE__, G=__G__;
const $=id=>document.getElementById(id), NS="http://www.w3.org/2000/svg";
const S=0.86, PH={ba:0,ti:1.3,ong:2.4};
function hex(c){return [1,3,5].map(i=>parseInt(c.substr(i,2),16))}
function mix(a,b,u){const A=hex(a),B=hex(b);return "#"+A.map((v,i)=>Math.round(v+(B[i]-v)*u).toString(16).padStart(2,"0")).join("")}
function keyed(list,t,fn){let i=0;while(i<list.length-1&&t>=list[i+1][0])i++;if(i>=list.length-1)return fn(list[i],list[i],0);
 const a=list[i],b=list[i+1],u=Math.min(1,Math.max(0,(t-a[0])/(b[0]-a[0])));return fn(a,b,u)}
const clouds=$("clouds");
[[80,200],[420,300],[620,420]].forEach((c,i)=>{const g=document.createElementNS(NS,"g");g.id="cl"+i;
 g.innerHTML='<ellipse cx="0" cy="0" rx="62" ry="24" fill="#fff" stroke="#3b2a20" stroke-width="4"/><ellipse cx="-24" cy="-16" rx="30" ry="22" fill="#fff" stroke="#3b2a20" stroke-width="4"/><ellipse cx="22" cy="-12" rx="26" ry="18" fill="#fff"/>';clouds.appendChild(g);});
const stars=$("stars");const SP=[];for(let i=0;i<34;i++){const x=(i*173+41)%700+10,y=(i*97+23)%520+20;SP.push([x,y,i]);
 const c=document.createElementNS(NS,"circle");c.setAttribute("cx",x);c.setAttribute("cy",y);c.setAttribute("r",2+(i%3));c.setAttribute("fill","#fff8d0");c.id="star"+i;stars.appendChild(c);}
const chars=$("chars");for(const k in CHARS){const g=document.createElementNS(NS,"g");g.id="c_"+k;chars.appendChild(g);}
document.querySelectorAll("defs > g.pose").forEach(p=>{const k=p.id.split("_")[0];$("c_"+k).appendChild(p);});
const steam=$("steam");for(let i=0;i<7;i++){const c=document.createElementNS(NS,"circle");c.setAttribute("fill","#fff");c.setAttribute("stroke","#3b2a20");c.setAttribute("stroke-width","3");c.id="st"+i;steam.appendChild(c);}
const spring=x=>{x=Math.max(0,Math.min(1,x));return x<=0?0:1-Math.exp(-6*x)*Math.cos(11*x)};
const pop=(t,t0,d=0.35)=>spring((t-t0)/d);
function charState(k,t){const L=CHARS[k];let i=0;while(i<L.length-1&&t>=L[i+1][0])i++;
 const a=L[i],b=L[Math.min(i+1,L.length-1)];
 const u=(b[0]>a[0])?Math.min(1,Math.max(0,(t-a[0])/(b[0]-a[0]))):0;
 const x=a[1]+(b[1]-a[1])*u, speed=(b[0]>a[0])?Math.abs(b[1]-a[1])/(b[0]-a[0]):0;
 const moving=speed>20&&u>0&&u<1;
 return {x,pose:a[2],flip:moving?(b[1]>a[1]?1:-1):a[3],vis:a[4]===1,moving,start:a[0]}}
function frame(t){
 // trời + độ tối
 const sk=(idx)=>keyed(SKY,t,(a,b,u)=>mix(a[idx],b[idx],u));
 $("sk0").setAttribute("stop-color",sk(1));$("sk1").setAttribute("stop-color",sk(2));
 const n=keyed(NIGHT,t,(a,b,u)=>a[1]+(b[1]-a[1])*u);
 $("tint").setAttribute("opacity",(n*0.55).toFixed(3));
 const fl=0.85+0.15*Math.sin(t*21)+0.07*Math.sin(t*33);
 $("glowc").setAttribute("opacity",(Math.min(1,0.25+n)*0.55*fl).toFixed(3));
 // sao, trăng, mặt trời, mây
 for(const [x,y,i] of SP)$("star"+i).setAttribute("opacity",(Math.max(0,n-0.5)*2*(0.55+0.45*Math.sin(t*3+i))).toFixed(3));
 const mo=Math.max(0,Math.min(1,(n-0.55)/0.4));$("moon").setAttribute("transform","translate(600,"+(330+(1-mo)*60)+") scale("+Math.max(0.01,mo)+")");
 const rise=Math.min(1,Math.max(0,(t-9.0)/2.6));$("sun").style.display=rise>0?"":"none";$("sun").setAttribute("transform","translate(600,"+(840-rise*520)+")");
 [0,1,2].forEach(i=>{const x=[80,420,620][i]+t*[10,6,8][i],y=[200,300,420][i];$("cl"+i).setAttribute("transform","translate("+(((x+100)%920)-100)+","+y+")");$("cl"+i).setAttribute("opacity",(1-n*0.7).toFixed(2))});
 $("win1").setAttribute("fill",n>0.5?"#ffd36b":"#cfe8f7");$("win2").setAttribute("fill",n>0.5?"#ffd36b":"#cfe8f7");
 // nhân vật
 for(const k in CHARS){const c=charState(k,t),g=$("c_"+k);g.style.display=c.vis?"":"none";if(!c.vis)continue;
  document.querySelectorAll("#c_"+k+" > .pose").forEach(p=>p.style.display=(p.id===k+"_"+c.pose)?"":"none");
  let kick=0;if(t>=c.start&&t-c.start<0.4&&!c.moving)kick=Math.exp(-8*(t-c.start))*Math.sin(24*(t-c.start))*0.06;
  const bob=c.moving?-Math.abs(Math.sin(t*10+PH[k]))*9:Math.sin(t*6.2+PH[k])*3, lean=c.moving?Math.sin(t*10+PH[k])*3:0;
  g.setAttribute("transform","translate("+c.x+","+(G+bob)+") rotate("+lean+") scale("+(c.flip*S)+","+(S*(1+kick))+") translate(-100,-400)");}
 // lửa, nắp nồi, hơi nước
 const f=1+0.12*Math.sin(t*22)+0.06*Math.sin(t*37);$("flame").setAttribute("transform","translate(0,-4) scale("+(1+0.05*Math.sin(t*19))+","+f+")");
 $("lid").setAttribute("transform","translate(0,"+(-Math.abs(Math.sin(t*11))*3.5)+")");
 for(let i=0;i<7;i++){const ph=((t*0.55+i/7)%1),c=$("st"+i);c.setAttribute("cx",(Math.sin(ph*6+i)*18+(i%3-1)*26));c.setAttribute("cy",-250-ph*210);c.setAttribute("r",12+ph*30);c.setAttribute("opacity",(1-ph)*0.9);}
 // tiêu đề, huy hiệu
 let b=BEATS[0];for(const x of BEATS){if(t>=x[0])b=x;}
 const tt=$("titletext");tt.textContent=b[1];tt.setAttribute("fill",b[2]);tt.setAttribute("stroke",b[3]);
 const fit=Math.min(1,640/tt.getBBox().width),ts=pop(t,b[0],0.4);
 $("title").setAttribute("transform","translate(360,"+(140-(1-Math.min(1,ts))*20)+") scale("+Math.max(0.01,ts*fit)+")");
 $("blabel").textContent=b[4];$("bbig").textContent=b[5];
 $("badge").setAttribute("transform","translate(120,"+(250+Math.sin(t*3)*3)+") scale("+Math.max(0.01,pop(t,b[0]+0.15,0.35))+")");
 // phụ đề
 let sub=null;for(const s of SUBS){if(t>=s[0]&&t<s[1])sub=s;}
 const st=$("subtext");if(sub){st.textContent=sub[2];const p=pop(t,sub[0],0.22);$("subg").setAttribute("transform","translate(360,930) scale("+(0.75+0.25*p)+")");st.style.display="";}else st.style.display="none";
 // ấm nước
 const kv=t>=KET[0]&&t<KET[1]+0.4;$("kettle").style.display=kv?"":"none";
 const kt=Math.min(1,Math.max(0,(t-KET[0]-0.2)/0.5)),out=Math.min(1,Math.max(0,(t-KET[1])/0.4)),sc=pop(t,KET[0],0.4)*(1-out);
 $("kettle").setAttribute("transform","translate(540,"+(420-Math.sin(t*4)*2*(1-kt))+") rotate("+(-38*kt)+") scale("+(-Math.max(0.01,sc))+","+Math.max(0.01,sc)+")");
 const sv=kt>0.8&&t<KET[1];$("stream").style.display=sv?"":"none";$("stream").setAttribute("stroke-dashoffset",-t*60);
}
</script></body></html>"""


def build_html():
    html = HTML.replace("<__POSES_DEFS__/>", poses_markup())
    rep = {
        "__W__": str(W), "__H__": str(H), "__G__": str(GROUND), "__GG__": str(GROUND - 10), "__GH__": str(H - GROUND),
        "__BEATS__": json.dumps([list(b) for b in BEATS], ensure_ascii=False),
        "__SUBS__": json.dumps([list(s) for s in SUBS], ensure_ascii=False),
        "__CHARS__": json.dumps({k: [list(r) for r in v] for k, v in CHARS.items()}),
        "__SKY__": json.dumps([list(r) for r in SKY]),
        "__NIGHT__": json.dumps([list(r) for r in NIGHT]),
        "__KETTLE__": json.dumps(list(KETTLE)),
    }
    for k, v in rep.items():
        html = html.replace(k, v)
    return html


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT_DIR, "banh_chung_dem" + ("_" + VOICE_NAME if VOICE_NAME else "") + ".html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build_html())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="scene_")
    with sync_playwright() as pw:
        try:
            br = pw.chromium.launch()
        except Exception:
            br = pw.chromium.launch(channel="chrome")
        pg = br.new_page(viewport={"width": W, "height": H})
        pg.goto("file://" + html_path)
        pg.wait_for_timeout(300)
        if only:
            for t in only:
                out = os.path.join(tmp, f"khung_{t}.png")
                pg.evaluate(f"frame({t})")
                pg.screenshot(path=out)
                print(out)
            return
        for i in range(int(DUR * FPS)):
            pg.evaluate(f"frame({i / FPS})")
            pg.screenshot(path=os.path.join(tmp, f"f{i:04d}.png"))
        br.close()
    mp4 = os.path.join(OUT_DIR, "banh_chung_dem" + ("_" + VOICE_NAME if VOICE_NAME else "") + ".mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    if VOICE_AT:
        for lid, _, _ in LINES:
            cmd += ["-i", os.path.join(VOICE_DIR, f"{lid}.wav")]
        fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(VOICE_AT[lid][0] * 1000)}:all=1[a{n}];"
                     for n, (lid, _, _) in enumerate(LINES))
        fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
        cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR)]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    print(mp4)


if __name__ == "__main__":
    main()
