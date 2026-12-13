"""어느 부위가 먼저 더워지는가 — 실내에서 실외로 나갈 때 부위별 피부온 상승 시간 경과.

냉각 부위와 센싱 부위를 함께 정당화하려면 '먼저 반응하는 부위'를 알아야 함.
실내 26 ℃ 안정 → 실외 33 ℃ 보행으로 전환한 뒤 30분간 17분절 피부온을 추적한다.
"""
import json, os
import numpy as np, jos3

SEG=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
     'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
KO={'Head':'머리','Neck':'목','Chest':'가슴','Back':'등','Pelvis':'골반',
    'LShoulder':'어깨','LArm':'팔','LHand':'손','LThigh':'허벅지','LLeg':'종아리','LFoot':'발'}
SHOW=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LThigh']
MIN=30

m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male')
m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
m.simulate(20,60,output=True)
d0=m.dict_results(); start={s:d0[f'Tsk{s}'][-1] for s in SEG}

m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=33.0,33.0,60.0,0.3,0.3,2.3
m.simulate(MIN,60,output=True)
d=m.dict_results()
tr={s:np.array(d[f'Tsk{s}'][-MIN:]) for s in SEG}

print(f"실내 26 ℃ 안정 20분 → 실외 33 ℃ · RH 60 % · 보행(PAR 2.3) {MIN}분\n")
print(f"{'부위':<7}{'실내':>8}{'1분':>8}{'3분':>8}{'5분':>8}{'10분':>8}{'30분':>8}   "
      f"{'5분 상승':>9}{'+1.0℃ 도달':>11}{'최대 기울기':>11}")
rows=[]
for s in SHOW:
    y=tr[s]; s0=start[s]
    rise=y-s0
    t1=next((i+1 for i,v in enumerate(rise) if v>=1.0), None)
    slope=float(np.max(np.diff(np.concatenate([[s0],y]))))
    print(f"{KO[s]:<7}{s0:>7.2f}℃{y[0]:>7.2f}℃{y[2]:>7.2f}℃{y[4]:>7.2f}℃{y[9]:>7.2f}℃{y[-1]:>7.2f}℃   "
          f"{rise[4]:>+8.2f}℃{(str(t1)+'분' if t1 else '미도달'):>11}{slope:>10.2f}℃/분")
    rows.append(dict(part=KO[s], seg=s, indoor=round(s0,2),
                     t1=round(float(y[0]),2), t3=round(float(y[2]),2), t5=round(float(y[4]),2),
                     t10=round(float(y[9]),2), t30=round(float(y[-1]),2),
                     rise5=round(float(rise[4]),2), min_to_plus1=t1,
                     max_slope=round(slope,2)))

order5=sorted(rows,key=lambda r:-r['rise5'])
print("\n5분 시점 상승폭 순위 — " + " > ".join(f"{r['part']} {r['rise5']:+.2f}" for r in order5))
order1=sorted([r for r in rows if r['min_to_plus1']],key=lambda r:r['min_to_plus1'])
print("+1.0 ℃ 도달 순서   — " + " > ".join(f"{r['part']} {r['min_to_plus1']}분" for r in order1))
print("\n주의 — 착의 0.3 clo 를 전 분절에 동일 적용함. 실제로는 등 · 가슴이 옷에 덮이고 머리 · 손은 맨살이라")
print("       실제 상승 순서는 이것과 다를 수 있음. 이 결과는 '같은 옷을 입었다면' 의 비교임.")

out=os.path.join(os.path.dirname(__file__),'..','results','onset.json')
json.dump(dict(setup=dict(indoor_c=26,outdoor_c=33,rh=60,va=0.3,clo=0.3,par=2.3,minutes=MIN),
               rows=rows),open(out,'w'),ensure_ascii=False,indent=1)
print("저장:",out)
