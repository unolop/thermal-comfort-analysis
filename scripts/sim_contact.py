"""접촉 전도를 제대로 모델링 — 피복률 근사가 전도를 과소평가했는지 확인.

기존 sim_vest.py / sim_baseline_lg.py 는 '면적 비율만큼 국소 공기온도를 낮추는' 근사를 썼다.
실제 전도는 Q = h_c · A · (T_sk − T_plate) 이고, 접촉열전달계수 h_c 가 크면
좁은 면적으로도 큰 열이 빠진다. 근사가 이걸 놓쳤는지 여기서 확인한다.

방법 — JOS-3 에 전도 입력이 없으므로, 분절이 '같은 양의 열을 잃는' 등가 작용온도를 역산해 넣는다.
  1) 기준선 실행 → 분절의 T_sk 와 건열손실에서 유효 열저항 R 을 역산
  2) 목표 열손실 q = (1−f)·주변손실 + h_c·A_c·(T_sk − T_plate)
  3) 등가 작용온도 T_eq = T_sk − q·R/BSA 를 그 분절에 넣고 재실행
  4) T_sk 가 바뀌므로 3회 반복 수렴
h_c 는 문헌값 범위를 스윕한다 (옷 너머 접촉 ~20, 맨살 느슨 ~50, 맨살 밀착 ~150 W/㎡K).
"""
import json, os
import numpy as np, jos3

SEG=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
     'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX={s:i for i,s in enumerate(SEG)}
OUT=dict(ta=33.0,rh=60.0,va=0.3,clo=0.3,par=2.3); MIN=20
T_PLATE=28.0          # 냉각판 표면 (Sony REON POCKET 5 공개 스펙 26.9~29.9 ℃)
_m0=jos3.JOS3(height=1.72,weight=68,age=25,sex='male')
BSA={s:_m0.BSA[IX[s]] for s in SEG}

def run(dTa=None):
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male',ex_output='all')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
    m.simulate(15,60,output=False)
    ta=np.full(17,OUT['ta']); tr=np.full(17,OUT['ta'])
    va=np.full(17,OUT['va']); clo=np.full(17,OUT['clo'])
    if dTa:
        for seg,d in dTa.items():
            i=IX[seg]; ta[i]+=d; tr[i]+=d
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,OUT['rh'],va,clo,OUT['par']
    m.simulate(MIN,60,output=True); d=m.dict_results()
    return d

def seg_state(d,seg):
    return d[f'Tsk{seg}'][-1], d[f'SHLsk{seg}'][-1]

def solve(seg, area_cm2, h_c, iters=3):
    """접촉 전도를 등가 작용온도로 변환해 수렴시킨다."""
    A_c=area_cm2*1e-4; A=BSA[seg]; f=min(A_c/A,1.0)
    d=run(); tsk,shl=seg_state(d,seg)
    R=(tsk-OUT['ta'])*A/shl if shl>0 else 0.2      # 유효 열저항 ㎡K/W
    dT=0.0
    for _ in range(iters):
        q_amb=(1-f)*(tsk-OUT['ta'])/R*A
        q_cond=h_c*A_c*(tsk-T_PLATE)
        q=q_amb+q_cond
        T_eq=tsk-q*R/A
        dT=T_eq-OUT['ta']
        d=run({seg:dT}); tsk,_=seg_state(d,seg)
    thl=sum(d[f'THLsk{s}'][-1] for s in SEG)
    return tsk, thl, dT, f

base=run(); thl0=sum(base[f'THLsk{s}'][-1] for s in SEG)
print(f"기준선 — 등 {base['TskBack'][-1]:.2f} ℃ · 목 {base['TskNeck'][-1]:.2f} ℃ · 전신 방열 {thl0:.1f} W")
print(f"냉각판 {T_PLATE} ℃ · 실외 {OUT['ta']} ℃ · 착의 {OUT['clo']} clo · {MIN}분\n")
rows=[]
for seg,ko,areas in [('Neck','목 (LG Plate)',[24.75]),('Back','등 (조끼)',[200,400])]:
    for a in areas:
        print(f"--- {ko} · 접촉 {a} cm² ---")
        print(f"{'h_c':>8}{'등가 ΔT':>10}{'해당 부위':>11}{'전신 방열':>11}{'기준 대비':>11}")
        for h in (20,50,100,150):
            tsk,thl,dT,f=solve(seg,a,h)
            print(f"{h:>5} W/㎡K{dT:>+9.1f}℃{tsk:>10.2f}℃{thl:>9.1f}W{thl-thl0:>+10.1f}W")
            rows.append(dict(part=ko,area_cm2=a,h_c=h,dT_equiv=round(dT,1),
                             tsk=round(tsk,2),thl=round(thl,1),d_thl=round(thl-thl0,1),
                             coverage=round(f,3)))
        print()
json.dump(dict(plate_c=T_PLATE,outdoor=OUT,minutes=MIN,baseline_thl=round(thl0,1),rows=rows),
          open(os.path.join(os.path.dirname(__file__),'..','results','contact.json'),'w'),
          ensure_ascii=False,indent=1)
print("저장: results/contact.json")
