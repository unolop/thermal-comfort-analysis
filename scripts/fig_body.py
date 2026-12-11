import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
import matplotlib.cm as cm
plt.rcParams['font.family']='Noto Sans CJK KR'
plt.rcParams['axes.unicode_minus']=False

SEG=[("머리 · 얼굴",-10.8,(5.0,18.3),(3.0,1.5)),
     ("목",0.2,(5.0,16.6),(1.7,0.9)),
     ("어깨",2.1,(2.45,15.4),(1.9,0.9)),("어깨",2.1,(7.55,15.4),(1.9,0.9)),
     ("가슴",-0.5,(4.0,14.2),(2.0,1.5)),("등",-0.7,(6.0,14.2),(2.0,1.5)),
     ("팔",1.9,(2.0,13.3),(1.6,2.4)),("팔",1.9,(8.0,13.3),(1.6,2.4)),
     ("골반",8.6,(5.0,12.1),(4.0,1.6)),
     ("손",0.7,(2.0,11.2),(1.6,1.1)),("손",0.7,(8.0,11.2),(1.6,1.1)),
     ("허벅지",4.1,(4.0,9.8),(1.8,2.6)),("허벅지",4.1,(6.0,9.8),(1.8,2.6)),
     ("종아리",3.0,(4.0,7.0),(1.8,2.6)),("종아리",3.0,(6.0,7.0),(1.8,2.6)),
     ("발",1.4,(4.0,5.3),(1.8,1.1)),("발",1.4,(6.0,5.3),(1.8,1.1))]

cmap=LinearSegmentedColormap.from_list("bw",["#2F63A8","#8FB3DC","#F2F0EC","#E8B27A","#C05A02"])
norm=TwoSlopeNorm(vmin=-11,vcenter=0,vmax=9)
fig,(ax,cax)=plt.subplots(1,2,figsize=(7.6,8.4),gridspec_kw={'width_ratios':[22,1]})
for name,v,(cx,cy),(w,h) in SEG:
    c=cmap(norm(v))
    ax.add_patch(FancyBboxPatch((cx-w/2,cy-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=0.22",
        fc=c,ec="#FFFFFF",lw=2.2))
    lum=0.299*c[0]+0.587*c[1]+0.114*c[2]
    tc="#FFFFFF" if lum<0.55 else "#17150F"
    ax.text(cx,cy+0.20,name,ha="center",va="center",fontsize=10.5,color=tc,weight="bold")
    ax.text(cx,cy-0.32,f"{v:+.1f} W",ha="center",va="center",fontsize=12,color=tc,weight="bold")
ax.set_xlim(0.4,9.6); ax.set_ylim(4.3,19.4); ax.axis("off")
ax.set_title("한 부위만 냉각했을 때 전신 방열량 변화\nJOS-3 17분절 인체 열생리 모델 · 외기 33 ℃ · 보행 20분",
             fontsize=13.5,weight="bold",color="#17150F",pad=16)
ax.text(5.0,4.55,"파란색 = 냉각해도 몸 전체가 열을 덜 내보냄    주황색 = 열을 더 내보냄",
        ha="center",fontsize=10,color="#5A6068")
cb=fig.colorbar(cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax)
cb.set_label("전신 방열량 변화 (W)",fontsize=10); cb.ax.tick_params(labelsize=9)
fig.tight_layout()
fig.savefig("figures/fig_bodymap.png",dpi=190,facecolor="white")
print("saved figures/fig_bodymap.png")
