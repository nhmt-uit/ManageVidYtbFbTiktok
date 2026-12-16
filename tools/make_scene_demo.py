#!/usr/bin/env python3
"""Cảnh mẫu series "Ông bà mình ngày xưa": bánh chưng luộc 12 tiếng (10 giây, 9:16, không tiếng).

Chạy: python3 tools/make_scene_demo.py   → docs/scenes/banh_chung_mau.mp4 (+ .html để chỉnh)
Nhân vật lấy từ tools/draw_characters.py; cảnh là SVG + JS tất định (frame(t)), Playwright chụp từng khung
rồi ffmpeg ghép. Nội dung chữ chỉ là MẪU để duyệt phong cách, chưa kiểm chứng sự thật.
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_characters as dc  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT_DIR = os.path.join(ROOT, "docs", "scenes")
W, H, FPS, DUR = 720, 1280, 30, 10.6
GROUND = 800

# --- dòng thời gian (giây) -------------------------------------------------
BEATS = [  # (bắt đầu, kết thúc, tiêu đề, màu chữ, màu viền)
    (0.0, 3.3, "BÁNH CHƯNG", "#ffcf40", "#5a3a1a"),
    (3.3, 6.7, "VÌ SAO LÂU?", "#ff6a55", "#4a1a14"),
    (6.7, 10.6, "CHÂM NƯỚC SÔI", "#6fd3ff", "#143a52"),
]
SUBS = [  # (bắt đầu, kết thúc, chữ)
    (0.2, 1.1, "Ông bà mình"), (1.1, 2.2, "luộc bánh chưng"), (2.2, 3.3, "12 tiếng"),
    (3.5, 4.2, "Hạt nếp"), (4.2, 5.4, "chín từ ngoài"), (5.4, 6.7, "vào trong"),
    (6.9, 7.7, "Nước cạn"), (7.7, 8.5, "thì châm"), (8.5, 9.4, "nước sôi"), (9.4, 10.6, "đừng nước lạnh"),
]
# tư thế từng nhân vật theo mốc: (từ giây, tên tư thế)
POSE = {
    "ong": [(0, "chi_tay"), (3.3, "dung"), (6.7, "chi_tay")],
    "ba": [(0, "dung"), (3.3, "chi_tay"), (6.7, "dung")],
    "ti": [(0, "suy_nghi"), (3.3, "dung"), (6.7, "ngac_nhien")],
}


def poses_markup():
    parts = []
    for key, draw in (("ong", dc.ong_tu), ("ba", dc.ba_hai), ("ti", dc.be_ti)):
        for p in dc.POSES:
            parts.append(f'<g id="{key}_{p}" class="pose" style="display:none">{draw(p)}</g>')
    return "".join(parts)


HTML = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000}svg{display:block}
.pose{}
text{font-family:"Arial Black","Helvetica Neue",Arial,sans-serif}
.sub{font-family:"Arial Rounded MT Bold","Helvetica Neue",Arial,sans-serif;font-weight:800}
</style></head><body>
<svg id="s" xmlns="http://www.w3.org/2000/svg" width="__W__" height="__H__" viewBox="0 0 __W__ __H__">
<defs>
 <clipPath id="lens"><circle cx="0" cy="0" r="140"/></clipPath>
 <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fc8ee"/><stop offset="1" stop-color="#d4ecf9"/></linearGradient>
 <__POSES_DEFS__/>
</defs>
<rect width="__W__" height="__H__" fill="url(#sky)"/>
<g id="sun"><circle cx="640" cy="90" r="42" fill="#ffe36b" stroke="#3b2a20" stroke-width="5"/></g>
<g id="clouds"></g>
<!-- nhà xa -->
<g transform="translate(470,630)">
 <rect x="0" y="60" width="210" height="110" fill="#f0dcb0" stroke="#3b2a20" stroke-width="5"/>
 <polygon points="-18,64 105,-10 228,64" fill="#c8553d" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <rect x="80" y="96" width="50" height="74" fill="#8a5a3c" stroke="#3b2a20" stroke-width="4"/>
 <rect x="20" y="86" width="34" height="34" fill="#cfe8f7" stroke="#3b2a20" stroke-width="4"/>
 <rect x="156" y="86" width="34" height="34" fill="#cfe8f7" stroke="#3b2a20" stroke-width="4"/>
</g>
<!-- cây chuối -->
<g transform="translate(40,610)" stroke="#3b2a20" stroke-width="4" stroke-linejoin="round">
 <rect x="-8" y="60" width="16" height="130" fill="#7a9a4a"/>
 <path d="M0 62 Q-70 20 -90 70 Q-40 52 0 70Z" fill="#6fb34a"/><path d="M0 62 Q70 20 92 70 Q40 52 0 70Z" fill="#6fb34a"/>
 <path d="M0 56 Q-20 -20 -4 -40 Q16 -10 8 56Z" fill="#7cc254"/>
</g>
<!-- đất -->
<rect y="__G__" width="__W__" height="__GH__" fill="#8a6a4a"/>
<rect y="__GG__" width="__W__" height="22" fill="#8fc46a"/>
<g fill="#a98763" stroke="#3b2a20" stroke-width="3">
 <ellipse cx="90" cy="1010" rx="18" ry="11"/><ellipse cx="610" cy="1090" rx="22" ry="12"/><ellipse cx="300" cy="1180" rx="16" ry="9"/>
 <ellipse cx="520" cy="985" rx="12" ry="8"/><ellipse cx="170" cy="1130" rx="20" ry="11"/>
</g>
<!-- bếp + nồi -->
<g id="stove" transform="translate(430,__G__)">
 <path d="M-100 0 L-80 -90 L80 -90 L100 0Z" fill="#b8734a" stroke="#3b2a20" stroke-width="6" stroke-linejoin="round"/>
 <path d="M-34 0 L-26 -50 L26 -50 L34 0Z" fill="#2a1a14" stroke="#3b2a20" stroke-width="4"/>
 <g id="flame" transform="translate(0,-4)">
  <path d="M-18 0 Q-24 -26 -6 -46 Q-4 -22 8 -34 Q26 -14 18 0Z" fill="#ff9a2e" stroke="#3b2a20" stroke-width="3"/>
  <path d="M-8 0 Q-10 -14 0 -26 Q10 -14 8 0Z" fill="#ffe36b"/>
 </g>
 <!-- nồi -->
 <g id="pot" transform="translate(0,-90)">
  <rect x="-112" y="-132" width="224" height="132" rx="16" fill="#6b7480" stroke="#3b2a20" stroke-width="6"/>
  <rect x="-112" y="-132" width="224" height="26" rx="12" fill="#8c95a1" stroke="#3b2a20" stroke-width="6"/>
  <circle cx="-126" cy="-82" r="14" fill="none" stroke="#3b2a20" stroke-width="8"/><circle cx="126" cy="-82" r="14" fill="none" stroke="#3b2a20" stroke-width="8"/>
  <path d="M-92 -112 L-92 -30" stroke="#a9b2bd" stroke-width="8" stroke-linecap="round" opacity=".6"/>
  <g id="lid"><path d="M-118 -132 Q0 -176 118 -132Z" fill="#8c95a1" stroke="#3b2a20" stroke-width="6" stroke-linejoin="round"/><circle cx="0" cy="-160" r="10" fill="#3b2a20"/></g>
 </g>
 <g id="steam"></g>
</g>
<!-- nhân vật -->
<g id="chars"></g>
<!-- ấm nước -->
<g id="kettle" transform="translate(540,420)">
 <g id="kettle_body">
  <path d="M-46 0 Q-50 -52 0 -56 Q50 -52 46 0Z" fill="#c8cdd4" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
  <path d="M46 -18 L82 -48 L90 -40 L52 0Z" fill="#c8cdd4" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
  <path d="M-44 -34 Q-86 -60 -50 -10" fill="none" stroke="#3b2a20" stroke-width="7" stroke-linecap="round"/>
  <ellipse cx="0" cy="-58" rx="20" ry="7" fill="#9aa1ab" stroke="#3b2a20" stroke-width="4"/>
 </g>
</g>
<path id="stream" d="M444 448 Q436 500 440 566" fill="none" stroke="#5ab8f0" stroke-width="10" stroke-linecap="round" stroke-dasharray="14 10"/>
<!-- kính lúp -->
<g id="lensg" transform="translate(400,430)">
 <line x1="100" y1="100" x2="190" y2="190" stroke="#3b2a20" stroke-width="30" stroke-linecap="round"/>
 <line x1="100" y1="100" x2="190" y2="190" stroke="#c98a3d" stroke-width="20" stroke-linecap="round"/>
 <circle r="140" fill="#cfe8f7"/>
 <g clip-path="url(#lens)">
  <rect x="-150" y="-150" width="300" height="300" fill="#7ec3ea"/>
  <rect x="-150" y="-150" width="300" height="60" fill="#e8f4fb"/>
  <g id="lensbub"></g>
  <g stroke="#3b2a20" stroke-width="4">
   <rect x="-95" y="-30" width="80" height="80" rx="6" fill="#5fae4a" transform="rotate(-8 -55 10)"/>
   <rect x="-5" y="-10" width="86" height="86" rx="6" fill="#4f9c3f" transform="rotate(6 38 33)"/>
  </g>
  <g stroke="#e9f3d0" stroke-width="3" fill="none">
   <path d="M-95 10 H-15 M-55 -30 V50" transform="rotate(-8 -55 10)"/><path d="M-5 33 H81 M38 -10 V76" transform="rotate(6 38 33)"/>
  </g>
  <g id="lensrice"></g>
 </g>
 <circle r="140" fill="none" stroke="#c98a3d" stroke-width="14"/><circle r="140" fill="none" stroke="#3b2a20" stroke-width="4"/>
</g>
<!-- huy hiệu 12 giờ -->
<g id="badge" transform="translate(120,230)">
 <rect x="-82" y="-50" width="164" height="110" rx="14" fill="#fffbe8" stroke="#3b2a20" stroke-width="5"/>
 <path d="M-82 -36 Q-82 -50 -68 -50 H68 Q82 -50 82 -36 V-18 H-82Z" fill="#d94b3a" stroke="#3b2a20" stroke-width="5" stroke-linejoin="round"/>
 <text x="0" y="-26" text-anchor="middle" font-size="22" fill="#fff" font-weight="900">LUỘC</text>
 <text x="0" y="40" text-anchor="middle" font-size="36" fill="#3b2a20" font-weight="900">12 GIỜ</text>
</g>
<g id="qmark" transform="translate(300,560)"><circle r="30" fill="#fff" stroke="#3b2a20" stroke-width="5"/><text y="14" text-anchor="middle" font-size="40" font-weight="900" fill="#3b2a20">?</text></g>
<g id="emark" transform="translate(300,560)"><circle r="30" fill="#fff" stroke="#3b2a20" stroke-width="5"/><text y="14" text-anchor="middle" font-size="40" font-weight="900" fill="#d94b3a">!</text></g>
<!-- tiêu đề -->
<g id="title" transform="translate(360,140)">
 <text id="titletext" text-anchor="middle" font-size="82" font-weight="900" stroke-linejoin="round" paint-order="stroke" stroke-width="16"></text>
</g>
<!-- phụ đề -->
<g id="subg" transform="translate(360,930)">
 <text id="subtext" class="sub" text-anchor="middle" font-size="62" fill="#fff" stroke="#3b2a20" stroke-width="12" stroke-linejoin="round" paint-order="stroke"></text>
</g>
</svg>
<script>
const BEATS=__BEATS__, SUBS=__SUBS__, POSE=__POSE__, G=__G__;
const $=id=>document.getElementById(id), NS="http://www.w3.org/2000/svg";
const CH={ba:{x:105,flip:1,s:0.86,ph:0},ti:{x:250,flip:1,s:0.86,ph:1.3},ong:{x:625,flip:-1,s:0.86,ph:2.4}};
// clouds
const clouds=$("clouds");
[[80,200,1],[420,300,.8],[620,420,.9]].forEach((c,i)=>{const g=document.createElementNS(NS,"g");g.id="cl"+i;
 g.innerHTML='<ellipse cx="0" cy="0" rx="62" ry="24" fill="#fff" stroke="#3b2a20" stroke-width="4"/><ellipse cx="-24" cy="-16" rx="30" ry="22" fill="#fff" stroke="#3b2a20" stroke-width="4"/><ellipse cx="22" cy="-12" rx="26" ry="18" fill="#fff"/>';
 clouds.appendChild(g);});
// nhân vật: đặt từng cái vào nhóm riêng
const chars=$("chars");
for(const k in CH){const g=document.createElementNS(NS,"g");g.id="c_"+k;chars.appendChild(g);}
document.querySelectorAll("defs > g.pose").forEach(p=>{const k=p.id.split("_")[0];$("c_"+k).appendChild(p);});
const steam=$("steam");for(let i=0;i<7;i++){const c=document.createElementNS(NS,"circle");c.setAttribute("fill","#fff");c.setAttribute("stroke","#3b2a20");c.setAttribute("stroke-width","3");c.id="st"+i;steam.appendChild(c);}
const lb=$("lensbub");for(let i=0;i<9;i++){const c=document.createElementNS(NS,"circle");c.setAttribute("fill","#e8f6ff");c.setAttribute("stroke","#fff");c.setAttribute("stroke-width","2");c.id="lb"+i;lb.appendChild(c);}
const lr=$("lensrice");for(let i=0;i<16;i++){const e=document.createElementNS(NS,"ellipse");e.setAttribute("rx","6");e.setAttribute("ry","3");e.setAttribute("fill","#fff8d6");e.setAttribute("stroke","#3b2a20");e.setAttribute("stroke-width","1.5");e.id="lr"+i;lr.appendChild(e);}
const spring=x=>{x=Math.max(0,Math.min(1,x));return x<=0?0:1-Math.exp(-6*x)*Math.cos(11*x)};
const pop=(t,t0,d=0.35)=>spring((t-t0)/d);
function poseAt(list,t){let r=list[0][1];for(const [s,n] of list){if(t>=s)r=n;}return r}
function frame(t){
 // mây trôi
 [0,1,2].forEach(i=>{const x=[80,420,620][i]+t*[10,6,8][i],y=[200,300,420][i];$("cl"+i).setAttribute("transform","translate("+(((x+100)%920)-100)+","+y+")")});
 $("sun").setAttribute("transform","rotate("+(t*6)+" 640 90)");
 // nhân vật
 for(const k in CH){const c=CH[k],cur=poseAt(POSE[k],t);
  document.querySelectorAll("#c_"+k+" > .pose").forEach(p=>p.style.display=(p.id===k+"_"+cur)?"":"none");
  // nhún khi đổi tư thế
  let kick=0;for(const [s] of POSE[k]){if(t>=s&&t-s<0.4)kick=Math.exp(-8*(t-s))*Math.sin(24*(t-s))*0.06;}
  const bob=Math.sin(t*6.2+c.ph)*3, sy=1+kick, sx=c.flip*c.s;
  $("c_"+k).setAttribute("transform","translate("+c.x+","+(G+bob)+") scale("+sx+","+(c.s*sy)+") translate(-100,-400)");}
 // lửa
 const f=1+0.12*Math.sin(t*22)+0.06*Math.sin(t*37);$("flame").setAttribute("transform","translate(0,-4) scale("+(1+0.05*Math.sin(t*19))+","+f+")");
 // nắp nồi rung nhẹ
 $("lid").setAttribute("transform","translate(0,"+(-Math.abs(Math.sin(t*11))*3.5)+")");
 // hơi nước
 for(let i=0;i<7;i++){const ph=((t*0.55+i/7)%1),c=$("st"+i);
  c.setAttribute("cx",(Math.sin(ph*6+i)*18+(i%3-1)*26));c.setAttribute("cy",-250-ph*210);
  c.setAttribute("r",12+ph*30);c.setAttribute("opacity",(1-ph)*0.9);}
 // tiêu đề
 let b=BEATS[0];for(const x of BEATS){if(t>=x[0])b=x;}
 const tt=$("titletext");tt.textContent=b[2];tt.setAttribute("fill",b[3]);tt.setAttribute("stroke",b[4]);
 const fit=Math.min(1,640/tt.getBBox().width);const ts=pop(t,b[0],0.4);$("title").setAttribute("transform","translate(360,"+(140-(1-Math.min(1,ts))*20)+") scale("+Math.max(0.01,ts*fit)+")");
 // phụ đề
 let sub=null;for(const s of SUBS){if(t>=s[0]&&t<s[1])sub=s;}
 const st=$("subtext");if(sub){st.textContent=sub[2];const p=pop(t,sub[0],0.22);$("subg").setAttribute("transform","translate(360,930) scale("+(0.75+0.25*p)+")");st.style.display="";}else st.style.display="none";
 // ? và !
 $("qmark").style.display=(t>=1.2&&t<3.3)?"":"none";const qp=pop(t,1.2,0.3);$("qmark").setAttribute("transform","translate(300,"+(552-8*Math.sin(t*5))+") scale("+qp+")");
 $("emark").style.display=(t>=7.3)?"":"none";const ep=pop(t,7.3,0.3);$("emark").setAttribute("transform","translate(300,"+(552-8*Math.sin(t*7))+") scale("+ep+")");
 // kính lúp
 const lv=t>=3.3&&t<6.7, lp=lv?pop(t,3.3,0.45):0, lo=(t>=6.45&&t<6.7)?(6.7-t)/0.25:1;
 $("lensg").style.display=lv?"":"none";$("lensg").setAttribute("transform","translate(400,430) scale("+Math.max(0.01,lp*lo)+")");
 for(let i=0;i<9;i++){const ph=((t*0.7+i*0.37)%1);const c=$("lb"+i);c.setAttribute("cx",-120+i*30+Math.sin(t*3+i)*6);c.setAttribute("cy",100-ph*220);c.setAttribute("r",4+(i%3)*3);}
 for(let i=0;i<16;i++){const e=$("lr"+i),a=t*0.5+i*0.9,pr=Math.min(1,Math.max(0,(t-3.8)/2.4));
  const x=-70+(i%8)*20+Math.sin(a*3)*4,y=(i<8?-14:34)+Math.cos(a*2)*3;e.setAttribute("cx",x);e.setAttribute("cy",y);
  e.setAttribute("fill",pr>(i%8)/8?"#f6efc0":"#fffbe8");}
 // huy hiệu
 const bv=t>=3.5&&t<6.7;$("badge").style.display=bv?"":"none";$("badge").setAttribute("transform","translate(120,"+(250+Math.sin(t*3)*3)+") scale("+Math.max(0.01,pop(t,3.5,0.35))+")");
 // ấm nước
 const kv=t>=6.7;$("kettle").style.display=kv?"":"none";
 const kt=Math.min(1,Math.max(0,(t-6.9)/0.5)),ang=-38*kt;
 $("kettle").setAttribute("transform","translate(540,"+(420-Math.sin(t*4)*2*(1-kt))+") rotate("+ang+") scale("+(-pop(t,6.7,0.4))+","+pop(t,6.7,0.4)+")");
 const sv=kt>0.8&&t<10.4;$("stream").style.display=sv?"":"none";$("stream").setAttribute("stroke-dashoffset",-t*60);
 // nước chảy xuống nồi (ấm xoay quanh gốc; vòi hơi lệch nên dòng ngắn)
}
</script></body></html>"""


