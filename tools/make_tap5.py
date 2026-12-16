#!/usr/bin/env python3
"""Tập 5 "Nếp Nhà Xưa": ấm trà trong trái dừa khô (~42 giây, 9:16, giọng Thiện Minh, cảnh ban ngày).

Chạy: python3 tools/make_tap5.py          → docs/scenes/tap5/tap5.mp4 (+ tap5.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap5.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap5/voice/T1..T12.wav (T12 = "Nhớ ngày" cắt từ "Nhớ ngày xưa").
Dùng lại khung của make_scene_banh_chung_dem.py; thêm ấm trà trên nền và các thẻ minh hoạ
(ấm vào dừa, cưa nắp nạo ruột, mặt cắt giữ nhiệt, vỏ cứng, ra đồng, nhóm bếp → giữ ấm, bình chọn).
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_scene_banh_chung_dem as m  # noqa: E402

W, H, FPS, GROUND = m.W, m.H, 30, m.GROUND
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "docs", "scenes", "tap5")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, ban sớm,", "bà pha một", "ấm trà nóng"]),
    ("T2", ["Tí thắc mắc:", "Bà ơi, sao bà lại", "cho ấm trà vào", "trong trái dừa khô", "vậy?"]),
    ("T3", ["Bà cười:", "Để trà nóng lâu,", "không cần điện,", "cũng không cần phích"]),
    ("T4", ["Người ta cưa", "phần đầu trái dừa", "khô làm nắp,", "rồi nạo sạch", "cơm dừa bên trong,", "phơi thật khô"]),
    ("T5", ["Rồi đặt ấm trà", "vừa pha vào,", "đậy nắp lại"]),
    ("T6", ["Vỏ dừa dày, lại", "có lớp xơ xốp,", "chứa đầy những", "khe khí nhỏ"]),
    ("T7", ["Không khí kẹt", "trong xơ dẫn nhiệt", "rất kém, nên hơi nóng", "khó thoát ra ngoài"]),
    ("T8", ["Lớp vỏ cứng", "còn giữ cho ấm", "khỏi bị va đập"]),
    ("T9", ["Người ta còn", "dùng nó giữ ấm", "khoai, cơm", "để đem ra đồng"]),
    ("T10", ["Tưởng chỉ dùng", "nhóm bếp,", "hoá ra vỏ dừa", "còn có công dụng đó"]),
    ("T11", ["Ở chỗ bạn ở,", "có còn ai giữ ấm", "trà bằng vỏ", "trái dừa không?"]),
    ("T12", ["Nhớ ngày..."]),
]
GAPS = {"T2": 0.45, "T12": 0.2}  # khoảng nghỉ trước câu (mặc định 0.55)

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


CFG = dict(
    reset=round(END - 0.3, 3), pot=s("T1", 0.15),
    hook=[s("T2", 0.1), e("T3", 0.3)], hookT=ch("cho ấm trà"), hookC=ch("trong trái dừa"), hookIn=ch("Để trà"), hookT2=ch("Để trà"), hookE=ch("không cần điện"), hookP=ch("cũng không cần"),
    make=[s("T4", -0.1), e("T5", 0.3)], mkCut=ch("Người ta cưa"), mkScoop=ch("rồi nạo sạch"), mkDry=ch("phơi thật khô"), mkPut=ch("Rồi đặt"), mkLid=ch("đậy nắp"),
    xo=[s("T6", -0.1), e("T7", 0.3)], xoWall=s("T6"), xoBub=ch("có lớp xơ"), xoHeat=ch("Không khí kẹt"), xoBlock=ch("khó thoát"),
    vo=[s("T8", -0.1), e("T8", 0.3)], voHit=ch("khỏi bị va"),
    dong=[s("T9", -0.1), e("T9", 0.3)], dgA=ch("khoai"), dgB=ch("khoai", 0.5),
    ban=[s("T10", -0.1), e("T10", 0.3)], bnA=ch("Tưởng chỉ"), bnB=ch("hoá ra"),
    poll=[s("T11", 0.1), s("T12", 0.1)], pollA=e("T11", -1.5), pollB=e("T11", -0.8),
    follow=[[s("T11", 0.6), END]],
)

GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "SÁNG SỚM, ẤM TRÀ", *GOLD, "BÀ PHA", "ẤM TRÀ"),
    (s("T2"), "TRÀ TRONG TRÁI DỪA?", *RED, "TÍ HỎI", "SAO VẬY?"),
    (s("T3"), "NÓNG LÂU, KHÔNG ĐIỆN", *GRN, "BÀ NÓI", "NÓNG LÂU"),
    (s("T4"), "LÀM TRÁI DỪA", *BLUE, "CƯA NẮP", "NẠO RỖNG"),
    (s("T5"), "ĐẶT ẤM VÀO", *ORG, "ĐẬY NẮP", "LẠI"),
    (s("T6"), "XƠ DỪA XỐP", *GOLD, "XƠ DỪA", "KHE KHÍ"),
    (s("T7"), "KHÔNG KHÍ GIỮ NHIỆT", *GRN, "NHIỆT", "KHÓ THOÁT"),
    (s("T8"), "VỎ CỨNG BẢO VỆ", *RED, "VỎ CỨNG", "CHỐNG VA"),
    (s("T9"), "GIỮ ẤM KHOAI, CƠM", *BLUE, "RA ĐỒNG", "KHOAI, CƠM"),
    (s("T10"), "NHÓM BẾP, GIỮ ẤM", *ORG, "VỎ DỪA", "CÒN GIỮ ẤM"),
    (s("T11"), "CÒN AI LÀM VẬY?", *GRN, "BẠN Ở ĐÂU", "CÒN KHÔNG?"),
    (s("T12"), "NHỚ NGÀY...", *GOLD, "XƯA", "ƠI"),
]

CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (s("T3", 0.3), 230, "chi_tay", 1, 1), (e("T3"), 230, "dung", 1, 1),
           (s("T7"), 230, "chi_tay", 1, 1), (e("T7"), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (e("T2"), 120, "dung", 1, 1),
           (s("T10"), 120, "ngac_nhien", 1, 1), (e("T10"), 120, "dung", 1, 1)],
    "ong": [(0, 960, "dung", -1, 0)],
}
DAY = ("#8fc8ee", "#fde0b0")
SKY = [(0, *DAY), (END, *DAY)]
NIGHT = [(0, 0.0), (END, 0.0)]
KETTLE = (-20.0, -19.0)
SUN = (-3.0, 1e6)

PROPS_SVG = r'''
<g id="nbtea" transform="translate(480,800)" style="display:none">
 <ellipse cx="0" cy="-1" rx="70" ry="8" fill="#3b2a20" opacity=".15"/>
 <g id="steam"></g>
 <g transform="translate(0,-34) scale(1.5)" stroke="#3b2a20" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
  <path d="M-30 -8 Q-30 -36 0 -36 Q30 -36 30 -8 Q30 14 0 14 Q-30 14 -30 -8Z" fill="#c98a3d"/>
  <path d="M28 -14 Q50 -28 52 -40 Q40 -26 26 -22Z" fill="#c98a3d"/>
  <path d="M-30 -16 Q-54 -16 -50 2 Q-47 12 -29 8" fill="none" stroke-width="5"/>
  <ellipse cx="0" cy="-37" rx="12" ry="5" fill="#a9772f"/><circle cx="0" cy="-45" r="5" fill="#a9772f"/>
  <path d="M-16 -24Q-8 -30 0 -28" stroke="#fff" stroke-width="4" fill="none" opacity=".5"/>
 </g>
</g>
'''

EXTRA_SVG = r'''
<g id="c_hook" transform="translate(360,590)" style="display:none"></g>
<g id="c_make" transform="translate(360,590)" style="display:none"></g>
<g id="c_xo" transform="translate(360,590)" style="display:none"></g>
<g id="c_vo" transform="translate(360,590)" style="display:none"></g>
<g id="c_dong" transform="translate(360,590)" style="display:none"></g>
<g id="c_ban" transform="translate(360,590)" style="display:none"></g>
<g id="c_poll" transform="translate(360,590)" style="display:none"></g>
<text id="follow" x="360" y="1195" text-anchor="middle" font-size="34" fill="#fff" stroke="#3b2a20" stroke-width="8" paint-order="stroke" style="display:none">Theo dõi để xem tập sau</text>
'''

EXTRA_JS = r'''
const SUN=__SUN__, CFG=__CFG__;
function frame(t){frame0(t);extra(t);}
const clamp=x=>Math.min(1,Math.max(0,x));
const mk=(parent,html,tf)=>{const g=document.createElementNS(NS,"g");if(tf)g.setAttribute("transform",tf);g.innerHTML=html;parent.appendChild(g);return g;};
const ST='stroke="#3b2a20" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"';
const FR={
 tea:'<g '+ST+'><path d="M-30 -8 Q-30 -36 0 -36 Q30 -36 30 -8 Q30 14 0 14 Q-30 14 -30 -8Z" fill="#c98a3d"/><path d="M28 -14 Q50 -28 52 -40 Q40 -26 26 -22Z" fill="#c98a3d"/><path d="M-30 -16 Q-54 -16 -50 2 Q-47 12 -29 8" fill="none" stroke-width="5"/><ellipse cx="0" cy="-37" rx="12" ry="5" fill="#a9772f"/><circle cx="0" cy="-45" r="5" fill="#a9772f"/><path d="M-16 -24Q-8 -30 0 -28" stroke="#fff" stroke-width="4" fill="none" opacity=".5"/></g>',
 body:'<g '+ST+'><ellipse rx="70" ry="78" fill="#8a3b22"/><path d="M-44 -26Q-26 -56 8 -60" stroke="#f0b08a" stroke-width="7" fill="none" opacity=".55"/><path d="M-36 38Q-4 62 40 36" stroke="#5a2314" stroke-width="5" fill="none" opacity=".5"/><path d="M-62 -6Q-66 20 -52 44M62 -6Q66 20 52 44" stroke="#5a2314" stroke-width="3" fill="none" opacity=".5"/></g>',
 lid:'<g '+ST+'><path d="M-54 -42Q0 -112 54 -42Q0 -34 -54 -42Z" fill="#7a3220"/><path d="M-28 -66Q-10 -88 12 -86" stroke="#f0b08a" stroke-width="5" fill="none" opacity=".5"/><rect x="-6" y="-100" width="12" height="16" rx="4" fill="#c8a070"/></g>',
 khoai:'<g '+ST+'><path d="M-24 -4Q-22 -22 0 -22Q24 -22 26 -4Q26 14 0 16Q-24 14 -24 -4Z" fill="#c9824a"/><circle cx="-8" cy="-6" r="3" fill="#8a4a24" stroke="none"/><circle cx="8" cy="2" r="3" fill="#8a4a24" stroke="none"/></g>',
 com:'<g '+ST+'><path d="M-30 -10H30Q30 22 0 22Q-30 22 -30 -10Z" fill="#9ec5ff"/><path d="M-26 -10Q-18 -32 0 -34Q18 -32 26 -10Z" fill="#fff"/></g>',
 cui:'<g '+ST+'><rect x="-40" y="-12" width="80" height="24" rx="12" fill="#8a5a2a"/><circle cx="-40" cy="0" r="10" fill="#d9a05a"/><circle cx="40" cy="0" r="10" fill="#d9a05a"/></g>',
 lua:'<g '+ST+'><path d="M0 -50Q22 -22 18 0Q16 18 0 20Q-16 18 -18 0Q-22 -22 0 -50Z" fill="#ff8a3a"/><path d="M0 -26Q10 -10 6 4Q0 12 -6 4Q-10 -10 0 -26Z" fill="#ffd84a" stroke="none"/></g>'
};
const placeF=(g,t,t0,x,y,sc,rot)=>{const p=pop(t,t0,0.35);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+x+","+y+") rotate("+(rot||0)+") scale("+Math.max(0.001,sc*p)+")");};
const FF=(parent,name)=>mk(parent,FR[name],"");
const TX=(parent,txt,y,fs,fill,x)=>{const el=document.createElementNS(NS,"text");el.setAttribute("text-anchor","middle");el.setAttribute("x",x||0);el.setAttribute("y",y);el.setAttribute("font-size",fs);el.setAttribute("font-weight",900);el.setAttribute("fill",fill);el.setAttribute("stroke","#fff");el.setAttribute("stroke-width",6);el.setAttribute("paint-order","stroke");el.textContent=txt;parent.appendChild(el);return el;};
const BASE='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/>';
const win=(id,w,t)=>{const g=$(id),v=t>=w[0]&&t<w[1];g.style.display=v?"":"none";if(v){const sc=Math.max(0.01,pop(t,w[0],0.4)*Math.min(1,(w[1]-t)/0.25));g.setAttribute("transform","translate(360,590) scale("+sc+")");}return v;};
const show=(el,v)=>{el.style.display=v?"":"none"};
const COCO=(parent)=>{const g=mk(parent,"","");const b=mk(g,FR.body,""),o=mk(g,'<ellipse cy="-44" rx="52" ry="10" fill="#f3e6c8" stroke="#3b2a20" stroke-width="3.5"/>',""),l=mk(g,FR.lid,"");return {g,b,o,l,oe:o.firstChild};};
const potSteam=[0,1,2].map(i=>mk($("steam"),'<circle r="14" fill="#fff" stroke="#3b2a20" stroke-width="3"/>',""));
const stm=(arr,t,y0,sp,x0)=>arr.forEach((g,i)=>{const ph=((t*0.5+i/arr.length)%1);g.setAttribute("transform","translate("+((x0||0)-14+i*14+Math.sin(t*3+i)*5)+","+(y0-ph*sp)+") scale("+(0.5+ph*0.6)+")");g.setAttribute("opacity",Math.min(1,(1-ph)*1.5)*0.9);});
// thẻ hook: ấm trà vào trái dừa
const hk=$("c_hook");hk.innerHTML=BASE;
const hk_t1=TX(hk,"TRÀ TRONG TRÁI DỪA?",-160,38,"#d94b3a"),hk_t2=TX(hk,"NÓNG LÂU, KHÔNG ĐIỆN",-160,34,"#2f8f3f");
const hkT=FF(hk,"tea"),hkC=COCO(hk),hkS=[0,1,2].map(i=>mk(hk,'<circle r="10" fill="#fff" stroke="#3b2a20" stroke-width="3"/>',""));
const hkE=TX(hk,"ĐIỆN ✖",150,30,"#e8402f",-110),hkP=TX(hk,"PHÍCH ✖",150,30,"#e8402f",110);
// thẻ cưa nắp, nạo ruột, đặt ấm
const mkc=$("c_make");mkc.innerHTML=BASE;
const mk_t1=TX(mkc,"LÀM TRÁI DỪA",-160,40,"#3b6fd9"),mk_t2=TX(mkc,"ĐẶT ẤM VÀO",-160,40,"#e07a1f");
const mkCo=COCO(mkc),mkTea=FF(mkc,"tea");
const mkSaw=mk(mkc,'<g '+ST+'><rect x="-48" y="-8" width="96" height="16" rx="4" fill="#cfd6dd"/><path d="M-48 8l8 8l8-8l8 8l8-8l8 8l8-8l8 8l8-8l8 8l8-8" fill="#cfd6dd"/><rect x="40" y="-14" width="30" height="28" rx="8" fill="#8a5a2a"/></g>',"");
const mkSp=mk(mkc,'<g '+ST+'><path d="M0 0L-60 -70" stroke-width="8" fill="none"/><ellipse cx="0" cy="4" rx="16" ry="10" fill="#cfd6dd"/></g>',"");
const mkSun=mk(mkc,'<g '+ST+'><circle r="28" fill="#ffd84a"/><path d="M0 -40V-52M0 40V52M-40 0H-52M40 0H52M-28 -28L-36 -36M28 -28L36 -36M-28 28L-36 36M28 28L36 36" fill="none"/></g>',"");
const mkLab=TX(mkc,"CƯA NẮP",150,32,"#3b2a20",0);
// thẻ mặt cắt giữ nhiệt
const xo=$("c_xo");xo.innerHTML=BASE;
const xo_t=TX(xo,"VÌ SAO GIỮ NHIỆT?",-160,38,"#d94b3a");
mk(xo,'<rect x="-270" y="-110" width="170" height="220" rx="12" fill="#ffb38a" stroke="#3b2a20" stroke-width="4"/><rect x="40" y="-110" width="230" height="220" rx="12" fill="#cfe8f7" stroke="#3b2a20" stroke-width="4"/>',"");
const xoW=mk(xo,'<rect x="-100" y="-110" width="26" height="220" fill="#8a3b22" stroke="#3b2a20" stroke-width="4"/><rect x="-74" y="-110" width="114" height="220" fill="#e6c48a" stroke="#3b2a20" stroke-width="4"/>',"");
const xoB=[];for(let i=0;i<14;i++){xoB.push(mk(xo,'<circle r="9" fill="#fffbe8" stroke="#3b2a20" stroke-width="2.5"/>',""));}
const xoTea=mk(xo,FR.tea,"translate(-185,0) scale(1.4)");
TX(xo,"TRONG: NÓNG",140,24,"#e8402f",-185);TX(xo,"NGOÀI: MÁT",140,24,"#3b6fd9",155);
const xoL=[TX(xo,"VỎ",-124,20,"#8a3b22",-100),TX(xo,"XƠ XỐP",-124,22,"#a9772f",2)];
const xoH=[0,1,2].map(i=>mk(xo,'<path d="M-30 0H10M0 -10L12 0L0 10" stroke="#e8402f" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',""));
const xoX=TX(xo,"✖",30,100,"#e8402f",-36);
// thẻ vỏ cứng bảo vệ
const vo=$("c_vo");vo.innerHTML=BASE;
TX(vo,"VỎ CỨNG BẢO VỆ",-160,40,"#d94b3a");
const voG=mk(vo,'<g '+ST+'><circle r="96" fill="#8a3b22"/><circle r="66" fill="#f3e6c8"/></g>',"");
const voT=mk(vo,FR.tea,"translate(0,10) scale(1.5)");
const voFx=mk(vo,'<path d="M72 -92L96 -116M92 -66L124 -80M58 -112L62 -136" stroke="#ffcf40" stroke-width="8" stroke-linecap="round"/>',"");
const voTx=TX(vo,"cốc!",-90,44,"#e07a1f",150);
// thẻ ra đồng
const dg=$("c_dong");dg.innerHTML=BASE+'<rect x="-290" y="120" width="580" height="75" rx="14" fill="#8bd06a" stroke="#3b2a20" stroke-width="4"/>';
TX(dg,"GIỮ ẤM KHOAI, CƠM",-160,36,"#3b6fd9");
const dgC=[COCO(dg),COCO(dg)];
const dgF=[FF(dg,"khoai"),FF(dg,"com")];
const dgS=[0,1].map(i=>[0,1,2].map(k=>mk(dg,'<circle r="9" fill="#fff" stroke="#3b2a20" stroke-width="2.5"/>',"")));
// thẻ nhóm bếp → giữ ấm
const bn=$("c_ban");bn.innerHTML=BASE;
TX(bn,"NHÓM BẾP → GIỮ ẤM",-160,36,"#e07a1f");
const bnF=mk(bn,'',""),bnLog=FF(bn,"cui"),bnFire=FF(bn,"lua"),bnC=COCO(bn),bnS=[0,1,2].map(k=>mk(bn,'<circle r="9" fill="#fff" stroke="#3b2a20" stroke-width="2.5"/>',""));
const bnA=mk(bn,'<path d="M-30 0H30M14 -16L30 0L14 16" stroke="#3b2a20" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',"");
const bnT=[TX(bn,"NHÓM BẾP",150,30,"#e8402f",-150),TX(bn,"GIỮ ẤM",150,30,"#2f8f3f",150)];
// thẻ bình chọn
const pol=$("c_poll");pol.innerHTML=BASE;
TX(pol,"CÒN AI GIỮ ẤM BẰNG DỪA?",-160,30,"#d94b3a");
const poC=[["CÒN","quê mình vẫn có","#ffcf40",-150,false],["HẾT RỒI","chỉ còn trong ký ức","#9ec5ff",150,true]].map(c=>{
 const g=mk(pol,'<rect x="-125" y="-110" width="250" height="250" rx="22" fill="'+c[2]+'" stroke="#3b2a20" stroke-width="5"/>',"translate("+c[3]+",20)");
 const co=COCO(g);co.g.setAttribute("transform","translate(0,-25) scale(0.8)");if(c[4])TX(g,"✖",30,110,"#e8402f",0);
 TX(g,c[0],74,34,"#3b2a20",0);TX(g,c[1],112,21,"#3b2a20",0);return g;});
function extra(t){
 $("stove").style.display="none";$("glowc").style.display="none";
 $("stream").setAttribute("d","M444 448 Q440 550 446 664");
 // ấm trà trên nền
 const ps=pop(t,CFG.pot,0.4)*(1-clamp((t-CFG.reset)/0.3));$("nbtea").style.display=ps>0.001?"":"none";
 $("nbtea").setAttribute("transform","translate(480,800) scale("+Math.max(0.001,ps)+")");stm(potSteam,t,-130,90);
 // thẻ hook
 if(win("c_hook",CFG.hook,t)){
  const sw=t>=CFG.hookT2;show(hk_t1,!sw);show(hk_t2,sw);
  placeF(hkC.g,t,CFG.hookC,110,15,1.2);hkC.l.style.display="";hkC.o.style.display="none";
  const mv=clamp((t-CFG.hookIn)/0.7);
  placeF(hkT,t,CFG.hookT,-110+mv*200,10-mv*50,1.7*(1-mv*0.55));hkT.setAttribute("opacity",1-clamp((mv-0.8)/0.2));
  hkS.forEach((g,i)=>{const ph=((t*0.5+i/3)%1);g.style.display=(t>=CFG.hookT&&mv<0.8)?"":"none";g.setAttribute("transform","translate("+(-110+mv*200-14+i*14)+","+(-60-ph*60)+") scale("+(0.5+ph*0.6)+")");g.setAttribute("opacity",(1-ph));});
  show(hkE,t>=CFG.hookE);hkE.setAttribute("opacity",clamp((t-CFG.hookE)/0.25));show(hkP,t>=CFG.hookP);hkP.setAttribute("opacity",clamp((t-CFG.hookP)/0.25));
 }
 // thẻ cưa, nạo, đặt ấm
 if(win("c_make",CFG.make,t)){
  const put=t>=CFG.mkPut;show(mk_t1,!put);show(mk_t2,put);
  mkCo.g.setAttribute("transform","translate(0,20) scale(1.3)");
  const cutP=clamp((t-CFG.mkCut)/0.9),lift=clamp((t-CFG.mkCut-0.9)/0.4),relid=clamp((t-CFG.mkLid)/0.35);
  const lidOff=t>=CFG.mkCut+0.9&&t<CFG.mkLid;
  mkCo.l.setAttribute("transform","translate("+(lidOff?(lift*70):(1-relid)*70*(t>=CFG.mkLid?1:0))+","+(lidOff?(-lift*40):(-(1-relid)*40*(t>=CFG.mkLid?1:0)))+") rotate("+(lidOff?lift*24:(1-relid)*24*(t>=CFG.mkLid?1:0))+")");
  mkCo.o.style.display=(t>=CFG.mkCut+0.9&&t<CFG.mkLid+0.3)?"":"none";
  const dark=clamp((t-CFG.mkScoop-0.8)/0.6);mkCo.oe.setAttribute("fill",dark<1?(dark>0?mixc("#f3e6c8","#3a2218",dark):"#f3e6c8"):"#3a2218");
  const sawOn=t>=CFG.mkCut&&t<CFG.mkCut+1.0;show(mkSaw,sawOn);mkSaw.setAttribute("transform","translate("+(Math.sin(t*14)*26)+",-34) scale(1)");
  const spOn=t>=CFG.mkScoop&&t<CFG.mkScoop+1.5;show(mkSp,spOn);mkSp.setAttribute("transform","translate("+(Math.sin(t*8)*20)+","+(-30+Math.cos(t*8)*6)+") rotate("+(Math.sin(t*8)*10)+")");
  const sunP=pop(t,CFG.mkDry,0.4)*(1-clamp((t-CFG.mkPut+0.1)/0.3));mkSun.style.display=sunP>0.001?"":"none";mkSun.setAttribute("transform","translate(180,-70) scale("+Math.max(0.001,sunP)+") rotate("+(t*30)+")");
  mkLab.textContent=t<CFG.mkScoop?"CƯA NẮP":(t<CFG.mkDry?"NẠO SẠCH CƠM":(t<CFG.mkPut?"PHƠI KHÔ":(t<CFG.mkLid?"ĐẶT ẤM VÀO":"ĐẬY NẮP")));
  const tp=clamp((t-CFG.mkPut)/0.8);mkTea.style.display=(t>=CFG.mkPut&&t<CFG.mkLid+0.1)?"":"none";
  mkTea.setAttribute("transform","translate(0,"+(-150+tp*(150+20))+") scale("+(1.7*(1-tp*0.45))+")");
 }
 // thẻ mặt cắt
 if(win("c_xo",CFG.xo,t)){
  const wp=pop(t,CFG.xoWall,0.4);xoW.setAttribute("opacity",clamp(wp));xoL.forEach(x=>show(x,t>=CFG.xoWall));
  const BP=[[-60,-90],[-20,-70],[10,-95],[-50,-40],[0,-30],[20,-60],[-40,10],[-10,20],[15,0],[-55,50],[-25,60],[5,45],[-45,90],[10,85]];
  xoB.forEach((g,i)=>{const p=pop(t,CFG.xoBub+i*0.06,0.3);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+BP[i][0]+","+BP[i][1]+") scale("+Math.max(0.001,p)+")");});
  xoH.forEach((g,i)=>{const k=clamp((t-CFG.xoHeat-i*0.25)/0.9),blocked=t>=CFG.xoBlock;const x=-150+Math.min(k,1)*75;g.style.display=(t>=CFG.xoHeat)?"":"none";g.setAttribute("transform","translate("+(blocked&&k>=1?-78:x)+","+(-60+i*60)+")");g.setAttribute("opacity",blocked?0.5:1);});
  show(xoX,t>=CFG.xoBlock);xoX.setAttribute("opacity",clamp((t-CFG.xoBlock)/0.25));
  xoTea.setAttribute("transform","translate(-185,"+(Math.sin(t*3)*2)+") scale(1.4)");
 }
 // thẻ vỏ cứng
 if(win("c_vo",CFG.vo,t)){
  const hit=t>=CFG.voHit,hp=clamp((t-CFG.voHit)/0.5);
  voG.setAttribute("transform","translate("+(hit&&hp<1?Math.sin(t*50)*5*(1-hp):0)+",20)");voT.setAttribute("transform","translate(0,30) scale(1.5)");
  show(voFx,hit);voFx.setAttribute("opacity",1-hp*0.6);show(voTx,hit);voTx.setAttribute("opacity",clamp((t-CFG.voHit)/0.2));
 }
 // thẻ ra đồng
 if(win("c_dong",CFG.dong,t)){
  [[-130,CFG.dgA],[130,CFG.dgB]].forEach((c,i)=>{const co=dgC[i];placeF(co.g,t,c[1]-0.2,c[0],30,1.2);co.l.style.display="none";co.o.style.display="";co.oe.setAttribute("fill","#3a2218");
   placeF(dgF[i],t,c[1],c[0],-60+10,1.5);stm(dgS[i],t,-110,60,c[0]);dgS[i].forEach(g=>{g.style.display=t>=c[1]?"":"none";});});
 }
 // thẻ nhóm bếp → giữ ấm
 if(win("c_ban",CFG.ban,t)){
  placeF(bnLog,t,CFG.bnA,-150,70,1.5);placeF(bnFire,t,CFG.bnA+0.2,-150,10,1.3);show(bnT[0],t>=CFG.bnA);
  show(bnA,t>=CFG.bnB);bnA.setAttribute("transform","translate(0,10) scale("+Math.max(0.01,pop(t,CFG.bnB,0.3))+")");
  placeF(bnC.g,t,CFG.bnB+0.2,150,20,1.2);bnC.o.style.display="none";show(bnT[1],t>=CFG.bnB+0.2);
  bnS.forEach((g,k)=>{const ph=((t*0.5+k/3)%1);g.style.display=t>=CFG.bnB+0.4?"":"none";g.setAttribute("transform","translate("+(136+k*14)+","+(-110-ph*60)+") scale("+(0.5+ph*0.6)+")");g.setAttribute("opacity",1-ph);});
 }
 // thẻ bình chọn
 if(win("c_poll",CFG.poll,t)){poC[0].setAttribute("opacity",clamp((t-CFG.pollA)/0.25));poC[1].setAttribute("opacity",clamp((t-CFG.pollB)/0.25));}
 let fo=0;CFG.follow.forEach(w=>{if(t>=w[0]&&t<w[1])fo=Math.min(1,(t-w[0])/0.3)*Math.min(1,Math.max(0,(w[1]-t)/0.3));});
 $("follow").style.display=fo>0?"":"none";$("follow").setAttribute("opacity",fo);
}
const mixc=(a,b,u)=>mix(a,b,u);
'''


def build():
    h = m.HTML.replace("<__POSES_DEFS__/>", m.poses_markup())
    h = h.replace("function frame(t){", "function frame0(t){", 1)
    h = h.replace('$("blabel").textContent=b[4];$("bbig").textContent=b[5];',
                  '$("blabel").textContent=b[4];const bg=$("bbig");bg.textContent=b[5];bg.setAttribute("font-size",36);const bw=bg.getBBox().width;if(bw>140)bg.setAttribute("font-size",36*140/bw);', 1)
    h = h.replace("const rise=Math.min(1,Math.max(0,(t-9.0)/2.6));",
                  "const rise=Math.min(1,Math.max(0,(t-SUN[0])/2.6))*(1-Math.min(1,Math.max(0,(t-SUN[1])/1.2)));", 1)
    h = h.replace('<g id="chars">', PROPS_SVG + '<g id="chars">', 1)
    h = h.replace('<g id="badge"', EXTRA_SVG + '<g id="badge"', 1)
    h = h.replace("</script></body>", EXTRA_JS + "</script></body>", 1)
    rep = {
        "__W__": str(W), "__H__": str(H), "__G__": str(GROUND), "__GG__": str(GROUND - 10), "__GH__": str(H - GROUND),
        "__BEATS__": json.dumps([list(b) for b in BEATS], ensure_ascii=False),
        "__SUBS__": json.dumps([list(x) for x in SUBS], ensure_ascii=False),
        "__CHARS__": json.dumps({k: [list(r) for r in v] for k, v in CHARS.items()}),
        "__SKY__": json.dumps([list(r) for r in SKY]), "__NIGHT__": json.dumps([list(r) for r in NIGHT]),
        "__KETTLE__": json.dumps(list(KETTLE)), "__SUN__": json.dumps(list(SUN)),
        "__CFG__": json.dumps(CFG, ensure_ascii=False),
    }
    for k, v in rep.items():
        h = h.replace(k, v)
    return h


def main():
    os.makedirs(OUT, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT, "tap5.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap5_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Ấm trà trong trái dừa khô")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap5.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
