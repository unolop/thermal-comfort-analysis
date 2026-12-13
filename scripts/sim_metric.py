"""지표를 바꾸면 '어디를 식힐까'의 답이 바뀌는가 — 순환논법 점검 (다시 확인할 것 #2).

지금까지 불쾌 지표를 '머리 피부온 34.5 ℃'로 두고 머리를 골랐다.
그런데 그 지표 자체가 우리가 정한 것이라, 다른 지표로 재면 답이 바뀔 수 있다.
같은 냉각(냉풍 −6 ℃ + 송풍 +1.2 m/s)을 부위별로 걸고 세 지표로 동시에 평가한다.
  ① 그 부위 피부온      — 국소 체감
  ② 전신 평균 피부온     — 표준 쾌적 지표에 가장 가까움
  ③ 전신 방열           — 실제로 몸이 버리는 열
"""
import json, os
import numpy as np, jos3
SEG=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
     'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX={s:i for i,s in enumerate(SEG)}
KO={'Head':'머리','Neck':'목','Chest':'가슴','Back':'등','LShoulder':'어깨','LThigh':'허벅지'}
OUT=dict(ta=33.0,rh=60.0,va=0.3,clo=0.3,par=2.3); MIN=20

def run(parts=()):
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male',ex_output='all')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
    m.simulate(15,60,output=False)
    ta=np.full(17,OUT['ta']);tr=np.full(17,OUT['ta'])
    va=np.full(17,OUT['va']);clo=np.full(17,OUT['clo'])
    for p in parts:
        i=IX[p]; ta[i]-=6.0; va[i]+=1.2
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,OUT['rh'],va,clo,OUT['par']
    m.simulate(MIN,60,output=True); d=m.dict_results()
    return (d['TskMean'][-1], sum(d[f'THLsk{s}'][-1] for s in SEG),
            {s:d[f'Tsk{s}'][-1] for s in SEG})

b_mean,b_thl,b_tsk=run()
print(f"기준선 — 평균 피부온 {b_mean:.2f} ℃ · 전신 방열 {b_thl:.1f} W")
print(f"같은 냉각(공기 −6 ℃ + 풍속 +1.2 m/s)을 부위별로 적용 · 좌우 대칭 부위는 양쪽\n")
print(f"{'부위':<7}{'① 그 부위':>11}{'② 전신 평균':>12}{'③ 전신 방열':>12}")
rows=[]
for s,ko in KO.items():
    ps=(s,) if s in ('Head','Neck','Chest','Back') else (s,'R'+s[1:])
    mn,th,tsk=run(ps)
    rows.append(dict(part=ko,own=round(tsk[s]-b_tsk[s],2),mean=round(mn-b_mean,2),thl=round(th-b_thl,1)))
    print(f"{ko:<7}{tsk[s]-b_tsk[s]:>+10.2f}℃{mn-b_mean:>+11.2f}℃{th-b_thl:>+11.1f}W")
print()
for k,lab,rev in (('own','① 그 부위 피부온',False),('mean','② 전신 평균 피부온',False),('thl','③ 전신 방열',True)):
    o=sorted(rows,key=lambda r:(-r[k] if rev else r[k]))
    print(f"{lab:<18} 1위 {o[0]['part']} ({o[0][k]:+}) → " + " > ".join(r['part'] for r in o[:4]))
print("\n읽는 법 — 지표에 따라 1위가 바뀌면 '머리를 고른 근거'는 지표 선택에 의존한다는 뜻임.")
json.dump(dict(baseline=dict(mean=round(b_mean,2),thl=round(b_thl,1)),rows=rows),
          open(os.path.join(os.path.dirname(__file__),'..','results','metric.json'),'w'),
          ensure_ascii=False,indent=1)