def build_html():
    html = HTML
    html = html.replace("<__POSES_DEFS__/>", poses_markup())
    rep = {
        "__W__": str(W), "__H__": str(H), "__G__": str(GROUND), "__GG__": str(GROUND - 10), "__GH__": str(H - GROUND),
        "__BEATS__": str([[a, b, c, d, e] for a, b, c, d, e in BEATS]).replace("'", '"'),
        "__SUBS__": str([[a, b, c] for a, b, c in SUBS]).replace("'", '"'),
        "__POSE__": str({k: [[a, b] for a, b in v] for k, v in POSE.items()}).replace("'", '"'),
    }
    for k, v in rep.items():
        html = html.replace(k, v)
    return html


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    html_path = os.path.abspath(os.path.join(OUT_DIR, "banh_chung_mau.html"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build_html())
    only = float(sys.argv[1]) if len(sys.argv) > 1 else None  # python3 make_scene_demo.py 4.5 → một khung thử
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
        if only is not None:
            pg.evaluate(f"frame({only})")
            out = os.path.join(OUT_DIR, "banh_chung_mau_khung.png")
            pg.screenshot(path=out)
            print(out)
            return
        n = int(DUR * FPS)
        for i in range(n):
            pg.evaluate(f"frame({i / FPS})")
            pg.screenshot(path=os.path.join(tmp, f"f{i:04d}.png"))
        br.close()
    mp4 = os.path.join(OUT_DIR, "banh_chung_mau.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png"),
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4], check=True)
    print(mp4)


if __name__ == "__main__":
    main()
