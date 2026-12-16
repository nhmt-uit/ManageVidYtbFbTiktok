#!/usr/bin/env python3
"""Tập 4 "Nếp Nhà Xưa": bánh chưng Bắc, bánh tét Nam (~48 giây, 9:16, giọng Thiện Minh, cảnh ban ngày).

Chạy: python3 tools/make_tap4.py          → docs/scenes/tap4/tap4.mp4 (+ tap4.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap4.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap4/voice/T1..T12.wav (T12 = "Nhớ ngày" cắt từ "Nhớ ngày xưa").
Dùng lại khung của make_scene_banh_chung_dem.py; thêm nồi bánh trên nền và các thẻ minh hoạ
(hai loại bánh, lá, dao/dây cắt, nhân, ruột giống nhau, bình chọn). Cuối video nồi biến mất để nối vòng.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap4")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, cứ đến Tết,", "nhà nào cũng nấu", "một nồi bánh nếp", "thật to"]),
    ("T2", ["Tí thắc mắc:", "Sao bánh nhà mình", "hình vuông,", "còn của dì", "trong miền Nam", "lại hình trụ,", "dài như khúc gỗ vậy bà?"]),
    ("T3", ["Bà cười:", "Ngoài Bắc gói", "bánh chưng,", "còn trong Nam", "họ gói bánh tét"]),
    ("T4", ["Bánh chưng", "dùng lá dong,", "gói thành khối vuông"]),
    ("T5", ["Bánh tét dùng", "lá chuối, cuộn tròn", "rồi buộc chặt", "thành khúc dài"]),
    ("T6", ["Bánh chưng", "dùng dao cắt", "thành miếng vuông.", "Còn bánh tét,", "người ta dùng luôn", "dây buộc cắt", "thành khoanh tròn"]),
    ("T7", ["Nghe nói chữ", "tét cũng từ", "cách cắt đó mà ra"]),
    ("T8", ["Bánh tét trong Nam", "còn nhiều kiểu nhân:", "nhân chuối,", "nhân đậu đen"]),
    ("T9", ["Nhưng lạ là,", "bóc lớp lá ra,", "ruột hai loại bánh", "đều là nếp,", "đậu xanh", "và thịt heo"]),
    ("T10", ["Tí gật gù:", "Thì ra khác hình,", "khác lá, mà vẫn", "cùng một cái Tết"]),
    ("T11", ["Dịp Tết này,", "nhà bạn gói", "bánh chưng,", "hay bánh tét?"]),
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
    cmp=[s("T2", 0.1), e("T3", 0.3)], cmpL=ch("hình vuông"), cmpR=ch("lại hình trụ"), cmpQ=ch("còn của dì"), cmpT2=ch("Ngoài Bắc"), cmpLab2=ch("Ngoài Bắc"), cmpLab3=ch("còn trong Nam"),
    two=[s("T4", -0.1), e("T5", 0.3)], twoLeaf1=ch("dùng lá dong"), twoCake1=ch("gói thành"), twoLeaf2=ch("lá chuối"), twoCake2=ch("rồi buộc"),
    cut=[s("T6", -0.1), e("T7", 0.3)], cutR=ch("Còn bánh tét"), cutK=ch("dùng dao"), cutS=ch("dây buộc cắt"), cutT2=ch("Nghe nói"),
    nhan=[s("T8", -0.1), e("T8", 0.3)], nhanA=s("T8", 0.15), nhanB=s("T8", 0.5), nhanC=ch("nhân chuối"), nhanD=ch("nhân đậu đen"),
    ruot=[s("T9", -0.1), e("T10", 0.3)], ruotL=ch("bóc lớp lá"), ruotR=ch("bóc lớp lá", 0.3), ruotEq=ch("ruột hai"), chip=[ch("đều là nếp"), ch("đậu xanh"), ch("và thịt heo")], ruotT2=ch("Thì ra"),
    poll=[s("T11", 0.1), s("T12", 0.1)], pollA=e("T11", -1.3), pollB=e("T11", -0.7),
    follow=[[s("T11", 0.6), END]],
)

GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "TẾT, NỒI BÁNH", *GOLD, "BÀ NẤU", "NỒI BÁNH"),
    (s("T2"), "VUÔNG HAY DÀI?", *RED, "TÍ HỎI", "SAO VẬY?"),
    (s("T3"), "CHƯNG VÀ TÉT", *GRN, "BÀ NÓI", "2 LOẠI BÁNH"),
    (s("T4"), "BÁNH CHƯNG", *BLUE, "LÁ DONG", "KHỐI VUÔNG"),
    (s("T5"), "BÁNH TÉT", *ORG, "LÁ CHUỐI", "KHÚC DÀI"),
    (s("T6"), "DAO HAY DÂY?", *GOLD, "CÁCH CẮT", "DAO / DÂY"),
    (s("T7"), "TÉT = CẮT DÂY", *GRN, "NGHE NÓI", "CHỮ TÉT"),
    (s("T8"), "NHIỀU KIỂU NHÂN", *RED, "BÁNH TÉT", "NHÂN LẠ"),
    (s("T9"), "RUỘT GIỐNG NHAU", *BLUE, "BÓC LÁ", "GIỐNG NHAU"),
    (s("T10"), "CÙNG MỘT CÁI TẾT", *ORG, "TÍ GẬT", "CÙNG TẾT"),
    (s("T11"), "CHƯNG HAY TÉT?", *GRN, "TẾT NÀY", "BẠN CHỌN?"),
    (s("T12"), "NHỚ NGÀY...", *GOLD, "XƯA", "ƠI"),
]

CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (s("T3", 0.3), 230, "chi_tay", 1, 1), (e("T3"), 230, "dung", 1, 1),
           (s("T6"), 230, "chi_tay", 1, 1), (e("T6"), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (e("T2"), 120, "dung", 1, 1),
           (s("T9"), 120, "ngac_nhien", 1, 1), (e("T9"), 120, "dung", 1, 1)],
    "ong": [(0, 960, "dung", -1, 0)],
}
DAY = ("#8fc8ee", "#fde0b0")
SKY = [(0, *DAY), (END, *DAY)]
NIGHT = [(0, 0.0), (END, 0.0)]
KETTLE = (-20.0, -19.0)
SUN = (-3.0, 1e6)

PROPS_SVG = r'''
<g id="nbpot" transform="translate(480,800)" style="display:none">
 <ellipse cx="0" cy="-1" rx="100" ry="10" fill="#3b2a20" opacity=".15"/>
 <g id="steam"></g>
 <rect x="-76" y="-96" width="152" height="94" rx="14" fill="#6b7380" stroke="#3b2a20" stroke-width="5"/>
 <rect x="-84" y="-104" width="168" height="18" rx="9" fill="#8c95a1" stroke="#3b2a20" stroke-width="5"/>
 <path d="M-76 -70Q-100 -70 -100 -52M76 -70Q100 -70 100 -52" stroke="#3b2a20" stroke-width="7" fill="none" stroke-linecap="round"/>
 <path d="M-56 -88V-14" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".35"/>
</g>
'''

EXTRA_SVG = r'''
<g id="c_cmp" transform="translate(360,590)" style="display:none"></g>
<g id="c_two" transform="translate(360,590)" style="display:none"></g>
<g id="c_cut" transform="translate(360,590)" style="display:none"></g>
<g id="c_nhan" transform="translate(360,590)" style="display:none"></g>
<g id="c_ruot" transform="translate(360,590)" style="display:none"></g>
<g id="c_poll" transform="translate(360,590)" style="display:none"></g>
<text id="follow" x="360" y="1195" text-anchor="middle" font-size="34" fill="#fff" stroke="#3b2a20" stroke-width="8" paint-order="stroke" style="display:none">Theo dõi để xem tập sau</text>
'''

EXTRA_JS = r'''
const SUN=__SUN__, CFG=__CFG__;
function frame(t){frame0(t);extra(t);}
const clamp=x=>Math.min(1,Math.max(0,x));
const mk=(parent,html,tf)=>{const g=document.createElementNS(NS,"g");if(tf)g.setAttribute("transform",tf);g.innerHTML=html;parent.appendChild(g);return g;};
const ST='stroke="#3b2a20" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"';
const SQ=(x,y,w)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+w+'" rx="6"';
const FR={
 chung:'<g '+ST+'><rect x="-42" y="-42" width="84" height="84" rx="8" fill="#4f9c3f"/><path d="M-42 -14H42M-42 14H42M-14 -42V42M14 -42V42" stroke="#e3d28a" stroke-width="3.5" fill="none"/></g>',
 tet:'<g '+ST+'><rect x="-78" y="-28" width="156" height="56" rx="26" fill="#7fbf4a"/><path d="M-50 -27V27M-22 -28V28M6 -28V28M34 -28V28M60 -26V26" stroke="#d8c06a" stroke-width="5" fill="none"/></g>',
 ladong:'<g '+ST+'><path d="M-62 0Q-30 -38 62 0Q-30 38 -62 0Z" fill="#2f7a2f"/><path d="M-56 0H56" stroke="#9fd48a" stroke-width="3" fill="none"/></g>',
 lachuoi:'<g '+ST+'><path d="M-62 0Q-30 -38 62 0Q-30 38 -62 0Z" fill="#8fd36a"/><path d="M-56 0H56M-34 -14L-24 0M-4 -17L6 0M26 -12L34 0" stroke="#4f9c3f" stroke-width="3" fill="none"/></g>',
 sqslice:'<g '+ST+'><rect x="-40" y="-40" width="80" height="80" rx="6" fill="#4f9c3f"/><rect x="-34" y="-34" width="68" height="68" fill="#fdf3dc" stroke="none"/><rect x="-24" y="-24" width="48" height="48" fill="#c9d870" stroke="none"/><rect x="-11" y="-11" width="22" height="22" rx="4" fill="#f2a99a" stroke="none"/><circle cx="-3" cy="-3" r="3.5" fill="#fff" stroke="none"/></g>',
 rdslice:'<g '+ST+'><circle r="40" fill="#7fbf4a"/><circle r="34" fill="#fdf3dc" stroke="none"/><circle r="25" fill="#c9d870" stroke="none"/><circle r="12" fill="#f2a99a" stroke="none"/><circle cx="-3" cy="-3" r="3.5" fill="#fff" stroke="none"/></g>',
 rdplain:'<g '+ST+'><circle r="40" fill="#7fbf4a"/><circle r="34" fill="#fdf3dc" stroke="none"/></g>',
 cban:'<g '+ST+'><ellipse rx="19" ry="14" fill="#ffd84a"/><path d="M-10 -6Q0 4 10 -6M-12 2Q0 12 12 2" fill="none" stroke="#c9a227" stroke-width="2.5"/></g>',
 cdau:'<g '+ST+'><circle r="15" fill="#3b2a2a"/><ellipse cx="-5" cy="-5" rx="5" ry="3" fill="#fff" stroke="none" opacity=".5"/></g>',
 knife:'<g '+ST+'><rect x="-7" y="-92" width="14" height="46" rx="6" fill="#8a5a2a"/><path d="M-24 -46H24L24 18L0 34L-24 18Z" fill="#cfd6dd"/></g>'
};
const placeF=(g,t,t0,x,y,sc,rot)=>{const p=pop(t,t0,0.35);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+x+","+y+") rotate("+(rot||0)+") scale("+Math.max(0.001,sc*p)+")");};
const FF=(parent,name)=>mk(parent,FR[name],"");
const TX=(parent,txt,y,fs,fill,x)=>{const el=document.createElementNS(NS,"text");el.setAttribute("text-anchor","middle");el.setAttribute("x",x||0);el.setAttribute("y",y);el.setAttribute("font-size",fs);el.setAttribute("font-weight",900);el.setAttribute("fill",fill);el.setAttribute("stroke","#fff");el.setAttribute("stroke-width",6);el.setAttribute("paint-order","stroke");el.textContent=txt;parent.appendChild(el);return el;};
const BASE='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/>';
const win=(id,w,t)=>{const g=$(id),v=t>=w[0]&&t<w[1];g.style.display=v?"":"none";if(v){const sc=Math.max(0.01,pop(t,w[0],0.4)*Math.min(1,(w[1]-t)/0.25));g.setAttribute("transform","translate(360,590) scale("+sc+")");}return v;};
const show=(el,v)=>{el.style.display=v?"":"none"};
// nồi bánh trên nền, hơi nước
const potSteam=[0,1,2].map(i=>mk($("steam"),'<circle r="16" fill="#fff" stroke="#3b2a20" stroke-width="3"/>',""));
// thẻ hai loại bánh (hook)
const cmp=$("c_cmp");cmp.innerHTML=BASE;
const cm_t1=TX(cmp,"VUÔNG HAY DÀI?",-160,40,"#d94b3a"),cm_t2=TX(cmp,"CHƯNG VÀ TÉT",-160,40,"#2f8f3f");
const cmL=FF(cmp,"chung"),cmR=FF(cmp,"tet"),cm_q=TX(cmp,"?",20,110,"#d94b3a",0);
const cmLa=TX(cmp,"NHÀ MÌNH",150,26,"#3b2a20",-150),cmRa=TX(cmp,"NHÀ DÌ (MIỀN NAM)",150,24,"#3b2a20",150);
// thẻ lá + bánh
const two=$("c_two");two.innerHTML=BASE;
TX(two,"LÁ GÓI, HÌNH DÁNG",-160,36,"#3b6fd9");
const twL1=FF(two,"ladong"),twC1=FF(two,"chung"),twL2=FF(two,"lachuoi"),twC2=FF(two,"tet");
const twT=[TX(two,"LÁ DONG",-5,24,"#2f7a2f",-150),TX(two,"KHỐI VUÔNG",160,24,"#3b2a20",-150),TX(two,"LÁ CHUỐI",-5,24,"#4f9c3f",150),TX(two,"KHÚC DÀI",160,24,"#3b2a20",150)];
// thẻ dao / dây
const cut=$("c_cut");cut.innerHTML=BASE;
const ct_t1=TX(cut,"DAO HAY DÂY?",-160,40,"#d94b3a"),ct_t2=TX(cut,"TÉT = CẮT BẰNG DÂY",-160,34,"#2f8f3f");
const ctQ=[0,1,2,3].map(i=>mk(cut,'<g '+ST+'><rect x="-20" y="-20" width="40" height="40" rx="4" fill="#4f9c3f"/><rect x="-14" y="-14" width="28" height="28" fill="#fdf3dc" stroke="none"/></g>',""));
const ctK=FF(cut,"knife");
const ctS=[0,1,2,3].map(i=>mk(cut,'<g '+ST+'><rect x="-17" y="-28" width="34" height="56" rx="12" fill="#7fbf4a"/><circle r="0"/><path d="M-5 -26V26" stroke="#d8c06a" stroke-width="4" fill="none"/></g>',""));
const ctStr=mk(cut,'<path d="M0 -60V60" stroke="#fff" stroke-width="9" stroke-linecap="round"/><path d="M0 -60V60" stroke="#d94b3a" stroke-width="5" stroke-linecap="round"/><circle cy="-60" r="9" fill="#d94b3a" stroke="#3b2a20" stroke-width="3"/><circle cy="60" r="9" fill="#d94b3a" stroke="#3b2a20" stroke-width="3"/>',"");
const ctL=[TX(cut,"DAO → MIẾNG VUÔNG",150,22,"#3b2a20",-150),TX(cut,"DÂY → KHOANH TRÒN",150,22,"#3b2a20",150)];
// thẻ nhân
const nhn=$("c_nhan");nhn.innerHTML=BASE;
TX(nhn,"NHÂN BÁNH TÉT",-160,40,"#d94b3a");
const nhS=[FF(nhn,"rdplain"),FF(nhn,"rdplain")],nhC=[FF(nhn,"cban"),FF(nhn,"cdau")];
const nhT=[TX(nhn,"NHÂN CHUỐI",140,28,"#c9a227",-140),TX(nhn,"NHÂN ĐẬU ĐEN",140,28,"#3b2a2a",140)];
// thẻ ruột giống nhau
const rut=$("c_ruot");rut.innerHTML=BASE;
const ru_t1=TX(rut,"RUỘT GIỐNG NHAU",-160,38,"#3b6fd9"),ru_t2=TX(rut,"CÙNG MỘT CÁI TẾT",-160,38,"#e07a1f");
const ruL=FF(rut,"sqslice"),ruR=FF(rut,"rdslice"),ruEq=TX(rut,"=",20,90,"#d94b3a",0);
const ruN=[TX(rut,"BÁNH CHƯNG",100,24,"#3b2a20",-150),TX(rut,"BÁNH TÉT",100,24,"#3b2a20",150)];
const ruCh=[["NẾP","#fdf3dc",-150],["ĐẬU XANH","#c9d870",0],["THỊT HEO","#f2a99a",150]].map(c=>mk(rut,'<rect x="-66" y="-22" width="132" height="44" rx="22" fill="'+c[1]+'" stroke="#3b2a20" stroke-width="4"/>',"translate("+c[2]+",160)"));
ruCh.forEach((g,i)=>TX(g,["NẾP","ĐẬU XANH","THỊT HEO"][i],8,20,"#3b2a20",0));
const ruSp=[-250,250].map(x=>TX(rut,"✨",-70,56,"#ffcf40",x));
// thẻ bình chọn
const pol=$("c_poll");pol.innerHTML=BASE;
TX(pol,"NHÀ BẠN GÓI GÌ?",-160,40,"#d94b3a");
const poC=[["BÁNH CHƯNG","lá dong, vuông","#ffcf40",-150,"chung",1.5],["BÁNH TÉT","lá chuối, khúc dài","#9ec5ff",150,"tet",1.0]].map(c=>{
 const g=mk(pol,'<rect x="-125" y="-110" width="250" height="250" rx="22" fill="'+c[2]+'" stroke="#3b2a20" stroke-width="5"/>',"translate("+c[3]+",20)");
 mk(g,FR[c[4]],"translate(0,-30) scale("+c[5]+")");TX(g,c[0],66,30,"#3b2a20",0);TX(g,c[1],106,22,"#3b2a20",0);return g;});
function extra(t){
 $("stove").style.display="none";$("glowc").style.display="none";
 $("stream").setAttribute("d","M444 448 Q440 550 446 664");
 // nồi bánh
 const ps=pop(t,CFG.pot,0.4)*(1-clamp((t-CFG.reset)/0.3));$("nbpot").style.display=ps>0.001?"":"none";
 $("nbpot").setAttribute("transform","translate(480,800) scale("+Math.max(0.001,ps)+")");
 potSteam.forEach((g,i)=>{const ph=((t*0.5+i/3)%1);g.setAttribute("transform","translate("+(-30+i*30+Math.sin(t*3+i)*6)+","+(-118-ph*80)+") scale("+(0.5+ph*0.7)+")");g.setAttribute("opacity",Math.min(1,(1-ph)*1.5)*0.9);});
 // thẻ hook
 if(win("c_cmp",CFG.cmp,t)){
  const two2=t>=CFG.cmpT2;show(cm_t1,!two2);show(cm_t2,two2);
  placeF(cmL,t,CFG.cmpL,-150,10,1.6);placeF(cmR,t,CFG.cmpR,150,10,1.2);
  show(cm_q,t>=CFG.cmpQ&&!two2);cm_q.setAttribute("transform","scale("+Math.max(0.01,pop(t,CFG.cmpQ,0.4))+")");cm_q.setAttribute("transform-origin","0 20");
  cmLa.textContent=t>=CFG.cmpLab2?"BÁNH CHƯNG":"NHÀ MÌNH";cmRa.textContent=t>=CFG.cmpLab3?"BÁNH TÉT":"NHÀ DÌ (MIỀN NAM)";
 }
 // thẻ lá
 if(win("c_two",CFG.two,t)){
  placeF(twL1,t,CFG.twoLeaf1,-150,-85,1.0);placeF(twC1,t,CFG.twoCake1,-150,52,1.3);
  placeF(twL2,t,CFG.twoLeaf2,150,-85,1.0);placeF(twC2,t,CFG.twoCake2,150,52,1.15);
  twT[0].style.display=pop(t,CFG.twoLeaf1,0.3)>0.001?"":"none";twT[1].style.display=pop(t,CFG.twoCake1,0.3)>0.001?"":"none";
  twT[2].style.display=pop(t,CFG.twoLeaf2,0.3)>0.001?"":"none";twT[3].style.display=pop(t,CFG.twoCake2,0.3)>0.001?"":"none";
  twT[0].setAttribute("y",-48);twT[2].setAttribute("y",-48);
 }
 // thẻ dao / dây
 if(win("c_cut",CFG.cut,t)){
  const t2=t>=CFG.cutT2;show(ct_t1,!t2);show(ct_t2,t2);
  const gk=clamp((t-CFG.cutK-0.5)/0.6)*16,pk=pop(t,CFG.cut[0]+0.1,0.35);
  ctQ.forEach((g,i)=>{const sx=i%2?1:-1,sy=i<2?-1:1;g.setAttribute("transform","translate("+(-150+sx*(21+gk))+","+(0+sy*(21+gk))+") scale("+Math.max(0.001,pk)+")");});
  const ky=-120+clamp((t-CFG.cutK)/0.5)*100,ko=t>=CFG.cutK?1-clamp((t-CFG.cutK-1.0)/0.3):0;
  ctK.style.display=ko>0?"":"none";ctK.setAttribute("transform","translate(-150,"+ky+")");ctK.setAttribute("opacity",ko);
  const gs=clamp((t-CFG.cutS-0.4)/0.8)*14,pr=pop(t,CFG.cutR,0.35);
  ctS.forEach((g,i)=>{g.style.display=pr>0.001?"":"none";g.setAttribute("transform","translate("+(150+(i-1.5)*(36+gs*0.6)+(i-1.5)*gs)+",0) scale("+Math.max(0.001,pr)+")");});
  const so=t>=CFG.cutS?Math.min(1,pop(t,CFG.cutS,0.3))*(1-clamp((t-CFG.cutS-1.6)/0.3)):0;
  ctStr.style.display=so>0.01?"":"none";ctStr.setAttribute("transform","translate("+(150+Math.sin((t-CFG.cutS)*3)*0)+",0)");ctStr.setAttribute("opacity",so);
  show(ctL[0],t>=CFG.cutK);show(ctL[1],t>=CFG.cutS);
 }
 // thẻ nhân
 if(win("c_nhan",CFG.nhan,t)){
  placeF(nhS[0],t,CFG.nhanA,-140,-10,1.6);placeF(nhS[1],t,CFG.nhanB,140,-10,1.6);
  placeF(nhC[0],t,CFG.nhanC,-140,-10,1.6);placeF(nhC[1],t,CFG.nhanD,140,-10,1.6);
  show(nhT[0],t>=CFG.nhanC);show(nhT[1],t>=CFG.nhanD);
 }
 // thẻ ruột giống nhau
 if(win("c_ruot",CFG.ruot,t)){
  const tt=t>=CFG.ruotT2;show(ru_t1,!tt);show(ru_t2,tt);
  placeF(ruL,t,CFG.ruotL,-150,-30,1.7);placeF(ruR,t,CFG.ruotR,150,-30,1.7);
  show(ruEq,t>=CFG.ruotEq);ruEq.setAttribute("opacity",clamp((t-CFG.ruotEq)/0.3));
  ruN.forEach((x,i)=>{show(x,t>=CFG.ruotL+0.3);});
  ruCh.forEach((g,i)=>{const p=pop(t,CFG.chip[i],0.3);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+[-150,0,150][i]+",160) scale("+Math.max(0.001,p)+")");});
  ruSp.forEach((x,i)=>{show(x,tt);x.setAttribute("transform","scale("+(0.8+0.25*Math.sin(t*6+i*2))+")");x.setAttribute("transform-origin",(i?250:-250)+" -70");});
 }
 // thẻ bình chọn
 if(win("c_poll",CFG.poll,t)){poC[0].setAttribute("opacity",clamp((t-CFG.pollA)/0.25));poC[1].setAttribute("opacity",clamp((t-CFG.pollB)/0.25));}
 let fo=0;CFG.follow.forEach(w=>{if(t>=w[0]&&t<w[1])fo=Math.min(1,(t-w[0])/0.3)*Math.min(1,Math.max(0,(w[1]-t)/0.3));});
 $("follow").style.display=fo>0?"":"none";$("follow").setAttribute("opacity",fo);
}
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
    html_path = os.path.abspath(os.path.join(OUT, "tap4.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap4_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Bánh chưng bánh tét khác nhau chỗ nào")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap4.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
