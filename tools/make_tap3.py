#!/usr/bin/env python3
"""Tập 3 "Nếp Nhà Xưa": mâm ngũ quả (~50 giây, 9:16, giọng Thiện Minh, cảnh ban ngày).

Chạy: python3 tools/make_tap3.py          → docs/scenes/tap3/tap3.mp4 (+ tap3.html) và bản vào OfflineYtb/NepNhaXua
      python3 tools/make_tap3.py 5.0 12   → chỉ xuất vài khung (giây) để xem thử
Cần docs/scenes/tap3/voice/T1..T11.wav (tools/vieneu_worker.py).
Dùng lại khung HTML/JS của make_scene_banh_chung_dem.py (nhà, trời, nhân vật, phụ đề), ẩn bếp,
thêm: mâm quả trên nền, các thẻ minh hoạ (so sánh hai mâm, miền Nam, miền Bắc, chuối bị kiêng, một quả hai ý,
bình chọn có chuối / kiêng chuối). Cuối video mâm biến mất để nối vòng về cảnh đầu.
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
OUT = os.path.join(ROOT, "docs", "scenes", "tap3")
VDIR = os.path.join(OUT, "voice")

LINES = [
    ("T1", ["Cứ đến Tết,", "nhà nào cũng bày", "một mâm quả", "giữa nhà"]),
    ("T2", ["Tí thắc mắc:", "Nhà mình bày", "chuối với bưởi,", "sao nhà dì", "trong miền Nam", "lại bày mãng cầu,", "dừa, xoài vậy bà?"]),
    ("T3", ["Bà cười:", "Vì ông bà mình", "ngày xưa hay gửi", "lời chúc vào", "tên quả"]),
    ("T4", ["Trong Nam,", "người ta bày", "mãng cầu, sung,", "dừa, đu đủ, xoài"]),
    ("T5", ["Đọc nối lại thành:", "Cầu sung,", "vừa đủ xài.", "Chúc cả năm", "vừa đủ tiêu,", "không thiếu thốn"]),
    ("T6", ["Còn ngoài Bắc,", "nải chuối xanh", "nằm dưới đáy,", "quả bưởi ở giữa,", "hồng, quýt", "xếp xung quanh"]),
    ("T7", ["Nải chuối xoè ra", "như bàn tay,", "nâng đỡ cả mâm.", "Hồng, quýt đỏ cam,", "ý gửi lời chúc", "thành đạt"]),
    ("T8", ["Nhưng lạ là,", "nhiều nhà ở trong Nam", "lại kiêng chuối ngày Tết,", "vì giọng miền Nam", "sẽ nói là chúi,", "chứ không phải chuối.", "Và nó cứ nghe", "như chúi nhủi"]),
    ("T9", ["Cùng một quả,", "nơi coi là che chở,", "nơi lại hơi ne né"]),
    ("T10", ["Lưu video lại,", "để dịp Tết", "bày mâm quả,", "gửi lời chúc", "đến cả nhà nha!"]),
    ("T11", ["Nhớ ngày xưa."]),
]
GAPS = {"T2": 0.45, "T11": 0.3}  # khoảng nghỉ trước câu (mặc định 0.55)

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
    reset=round(END - 0.3, 3),
    mam=[s("T1", 0.15), s("T1", 0.35), s("T1", 1.0), ch("một mâm quả"), ch("một mâm quả", 0.4)],  # mâm, chuối, bưởi, hồng, quýt
    cmp=[s("T2", 0.1), e("T3", 0.3)], cmpL=ch("Nhà mình"), cmpQ=ch("sao nhà dì"),
    cmpR=[ch("lại bày"), ch("dừa, xoài"), ch("dừa, xoài", 0.4)], cmpT2=ch("Vì ông bà"),
    nam=[s("T4", -0.1), e("T5", 0.3)], namA=ch("mãng cầu"), namB=e("T4", -0.15), namP1=ch("Cầu sung"), namP2=ch("vừa đủ xài"), namP3=ch("Chúc cả năm"), namT2=s("T5"),
    bac=[s("T6", -0.1), e("T7", 0.3)], bacT=[ch("nải chuối"), ch("quả bưởi"), ch("hồng, quýt")], bacT2=ch("Nải chuối"), bacT3=ch("Hồng, quýt đỏ"),
    kieng=[s("T8", -0.1), e("T8", 0.3)], kiX=ch("lại kiêng"), kiC=ch("sẽ nói là chúi"), kiN=ch("như chúi nhủi"),
    hai=[s("T9", -0.1), e("T9", 0.3)], haiL=ch("nơi coi"), haiR=ch("nơi lại"),
    poll=[s("T10", 0.2), s("T11", 0.1)], pollA=s("T10", 0.5), pollB=s("T10", 1.1),
    follow=[[ch("gửi lời chúc"), END]], ti=[s("T8"), e("T8")],
)

GOLD, RED, BLUE, ORG, GRN = ("#ffcf40", "#5a3a1a"), ("#ff6a55", "#4a1a14"), ("#9ec5ff", "#101a44"), ("#ff9a55", "#4a1f10"), ("#8be07a", "#173a14")
BEATS = [
    (s("T1"), "TẾT, MÂM QUẢ", *GOLD, "BÀ BÀY", "MÂM QUẢ"),
    (s("T2"), "MỖI NHÀ MỘT KIỂU?", *RED, "TÍ HỎI", "SAO VẬY?"),
    (s("T3"), "CHÚC TRONG TÊN QUẢ", *GRN, "BÀ NÓI", "LỜI CHÚC"),
    (s("T4"), "MIỀN NAM", *BLUE, "BÀY", "5 QUẢ"),
    (s("T5"), "CẦU SUNG VỪA ĐỦ XÀI", *ORG, "ĐỌC NỐI", "VỪA ĐỦ"),
    (s("T6"), "MIỀN BẮC", *GOLD, "XẾP", "TỪNG LỚP"),
    (s("T7"), "CHUỐI: NÂNG ĐỠ", *GRN, "NẢI CHUỐI", "NÂNG ĐỠ"),
    (s("T8"), "NAM KIÊNG CHUỐI", *RED, "LẠ LÀ", "CHÚI NHỦI"),
    (s("T9"), "CÙNG MỘT QUẢ, HAI Ý", *BLUE, "MỘT QUẢ", "HAI Ý"),
    (s("T10"), "LƯU VIDEO NHÉ", *ORG, "LƯU", "VIDEO"),
    (s("T11"), "NHỚ NGÀY XƯA", *GOLD, "XƯA", "ƠI"),
]

CHARS = {
    "ba": [(0, 230, "dung", 1, 1), (s("T3", 0.3), 230, "chi_tay", 1, 1), (e("T3"), 230, "dung", 1, 1),
           (s("T7"), 230, "chi_tay", 1, 1), (e("T7"), 230, "dung", 1, 1)],
    "ti": [(0, 120, "dung", 1, 1), (s("T2"), 120, "suy_nghi", 1, 1), (e("T2"), 120, "dung", 1, 1),
           (s("T8"), 120, "ngac_nhien", 1, 1), (e("T8"), 120, "dung", 1, 1)],
    "ong": [(0, 960, "dung", -1, 0)],
}
DAY = ("#8fc8ee", "#fde0b0")
SKY = [(0, *DAY), (END, *DAY)]
NIGHT = [(0, 0.0), (END, 0.0)]
KETTLE = (-20.0, -19.0)
SUN = (-3.0, 1e6)

PROPS_SVG = r'''
<g id="mam" transform="translate(480,800)" style="display:none">
 <ellipse cx="0" cy="-1" rx="96" ry="10" fill="#3b2a20" opacity=".15"/>
 <path d="M-16 -36H16L26 -4H-26Z" fill="#b87a30" stroke="#3b2a20" stroke-width="4" stroke-linejoin="round"/>
 <ellipse cx="0" cy="-2" rx="40" ry="7" fill="#c98a3d" stroke="#3b2a20" stroke-width="4"/>
 <g id="mamf"></g>
 <path d="M-90 -74 Q-90 -34 -42 -34 H42 Q90 -34 90 -74Z" fill="#d9a05a" stroke="#3b2a20" stroke-width="4" stroke-linejoin="round"/>
 <path d="M-92 -74H92" stroke="#3b2a20" stroke-width="6" stroke-linecap="round"/>
 <g id="mamfront"></g>
</g>
'''

EXTRA_SVG = r'''
<g id="c_cmp" transform="translate(360,590)" style="display:none"></g>
<g id="c_nam" transform="translate(360,590)" style="display:none"></g>
<g id="c_bac" transform="translate(360,590)" style="display:none"></g>
<g id="c_kieng" transform="translate(360,590)" style="display:none"></g>
<g id="c_hai" transform="translate(360,590)" style="display:none"></g>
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
 chuoi:'<g '+ST+'><path d="M-40 -14 Q-6 40 44 -22 Q8 12 -40 -14Z" fill="#a9d04a"/><path d="M-40 -4 Q-4 50 46 -10 Q8 24 -40 -4Z" fill="#bddc58"/><path d="M-40 6 Q-2 58 44 4 Q8 36 -40 6Z" fill="#a9d04a"/><rect x="-54" y="-20" width="16" height="36" rx="6" fill="#7a5a2a"/></g>',
 buoi:'<g '+ST+'><circle r="34" fill="#c9d95c"/><ellipse cx="-11" cy="-12" rx="11" ry="7" fill="#fff" opacity=".4" stroke="none"/><path d="M0 -34 Q4 -46 14 -44" fill="none" stroke-width="5"/><ellipse cx="16" cy="-43" rx="10" ry="5" fill="#6fb34a"/></g>',
 hong:'<g '+ST+'><ellipse rx="28" ry="23" fill="#ff8a3a"/><path d="M-12 -20 L0 -13 L12 -20 L7 -27 L-7 -27Z" fill="#6fb34a"/><ellipse cx="-10" cy="-6" rx="8" ry="5" fill="#fff" opacity=".35" stroke="none"/></g>',
 quyt:'<g '+ST+'><circle r="22" fill="#ffa21f"/><ellipse cx="8" cy="-24" rx="10" ry="5" fill="#6fb34a" transform="rotate(-20 8 -24)"/><circle cx="-8" cy="-7" r="4" fill="#fff" opacity=".4" stroke="none"/></g>',
 mangcau:'<g '+ST+'><ellipse rx="28" ry="34" fill="#8fc65a"/><path d="M-14 -18l-5 -4M2 -24l0 -7M16 -16l6 -4M-20 2l-7 0M20 6l7 0M-10 18l-4 6M10 22l3 6M-2 0l0 -4" fill="none" stroke-width="3"/><ellipse cx="-10" cy="-14" rx="6" ry="9" fill="#fff" opacity=".3" stroke="none"/></g>',
 sung:'<g '+ST+'><path d="M0 -30Q28 -14 24 14Q16 34 0 32Q-16 34 -24 14Q-28 -14 0 -30Z" fill="#9c5a86"/><ellipse cx="0" cy="-30" rx="10" ry="5" fill="#6fb34a"/></g>',
 dua:'<g '+ST+'><circle r="30" fill="#6fa84a"/><ellipse cy="-20" rx="16" ry="8" fill="#efe6b8"/><circle cx="-7" cy="6" r="3.5" fill="#3b2a20"/><circle cx="7" cy="6" r="3.5" fill="#3b2a20"/><circle cy="15" r="3.5" fill="#3b2a20"/></g>',
 dudu:'<g '+ST+' transform="rotate(20)"><ellipse rx="20" ry="34" fill="#ffa94d"/><ellipse cy="-30" rx="9" ry="6" fill="#6fb34a"/><path d="M-8 -14Q-12 6 -6 24" fill="none" stroke="#fff" stroke-width="4" opacity=".5"/></g>',
 xoai:'<g '+ST+' transform="rotate(-18)"><ellipse rx="32" ry="22" fill="#ffcf40"/><ellipse cx="14" cy="4" rx="16" ry="14" fill="#ff7a45" opacity=".55" stroke="none"/><ellipse cx="-4" cy="-24" rx="12" ry="5" fill="#6fb34a" transform="rotate(-25 -4 -24)"/></g>'
};
const placeF=(g,t,t0,x,y,sc,rot)=>{const p=pop(t,t0,0.35);g.style.display=p>0.001?"":"none";g.setAttribute("transform","translate("+x+","+y+") rotate("+(rot||0)+") scale("+Math.max(0.001,sc*p)+")");};
const FF=(parent,name)=>mk(parent,FR[name],"");
const TX=(parent,txt,y,fs,fill,x)=>{const el=document.createElementNS(NS,"text");el.setAttribute("text-anchor","middle");el.setAttribute("x",x||0);el.setAttribute("y",y);el.setAttribute("font-size",fs);el.setAttribute("font-weight",900);el.setAttribute("fill",fill);el.setAttribute("stroke","#fff");el.setAttribute("stroke-width",6);el.setAttribute("paint-order","stroke");el.textContent=txt;parent.appendChild(el);return el;};
const BASE='<rect x="-310" y="-215" width="620" height="430" rx="28" fill="#fffbe8" stroke="#3b2a20" stroke-width="6" opacity=".97"/>';
const bowl=(x,y,w)=>'<g transform="translate('+x+','+y+')"><path d="M-14 12H14L22 46H-22Z" fill="#b87a30" stroke="#3b2a20" stroke-width="4" stroke-linejoin="round"/><path d="M-'+w+' -10Q-'+w+' 24 -'+(w*0.5)+' 24H'+(w*0.5)+'Q'+w+' 24 '+w+' -10Z" fill="#d9a05a" stroke="#3b2a20" stroke-width="4" stroke-linejoin="round"/><path d="M-'+(w+2)+' -10H'+(w+2)+'" stroke="#3b2a20" stroke-width="6" stroke-linecap="round"/></g>';
const win=(id,w,t)=>{const g=$(id),v=t>=w[0]&&t<w[1];g.style.display=v?"":"none";if(v){const sc=Math.max(0.01,pop(t,w[0],0.4)*Math.min(1,(w[1]-t)/0.25));g.setAttribute("transform","translate(360,590) scale("+sc+")");}return v;};
const show=(el,v)=>{el.style.display=v?"":"none"};
// mâm quả trên nền
const MF=[["chuoi",0,-92,1.1,1],["hong",-62,-118,.9,3],["quyt",62,-116,.9,4],["buoi",0,-146,1,2]].map(a=>({g:FF($("mamf"),a[0]),x:a[1],y:a[2],s:a[3],k:a[4]}));
// thẻ so sánh hai mâm
const cmp=$("c_cmp");cmp.innerHTML=BASE+bowl(-150,100,76)+bowl(150,100,76);
const cm_t1=TX(cmp,"MỖI NHÀ MỘT KIỂU?",-160,38,"#d94b3a"),cm_t2=TX(cmp,"CHÚC TRONG TÊN QUẢ",-160,36,"#2f8f3f");
TX(cmp,"NHÀ MÌNH",182,24,"#3b2a20",-150);TX(cmp,"NHÀ DÌ (MIỀN NAM)",182,24,"#3b2a20",150);
const cmL=[FF(cmp,"chuoi"),FF(cmp,"buoi")],cmR=[FF(cmp,"mangcau"),FF(cmp,"dua"),FF(cmp,"xoai")],cm_q=TX(cmp,"?",40,110,"#d94b3a",0);
const cmw=[0,1,2].map(i=>TX(cmp,"CHÚC",40,34,"#e8402f",[-60,0,60][i]));
// thẻ miền Nam
const nam=$("c_nam");nam.innerHTML=BASE;
const nm_t1=TX(nam,"MIỀN NAM",-160,40,"#3b6fd9"),nm_t2=TX(nam,"ĐỌC NỐI LẠI",-160,40,"#d94b3a");
const NN=[["mangcau","MÃNG CẦU","CẦU"],["sung","SUNG","SUNG"],["dua","DỪA","VỪA"],["dudu","ĐU ĐỦ","ĐỦ"],["xoai","XOÀI","XÀI"]];
const nmF=NN.map((n,i)=>FF(nam,n[0])),nmL=NN.map((n,i)=>TX(nam,n[1],68,22,"#3b2a20",-240+i*120));
const nm_p=TX(nam,"CẦU SUNG, VỪA ĐỦ XÀI",130,34,"#d94b3a",0),nm_s=TX(nam,"= cả năm vừa đủ tiêu",184,26,"#2f8f3f",0);
// thẻ miền Bắc
const bac=$("c_bac");bac.innerHTML=BASE+bowl(0,92,118);
const bc_t1=TX(bac,"MIỀN BẮC",-160,40,"#3b6fd9"),bc_t2=TX(bac,"CHUỐI: NÂNG ĐỠ",-160,38,"#2f8f3f"),bc_t3=TX(bac,"HỒNG, QUÝT: THÀNH ĐẠT",-160,30,"#e07a1f");
const bcB=FF(bac,"chuoi"),bcU=FF(bac,"buoi"),bcH=[FF(bac,"hong"),FF(bac,"hong")],bcQ=[FF(bac,"quyt"),FF(bac,"quyt")];
const bcS=[-130,130].map(x=>TX(bac,"✨",-60,48,"#ffcf40",x));
// thẻ miền Nam kiêng chuối
const kie=$("c_kieng");kie.innerHTML=BASE;
TX(kie,"NHÀ MIỀN NAM",-160,40,"#3b6fd9");
const kiB=FF(kie,"chuoi"),kiX=TX(kie,"✖",90,210,"#e8402f",0),kiT1=TX(kie,"CHUỐI → CHÚI",140,40,"#3b2a20",0),kiT2=TX(kie,"CHÚI NHỦI",192,34,"#e8402f",0);
// thẻ một quả hai ý
const hai=$("c_hai");hai.innerHTML=BASE+'<path d="M-70 10L-150 70M70 10L150 70" stroke="#3b2a20" stroke-width="5" stroke-linecap="round" fill="none"/>';
TX(hai,"CÙNG MỘT QUẢ",-160,40,"#d94b3a");
const haB=FF(hai,"chuoi"),haL=mk(hai,'<rect x="-120" y="-34" width="240" height="96" rx="20" fill="#8be07a" stroke="#3b2a20" stroke-width="5"/>',"translate(-170,130) scale(.83)"),haR=mk(hai,'<rect x="-120" y="-34" width="240" height="96" rx="20" fill="#ff8a7a" stroke="#3b2a20" stroke-width="5"/>',"translate(170,130) scale(.83)");
const haTL=[TX(haL,"BẮC",0,30,"#3b2a20",0),TX(haL,"CHE CHỞ ✔",44,28,"#2f8f3f",0)],haTR=[TX(haR,"NAM",0,30,"#3b2a20",0),TX(haR,"NÉ ✖",44,28,"#e8402f",0)];
// thẻ bình chọn
const pol=$("c_poll");pol.innerHTML=BASE;
TX(pol,"NHÀ BẠN CÓ NẢI CHUỐI?",-160,36,"#d94b3a");
const poC=[["CÓ CHUỐI","như miền Bắc","#ffcf40",-150,false],["KIÊNG CHUỐI","như nhiều nhà Nam","#9ec5ff",150,true]].map(c=>{
 const g=mk(pol,'<rect x="-125" y="-110" width="250" height="250" rx="22" fill="'+c[2]+'" stroke="#3b2a20" stroke-width="5"/>',"translate("+c[3]+",20)");
 const fb=mk(g,FR.chuoi,"translate(0,-30) scale(1.6)");if(c[4])TX(g,"✖",30,120,"#e8402f",0);
 TX(g,c[0],66,c[4]?30:33,"#3b2a20",0);TX(g,c[1],106,22,"#3b2a20",0);return g;});
function extra(t){
 $("stove").style.display="none";$("glowc").style.display="none";
 $("stream").setAttribute("d","M444 448 Q440 550 446 664");
 // mâm quả trên nền
 const ms=pop(t,CFG.mam[0],0.4)*(1-clamp((t-CFG.reset)/0.3));$("mam").style.display=ms>0.001?"":"none";
 $("mam").setAttribute("transform","translate(480,800) scale("+Math.max(0.001,ms)+")");
 MF.forEach(f=>placeF(f.g,t,CFG.mam[f.k],f.x,f.y,f.s));
 // thẻ so sánh
 if(win("c_cmp",CFG.cmp,t)){
  const two=t>=CFG.cmpT2;show(cm_t1,!two);show(cm_t2,two);
  placeF(cmL[0],t,CFG.cmpL,-150,60,0.95);placeF(cmL[1],t,CFG.cmpL+0.45,-150,4,0.95);
  placeF(cmR[0],t,CFG.cmpR[0],118,60,0.85);placeF(cmR[1],t,CFG.cmpR[1],185,62,0.8);placeF(cmR[2],t,CFG.cmpR[2],152,6,0.85);
  show(cm_q,t>=CFG.cmpQ&&!two);cm_q.setAttribute("transform","scale("+Math.max(0.01,pop(t,CFG.cmpQ,0.4))+")");cm_q.setAttribute("transform-origin","0 40");
  cmw.forEach((w,i)=>{const ph=((t-CFG.cmpT2)*0.6+i/3)%1;show(w,two&&t>=CFG.cmpT2);w.setAttribute("y",50-ph*120);w.setAttribute("opacity",Math.min(1,(1-ph)*2)*Math.min(1,(t-CFG.cmpT2)/0.3));});
 }
 // thẻ miền Nam
 if(win("c_nam",CFG.nam,t)){
  const t2=t>=CFG.namT2;show(nm_t1,!t2);show(nm_t2,t2);
  NN.forEach((n,i)=>{const t0=CFG.namA+i*(CFG.namB-CFG.namA)/4;placeF(nmF[i],t,t0,-240+i*120,-20,1.25);nmL[i].style.display=pop(t,t0,0.3)>0.001?"":"none";
   const sw=i<2?t>=CFG.namP1:t>=CFG.namP2;nmL[i].textContent=sw?n[2]:n[1];nmL[i].setAttribute("fill",sw?"#d94b3a":"#3b2a20");nmL[i].setAttribute("font-size",sw?30:22);});
  show(nm_p,t>=CFG.namP1);nm_p.setAttribute("opacity",clamp((t-CFG.namP1)/0.3));
  show(nm_s,t>=CFG.namP3);nm_s.setAttribute("opacity",clamp((t-CFG.namP3)/0.3));
 }
 // thẻ miền Bắc
 if(win("c_bac",CFG.bac,t)){
  show(bc_t1,t<CFG.bacT2);show(bc_t2,t>=CFG.bacT2&&t<CFG.bacT3);show(bc_t3,t>=CFG.bacT3);
  const pulse=1+0.08*Math.sin(clamp((t-CFG.bacT2)/0.6)*Math.PI)*(t<CFG.bacT3?1:0);
  placeF(bcB,t,CFG.bacT[0],0,50,1.5*pulse);placeF(bcU,t,CFG.bacT[1],0,-20,1.2);
  placeF(bcH[0],t,CFG.bacT[2],-100,36,1.05);placeF(bcH[1],t,CFG.bacT[2]+0.2,-82,-34,0.95);
  placeF(bcQ[0],t,CFG.bacT[2]+0.1,100,36,1.0);placeF(bcQ[1],t,CFG.bacT[2]+0.3,82,-34,0.95);
  bcS.forEach((x,i)=>{show(x,t>=CFG.bacT3);x.setAttribute("transform","scale("+(0.8+0.25*Math.sin(t*6+i*2))+")");x.setAttribute("transform-origin",(i?130:-130)+" -60");});
 }
 // thẻ kiêng chuối
 if(win("c_kieng",CFG.kieng,t)){
  const fall=clamp((t-CFG.kiN)/0.45);
  placeF(kiB,t,CFG.kieng[0]+0.1,fall*-30,-5+fall*40,2.2,-fall*35);
  show(kiX,t>=CFG.kiX);kiX.setAttribute("opacity",Math.min(1,pop(t,CFG.kiX,0.3)));
  show(kiT1,t>=CFG.kiC);kiT1.setAttribute("opacity",clamp((t-CFG.kiC)/0.3));
  show(kiT2,t>=CFG.kiN);kiT2.setAttribute("opacity",clamp((t-CFG.kiN)/0.3));
 }
 // thẻ một quả hai ý
 if(win("c_hai",CFG.hai,t)){
  placeF(haB,t,CFG.hai[0]+0.1,0,-20,2.1);
  haL.setAttribute("opacity",clamp((t-CFG.haiL)/0.25));haR.setAttribute("opacity",clamp((t-CFG.haiR)/0.25));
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
    html_path = os.path.abspath(os.path.join(OUT, "tap3.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build())
    only = [float(a) for a in sys.argv[1:]]
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="tap3_")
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
    vdir = os.path.join(os.path.expanduser("~/Documents/My_Project/MakingVideo/OfflineYtb/NepNhaXua"), "20261216 - Mâm ngũ quả gửi lời chúc")
    os.makedirs(vdir, exist_ok=True)
    mp4 = os.path.join(vdir, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png")]
    for lid, _ in LINES:
        cmd += ["-i", os.path.join(VDIR, f"{lid}.wav")]
    fc = "".join(f"[{n + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(S[lid] * 1000)}:all=1[a{n}];" for n, (lid, _) in enumerate(LINES))
    fc += "".join(f"[a{n}]" for n in range(len(LINES))) + f"amix=inputs={len(LINES)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4]
    subprocess.run(cmd, check=True)
    subprocess.run(["cp", mp4, os.path.join(OUT, "tap3.mp4")], check=True)
    print(mp4, DUR)


if __name__ == "__main__":
    main()
