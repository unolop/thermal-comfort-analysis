import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
import matplotlib.cm as cm, json, sys, os
sys.path.insert(0, os.path.dirname(__file__)); from _fonts import use_korean_font; use_korean_font()
# 전신 방열 변화 (W) — sim_norm.py 결과에서 읽음 (Q4 표와 같은 값)
V = {r['part']: r['total'] for r in json.load(open('results/norm.json'))}
V['머리 · 얼굴'] = V.pop('머리·얼굴')

SEG=[("머리 · 얼굴",V["머리 · 얼굴"],(5.0,18.3),(3.0,1.5)),
     ("목",V["목"],(5.0,16.6),(1.7,0.9)),
     ("어깨",V["어깨"],(2.45,15.5),(2.1,0.8)),("어깨",V["어깨"],(7.55,15.5),(2.1,0.8)),
     ("가슴",V["가슴"],(4.0,14.2),(2.0,1.5)),("등",V["등"],(6.0,14.2),(2.0,1.5)),
     ("팔",V["팔"],(2.0,13.3),(1.6,2.4)),("팔",V["팔"],(8.0,13.3),(1.6,2.4)),
     ("골반",V["골반"],(5.0,12.1),(4.0,1.6)),
     ("손",V["손"],(2.0,11.2),(1.6,1.1)),("손",V["손"],(8.0,11.2),(1.6,1.1)),
     ("허벅지",V["허벅지"],(4.0,9.8),(1.8,2.6)),("허벅지",V["허벅지"],(6.0,9.8),(1.8,2.6)),
     ("종아리",V["종아리"],(4.0,7.0),(1.8,2.6)),("종아리",V["종아리"],(6.0,7.0),(1.8,2.6)),
     ("발",V["발"],(4.0,5.3),(1.8,1.1)),("발",V["발"],(6.0,5.3),(1.8,1.1))]

cmap=LinearSegmentedColormap.from_list("bw",["#2F63A8","#8FB3DC","#F2F0EC","#E8B27A","#C05A02"])
norm=TwoSlopeNorm(vmin=-11,vcenter=0,vmax=9)
fig,(ax,cax)=plt.subplots(1,2,figsize=(7.6,8.4),gridspec_kw={'width_ratios':[22,1]})
for name,v,(cx,cy),(w,h) in SEG:
    c=cmap(norm(v))
    ax.add_patch(FancyBboxPatch((cx-w/2,cy-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=0.22",
        fc=c,ec="#FFFFFF",lw=2.2))
    lum=0.299*c[0]+0.587*c[1]+0.114*c[2]
    tc="#FFFFFF" if lum<0.55 else "#17150F"
    if h < 1.2:   # 낮은 칸은 한 줄로 (값이 칸 밖으로 나가지 않게)
        ax.text(cx,cy,f"{name}  {v:+.1f} W",ha="center",va="center",fontsize=10.5,color=tc,weight="bold")
    else:
        ax.text(cx,cy+0.20,name,ha="center",va="center",fontsize=10.5,color=tc,weight="bold")
        ax.text(cx,cy-0.32,f"{v:+.1f} W",ha="center",va="center",fontsize=12,color=tc,weight="bold")
ax.set_xlim(0.4,9.6); ax.set_ylim(3.7,19.4); ax.axis("off")
ax.set_title("한 부위만 냉각했을 때 전신 방열량 변화\nJOS-3 17분절 인체 열생리 모델 · 외기 33 ℃ · 보행 20분",
             fontsize=13.5,weight="bold",color="#17150F",pad=16)
ax.text(5.0,4.0,"파란색 = 냉각해도 몸 전체가 열을 덜 내보냄    주황색 = 열을 더 내보냄",
        ha="center",fontsize=10,color="#5A6068")
cb=fig.colorbar(cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax)
cb.set_label("전신 방열량 변화 (W)",fontsize=10); cb.ax.tick_params(labelsize=9)
fig.tight_layout()
fig.savefig("figures/fig_bodymap.png",dpi=190,facecolor="white")
print("saved figures/fig_bodymap.png")
