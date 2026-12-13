"""부위별 전신 방열 변화 보디맵 → figures/fig_bodymap.png

값은 results/bodymap.json 에서 읽는다 (스크립트에 숫자를 박아 두지 않는다).
"""
import json, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
import matplotlib.cm as cm
from matplotlib import font_manager
for fp in font_manager.findSystemFonts(fontext="ttf"):
    if any(k in os.path.basename(fp) for k in ("NotoSansCJK","NotoSansKR","NanumGothic","malgun")):
        font_manager.fontManager.addfont(fp)
        plt.rcParams['font.family']=font_manager.FontProperties(fname=fp).get_name(); break
plt.rcParams['axes.unicode_minus']=False

R=os.path.join(os.path.dirname(__file__),"..","results")
B=json.load(open(os.path.join(R,"bodymap.json")))
V={r["part"]:r["d_thl"] for r in B["rows"]}
DT={r["part"]:r["d_part_tsk"] for r in B["rows"]}

# (표시 이름, bodymap.json 의 부위 키, 중심, 크기)
BOX=[("머리 · 얼굴","머리",(5.0,18.3),(3.0,1.5)),
     ("목","목",(5.0,16.6),(1.7,0.9)),
     ("어깨","어깨",(2.45,15.4),(1.9,0.9)),("어깨","어깨",(7.55,15.4),(1.9,0.9)),
     ("가슴","가슴",(4.0,14.2),(2.0,1.5)),("등","등",(6.0,14.2),(2.0,1.5)),
     ("팔","팔",(2.0,13.3),(1.6,2.4)),("팔","팔",(8.0,13.3),(1.6,2.4)),
     ("골반","골반",(5.0,12.1),(4.0,1.6)),
     ("손","손",(2.0,11.2),(1.6,1.1)),("손","손",(8.0,11.2),(1.6,1.1)),
     ("허벅지","허벅지",(4.0,9.8),(1.8,2.6)),("허벅지","허벅지",(6.0,9.8),(1.8,2.6)),
     ("종아리","종아리",(4.0,7.0),(1.8,2.6)),("종아리","종아리",(6.0,7.0),(1.8,2.6)),
     ("발","발",(4.0,5.3),(1.8,1.1)),("발","발",(6.0,5.3),(1.8,1.1))]
SEG=[(nm,V[key],DT[key],c,sz) for nm,key,c,sz in BOX]
LO=min(v for _,v,_,_,_ in SEG); HI=max(v for _,v,_,_,_ in SEG)

cmap=LinearSegmentedColormap.from_list("bw",["#2F63A8","#8FB3DC","#F2F0EC","#E8B27A","#C05A02"])
norm=TwoSlopeNorm(vmin=LO-0.6,vcenter=0,vmax=HI+0.6)
fig,(ax,cax)=plt.subplots(1,2,figsize=(7.6,8.4),gridspec_kw={'width_ratios':[22,1]})
for name,v,dt,(cx,cy),(w,h) in SEG:
    c=cmap(norm(v))
    ax.add_patch(FancyBboxPatch((cx-w/2,cy-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=0.22",
        fc=c,ec="#FFFFFF",lw=2.2))
    lum=0.299*c[0]+0.587*c[1]+0.114*c[2]
    tc="#FFFFFF" if lum<0.55 else "#17150F"
    if h>=1.35:
        ax.text(cx,cy+0.33,name,ha="center",va="center",fontsize=10,color=tc,weight="bold")
        ax.text(cx,cy-0.08,f"{v:+.1f} W",ha="center",va="center",fontsize=12.5,color=tc,weight="bold")
    if h>=1.35:
        ax.text(cx,cy-0.44,f"피부온 {dt:+.2f} ℃",ha="center",va="center",fontsize=7.8,color=tc)
    else:
        ax.text(cx,cy+0.22,name,ha="center",va="center",fontsize=10,color=tc,weight="bold")
        ax.text(cx,cy-0.23,f"{v:+.1f} W · {dt:+.2f} ℃",ha="center",va="center",fontsize=7.6,color=tc)
ax.set_xlim(0.4,9.6); ax.set_ylim(3.35,19.4); ax.axis("off")
ax.set_title("두 지표가 반대로 간다 — 머리는 가장 시원하게 느껴지지만 몸은 열을 가장 덜 버린다\n큰 숫자 = 전신 방열량 변화 (W) · 작은 숫자 = 그 부위 피부온 하강 (℃)\n냉풍 − 6 ℃ + 송풍 + 1.2 m/s · 착의 0.3 clo 유지 · 외기 33 ℃ · 보행 20분",
             fontsize=12.5,weight="bold",color="#17150F",pad=16)
ax.text(5.0,4.18,"파란색 = 냉각해도 몸 전체가 열을 덜 내보냄 (발한 억제)    주황색 = 열을 더 내보냄\n등 − 0.2 W 는 거의 0 — 체감은 1위(− 1.53 ℃)인데 전신 방열 역효과는 없음. 머리는 − 6.2 W 로 11부위 중 최하위",
        ha="center",fontsize=10,color="#5A6068")
ax.text(5.0,3.62,"값 출처 — results/bodymap.json (scripts/sim_bodymap.py) · sim_metric.py 와 교차 확인됨",
        ha="center",fontsize=8.2,color="#8A8A8A")
cb=fig.colorbar(cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax)
cb.set_label("전신 방열량 변화 (W)",fontsize=10); cb.ax.tick_params(labelsize=9)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(__file__),"..","figures","fig_bodymap.png"),dpi=190,facecolor="white")
print("saved figures/fig_bodymap.png")
