"""Commute temperature and electrical-power traces on aligned time axes."""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, json, numpy as np
from PIL import Image
import io, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _fonts import use_korean_font, to_gif_frame
use_korean_font()
d=json.load(open('results/ladder.json')); IN_PRE,OUT=5,11; T=25; PMAX=5.5
POL=[('냉각 없음','no_cooling','#52514e'),('수동 (보행 내내 정출력)','manual','#a8a7a0'),
     ('자동 반응형','reactive','#2a78d6'),('예측형','predictive','#eb6834')]
times=np.arange(T+1)
ymin=min(min(v['tsk']) for v in d.values())-0.2
ymax=max(max(v['tsk']) for v in d.values())+0.4
frames=[]
for f in range(T+1):
    fig,(a1,a2)=plt.subplots(2,1,figsize=(10,6.4),sharex=True,facecolor='white',
                             gridspec_kw={'height_ratios':[2.1,1],'hspace':0.12})
    for ax in (a1,a2):
        ax.set_facecolor('white'); ax.axvspan(IN_PRE,IN_PRE+OUT,color='#e1e0d9',alpha=.4)
        ax.set_xlim(0,T); ax.grid(color='#e1e0d9',lw=.6)
        for sp in ('top','right'): ax.spines[sp].set_visible(False)
    for x,label in [(2.5,'실내 26 ℃'),(10.5,'실외 보행 33 ℃'),(20.5,'실내 26 ℃')]:
        a1.text(x,ymax-.15,label,ha='center',fontsize=10,color='#52514e')
    a1.axhline(34.5,color='#898781',lw=1,ls=':')
    for lab,k,c in POL:
        y=[d[k]['initial_tsk']]+d[k]['tsk']; ls='--' if k=='no_cooling' else '-'
        a1.plot(times,y,color=c,lw=1,alpha=.2,ls=ls)
        a1.plot(times[:f+1],y[:f+1],color=c,lw=2.2,label=lab,ls=ls)
        a1.plot([f],[y[f]],'o',color=c,ms=5)
    a1.set_ylim(ymin,ymax); a1.set_ylabel('머리 피부 온도 (℃)',fontsize=11)
    a1.legend(loc='lower right',fontsize=9,framealpha=.95)
    a1.set_title(f'통근 시뮬레이션 — {f}분 경과 | 착의 일치 · 실내 120분 안정화',fontsize=12,weight='bold')
    for i,(lab,k,c) in enumerate(POL[1:]):
        power=np.array(d[k]['u'])*PMAX
        a2.step(times,np.r_[power,0],where='post',color=c,lw=1,alpha=.2)
        if f: a2.stairs(power[:f],times[:f+1],color=c,lw=2,baseline=None)
        e=power[:f].sum()/60
        a2.text(.99,.92-i*.23,f'{lab}: {e*1000:.0f} mWh',transform=a2.transAxes,
                fontsize=9,color=c,weight='bold',ha='right',va='top',bbox=dict(facecolor='white',alpha=.8,edgecolor='none'))
    a2.set_ylim(0,6); a2.set_ylabel('가정한 전기 입력 (W)',fontsize=11); a2.set_xlabel('경과 시간 (분)',fontsize=11)
    buf=io.BytesIO(); fig.savefig(buf,format='png',dpi=110,facecolor='white',bbox_inches='tight')
    plt.close(fig); buf.seek(0); frames.append(to_gif_frame(buf))
frames[-1].convert('RGB').save('figures/fig_commute.png')
frames += [frames[-1]]*8
frames[0].save('figures/sim_commute.gif',save_all=True,append_images=frames[1:],duration=380,loop=0,optimize=True)
print('saved figures/sim_commute.gif + figures/fig_commute.png')
