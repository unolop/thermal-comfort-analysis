"""조끼 근거 3패널 — ① 어디가 먼저 더워지나 ② 무엇으로 식히나 ③ 전도는 면적으로 해결되나"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

R=os.path.join(os.path.dirname(__file__),"..","results")
for fp in font_manager.findSystemFonts(fontext="ttf"):
    if any(k in os.path.basename(fp) for k in ("NanumGothic","malgun","AppleGothic","NotoSansCJK","NotoSansKR")):
        font_manager.fontManager.addfont(fp)
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=fp).get_name(); break
plt.rcParams["axes.unicode_minus"]=False
OR,BL,GY,INK,LINE,GN,RD="#C05A02","#3B6FB6","#8A8A8A","#1A1A1A","#D8DCE0","#4F9D69","#B23A3A"

onset=json.load(open(os.path.join(R,"onset.json")))["rows"]
vest=json.load(open(os.path.join(R,"vest.json")))

fig,(a1,a2,a3)=plt.subplots(1,3,figsize=(14.6,4.5),gridspec_kw=dict(wspace=0.38))

# ① 먼저 더워지는 순서
o=sorted(onset,key=lambda r:r["rise5"])
ys=range(len(o))
for y,r in zip(ys,o):
    hot = r["part"] in ("어깨",)
    cool= r["part"] in ("등",)
    a1.barh(y,r["rise5"],height=0.6,color=(BL if hot else (OR if cool else "#E8B27A")),
            edgecolor="white",linewidth=0.8,zorder=2)
    lab=f'{r["rise5"]:+.2f}' + (f'  ({r["min_to_plus1"]}분)' if r["min_to_plus1"] else "")
    a1.text(r["rise5"]+0.02,y,lab,va="center",fontsize=9,color=INK,
            fontweight="bold" if (hot or cool) else "normal",zorder=3)
a1.set_yticks(list(ys)); a1.set_yticklabels([r["part"] for r in o],fontsize=10)
a1.set_xlim(0,1.32); a1.set_xlabel("실외 전환 5분 뒤 피부온 상승 (℃)",fontsize=10)
a1.set_title("① 어디가 먼저 더워지나\n센서 자리 — 어깨가 빠르고 등은 느리다",
             fontsize=11.5,fontweight="bold",color=BL,loc="left",pad=10)
a1.grid(axis="x",color=LINE,lw=0.6,alpha=.7,zorder=0)

# ② 조끼 구성별 등 피부온
cs=[c for c in vest["cases"]]
labs=["아무것도\n안 함","LG Plate\n(목 25 cm²)","조끼\n전도만","조끼\n송풍만","조끼\n전도+송풍","조끼 냉풍\n+송풍"]
vals=[cs[0]["back"],cs[1]["back"],cs[2]["back"],cs[3]["back"],cs[4]["back"],cs[5]["back"]]
cols=[GY,RD,"#E8B27A","#E8B27A",OR,GN]
bars=a2.bar(range(len(vals)),vals,color=cols,width=0.62,edgecolor="white",linewidth=1,zorder=2)
b0=vals[0]
for i,(b,v) in enumerate(zip(bars,vals)):
    a2.text(i,v+0.03,f"{v:.2f}",ha="center",fontsize=9.5,fontweight="bold",color=INK,zorder=3)
    if i: a2.text(i,v-0.12,f"{v-b0:+.2f}",ha="center",fontsize=8.5,color="white",
                  fontweight="bold",zorder=4)
a2.axhline(b0,color=GY,lw=1.1,ls="--",zorder=1)
a2.annotate("‘조끼 전도만’ 은 피복률 근사값 —\n접촉 전도를 제대로 풀면 32.76 ℃ (−1.96), 패널 ③",
            xy=(2,vals[2]-0.04),xytext=(2.62,33.19),fontsize=7.8,color=RD,ha="center",va="top",
            arrowprops=dict(arrowstyle="->",color=RD,lw=0.9),zorder=6,
            bbox=dict(boxstyle="round,pad=0.3",fc="white",ec=RD,lw=0.7,alpha=.96))
a2.set_xticks(range(len(labs))); a2.set_xticklabels(labs,fontsize=8.5)
a2.set_ylim(32.9,35.1); a2.set_ylabel("등 피부온 (℃)",fontsize=10)
a2.set_title("② 무엇으로 식히나\nLG Plate 는 등을 전혀 못 건드린다",
             fontsize=11.5,fontweight="bold",color=OR,loc="left",pad=10)
a2.grid(axis="y",color=LINE,lw=0.6,alpha=.7,zorder=0)

# ③ 전도 면적 스윕
sw=vest["area_sweep"]
xs=[s["area_cm2"] for s in sw]; dt=[-s["d_back"] for s in sw]
thl=[s["thl"] for s in sw]
# ③ 접촉 전도를 제대로 푼 결과 (results/contact.json) — 피복률 근사는 국소 냉각을 10배 과소평가했다
ct=json.load(open(os.path.join(R,"contact.json")))
BASE={"등":34.72,"목":35.86}
def pick(part,area):
    return [r for r in ct["rows"] if r["part"]==part and abs(r["area_cm2"]-area)<1]
HS=[20,50,100,150]
SER=[("등 200 cm² (조끼)","등 (조끼)",200,OR,"-o"),
     ("등 400 cm² (조끼)","등 (조끼)",400,"#E8B27A","-o"),
     ("목 25 cm² (LG Plate)","목 (LG Plate)",24.75,RD,":s")]
CAP=6.3
for lab,part,area,c,st in SER:
    rs=pick(part,area)
    base=BASE["등" if part.startswith("등") else "목"]
    dd=[base-r["tsk"] for r in rs]
    hs=[h for h,v in zip(HS,dd) if v<=CAP]; vv=[v for v in dd if v<=CAP]
    a3.plot(hs,vv,st,color=c,lw=2.0,ms=5.5,zorder=4,
            markeredgecolor="white",markeredgewidth=1.0,label=lab)
    if len(vv)<len(dd):   # 축 밖으로 나간 구간은 점선으로만 방향 표시
        a3.plot([hs[-1],HS[len(dd)-1]],[vv[-1],CAP],":",color=c,lw=1.6,zorder=4)
a3.axhspan(1.0,4.0,color="#F1F8F3",zorder=0)
a3.text(14,3.88,"쓸 만한 범위 1~4 ℃",fontsize=8,color=GN,va="top")
a3.annotate("400 cm² · $h_c$ 150 → 피부 18.9 ℃\n동상 위험, 사용 불가",xy=(148,CAP-0.08),
            xytext=(26,6.22),fontsize=7.8,color=RD,ha="left",va="top",zorder=6,
            bbox=dict(boxstyle="round,pad=0.3",fc="white",ec=RD,lw=0.7,alpha=.96),
            arrowprops=dict(arrowstyle="->",color=RD,lw=0.9))
a3.set_xticks(HS); a3.set_xticklabels([str(h) for h in HS],fontsize=8.5)
a3.set_xlabel("피부–냉각판 접촉 전도계수 $h_c$ (W/m²K)",fontsize=10)
a3.set_ylabel("해당 부위 피부온 하강 (℃)",fontsize=10,color=OR)
a3.tick_params(axis="y",colors=OR)
a3.set_ylim(0,6.3); a3.set_xlim(10,165)
a3.legend(fontsize=8.2,loc="lower right",framealpha=.95,edgecolor=LINE)
a3b=a3.twinx()
for lab,part,area,c,st in SER:
    rs=pick(part,area)
    a3b.plot(HS,[r["d_thl"] for r in rs],"--",color=c,lw=1.2,alpha=.55,zorder=2)
a3b.set_ylabel("전신 방열 변화 (W, 점선)",fontsize=10,color=BL); a3b.tick_params(axis="y",colors=BL)
a3b.set_ylim(-6.5,1.0); a3b.axhline(0,color=BL,lw=0.8,alpha=.4)
a3.set_title("③ 전도를 제대로 풀면 국소는 충분히 내려간다\n— 그래도 전신 방열은 −0.2 W 뿐",
             fontsize=11.5,fontweight="bold",color=OR,loc="left",pad=10)
a3.grid(color=LINE,lw=0.6,alpha=.7,zorder=1)

for ax in (a1,a2,a3,a3b):
    for s in ("top","right"): ax.spines[s].set_visible(False)
a3b.spines["right"].set_visible(True); a3b.spines["right"].set_color(BL)

fig.text(0.006,0.012,
 "JOS-3 v0.5.0 · 실외 33 ℃ · RH 60 % · 보행 PAR 2.3 · 착의 0.3 clo · 20분 (①은 30분 추적) · 가상 1인 (25세 남성 172 cm 68 kg). "
 "①② 의 전도는 피복률 근사 · ③ 은 접촉 전도를 등가 작용온도로 반복 계산한 값 (냉각판 28 ℃ 고정).\n"
 "재현 — scripts/sim_onset.py · sim_vest.py · sim_contact.py · github.com/unolop/thermal-comfort-analysis",
 fontsize=8.2,color=GY,va="bottom",linespacing=1.5)
fig.subplots_adjust(left=0.062,right=0.955,top=0.84,bottom=0.235)
out=os.path.join(os.path.dirname(__file__),"..","figures","fig_vest.png")
fig.savefig(out,dpi=190); print("저장:",out)
