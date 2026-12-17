#!/usr/bin/env python3
"""Tập 6 "Nếp Nhà Xưa": ủ lửa bằng tro (~43 giây, 9:16, giọng Thiện Minh bản F, tối → sáng).

Chạy: python3 tools/make_tap6.py          → docs/scenes/tap6/tap6.mp4 (+ tap6.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap6.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap6/voice/T1..T12.wav (giọng đã chỉnh cao +2 cung, nhanh 8%, to 30%; bản gốc ở voice_goc/).
Dùng lại khung của make_scene_banh_chung_dem.py (trời tối → sáng như tập 1); thêm bếp tro trên nền và các thẻ minh hoạ
(hỏi sao không dập lửa, que diêm quý, than cháy nhanh, mặt cắt tro, sáng gạt tro, tro và than, bình chọn).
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap6")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, cứ tối đến,", "bếp nấu xong", "là bà vùi mấy", "cục than hồng", "vào tro bếp"]),
    ("T2", ["Tí thắc mắc:", "Bà ơi, sao bà", "không dập lửa", "cho tắt hẳn,", "mà lại phủ tro lên vậy?"]),
    ("T3", ["Bà cười:", "Để sáng mai", "còn lửa,", "khỏi phải nhóm", "lại từ đầu"]),
    ("T4", ["Ngày xưa chưa", "có bật lửa,", "một que diêm", "rất quý,", "nên ông bà giữ", "lửa như giữ của"]),
    ("T5", ["Than hồng để ngoài", "không khí thì", "cháy hết rất nhanh"]),
    ("T6", ["Phủ một lớp", "tro dày lên,", "than ít tiếp xúc", "không khí,", "nên chỉ âm ỉ", "cháy chậm"]),
    ("T7", ["Tro lại dẫn", "nhiệt kém, nên", "giữ hơi nóng", "trong lòng", "đống than"]),
    ("T8", ["Sáng ra, bà gạt", "lớp tro, thổi nhẹ,", "than lại hồng lên,", "rồi bén vào củi"]),
    ("T9", ["Tro và than,", "cứ tưởng cháy là", "không còn liên quan,", "nhưng lại", "liên quan đến lạ"]),
    ("T10", ["Tí gật gù:", "Thì ra tro không", "dập lửa, mà là", "chăn đắp cho", "lửa ngủ"]),
    ("T11", ["Ở chỗ bạn ở,", "có còn nhà nào", "ủ lửa bằng", "tro không?"]),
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
    reset=round(END - 0.3, 3), bep=0.2,
    cover=[ch("là bà vùi"), ch("vào tro bếp", 0.5)], uncover=[ch("lớp tro"), ch("lớp tro", 1.0)], blow=ch("lớp tro", 0.6), wood=ch("rồi bén"),
    hook=[s("T2", 0.1), e("T3", 0.3)], hkSun=ch("Để sáng mai"), hkX=ch("khỏi phải nhóm"),
    diem=[s("T4", -0.1), e("T4", 0.3)], dmA=ch("có bật lửa"), dmB=ch("một que diêm"), dmC=ch("rất quý"), dmD=ch("nên ông bà"),
    nhanh=[s("T5", -0.1), e("T5", 0.3)], nhS=ch("cháy hết"),
    tro=[s("T6", -0.1), e("T7", 0.3)], troAsh=ch("tro dày"), troAir=ch("than ít tiếp"), troT2=s("T7"), troHeat=ch("giữ hơi nóng"),
    sang=[s("T8", -0.1), e("T8", 0.3)], sgA=ch("Sáng ra"), sgB=ch("lớp tro"), sgC=ch("than lại hồng"), sgD=ch("rồi bén"),
    chan=[s("T9", -0.1), e("T10", 0.3)], chQ=ch("cứ tưởng"), chOk=ch("nhưng lại"), chT2=s("T10"), chBl=ch("chăn đắp"),
    poll=[s("T11", 0.1), s("T12", 0.1)], pollA=e("T11", -1.5), pollB=e("T11", -0.8),
    follow=[[s("T11", 0.6), END]],
)

GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "TỐI, VÙI THAN", *GOLD, "BÀ VÙI", "THAN HỒNG"),
    (s("T2"), "SAO KHÔNG DẬP LỬA?", *RED, "TÍ HỎI", "SAO VẬY?"),
    (s("T3"), "SÁNG MAI CÒN LỬA", *GRN, "BÀ NÓI", "GIỮ LỬA"),
    (s("T4"), "CHƯA CÓ BẬT LỬA", *BLUE, "QUE DIÊM", "RẤT QUÝ"),
    (s("T5"), "THAN CHÁY HẾT NHANH", *ORG, "KHÔNG KHÍ", "CHÁY NHANH"),
    (s("T6"), "THIẾU KHÔNG KHÍ", *GOLD, "TRO PHỦ", "CHÁY CHẬM"),
    (s("T7"), "TRO GIỮ NHIỆT", *GRN, "TRO", "DẪN NHIỆT KÉM"),
    (s("T8"), "SÁNG RA, THỔI NHẸ", *RED, "SÁNG", "LỬA LẠI"),
    (s("T9"), "TRO VÀ THAN", *BLUE, "LIÊN QUAN", "ĐẾN LẠ"),
    (s("T10"), "CHĂN CHO LỬA NGỦ", *ORG, "TÍ GẬT", "LỬA NGỦ"),
    (s("T11"), "CÒN AI LÀM VẬY?", *GRN, "BẠN Ở ĐÂU", "CÒN KHÔNG?"),
    (s("T12"), "NHỚ NGÀY...", *GOLD, "XƯA", "ƠI"),
]

CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (s("T1", 1.0), 230, "chi_tay", 1, 1), (e("T1"), 230, "dung", 1, 1),
           (s("T8"), 230, "chi_tay", 1, 1), (e("T8"), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (e("T2"), 120, "dung", 1, 1),
           (s("T9"), 120, "ngac_nhien", 1, 1), (e("T9"), 120, "dung", 1, 1)],
    "ong": [(0, 960, "dung", -1, 0)],
}
DUSK, NIGHT_C, DAWN, DAY = ("#3c4f8f", "#f2a05c"), ("#0c1236", "#2b3a73"), ("#6a7fc0", "#ffb27a"), ("#8fc8ee", "#fde0b0")
SKY = [(0, *NIGHT_C), (s("T8", -0.3), *NIGHT_C), (s("T8", 1.2), *DAWN), (s("T9"), *DAY), (e("T11"), *DAY), (END, *NIGHT_C)]
NIGHT = [(0, 1.0), (s("T8", -0.3), 1.0), (s("T8", 1.2), 0.2), (s("T9"), 0.0), (e("T11"), 0.0), (END, 1.0)]
KETTLE = (-20.0, -19.0)
SUN = (s("T8", 0.2), 1e6)

PROPS_SVG = r'''
<g id="nbbep" transform="translate(470,800)" style="display:none">
 <ellipse cx="0" cy="-1" rx="110" ry="10" fill="#3b2a20" opacity=".2"/>
 <circle id="bglow" cx="0" cy="-48" r="55" fill="#ff7a2a" opacity=".3"/>
 <g id="bgrp"></g>
</g>
'''

EXTRA_SVG = r'''
<g id="c_hook" transform="translate(360,590)" style="display:none"></g>
<g id="c_diem" transform="translate(360,590)" style="display:none"></g>
<g id="c_nhanh" transform="translate(360,590)" style="display:none"></g>
<g id="c_tro" transform="translate(360,590)" style="display:none"></g>
<g id="c_sang" transform="translate(360,590)" style="display:none"></g>
<g id="c_chan" transform="translate(360,590)" style="display:none"></g>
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
 lua:'<g '+ST+'><path d="M0 -50Q22 -22 18 0Q16 18 0 20Q-16 18 -18 0Q-22 -22 0 -50Z" fill="#ff8a3a"/><path d="M0 -26Q10 -10 6 4Q0 12 -6 4Q-10 -10 0 -26Z" fill="#ffd84a" stroke="none"/></g>',
 cui:'<g '+ST+'><rect x="-40" y="-12" width="80" height="24" rx="12" fill="#8a5a2a"/><circle cx="-40" cy="0" r="10" fill="#d9a05a"/><circle cx="40" cy="0" r="10" fill="#d9a05a"/></g>',
 than:'<g '+ST+'><ellipse rx="30" ry="22" fill="#4a3030"/><ellipse cx="-4" cy="2" rx="18" ry="11" fill="#ff6a2a" stroke="none"/><path d="M-12 -4L-2 4L6 -2L14 6" stroke="#ffd84a" stroke-width="3" fill="none"/></g>',
 tro:'<g '+ST+'><path d="M-54 0Q-34 -44 0 -48Q34 -44 54 0Z" fill="#b9b4ad"/><circle cx="-14" cy="-18" r="3" fill="#8e8982" stroke="none"/><circle cx="12" cy="-26" r="3" fill="#8e8982" stroke="none"/><circle cx="22" cy="-10" r="3" fill="#8e8982" stroke="none"/></g>',
 hop:'<g '+ST+'><rect x="-36" y="-22" width="72" height="44" rx="6" fill="#d94b3a"/><rect x="-30" y="-8" width="60" height="12" fill="#f4e2b0" stroke="none"/><path d="M-30 -2H30" stroke="#8a2a1a" stroke-width="2" fill="none"/></g>',
 que:'<g '+ST+'><path d="M-34 30L28 -26" stroke-width="7" fill="none"/><circle cx="30" cy="-28" r="9" fill="#d94b3a"/></g>',
 bat:'<g '+ST+'><rect x="-22" y="-8" width="44" height="52" rx="8" fill="#9ec5ff"/><rect x="-14" y="-24" width="28" height="18" rx="4" fill="#cfd6dd"/></g>',
 ruong:'<g '+ST+'><rect x="-46" y="-8" width="92" height="52" rx="8" fill="#a9772f"/><path d="M-46 8H46" stroke-width="3" fill="none"/><rect x="-10" y="4" width="20" height="14" rx="3" fill="#ffd84a"/></g>'
};
const placeF=(g,t,t0,x,y,sc,rot)=>{const p=pop(t,t0,0.35);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+x+","+y+") rotate("+(rot||0)+") scale("+Math.max(0.001,sc*p)+")");};
const FF=(parent,name)=>mk(parent,FR[name],"");
const TX=(parent,txt,y,fs,fill,x)=>{const el=document.createElementNS(NS,"text");el.setAttribute("text-anchor","middle");el.setAttribute("x",x||0);el.setAttribute("y",y);el.setAttribute("font-size",fs);el.setAttribute("font-weight",900);el.setAttribute("fill",fill);el.setAttribute("stroke","#fff");el.setAttribute("stroke-width",6);el.setAttribute("paint-order","stroke");el.textContent=txt;parent.appendChild(el);return el;};
const BASE='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/>';
const win=(id,w,t)=>{const g=$(id),v=t>=w[0]&&t<w[1];g.style.display=v?"":"none";if(v){const sc=Math.max(0.01,pop(t,w[0],0.4)*Math.min(1,(w[1]-t)/0.25));g.setAttribute("transform","translate(360,590) scale("+sc+")");}return v;};
const show=(el,v)=>{el.style.display=v?"":"none"};
// bếp tro trên nền: đá kê, than, tro phủ, củi + lửa
const bg=$("bgrp");
[-62,0,62].forEach(x=>mk(bg,'<g '+ST+'><ellipse rx="26" ry="20" fill="#8e8982"/></g>',"translate("+x+",-18)"));
const bpC=[[-30,-36],[8,-44],[34,-34]].map(c=>mk(bg,FR.than,"translate("+c[0]+","+c[1]+") scale(.8)"));
const bpAsh=mk(bg,'<g '+ST+'><path d="M-80 -22Q-60 -96 0 -100Q60 -96 80 -22Z" fill="#b9b4ad"/><circle cx="-30" cy="-50" r="4" fill="#8e8982" stroke="none"/><circle cx="20" cy="-70" r="4" fill="#8e8982" stroke="none"/><circle cx="44" cy="-42" r="4" fill="#8e8982" stroke="none"/></g>',"");
const bpLog=mk(bg,FR.cui,""),bpFl=mk(bg,FR.lua,"");
const bpZ=TX(bg,"Zz",-120,34,"#9ec5ff",30);
// thẻ hook: sao không dập lửa
const hk=$("c_hook");hk.innerHTML=BASE;
const hk_t1=TX(hk,"SAO KHÔNG DẬP LỬA?",-160,38,"#d94b3a"),hk_t2=TX(hk,"SÁNG MAI CÒN LỬA",-160,38,"#2f8f3f");
const hkA=FF(hk,"tro"),hkC=FF(hk,"than"),hkSun=mk(hk,'<g '+ST+'><circle r="28" fill="#ffd84a"/><path d="M0 -40V-52M0 40V52M-40 0H-52M40 0H52M-28 -28L-36 -36M28 -28L36 -36M-28 28L-36 36M28 28L36 36" fill="none"/></g>',"");
const hkX=TX(hk,"NHÓM LẠI ✖",150,32,"#e8402f",0),hkZ=TX(hk,"Zz",-40,44,"#9ec5ff",60);
// thẻ que diêm
const dm=$("c_diem");dm.innerHTML=BASE;
const dm_t=TX(dm,"CHƯA CÓ BẬT LỬA",-160,38,"#3b6fd9");
const dmB=FF(dm,"bat"),dmX1=TX(dm,"✖",20,110,"#e8402f",-150),dmH=FF(dm,"hop"),dmQ=FF(dm,"que"),dmSp=TX(dm,"✨",-20,52,"#ffcf40",60),dmCh=FF(dm,"ruong"),dmF=FF(dm,"lua");
const dmT=[TX(dm,"RẤT QUÝ",140,28,"#e07a1f",60),TX(dm,"GIỮ LỬA NHƯ GIỮ CỦA",185,24,"#3b2a20",0)];
// thẻ than cháy nhanh
const nh=$("c_nhanh");nh.innerHTML=BASE;
TX(nh,"THAN NGOÀI KHÔNG KHÍ",-160,34,"#d94b3a");
const nhC=FF(nh,"than"),nhF=FF(nh,"lua"),nhW=[0,1,2].map(i=>mk(nh,'<path d="M-90 0Q-60 -14 -30 0T30 0T90 0" stroke="#7fb4e8" stroke-width="6" fill="none" stroke-linecap="round"/>',"")),nhT=TX(nh,"CHÁY HẾT NHANH",150,34,"#e8402f",0);
// thẻ mặt cắt tro
const tr=$("c_tro");tr.innerHTML=BASE+'<rect x="-290" y="70" width="580" height="110" rx="14" fill="#8a6a46" stroke="#3b2a20" stroke-width="4"/>';
const tr_t1=TX(tr,"THIẾU KHÔNG KHÍ",-160,38,"#3b6fd9"),tr_t2=TX(tr,"TRO GIỮ NHIỆT",-160,38,"#2f8f3f");
const trC=mk(tr,'<g '+ST+'><ellipse rx="60" ry="30" fill="#4a3030"/><ellipse cx="-4" cy="2" rx="38" ry="16" fill="#ff6a2a" stroke="none"/></g>',"translate(0,60)");
const trA=mk(tr,'<g '+ST+'><path d="M-120 70Q-100 -30 0 -36Q100 -30 120 70Z" fill="#b9b4ad"/><circle cx="-50" cy="10" r="5" fill="#8e8982" stroke="none"/><circle cx="20" cy="-10" r="5" fill="#8e8982" stroke="none"/><circle cx="60" cy="20" r="5" fill="#8e8982" stroke="none"/></g>',"");
const trAir=[0,1,2].map(i=>mk(tr,'<path d="M-40 0H10M-2 -10L10 0L-2 10" stroke="#3b9ae0" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',""));
const trX=TX(tr,"✖",20,70,"#e8402f",-130);
const trH=[0,1,2].map(i=>mk(tr,'<path d="M0 -8Q8 -18 0 -28Q-8 -38 0 -48" stroke="#e8402f" stroke-width="6" fill="none" stroke-linecap="round"/>',""));
// thẻ sáng ra
const sg=$("c_sang");sg.innerHTML=BASE+'<rect x="-290" y="70" width="580" height="110" rx="14" fill="#8a6a46" stroke="#3b2a20" stroke-width="4"/>';
const sg_t=TX(sg,"SÁNG RA: GẠT TRO",-160,38,"#d94b3a");
const sgC=mk(sg,'<g '+ST+'><ellipse rx="60" ry="30" fill="#4a3030"/><ellipse id="sgglow" cx="-4" cy="2" rx="38" ry="16" fill="#ff6a2a" stroke="none"/></g>',"translate(0,60)");
const sgA=mk(sg,'<g '+ST+'><path d="M-120 70Q-100 -30 0 -36Q100 -30 120 70Z" fill="#b9b4ad"/><circle cx="-50" cy="10" r="5" fill="#8e8982" stroke="none"/><circle cx="20" cy="-10" r="5" fill="#8e8982" stroke="none"/></g>',"");
const sgSt=mk(sg,'<g '+ST+'><path d="M0 0L-90 -90" stroke-width="9" fill="none"/></g>',"");
const sgP=TX(sg,"phù…",-20,44,"#3b6fd9",-130),sgLog=FF(sg,"cui"),sgFl=FF(sg,"lua");
// thẻ tro và than
const ch2=$("c_chan");ch2.innerHTML=BASE;
const chT1=TX(ch2,"TRO VÀ THAN",-160,38,"#3b6fd9"),chT2=TX(ch2,"CHĂN CHO LỬA NGỦ",-160,38,"#e07a1f");
const chA=FF(ch2,"tro"),chB=FF(ch2,"than"),chQ=TX(ch2,"?",30,100,"#d94b3a",0),chOk=TX(ch2,"LIÊN QUAN!",150,32,"#2f8f3f",0);
const chBl=mk(ch2,'<g '+ST+'><path d="M-110 20Q-100 -50 0 -54Q100 -50 110 20Z" fill="#b9b4ad"/><path d="M-80 -4Q0 -26 80 -4M-70 18Q0 0 70 18" stroke="#8e8982" stroke-width="5" fill="none"/></g>',"");
const chZ=TX(ch2,"Zz",-90,56,"#9ec5ff",90);
// thẻ bình chọn
const pol=$("c_poll");pol.innerHTML=BASE;
TX(pol,"CÒN AI Ủ LỬA BẰNG TRO?",-160,30,"#d94b3a");
const poC=[["CÒN","quê mình vẫn có","#ffcf40",-150,false],["HẾT RỒI","chỉ còn trong ký ức","#9ec5ff",150,true]].map(c=>{
 const g=mk(pol,'<rect x="-125" y="-110" width="250" height="250" rx="22" fill="'+c[2]+'" stroke="#3b2a20" stroke-width="5"/>',"translate("+c[3]+",20)");
 mk(g,FR.tro,"translate(-6,10) scale(1.5)");mk(g,FR.than,"translate(0,-20) scale(1.2)");if(c[4])TX(g,"✖",30,110,"#e8402f",0);
 TX(g,c[0],74,34,"#3b2a20",0);TX(g,c[1],112,21,"#3b2a20",0);return g;});
function extra(t){
 $("stove").style.display="none";$("glowc").style.display="none";
 $("stream").setAttribute("d","M444 448 Q440 550 446 664");
 // bếp tro trên nền
 const ps=pop(t,CFG.bep,0.4)*(1-clamp((t-CFG.reset)/0.3));$("nbbep").style.display=ps>0.001?"":"none";
 $("nbbep").setAttribute("transform","translate(470,800) scale("+Math.max(0.001,ps)+")");
 const cov=clamp((t-CFG.cover[0])/(CFG.cover[1]-CFG.cover[0]))*(1-clamp((t-CFG.uncover[0])/(CFG.uncover[1]-CFG.uncover[0])))*(t<CFG.reset?1:0);
 bpAsh.style.display=cov>0.01?"":"none";bpAsh.setAttribute("transform","translate(0,"+((1-cov)*-0)+") scale(1,"+Math.max(0.01,cov)+")");bpAsh.setAttribute("transform-origin","0 -22");
 const blow=t>=CFG.blow&&t<CFG.reset?1:0;
 bpC.forEach((g,i)=>g.style.opacity=cov>0.5?0.35+0.1*Math.sin(t*3+i):1);
 $("bglow").setAttribute("opacity",(cov>0.5?0.12:0.32+0.1*blow)+0.04*Math.sin(t*6));
 const wd=clamp((t-CFG.wood)/0.5)*(t<CFG.reset?1:0);
 bpLog.style.display=wd>0.01?"":"none";bpLog.setAttribute("transform","translate(0,"+(-62)+") scale("+wd+")");
 bpFl.style.display=wd>0.01?"":"none";bpFl.setAttribute("transform","translate(0,"+(-86)+") scale("+(wd*(1+0.08*Math.sin(t*14)))+")");
 bpZ.style.display=cov>0.9?"":"none";bpZ.setAttribute("opacity",0.6+0.4*Math.sin(t*3));
 // thẻ hook
 if(win("c_hook",CFG.hook,t)){
  const sw=t>=CFG.hkSun;show(hk_t1,!sw);show(hk_t2,sw);
  placeF(hkC,t,CFG.hook[0]+0.2,0,40,2.0);placeF(hkA,t,CFG.hook[0]+0.7,0,60,2.3);hkA.setAttribute("opacity",0.95);
  show(hkZ,true);hkZ.setAttribute("opacity",0.6+0.4*Math.sin(t*3));
  placeF(hkSun,t,CFG.hkSun,-200,-70,1.3);show(hkX,t>=CFG.hkX);hkX.setAttribute("opacity",clamp((t-CFG.hkX)/0.25));
 }
 // thẻ que diêm
 if(win("c_diem",CFG.diem,t)){
  placeF(dmB,t,CFG.dmA,-150,0,1.6);show(dmX1,t>=CFG.dmA+0.3);
  placeF(dmH,t,CFG.dmB,60,20,1.4);placeF(dmQ,t,CFG.dmB+0.1,90,-20,1.2);show(dmSp,t>=CFG.dmC);dmSp.setAttribute("transform","scale("+(0.8+0.25*Math.sin(t*6))+")");dmSp.setAttribute("transform-origin","60 -20");
  show(dmT[0],t>=CFG.dmC);placeF(dmCh,t,CFG.dmD,-60,-30,0.01+0);dmCh.style.display="none";dmF.style.display="none";show(dmT[1],t>=CFG.dmD);dmT[1].setAttribute("opacity",clamp((t-CFG.dmD)/0.3));
 }
 // thẻ than cháy nhanh
 if(win("c_nhanh",CFG.nhanh,t)){
  const sh=1-0.7*clamp((t-CFG.nhS)/(CFG.nhanh[1]-CFG.nhS-0.4));
  placeF(nhC,t,CFG.nhanh[0]+0.2,0,70,2.0*sh);
  placeF(nhF,t,CFG.nhanh[0]+0.4,0,20-30*(1-sh),(1.8*sh)*(1+0.1*Math.sin(t*14)));
  nhW.forEach((g,i)=>{const ph=((t*0.6+i/3)%1);g.setAttribute("transform","translate("+(-150+ph*300)+","+(-70+i*50)+")");g.setAttribute("opacity",Math.sin(ph*Math.PI));});
  show(nhT,t>=CFG.nhS);nhT.setAttribute("opacity",clamp((t-CFG.nhS)/0.25));
 }
 // thẻ mặt cắt tro
 if(win("c_tro",CFG.tro,t)){
  const t2=t>=CFG.troT2;show(tr_t1,!t2);show(tr_t2,t2);
  placeF(trC,t,CFG.tro[0]+0.15,0,60,1.0);
  const ap=pop(t,CFG.troAsh,0.4);trA.style.display=ap>0.001?"":"none";trA.setAttribute("transform","translate(0,"+(0)+") scale(1,"+Math.max(0.001,ap)+")");trA.setAttribute("transform-origin","0 70");
  trAir.forEach((g,i)=>{const ph=((t*0.5+i/3)%1);const x=-270+ph*150;g.style.display=t>=CFG.troAir?"":"none";g.setAttribute("transform","translate("+x+","+(-10+i*40)+")");g.setAttribute("opacity",ph>0.9?(1-ph)*10:1);});
  show(trX,t>=CFG.troAir+0.6&&!t2);trX.setAttribute("opacity",clamp((t-CFG.troAir-0.6)/0.25));
  trH.forEach((g,i)=>{const ph=((t*0.7+i/3)%1);g.style.display=t>=CFG.troHeat?"":"none";g.setAttribute("transform","translate("+(-60+i*60)+","+(30-ph*40)+")");g.setAttribute("opacity",Math.sin(ph*Math.PI));});
 }
 // thẻ sáng ra
 if(win("c_sang",CFG.sang,t)){
  sg_t.textContent=t<CFG.sgB?"SÁNG RA":(t<CFG.sgC?"GẠT TRO, THỔI NHẸ":(t<CFG.sgD?"THAN HỒNG LÊN":"BÉN VÀO CỦI"));
  placeF(sgC,t,CFG.sang[0]+0.1,0,60,1.0);
  const up=clamp((t-CFG.sgB)/0.8);sgA.setAttribute("transform","translate("+(up*180)+","+(up*10)+") scale(1,"+(1-up*0.6)+")");sgA.setAttribute("transform-origin","0 70");sgA.style.opacity=1-up*0.7;
  show(sgSt,t>=CFG.sgB-0.2&&t<CFG.sgB+1.2);sgSt.setAttribute("transform","translate("+(60+up*130)+",50)");
  show(sgP,t>=CFG.sgB+0.8&&t<CFG.sgC+0.4);
  $("sgglow").setAttribute("fill",t>=CFG.sgC?"#ffd84a":"#ff6a2a");
  const wd=clamp((t-CFG.sgD)/0.5);placeF(sgLog,t,CFG.sgD,0,10,1.6);placeF(sgFl,t,CFG.sgD+0.2,0,-30,2.0*(1+0.08*Math.sin(t*14)));
 }
 // thẻ tro và than / chăn cho lửa ngủ
 if(win("c_chan",CFG.chan,t)){
  const t2=t>=CFG.chT2;show(chT1,!t2);show(chT2,t2);
  placeF(chA,t,CFG.chan[0]+0.1,-130,20,2.2);placeF(chB,t,CFG.chan[0]+0.4,130,30,2.2);
  chA.style.display=t2?"none":chA.style.display;chB.setAttribute("transform",t2?"translate(0,70) scale(2.2)":chB.getAttribute("transform"));
  show(chQ,t>=CFG.chQ&&t<CFG.chOk&&!t2);show(chOk,t>=CFG.chOk&&!t2);chOk.setAttribute("opacity",clamp((t-CFG.chOk)/0.25));
  const bp=pop(t,CFG.chBl,0.4);chBl.style.display=(t2&&bp>0.001)?"":"none";chBl.setAttribute("transform","translate(0,"+(40)+") scale("+Math.max(0.001,bp)+")");
  show(chZ,t>=CFG.chBl);chZ.setAttribute("opacity",0.6+0.4*Math.sin(t*3));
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
    html_path = os.path.abspath(os.path.join(OUT, "tap6.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap6_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Ủ lửa bằng tro giữ lửa cả đêm")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap6.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
