#!/usr/bin/env python3
"""Tập 7 "Nếp Nhà Xưa": gác bếp (~48 giây, 9:16, giọng Thiện Minh bản F nhanh 5%).

Chạy: python3 tools/make_tap7.py          → docs/scenes/tap7/tap7.mp4 (+ tap7.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap7.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap7/voice/T1..T13.wav (giọng cao +2 cung, nhanh 5%, to 30%; bản gốc ở voice_goc/).
Dùng lại khung của make_scene_banh_chung_dem.py (ban ngày); thêm giàn gác bếp trên nền và các thẻ minh hoạ
(hỏi sao cất lên bếp, hơi ấm + khói, mùa đông/mất mùa, ướp muối treo thịt, khô ráo, thịt cá, yên tâm, bếp = tủ sấy, bình chọn).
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap7")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Xưa, nhiều nhà", "có cái giàn treo", "ngay phía trên bếp,", "chất đầy thứ này", "thứ kia"]),
    ("T2", ["Tí thắc mắc:", "Bà ơi, sao bà", "cất đồ lên trên bếp,", "vừa nóng vừa khói", "mù mịt vậy?"]),
    ("T3", ["Bà cười:", "Đó là gác bếp,", "kinh nghiệm của", "ông cha ngày xưa,", "để trữ đồ ăn", "được lâu"]),
    ("T4", ["Hơi ấm và khói bếp", "bay lên, làm đồ", "ở trên khô dần"]),
    ("T5", ["Để đến mùa đông lạnh,", "hay năm nào mất mùa,", "nhà vẫn còn", "đồ ăn dự trữ"]),
    ("T6", ["Thịt thì ướp muối", "rồi treo lên,", "hơi ấm làm khô dần,", "ít mốc, mối mọt", "cũng ngại ghé"]),
    ("T7", ["Bắp, lúa giống,", "củi cũng được khô ráo,", "qua cả mùa", "mưa ẩm"]),
    ("T8", ["Đôi khi gác cả", "miếng thịt, con cá,", "để dành ăn dần"]),
    ("T9", ["Nhờ vậy, ông bà", "yên tâm đi qua", "những mùa khó"]),
    ("T10", ["Bếp lửa cứ tưởng", "chỉ để nấu cơm,", "nhưng lại kiêm luôn", "cái tủ sấy", "của cả nhà"]),
    ("T11", ["Tí gật gù:", "Thì ra bếp không", "chỉ nấu ăn,", "mà còn giữ đồ", "cho cả nhà"]),
    ("T12", ["Ở chỗ bạn ở,", "nhà bạn từng", "gác gì lên bếp?"]),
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
    bep=0.2, meatAt=ch("miếng thịt", -0.2),
    hook=[s("T2", 0.1), e("T3", 0.3)], hkB=ch("Đó là gác bếp"),
    nhiet=[s("T4", -0.1), e("T4", 0.3)], nhUp=ch("bay lên"),
    mua=[s("T5", -0.1), e("T5", 0.3)], muaA=ch("hay năm nào"), muaB=ch("nhà vẫn còn"),
    thit=[s("T6", -0.1), e("T6", 0.3)], thMuoi=s("T6"), thTreo=ch("rồi treo"), thKho=ch("hơi ấm làm"), thMoc=ch("ít mốc"),
    kho=[s("T7", -0.1), e("T7", 0.3)], kA=ch("Bắp"), kB=ch("củi"), kC=ch("qua cả mùa"),
    ca=[s("T8", -0.1), e("T8", 0.3)], caA=ch("miếng thịt"), caB=ch("để dành"),
    yen=[s("T9", -0.1), e("T9", 0.3)],
    xoay=[s("T10", -0.1), e("T11", 0.3)], xoA=ch("nhưng lại"), xoT2=s("T11"),
    poll=[s("T12", 0.1), s("T13", 0.1)], pollA=e("T12", -1.5), pollB=e("T12", -0.8),
    follow=[[s("T12", 0.6), END]],
)

GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "GIÀN TRÊN BẾP", *GOLD, "XƯA", "GÁC BẾP"),
    (s("T2"), "SAO CẤT LÊN BẾP?", *RED, "TÍ HỎI", "SAO VẬY?"),
    (s("T3"), "KINH NGHIỆM ÔNG CHA", *GRN, "BÀ NÓI", "TRỮ ĐỒ"),
    (s("T4"), "HƠI ẤM + KHÓI", *ORG, "KHÔ DẦN", "ĐỒ TRÊN GIÀN"),
    (s("T5"), "ĐỦ ĂN QUA MÙA KHÓ", *BLUE, "ĐÔNG LẠNH", "MẤT MÙA"),
    (s("T6"), "ƯỚP MUỐI, TREO LÊN", *GOLD, "THỊT", "ÍT MỐC"),
    (s("T7"), "KHÔ RÁO", *GRN, "BẮP LÚA", "CỦI KHÔ"),
    (s("T8"), "THỊT, CÁ GÁC BẾP", *RED, "ĂN DẦN", "DỰ TRỮ"),
    (s("T9"), "YÊN TÂM QUA MÙA KHÓ", *ORG, "NHỜ VẬY", "YÊN TÂM"),
    (s("T10"), "BẾP = TỦ SẤY", *BLUE, "BẾP LỬA", "TỦ SẤY"),
    (s("T11"), "BẾP GIỮ ĐỒ", *GRN, "TÍ GẬT", "GIỮ ĐỒ"),
    (s("T12"), "GÁC GÌ LÊN BẾP?", *GOLD, "BẠN Ở ĐÂU", "GÁC GÌ?"),
    (s("T13"), "NHỚ NGÀY...", *ORG, "XƯA", "ƠI"),
]

CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (s("T1", 1.0), 230, "chi_tay", 1, 1), (e("T1"), 230, "dung", 1, 1),
           (s("T3"), 230, "chi_tay", 1, 1), (e("T3"), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (e("T2"), 120, "dung", 1, 1),
           (s("T11"), 120, "ngac_nhien", 1, 1), (e("T11"), 120, "dung", 1, 1)],
    "ong": [(0, 960, "dung", -1, 0)],
}
DAY = ("#8fc8ee", "#fde0b0")
SKY = [(0, *DAY), (END, *DAY)]
NIGHT = [(0, 0.0), (END, 0.0)]
KETTLE = (-20.0, -19.0)
SUN = (0.0, 1e6)

PROPS_SVG = r'''
<g id="nbbep" transform="translate(470,800)" style="display:none">
 <ellipse cx="0" cy="-1" rx="110" ry="10" fill="#3b2a20" opacity=".2"/>
 <circle id="bglow" cx="0" cy="-48" r="55" fill="#ff7a2a" opacity=".28"/>
 <g id="bgrp"></g>
</g>
<g id="nbrack" transform="translate(470,690)" style="display:none"></g>
'''

EXTRA_SVG = r'''
<g id="c_hook" transform="translate(360,590)" style="display:none"></g>
<g id="c_nhiet" transform="translate(360,590)" style="display:none"></g>
<g id="c_mua" transform="translate(360,590)" style="display:none"></g>
<g id="c_thit" transform="translate(360,590)" style="display:none"></g>
<g id="c_kho" transform="translate(360,590)" style="display:none"></g>
<g id="c_ca" transform="translate(360,590)" style="display:none"></g>
<g id="c_yen" transform="translate(360,590)" style="display:none"></g>
<g id="c_xoay" transform="translate(360,590)" style="display:none"></g>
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
 corn:'<g '+ST+'><path d="M-12 -32Q14 -36 16 -2Q14 30 0 34Q-14 30 -16 -2Q-16 -28 -12 -32Z" fill="#ffd84a"/><path d="M-22 34Q-36 0 -26 -34M20 34Q34 0 26 -34" fill="none" stroke="#3f9f4a" stroke-width="7"/><path d="M-6 -14V20M6 -14V20M-6 4H6" stroke="#d9a520" stroke-width="2.5" fill="none"/></g>',
 rice:'<g '+ST+'><path d="M-26 30Q-30 -10 -16 -40M-8 30Q-8 -10 -2 -44M10 30Q14 -10 8 -42M28 30Q30 -10 22 -36" fill="none" stroke="#d9a520" stroke-width="9"/><rect x="-30" y="2" width="64" height="10" rx="4" fill="#a9772f"/></g>',
 log:'<g '+ST+'><rect x="-34" y="-10" width="68" height="20" rx="10" fill="#8a5a2a"/><circle cx="-34" cy="0" r="9" fill="#d9a05a"/><circle cx="34" cy="0" r="9" fill="#d9a05a"/></g>',
 meat:'<g '+ST+'><path d="M-30 -16Q0 -30 30 -16Q38 14 10 26Q-20 30 -34 8Z" fill="#c85a4a"/><path d="M-14 -8Q0 0 -6 14" stroke="#f4c0b0" stroke-width="5" fill="none"/></g>',
 fish:'<g '+ST+'><ellipse rx="34" ry="16" fill="#9aa8b8"/><path d="M30 0L52 -16V16Z" fill="#9aa8b8"/><circle cx="-18" cy="-4" r="3" fill="#3b2a20" stroke="none"/></g>',
 salt:'<g stroke="#3b2a20" stroke-width="2"><circle cx="-8" cy="0" r="4" fill="#fff"/><circle cx="6" cy="-8" r="4" fill="#fff"/><circle cx="4" cy="8" r="4" fill="#fff"/></g>',
 drop:'<path d="M0 -14Q10 2 0 10Q-10 2 0 -14Z" fill="#7fb4e8" stroke="#3b2a20" stroke-width="2.5"/>',
 mold:'<g '+ST+'><circle r="26" fill="#6fbf5f"/><circle cx="-9" cy="-6" r="6" fill="#3f8f3f" stroke="none"/><circle cx="9" cy="8" r="7" fill="#3f8f3f" stroke="none"/></g>',
 bug:'<g '+ST+'><ellipse rx="20" ry="12" fill="#5a4030"/><path d="M-14 8L-24 20M0 10V24M14 8L24 20M-14 -8L-24 -20M14 -8L24 -20" fill="none" stroke-width="3"/></g>',
 smk:'<path d="M0 0Q12 -14 0 -28Q-12 -42 0 -56" stroke="#9aa0a8" stroke-width="8" fill="none" stroke-linecap="round"/>',
 hot:'<path d="M0 0Q12 -14 0 -28Q-12 -42 0 -56" stroke="#e8402f" stroke-width="7" fill="none" stroke-linecap="round"/>',
 pot:'<g '+ST+'><path d="M-40 -20H40L34 30Q0 40 -34 30Z" fill="#7a7f87"/><rect x="-46" y="-26" width="92" height="10" rx="5" fill="#9aa0a8"/></g>',
 cloud:'<g '+ST+'><ellipse rx="48" ry="26" fill="#cfd6dd"/><ellipse cx="-26" cy="8" rx="28" ry="20" fill="#cfd6dd"/><ellipse cx="28" cy="8" rx="30" ry="20" fill="#cfd6dd"/></g>',
 roof:'<g '+ST+'><path d="M-250 0L0 -60L250 0Z" fill="#c8553a"/></g>'
};
const placeF=(g,t,t0,x,y,sc,rot)=>{const p=pop(t,t0,0.35);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+x+","+y+") rotate("+(rot||0)+") scale("+Math.max(0.001,sc*p)+")");};
const mkF=(parent,name)=>mk(parent,FR[name],"");
const TX=(parent,txt,y,fs,fill,x)=>{const el=document.createElementNS(NS,"text");el.setAttribute("text-anchor","middle");el.setAttribute("x",x||0);el.setAttribute("y",y);el.setAttribute("font-size",fs);el.setAttribute("font-weight",900);el.setAttribute("fill",fill);el.setAttribute("stroke","#fff");el.setAttribute("stroke-width",6);el.setAttribute("paint-order","stroke");el.textContent=txt;parent.appendChild(el);return el;};
const BASE='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/>';
const POLE='<path d="M-235 -112H235" stroke="#8a5a2a" stroke-width="10" stroke-linecap="round"/><path d="M-225 -112V-80M225 -112V-80" stroke="#8a5a2a" stroke-width="8"/>';
const win=(id,w,t)=>{const g=$(id),v=t>=w[0]&&t<w[1];g.style.display=v?"":"none";if(v){const sc=Math.max(0.01,pop(t,w[0],0.4)*Math.min(1,(w[1]-t)/0.25));g.setAttribute("transform","translate(360,590) scale("+sc+")");}return v;};
const show=(el,v)=>{el.style.display=v?"":"none"};
// món treo: dây + hình
const hang=(parent,name)=>mk(parent,'<path d="M0 -50V-28" stroke="#3b2a20" stroke-width="4"/>'+FR[name],"");
const RX={corn:-195,rice:-115,log:-20,meat:75,fish:175};
// lửa dưới thẻ
const fire=(parent,y)=>{const g=mk(parent,"","translate(0,"+y+")");mk(g,FR.cui,"translate(0,10)");const f=mk(g,FR.lua,"translate(0,-24) scale(1.4)");return {g,f};};
const flick=(o,t)=>o.f.setAttribute("transform","translate(0,-24) scale("+(1.4*(1+0.08*Math.sin(t*14)))+")");
const wisps=(arr,t,t0,y0,y1,xs,fade)=>arr.forEach((g,i)=>{const ph=((t-t0)*0.5+i/arr.length)%1;g.style.display=t>=t0?"":"none";g.setAttribute("transform","translate("+xs[i]+","+(y0+(y1-y0)*ph)+")");g.setAttribute("opacity",fade?Math.sin(ph*Math.PI):1-ph);});
// nền: bếp + giàn
const bg=$("bgrp");
[-62,0,62].forEach(x=>mk(bg,'<g '+ST+'><ellipse rx="26" ry="20" fill="#8e8982"/></g>',"translate("+x+",-18)"));
mk(bg,FR.cui,"translate(0,-52)");const bpFl=mk(bg,FR.lua,"translate(0,-76)");
const nr=$("nbrack");nr.innerHTML='<path d="M-125 -50H125" stroke="#8a5a2a" stroke-width="8" stroke-linecap="round"/>';
const nrI={};["corn","rice","log","meat","fish"].forEach(k=>{nrI[k]=mk(nr,'<path d="M0 -50V-30" stroke="#3b2a20" stroke-width="4"/>'+FR[k],"");});
const NRX={corn:-100,rice:-50,log:0,meat:50,fish:100};
// thẻ hook
const hk=$("c_hook");hk.innerHTML=BASE+POLE;
const hk_t1=TX(hk,"SAO CẤT LÊN BẾP?",-160,38,"#d94b3a"),hk_t2=TX(hk,"GÁC BẾP, TRỮ ĐỒ",-160,38,"#2f8f3f");
const hkI={};["corn","rice","log","meat","fish"].forEach(k=>hkI[k]=hang(hk,k));
const hkW=[0,1,2].map(i=>mk(hk,FR.smk,"")),hkFire=fire(hk,150);
// thẻ hơi ấm + khói
const nh=$("c_nhiet");nh.innerHTML=BASE+POLE;
TX(nh,"HƠI ẤM + KHÓI",-160,38,"#e07a1f");
const nhI={};["corn","rice","log"].forEach(k=>nhI[k]=hang(nh,k));
const nhH=[0,1,2].map(i=>mk(nh,FR.hot,"")),nhS=[0,1,2].map(i=>mk(nh,FR.smk,"")),nhFire=fire(nh,150);
const nhD=[0,1].map(i=>mk(nh,FR.drop,"")),nhT=TX(nh,"ĐỒ KHÔ DẦN",190,30,"#2f8f3f",0);
// thẻ mùa khó
const mu=$("c_mua");mu.innerHTML=BASE+POLE;
const mu_t=TX(mu,"ĐỦ ĂN QUA MÙA KHÓ",-160,34,"#3b6fd9");
const muI={};["corn","rice","log","meat","fish"].forEach(k=>muI[k]=hang(mu,k));
muSn=TX(mu,"❄",-150,56,"#7fb4e8",-262),muSn2=TX(mu,"❄",-150,48,"#7fb4e8",262),muFire=fire(mu,150);
const muTag=TX(mu,"MÙA ĐÔNG LẠNH",195,28,"#3b6fd9",0);
// thẻ thịt
const th=$("c_thit");th.innerHTML=BASE+POLE;
TX(th,"ƯỚP MUỐI, TREO LÊN",-160,34,"#e07a1f");
const thM=hang(th,"meat"),thS=[0,1,2,3,4].map(i=>mkF(th,"salt")),thD=[0,1,2].map(i=>mkF(th,"drop")),thH=[0,1,2].map(i=>mk(th,FR.hot,""));
const thMold=mkF(th,"mold"),thBug=mkF(th,"bug"),thX1=TX(th,"✖",20,70,"#e8402f",-200),thX2=TX(th,"✖",20,70,"#e8402f",200),thT=TX(th,"ÍT MỐC, ÍT MỌT",190,30,"#2f8f3f",0);
// thẻ khô ráo
const kh=$("c_kho");kh.innerHTML=BASE+POLE;
TX(kh,"KHÔ RÁO",-184,34,"#2f8f3f");
const khI={};["corn","rice","log"].forEach(k=>khI[k]=hang(kh,k));
const khRoof=mkF(kh,"roof"),khR=[0,1,2,3,4,5].map(i=>mkF(kh,"drop")),khT=TX(kh,"QUA CẢ MÙA MƯA ẨM",190,28,"#3b6fd9",0);
// thẻ thịt, cá
const ca=$("c_ca");ca.innerHTML=BASE+POLE;
TX(ca,"THỊT, CÁ GÁC BẾP",-160,36,"#d94b3a");
const caM=hang(ca,"meat"),caF=hang(ca,"fish"),caW=[0,1,2].map(i=>mk(ca,FR.smk,"")),caFire=fire(ca,150),caT=TX(ca,"ĂN DẦN",190,32,"#e07a1f",0);
// thẻ yên tâm
const ye=$("c_yen");ye.innerHTML=BASE+POLE;
TX(ye,"YÊN TÂM QUA MÙA KHÓ",-160,32,"#e07a1f");
const yeI={};["corn","rice","log","meat","fish"].forEach(k=>yeI[k]=hang(ye,k));
const yeFire=fire(ye,150),yeH=TX(ye,"♥",70,90,"#e8402f",0);
// thẻ bếp = tủ sấy
const xo=$("c_xoay");xo.innerHTML=BASE+POLE;
const xo_t1=TX(xo,"BẾP = TỦ SẤY",-160,38,"#3b6fd9"),xo_t2=TX(xo,"BẾP GIỮ ĐỒ",-160,38,"#2f8f3f");
const xoI={};["corn","rice","log","meat","fish"].forEach(k=>xoI[k]=hang(xo,k));
const xoPot=mkF(xo,"pot"),xoFire=fire(xo,160),xoSt=[0,1].map(i=>mk(xo,FR.smk,"")),xoQ=TX(xo,"NẤU CƠM",120,26,"#3b2a20",-150);
// thẻ bình chọn
const pol=$("c_poll");pol.innerHTML=BASE;
TX(pol,"NHÀ BẠN TỪNG GÁC GÌ LÊN BẾP?",-160,26,"#d94b3a");
const poC=[["BẮP, LÚA","hạt giống, củi khô","#ffcf40",-150,["corn","rice"]],["THỊT, CÁ","để dành ăn dần","#ff9a8a",150,["meat","fish"]]].map(c=>{
 const g=mk(pol,'<rect x="-125" y="-110" width="250" height="250" rx="22" fill="'+c[2]+'" stroke="#3b2a20" stroke-width="5"/>',"translate("+c[3]+",20)");
 mk(g,FR[c[4][0]],"translate(-42,-20) scale(1.5)");mk(g,FR[c[4][1]],"translate(42,-10) scale(1.5)");
 TX(g,c[0],74,34,"#3b2a20",0);TX(g,c[1],112,21,"#3b2a20",0);return g;});
function extra(t){
 $("stove").style.display="none";$("glowc").style.display="none";
 $("stream").setAttribute("d","M444 448 Q440 550 446 664");
 // nền: bếp lửa + giàn
 const ps=pop(t,CFG.bep,0.4);$("nbbep").style.display=ps>0.001?"":"none";$("nbrack").style.display=ps>0.001?"":"none";
 $("nbbep").setAttribute("transform","translate(470,800) scale("+Math.max(0.001,ps)+")");
 bpFl.setAttribute("transform","translate(0,-76) scale("+(1+0.08*Math.sin(t*14))+")");
 $("bglow").setAttribute("opacity",0.28+0.05*Math.sin(t*6));
 $("nbrack").setAttribute("transform","translate(470,690) scale("+Math.max(0.001,ps)+")");
 ["corn","rice","log"].forEach((k,i)=>placeF(nrI[k],t,0.5+i*0.25,NRX[k],-10,0.9));
 ["meat","fish"].forEach((k,i)=>placeF(nrI[k],t,CFG.meatAt+i*0.3,NRX[k],-10,0.9));
 // hook
 if(win("c_hook",CFG.hook,t)){
  const sw=t>=CFG.hkB;show(hk_t1,!sw);show(hk_t2,sw);
  ["corn","rice","log","meat","fish"].forEach((k,i)=>placeF(hkI[k],t,CFG.hook[0]+0.1+i*0.12,RX[k],-55,1.1));
  wisps(hkW,t,CFG.hook[0]+0.2,90,-20,[-110,0,110],true);flick(hkFire,t);
 }
 // hơi ấm + khói
 if(win("c_nhiet",CFG.nhiet,t)){
  ["corn","rice","log"].forEach((k,i)=>placeF(nhI[k],t,CFG.nhiet[0]+0.1+i*0.12,[-150,-20,110][i],-55,1.2));
  const u=t>=CFG.nhUp;wisps(nhH,t,CFG.nhiet[0]+0.2,100,-20,[-140,-70,0],true);wisps(nhS,t,CFG.nhUp,100,-20,[70,140,200],true);flick(nhFire,t);
  nhD.forEach((g,i)=>{const ph=((t-CFG.nhUp)*0.7+i/2)%1;g.style.display=t>=CFG.nhUp?"":"none";g.setAttribute("transform","translate("+(-110+i*110)+","+(-10+ph*70)+")");g.setAttribute("opacity",1-ph);});
  show(nhT,t>=CFG.nhUp+0.3);
 }
 // mùa khó
 if(win("c_mua",CFG.mua,t)){
  ["corn","rice","log","meat","fish"].forEach((k,i)=>placeF(muI[k],t,CFG.mua[0]+0.2+i*0.12,RX[k],-55,1.1));
  muSn.setAttribute("opacity",0.6+0.4*Math.sin(t*4));muSn2.setAttribute("opacity",0.6+0.4*Math.sin(t*4+2));flick(muFire,t);
  muTag.textContent=t<CFG.muaA?"MÙA ĐÔNG LẠNH":(t<CFG.muaB?"NĂM NÀO MẤT MÙA":"VẪN CÒN ĐỒ DỰ TRỮ");
 }
 // thịt
 if(win("c_thit",CFG.thit,t)){
  const up=clamp((t-CFG.thTreo)/0.6),y=70-up*125;
  placeF(thM,t,CFG.thit[0]+0.1,0,y,1.8);
  thS.forEach((g,i)=>{const ph=((t-CFG.thMuoi)*1.3+i/5)%1;g.style.display=(t>=CFG.thMuoi&&t<CFG.thTreo)?"":"none";g.setAttribute("transform","translate("+(-40+i*20)+","+(-90+ph*130)+") scale(1.3)");});
  thD.forEach((g,i)=>{const ph=((t-CFG.thMuoi-0.5)*0.9+i/3)%1;g.style.display=(t>=CFG.thMuoi+0.5&&t<CFG.thKho)?"":"none";g.setAttribute("transform","translate("+(-30+i*30)+","+(60+ph*80)+")");g.setAttribute("opacity",1-ph);});
  wisps(thH,t,CFG.thKho,140,-20,[-110,110,170],true);
  placeF(thMold,t,CFG.thMoc,-190,70,1.3);placeF(thBug,t,CFG.thMoc+0.2,190,70,1.3);show(thX1,t>=CFG.thMoc+0.4);show(thX2,t>=CFG.thMoc+0.6);show(thT,t>=CFG.thMoc+0.3);
 }
 // khô ráo
 if(win("c_kho",CFG.kho,t)){
  placeF(khI.corn,t,CFG.kA,-150,-55,1.2);placeF(khI.rice,t,CFG.kA+0.3,-20,-55,1.2);placeF(khI.log,t,CFG.kB,110,-55,1.2);
  placeF(khRoof,t,CFG.kho[0]+0.1,0,-120,0.9);
  khR.forEach((g,i)=>{const ph=((t-CFG.kC)*0.9+i/6)%1;g.style.display=t>=CFG.kC?"":"none";g.setAttribute("transform","translate("+(-240+i*96)+","+(-150+ph*330)+")");g.setAttribute("opacity",ph<0.85?1:(1-ph)*6);});
  show(khT,t>=CFG.kC);
 }
 // thịt, cá
 if(win("c_ca",CFG.ca,t)){
  placeF(caM,t,CFG.caA,-80,-55,1.5);placeF(caF,t,CFG.caA+0.4,90,-55,1.5);
  wisps(caW,t,CFG.ca[0]+0.2,90,-20,[-110,0,110],true);flick(caFire,t);show(caT,t>=CFG.caB);
 }
 // yên tâm
 if(win("c_yen",CFG.yen,t)){
  ["corn","rice","log","meat","fish"].forEach((k,i)=>placeF(yeI[k],t,CFG.yen[0]+0.1+i*0.12,RX[k],-55,1.1));
  flick(yeFire,t);const hp=pop(t,CFG.yen[0]+0.8,0.4);yeH.setAttribute("transform","translate(0,"+(-10)+") scale("+(Math.max(0.001,hp)*(1+0.06*Math.sin(t*6)))+")");yeH.setAttribute("transform-origin","0 70");
 }
 // bếp = tủ sấy / giữ đồ
 if(win("c_xoay",CFG.xoay,t)){
  const t2=t>=CFG.xoT2;show(xo_t1,!t2);show(xo_t2,t2);
  ["corn","rice","log","meat","fish"].forEach((k,i)=>placeF(xoI[k],t,CFG.xoay[0]+0.8+i*0.15,RX[k],-55,1.1));
  placeF(xoPot,t,CFG.xoay[0]+0.1,0,90,1.4);flick(xoFire,t);
  wisps(xoSt,t,CFG.xoay[0]+0.4,60,0,[-40,40],true);show(xoQ,t<CFG.xoA);
 }
 // bình chọn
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
    html_path = os.path.abspath(os.path.join(OUT, "tap7.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap7_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Gác bếp trữ đồ qua mùa khó")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap7.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
