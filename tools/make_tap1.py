#!/usr/bin/env python3
"""Tập 1 "Ông bà mình ngày xưa": bánh chưng luộc thâu đêm (~40 giây, 9:16, giọng Thiện Minh).

Chạy: python3 tools/make_tap1.py          → docs/scenes/tap1/tap1.mp4 (+ tap1.html)
      python3 tools/make_tap1.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần voice/T1..T13.wav (tools/vieneu_worker.py, job.json ở docs/scenes/tap1/voice).
Dùng lại khung HTML/JS của make_scene_banh_chung_dem.py, thêm: kính lúp 3 chế độ, tư thế ngủ gật, lửa yếu,
thẻ bình chọn cuối, vòng lặp (hết "Nhớ ngày" nối sang "Xưa" ở đầu).
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_scene_banh_chung_dem as m  # noqa: E402  (HTML gốc + hàm tiện ích)

W, H, FPS, GROUND = m.W, m.H, 30, m.GROUND
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "docs", "scenes", "tap1")
VDIR = os.path.join(OUT, "voice")

# (id, các cụm phụ đề) — mỗi câu một file giọng
LINES = [
    ("T1", ["Xưa, đêm 28 Tết", "nhiều nhà quây quần", "bên bếp luộc", "nồi bánh chưng"]),
    ("T2", ["Tí thắc mắc:", "Bánh gì luộc", "cả đêm mới xong", "vậy bà?"]),
    ("T3", ["Bánh chưng khi gói,", "được siết chặt và dày,", "nhiệt phải ngấm từ từ", "vào tận lõi"]),
    ("T4", ["Một nồi bánh tận", "hai ba chục cái,", "vì đâu phải", "mỗi nhà mình ăn.", "Còn dành đem cho", "bà con, hàng xóm nữa."]),
    ("T5", ["Vậy nên nồi bánh chưng", "bao giờ cũng to,", "đầy ấp nước.", "Thường phải mất", "từ 8 đến", "12 tiếng,", "bánh mới chín", "từ từ vào trong"]),
    ("T6", ["Tối đó", "bà với bé Tí", "canh bánh"]),
    ("T7", ["Tí buồn ngủ,", "quên canh lửa,", "lửa yếu hay", "tắt giữa chừng,", "bánh dễ bị", "không chín đều.", "May là còn có bà."]),
    ("T8", ["Nửa đêm,", "ông ra thay bà."]),
    ("T9", ["Nước cạn,", "ông châm thêm nước,", "nhưng phải là", "nước sôi."]),
    ("T10", ["Vì nước lạnh đổ vào,", "nồi ngừng sôi,", "bánh dễ bị", "sượng lõi."]),
    ("T11", ["Sáng ra,", "bánh vừa chín,", "thơm lừng."]),
    ("T12", ["Dịp Tết này,", "nhà bạn có làm bánh", "không, hay mua sẵn", "ngoài tiệm cho nhanh?"]),
    ("T13", ["Nhớ ngày..."]),
]
GAPS = {"T2": 0.45, "T13": 0.2}  # khoảng nghỉ trước câu (mặc định 0.55)

D = {i: m._dur(os.path.join(VDIR, f"{i}.wav")) for i, _ in LINES}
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

# --- phụ đề: cắt theo số chữ, dính vào quãng im gần nhất trong file giọng ---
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

MAY = [a for a, b, c in SUBS if c.startswith("May là")][0]  # lúc đọc "May là còn có bà" → bà thêm củi

# --- tiêu đề + huy hiệu theo câu ---
GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "XƯA, ĐÊM 28 TẾT", *GOLD, "ĐÊM", "28 TẾT"),
    (s("T2"), "BÁNH GÌ LUỘC CẢ ĐÊM?", *RED, "LUỘC", "CẢ ĐÊM"),
    (s("T3"), "CHÍN TỪ NGOÀI VÀO", *GRN, "BÁNH", "DÀY, CHẶT"),
    (s("T4"), "MỘT NỒI 20–30 CÁI", *ORG, "NỒI", "CHO CẢ XÓM"),
    (s("T5"), "8–12 TIẾNG", *GOLD, "THƯỜNG", "8–12 GIỜ"),
    (s("T6"), "BÀ VÀ TÍ CANH LỬA", *BLUE, "TỐI", "19 GIỜ"),
    (s("T7"), "TÍ NGỦ QUÊN!", *RED, "LỬA", "YẾU RỒI"),
    (s("T8"), "NỬA ĐÊM", *BLUE, "KHUYA", "0 GIỜ"),
    (s("T9"), "CHÂM NƯỚC SÔI", *GOLD, "ÔNG", "NƯỚC SÔI"),
    (s("T10"), "NƯỚC LẠNH = SƯỢNG", *RED, "CẤM", "NƯỚC LẠNH"),
    (s("T11"), "SÁNG RA LÀ CHÍN", *ORG, "SÁNG", "7 GIỜ"),
    (s("T12"), "TẾT NÀY NHÀ BẠN?", *GRN, "TẾT NÀY", "BẠN CÓ?"),
    (s("T13"), "NHỚ NGÀY...", *GOLD, "XƯA", "ƠI"),
]

# --- nhân vật: (giây, x, tư thế, hướng, hiện) ---
def hide(tm, x): return [(tm, x, "dung", -1, 0)]
CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (round(MAY - 0.05, 3), 230, "chi_tay", 1, 1), (e("T7", 0.1), 230, "dung", 1, 1),
           (s("T8", 0.4), 230, "dung", 1, 1), (s("T8", 1.9), -150, "dung", -1, 1)] + hide(s("T8", 1.91), -150)
          + [(s("T11", -0.1), -150, "dung", 1, 0), (s("T11", -0.09), -150, "dung", 1, 1), (s("T11", 1.4), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (s("T3"), 120, "dung", 1, 1),
           (s("T7", 0.3), 120, "ngu_gat", 1, 1), (round(MAY + 0.1, 3), 120, "dung", 1, 1),
           (s("T8", 0.5), 120, "dung", 1, 1), (s("T8", 2.0), -180, "dung", -1, 1)] + hide(s("T8", 2.01), -180)
          + [(s("T11", -0.1), -180, "dung", 1, 0), (s("T11", -0.09), -180, "dung", 1, 1), (s("T11", 1.6), 120, "dung", 1, 1)],
    "ong": [(0, 625, "dung", -1, 1), (s("T4"), 625, "chi_tay", -1, 1), (s("T5"), 625, "dung", -1, 1),
            (s("T6", 0.2), 625, "dung", -1, 1), (s("T6", 1.4), 960, "dung", 1, 1)] + hide(s("T6", 1.41), 960)
           + [(s("T8", 0.49), 960, "dung", -1, 0), (s("T8", 0.5), 960, "dung", -1, 1), (s("T8", 1.9), 625, "dung", -1, 1),
              (s("T9"), 625, "chi_tay", -1, 1), (e("T10"), 625, "dung", -1, 1)],
}
DUSK, MID, NIGHT_C, DAWN, DAY = ("#3c4f8f", "#f2a05c"), ("#1b2455", "#6b5a8c"), ("#0c1236", "#2b3a73"), ("#6a7fc0", "#ffb27a"), ("#8fc8ee", "#fde0b0")
SKY = [(0, *DUSK), (e("T5"), *DUSK), (e("T6"), *MID), (s("T7"), *NIGHT_C), (e("T10"), *NIGHT_C),
       (s("T11", 0.5), *DAWN), (s("T12"), *DAY), (s("T13"), *DAY), (END, *DUSK)]
NIGHT = [(0, 0.30), (e("T5"), 0.35), (s("T7"), 0.95), (e("T10"), 1.0), (s("T11", 0.6), 0.15), (s("T12"), 0.0), (s("T13"), 0.05), (END, 0.30)]
KETTLE = (s("T9", 0.05), e("T9", 0.1))
SUN = (s("T11", 0.2), e("T12"))
FLAME = [(0, 1.0), (s("T7", 0.4), 1.0), (s("T7", 1.4), 0.3), (round(MAY - 0.05, 3), 0.3), (round(MAY + 0.45, 3), 1.25), (round(MAY + 1.15, 3), 1.0)]
LENS = {"A": (s("T3"), e("T3", 0.3)), "B": (s("T4"), e("T4", 0.3)), "C": (s("T10"), e("T10", 0.3))}
SLEEP = (s("T7", 0.3), round(MAY + 0.1, 3))
POLL = (s("T12", 0.3), s("T13", 0.05))
COLD = s("T10", 0.9)  # lúc nước lạnh đổ vào: bong bóng ngừng

EXTRA_SVG = r'''
<g id="lensg" transform="translate(400,430)" style="display:none">
 <line x1="100" y1="100" x2="190" y2="190" stroke="#3b2a20" stroke-width="30" stroke-linecap="round"/>
 <line x1="100" y1="100" x2="190" y2="190" stroke="#c98a3d" stroke-width="20" stroke-linecap="round"/>
 <circle r="140" fill="#cfe8f7"/>
 <g clip-path="url(#lens)">
  <g id="lensA">
   <rect x="-150" y="-150" width="300" height="300" fill="#dff0f8"/>
   <rect x="-88" y="-88" width="176" height="176" rx="12" fill="#4f9c3f" stroke="#3b2a20" stroke-width="5"/>
   <rect x="-74" y="-74" width="148" height="148" rx="8" fill="#f4c565" stroke="#3b2a20" stroke-width="3"/>
   <rect id="la_raw" x="-74" y="-74" width="148" height="148" rx="8" fill="#fffbe8"/>
   <text id="la_txt" y="10" text-anchor="middle" font-size="30" font-weight="900" fill="#b8a46a">SỐNG</text>
   <g id="la_arr" fill="#e8501f" stroke="#3b2a20" stroke-width="3">
    <path d="M0 -126 l-14 -20 h28z" transform="translate(0,0)"/><path d="M0 126 l-14 20 h28z"/><path d="M-126 0 l-20 -14 v28z"/><path d="M126 0 l20 -14 v28z"/>
   </g>
  </g>
  <g id="lensB" style="display:none"><rect x="-150" y="-150" width="300" height="300" fill="#7ec3ea"/><g id="lb_grid"></g></g>
  <g id="lensC" style="display:none">
   <rect x="-150" y="-150" width="300" height="300" fill="#7ec3ea"/><g id="lc_bub"></g>
   <rect x="-60" y="-10" width="120" height="120" rx="10" fill="#4f9c3f" stroke="#3b2a20" stroke-width="5"/>
   <rect x="-34" y="16" width="68" height="68" rx="6" fill="#fffbe8" stroke="#3b2a20" stroke-width="3"/>
   <text y="60" text-anchor="middle" font-size="15" font-weight="900" fill="#8a7a50">SƯỢNG</text>
   <text id="lc_snow" y="-70" text-anchor="middle" font-size="64" style="display:none">❄️</text>
  </g>
 </g>
 <circle r="140" fill="none" stroke="#c98a3d" stroke-width="14"/><circle r="140" fill="none" stroke="#3b2a20" stroke-width="4"/>
</g>
<g id="zzz" style="display:none"><text id="z1" font-size="44" font-weight="900" fill="#fff" stroke="#3b2a20" stroke-width="7" paint-order="stroke">Z</text><text id="z2" font-size="34" font-weight="900" fill="#fff" stroke="#3b2a20" stroke-width="6" paint-order="stroke">z</text><text id="z3" font-size="26" font-weight="900" fill="#fff" stroke="#3b2a20" stroke-width="5" paint-order="stroke">z</text></g>
<g id="poll" transform="translate(360,590)" style="display:none"></g>
<text id="follow" x="360" y="1195" text-anchor="middle" font-size="34" fill="#fff" stroke="#3b2a20" stroke-width="8" paint-order="stroke" style="display:none">Theo dõi để xem tập sau</text>
'''

EXTRA_JS = r'''
const SUN=__SUN__, FLAME=__FLAME__, LENS=__LENS__, SLEEP=__SLEEP__, POLL=__POLL__, COLD=__COLD__, FOLLOW=__FOLLOW__;
function frame(t){frame0(t);extra(t);}
const rects=(parent,n,fn)=>{for(let i=0;i<n;i++){const g=document.createElementNS(NS,"g");parent.appendChild(g);fn(g,i);}};
// lưới 25 cái bánh (kính lúp B)
rects($("lb_grid"),25,(g,i)=>{const x=-80+(i%5)*40,y=-80+Math.floor(i/5)*40;g.id="lbn"+i;g.setAttribute("data-x",x);g.setAttribute("data-y",y);
 g.innerHTML='<rect x="-17" y="-17" width="34" height="34" rx="4" fill="#4f9c3f" stroke="#3b2a20" stroke-width="3"/><path d="M-17 0H17M0 -17V17" stroke="#e9f3d0" stroke-width="2.5"/>';});
rects($("lc_bub"),9,(g,i)=>{g.id="lcb"+i;g.innerHTML='<circle r="'+(5+(i%3)*3)+'" fill="#e8f6ff" stroke="#fff" stroke-width="2"/>';});
// thẻ bình chọn
const ROWS=[["LUỘC MẤY TIẾNG?",["6 TIẾNG","8 TIẾNG","12 TIẾNG"],"#ffcf40"],["NẤU NGÀY NÀO?",["25 TẾT","28 TẾT","29 TẾT"],"#8be07a"],["TỰ NẤU HAY MUA?",["TỰ NẤU","MUA SẴN"],"#9ec5ff"]];
(function(){const p=$("poll");let h='<rect x="-310" y="-250" width="620" height="500" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/><text y="-190" text-anchor="middle" font-size="44" fill="#d94b3a" font-weight="900">NHÀ BẠN THÌ SAO?</text>';
 ROWS.forEach((r,i)=>{const y=-100+i*115,n=r[1].length;h+='<g id="pr'+i+'" transform="translate(0,'+y+')"><text y="-22" text-anchor="middle" font-size="27" fill="#3b2a20" font-weight="900">'+r[0]+'</text>';
  r[1].forEach((c,k)=>{const x=(k-(n-1)/2)*(n==3?190:230);h+='<rect x="'+(x-86)+'" y="-6" width="172" height="52" rx="26" fill="'+r[2]+'" stroke="#3b2a20" stroke-width="4"/><text x="'+x+'" y="30" text-anchor="middle" font-size="24" fill="#3b2a20" font-weight="900">'+c+'</text>';});
  h+='</g>';});
 p.innerHTML=h;})();
const lerpK=(L,t)=>{let i=0;while(i<L.length-1&&t>=L[i+1][0])i++;if(i>=L.length-1)return L[i][1];const a=L[i],b=L[i+1],u=Math.min(1,Math.max(0,(t-a[0])/(b[0]-a[0])));return a[1]+(b[1]-a[1])*u};
function extra(t){
 // lửa yếu/mạnh
 const lv=lerpK(FLAME,t),f=(1+0.12*Math.sin(t*22)+0.06*Math.sin(t*37))*lv;
 $("flame").setAttribute("transform","translate(0,-4) scale("+((1+0.05*Math.sin(t*19))*(0.55+0.45*lv))+","+f+")");
 // kính lúp
 let mode=null;for(const k of ["A","B","C"]){if(t>=LENS[k][0]&&t<LENS[k][1])mode=k;}
 const lg=$("lensg");if(mode){const w=LENS[mode],p=pop(t,w[0],0.4),o=Math.min(1,(w[1]-t)/0.25);lg.style.display="";
  lg.setAttribute("transform","translate(400,430) scale("+Math.max(0.01,p*Math.min(1,o))+")");
  $("lensA").style.display=mode=="A"?"":"none";$("lensB").style.display=mode=="B"?"":"none";$("lensC").style.display=mode=="C"?"":"none";
  const u=Math.min(1,Math.max(0,(t-w[0])/(w[1]-w[0]-0.3)));
  if(mode=="A"){const sz=148*(1-0.9*u);const r=$("la_raw");r.setAttribute("x",-sz/2);r.setAttribute("y",-sz/2);r.setAttribute("width",sz);r.setAttribute("height",sz);
   $("la_txt").setAttribute("opacity",Math.max(0,1-u*2.2));$("la_arr").setAttribute("transform","scale("+(0.88+0.06*Math.sin(t*9))+")");}
  if(mode=="B"){const n=Math.floor(25*u*1.15);for(let i=0;i<25;i++){const g=$("lbn"+i),x=+g.getAttribute("data-x"),y=+g.getAttribute("data-y"),q=i<n?pop(t,w[0]+(i/25)*(w[1]-w[0]-0.3)/1.15,0.3):0;g.setAttribute("transform","translate("+x+","+y+") scale("+Math.max(0.001,q)+")");}}
  if(mode=="C"){const cold=t>=COLD;for(let i=0;i<9;i++){const ph=cold?0.55:((t*0.7+i*0.37)%1);const g=$("lcb"+i);g.setAttribute("transform","translate("+(-120+i*30+(cold?0:Math.sin(t*3+i)*6))+","+(120-ph*220)+")");g.setAttribute("opacity",cold?0.5:1);}
   $("lc_snow").style.display=cold?"":"none";$("lc_snow").setAttribute("transform","scale("+pop(t,COLD,0.3)+")");}
 }else lg.style.display="none";
 // Tí ngủ gật: nghiêng người + chữ Z
 const c=charState("ti",t),sl=t>=SLEEP[0]&&t<SLEEP[1];
 if(c.vis&&sl){const bob=Math.sin(t*1.6)*2.5,rot=9+Math.sin(t*1.6)*3;
  $("c_ti").setAttribute("transform","translate("+c.x+","+(G+bob)+") rotate("+rot+") scale("+(c.flip*S)+","+S+") translate(-100,-400)");}
 $("zzz").style.display=sl?"":"none";if(sl){[["z1",0],["z2",0.4],["z3",0.8]].forEach(([id,o],i)=>{const ph=((t*0.6+o)%1);const el=$(id);el.setAttribute("x",c.x+40+i*16);el.setAttribute("y",G-300-ph*70-i*20);el.setAttribute("opacity",Math.sin(ph*3.14));});}
 // thẻ bình chọn
 const pl=$("poll");const pv=t>=POLL[0]&&t<POLL[1];pl.style.display=pv?"":"none";
 if(pv){const po=Math.min(1,(POLL[1]-t)/0.25),pp=pop(t,POLL[0],0.4);pl.setAttribute("transform","translate(360,590) scale("+Math.max(0.01,pp*po)+")");
  for(let i=0;i<3;i++){$("pr"+i).setAttribute("opacity",Math.min(1,Math.max(0,(t-POLL[0]-0.35-i*0.35)/0.25)));}}
 $("follow").style.display=(t>=FOLLOW[0])?"":"none";if(t>=FOLLOW[0])$("follow").setAttribute("opacity",Math.min(1,(t-FOLLOW[0])/0.3)*Math.min(1,Math.max(0,(FOLLOW[1]-t)/0.3)));
}
'''


def build():
    h = m.HTML.replace("<__POSES_DEFS__/>", '<clipPath id="lens"><circle cx="0" cy="0" r="140"/></clipPath>' + m.poses_markup())
    h = h.replace("function frame(t){", "function frame0(t){", 1)
    # chữ lớn trên huy hiệu tự thu nhỏ cho vừa khung
    h = h.replace('$("blabel").textContent=b[4];$("bbig").textContent=b[5];',
                  '$("blabel").textContent=b[4];const bg=$("bbig");bg.textContent=b[5];bg.setAttribute("font-size",36);const bw=bg.getBBox().width;if(bw>140)bg.setAttribute("font-size",36*140/bw);', 1)
    h = h.replace("const rise=Math.min(1,Math.max(0,(t-9.0)/2.6));",
                  "const rise=Math.min(1,Math.max(0,(t-SUN[0])/2.6))*(1-Math.min(1,Math.max(0,(t-SUN[1])/1.2)));", 1)
    h = h.replace('<g id="badge"', EXTRA_SVG + '<g id="badge"', 1)
    h = h.replace("</script></body>", EXTRA_JS + "</script></body>", 1)
    rep = {
        "__W__": str(W), "__H__": str(H), "__G__": str(GROUND), "__GG__": str(GROUND - 10), "__GH__": str(H - GROUND),
        "__BEATS__": json.dumps([list(b) for b in BEATS], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
        "__CHARS__": json.dumps({k: [list(r) for r in v] for k, v in CHARS.items()}),
        "__SKY__": json.dumps([list(r) for r in SKY]), "__NIGHT__": json.dumps([list(r) for r in NIGHT]),
        "__KETTLE__": json.dumps(list(KETTLE)),
        "__SUN__": json.dumps(list(SUN)), "__FLAME__": json.dumps([list(r) for r in FLAME]),
        "__LENS__": json.dumps({k: list(v) for k, v in LENS.items()}), "__SLEEP__": json.dumps(list(SLEEP)),
        "__POLL__": json.dumps(list(POLL)), "__COLD__": json.dumps(COLD), "__FOLLOW__": json.dumps([s("T12", 0.3), END]),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap1.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap1_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Bánh chưng luộc thâu đêm")  # kênh Nếp Nhà Xưa trong OfflineYtb
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
