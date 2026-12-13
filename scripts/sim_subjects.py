"""피험체 1명 한계 — 체격을 바꿔 돌리면 결론이 유지되나."""
import numpy as np, jos3
SEG=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
     'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX={s:i for i,s in enumerate(SEG)}
def run(h,w,a,sex,cool=True):
    m=jos3.JOS3(height=h,weight=w,age=a,sex=sex,ex_output='all')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
    m.simulate(15,60,output=False)
    ta=np.full(17,33.0);tr=np.full(17,33.0);va=np.full(17,0.3);clo=np.full(17,0.3)
    if cool:
        for seg in ('Back','Chest'):
            i=IX[seg]; ta[i]-=6.0; va[i]+=1.2
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,60.0,va,clo,2.3
    m.simulate(20,60,output=True); d=m.dict_results()
    return d['TskBack'][-1], sum(d[f'THLsk{s}'][-1] for s in SEG)
SUBJ=[("표준 25세 남 172/68",1.72,68,25,'male'),
      ("여성 중앙 165/54",1.65,54,30,'female'),
      ("남성 중앙 173/73",1.73,73,30,'male'),
      ("소형 151/39",1.51,39,25,'female'),
      ("대형 181/88",1.81,88,44,'male'),
      ("고령 44세 170/70",1.70,70,44,'male')]
print(f"{'피험체':<22}{'등 피부온(냉각X)':>16}{'등 피부온(조끼)':>16}{'하강':>9}{'전신 방열차':>12}")
for lab,h,w,a,sx in SUBJ:
    b0,t0=run(h,w,a,sx,False); b1,t1=run(h,w,a,sx,True)
    print(f"{lab:<22}{b0:>15.2f}℃{b1:>15.2f}℃{b1-b0:>+8.2f}℃{t1-t0:>+11.1f}W")
