# -*- coding: utf-8 -*-
"""선행 가동이 미래를 안다는 가정 — 그 정보가 틀리면 얼마나 손해인가.

sim_ladder_neck.py 의 '예측형'은 실외 진입 시각을 정확히 안다고 보고 3분 전에 켠다.
시뮬레이션이 일정을 공짜로 알려주기 때문이다. 제품에서는 캘린더·위치·ThinQ 에서
와야 하고 틀릴 수 있다. 예측 시각을 ±N분 흔들어 결과가 얼마나 무너지는지 본다.
"""
import numpy as np, json, os, importlib.util
spec = importlib.util.spec_from_file_location("L", "scripts/sim_ladder_neck.py")
# 모듈을 그대로 불러오면 전체가 재실행되므로 핵심 상수·함수만 복제한다
import jos3
SEG=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand','RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX={s:i for i,s in enumerate(SEG)}; COOLED=IX['Neck']
CLO=[0,0,.45,.45,.45,.35,0,0,.35,0,0,.35,0,.2,.35,0,.2]
IN_PRE,OUT_MIN,IN_POST=5,11,9; TOTAL=IN_PRE+OUT_MIN+IN_POST
T_IN,T_OUT,RH_IN,RH_OUT=26.0,33.0,50.0,60.0
A_C=24.75e-4; H_C=100.0; T_PLATE=28.0; COP=3.07; FAN_W=0.35; VA_MAX=1.5; BATT_WH=3.7
_m0=jos3.JOS3(height=1.72,weight=68,age=25,sex='male'); A_SEG=_m0.BSA[COOLED]; F=min(A_C/A_SEG,1.0)
R_TH={'in':0.0,'out':0.0}
def env(t): return "out" if IN_PRE<=t<IN_PRE+OUT_MIN else "in"
def step(m,t,u):
    e=env(t); tb=T_OUT if e=="out" else T_IN; rh=RH_OUT if e=="out" else RH_IN
    par=2.3 if e=="out" else 1.2; vb=0.3 if e=="out" else 0.1
    ta=np.full(17,tb); tr=np.full(17,tb); va=np.full(17,vb)
    if u>0:
        tsk=m.Tsk[COOLED]; r=R_TH[e]
        q=u*H_C*A_C*max(tsk-T_PLATE,0.0)+(1-F)*(tsk-tb)/r*A_SEG
        ta[COOLED]=tsk-q*r/A_SEG; tr[COOLED]=ta[COOLED]; va[COOLED]=vb+u*(VA_MAX-vb)
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,rh,va,np.array(CLO,float),par
    m.simulate(1,60,output=True)
    q=u*H_C*A_C*max(m.Tsk[COOLED]-T_PLATE,0.0)
    return m.Tsk[COOLED], q/COP+u*FAN_W
def cal():
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male',ex_output='all')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=T_IN,T_IN,RH_IN,0.1,np.array(CLO,float),1.2
    m.simulate(15,60,output=True); d=m.dict_results()
    R_TH['in']=(d['TskNeck'][-1]-T_IN)*A_SEG/d['SHLskNeck'][-1]
    m.Ta,m.Tr,m.RH,m.Va,m.PAR=T_OUT,T_OUT,RH_OUT,0.3,2.3
    m.simulate(11,60,output=True); d=m.dict_results()
    R_TH['out']=(d['TskNeck'][-1]-T_OUT)*A_SEG/d['SHLskNeck'][-1]
    return d['TskNeck'][-1]
base_out=cal(); DISC=base_out-0.15; T_FLOOR=base_out-2.2; T_SET=base_out-1.4
PRE,COAST=3,2; FF,KP=0.45,0.9; KP_PRE,U_PRE_MAX=0.5,0.5
def run(pol):
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=T_IN,T_IN,RH_IN,0.1,np.array(CLO,float),1.2
    m.simulate(15,60,output=False)
    tsk,ws=[],[]; cur=m.Tsk[COOLED]
    for t in range(TOTAL):
        u=pol(t,cur); cur,w=step(m,t,u); tsk.append(cur); ws.append(w)
    tsk=np.array(tsk); ws=np.array(ws); e=float(ws.sum()/60)
    return dict(energy=e,peak=float(ws.max()),mean=float(tsk.mean()),mx=float(tsk.max()),
                disc=int((tsk>DISC).sum()),cold=int((tsk<T_FLOOR).sum()),commutes=BATT_WH/e)
def make(err):
    """err 분만큼 실외 진입 시각을 잘못 안다. 양수 = 늦게 안다(지각)."""
    a_hat=IN_PRE+err                       # 제어기가 믿는 실외 진입 시각
    def f(t,tsk):
        b=IN_PRE+OUT_MIN
        if not (a_hat-PRE<=t<b-COAST): return 0.0
        if tsk<T_FLOOR: return 0.0
        if t<a_hat: return float(np.clip(KP_PRE*(tsk-T_FLOOR),0,U_PRE_MAX))
        return float(np.clip(FF+KP*(tsk-T_SET),0,1))
    return f
print(f"실외 진입 시각 예측 오차에 대한 민감도 — 기준 {IN_PRE}분\n")
print(f"{'오차':<16}{'에너지':>10}{'피크':>9}{'최고 피부온':>12}{'더움':>7}{'과냉':>7}{'충전당':>9}")
print("-"*72)
rows=[]
for err in (-5,-3,-2,0,2,3,5):
    r=run(make(err))
    lab = "정확" if err==0 else (f"{abs(err)}분 일찍 앎" if err<0 else f"{abs(err)}분 늦게 앎")
    print(f"{lab:<16}{r['energy']*1000:>8.0f}mWh{r['peak']:>7.2f}W{r['mx']:>10.2f}℃{r['disc']:>5}분{r['cold']:>6}분{r['commutes']:>7.1f}회")
    rows.append(dict(err_min=err,**{k:round(v,4) for k,v in r.items()}))
# 선행 자체를 끈 경우
def no_pre(t,tsk):
    a,b=IN_PRE,IN_PRE+OUT_MIN
    if not (a<=t<b-COAST): return 0.0
    if tsk<T_FLOOR: return 0.0
    return float(np.clip(FF+KP*(tsk-T_SET),0,1))
r=run(no_pre)
print(f"{'선행 없음':<16}{r['energy']*1000:>8.0f}mWh{r['peak']:>7.2f}W{r['mx']:>10.2f}℃{r['disc']:>5}분{r['cold']:>6}분{r['commutes']:>7.1f}회")
rows.append(dict(err_min=None,label="선행 없음",**{k:round(v,4) for k,v in r.items()}))
json.dump(dict(baseline_out_tsk=round(float(base_out),2),disc=round(DISC,2),t_floor=round(T_FLOOR,2),
               note="실외 진입 시각 예측 오차 민감도 — 음수는 일찍 앎, 양수는 늦게 앎",rows=rows),
          open('results/timing_error.json','w'),ensure_ascii=False,indent=1)
print("\n저장: results/timing_error.json")
