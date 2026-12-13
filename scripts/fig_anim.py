import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, json, numpy as np
from PIL import Image
import io, sys, os
sys.path.insert(0, os.path.dirname(__file__)); from _fonts import use_korean_font; use_korean_font()
d=json.load(open('results/ladder.json')); IN_PRE,OUT=5,11; T=25; PMAX=5.5
POL=[("수동 정출력","manual","#a8a7a0"),("자동 반응형","reactive","#2a78d6"),("예측형 (제안)","predictive","#eb6834")]
frames=[]
for f in range(T):
    fig,(a1,a2)=plt.subplots(2,1,figsize=(8.6,5.4),sharex=True,facecolor='white',
                             gridspec_kw={'height_ratios':[2.1,1],'hspace':0.14})
    for ax in (a1,a2):
        ax.set_facecolor("white")
        for x in (IN_PRE, IN_PRE+OUT): ax.axvline(x-0.5, color="#c3c2b7", lw=1, zorder=0)
        ax.set_xlim(0,T-1); ax.grid(color="#e1e0d9",lw=.6)
        for sp in ('top','right'): ax.spines[sp].set_visible(False)
    a1.text(IN_PRE+OUT/2,35.02,"실외 보행 33 ℃",ha="center",fontsize=9.5,color="#52514e",weight="bold")
    a1.text(2.5,35.02,"실내 26 ℃",ha="center",fontsize=9.5,color="#898781")
    a1.text(20.5,35.02,"실내 26 ℃",ha="center",fontsize=9.5,color="#898781")
    a1.axhline(34.5,color="#898781",lw=1)
    a1.text(T-1.2,34.56,"불쾌 임계 34.5 ℃",fontsize=8.5,color="#52514e",ha="right")
    for lab,k,c in POL:
        y=d[k]['tsk']; a1.plot(range(T),y,color=c,lw=1.1,alpha=.25)
        a1.plot(range(f+1),y[:f+1],color=c,lw=2.4,label=lab)
        a1.plot([f],[y[f]],'o',color=c,ms=6)
    a1.set_ylim(33.2,35.2); a1.set_ylabel("머리 피부 온도 (℃)",fontsize=10)
    a1.legend(loc="lower right",fontsize=9,framealpha=.95)
    a1.set_title(f"통근 1회 시뮬레이션 — {f} 분 경과   (JOS-3 17분절 인체 열생리 모델)",
                 fontsize=12,weight="bold",pad=10)
    w=0.26
    for i,(lab,k,c) in enumerate(POL):
        u=np.array(d[k]['u'])*PMAX
        a2.bar(np.arange(T)+(i-1)*w,u,width=w,color=c,alpha=.22)
        a2.bar(np.arange(f+1)+(i-1)*w,u[:f+1],width=w,color=c)
    a2.set_ylim(0,6); a2.set_ylabel("냉각 출력 (W)",fontsize=10); a2.set_xlabel("경과 시간 (분)",fontsize=10)
    for i,(lab,k,c) in enumerate(POL):
        e=sum(d[k]['u'][:f+1])*PMAX/60
        a2.text(T-1.2,5.5-i*0.85,f"{lab}  누적 {e*1000:5.0f} mWh",fontsize=9,color=c,weight="bold",ha="right")
    buf=io.BytesIO(); fig.savefig(buf,format="png",dpi=96,facecolor="white",bbox_inches="tight")
    plt.close(fig); buf.seek(0); frames.append(Image.open(buf).convert("P",palette=Image.ADAPTIVE))
frames+= [frames[-1]]*8
frames[0].save("figures/sim_commute.gif",save_all=True,append_images=frames[1:],
               duration=380,loop=0,optimize=True)
frames[T-1].convert("RGB").save("figures/fig_commute.png")
print("saved figures/sim_commute.gif + figures/fig_commute.png")
