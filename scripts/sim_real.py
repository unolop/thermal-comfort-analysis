"""실측 예측 정확도(AUC 0.697)를 제어 시뮬레이션에 반영"""
import numpy as np, json, jos3
IN_PRE,OUT,IN_POST=5,11,9; TOTAL=IN_PRE+OUT+IN_POST
T_IN,T_OUT,RH_IN,RH_OUT=26.0,33.0,50.0,60.0
P_MAX=5.5; BATT_WH=3.7; DISC=34.5
def env(t): return "out" if IN_PRE<=t<IN_PRE+OUT else "in"
def step(m,t,u):
    tb=T_OUT if env(t)=="out" else T_IN; rh=RH_OUT if env(t)=="out" else RH_IN
    par=2.3 if env(t)=="out" else 1.2
    ta=np.full(17,tb); tr=np.full(17,tb); va=np.full(17,0.3 if env(t)=="out" else 0.1)
    icl=np.full(17,0.3); icl[0]=0.0
    ta[0]-=6.0*u; tr[0]-=6.0*u; va[0]+=1.2*u
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,rh,va,icl,par
    m.simulate(1,60,output=True); return m.Tsk[0]
def run(pol):
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=T_IN,T_IN,RH_IN,0.1,0.4,1.2
    m.simulate(15,60,output=False)
    tsk=[];us=[];st={"on":False};cur=m.Tsk[0]
    for t in range(TOTAL):
        u=pol(t,cur,st); cur=step(m,t,u); tsk.append(cur); us.append(u)
    tsk=np.array(tsk);us=np.array(us); e=float(us.sum()*P_MAX/60)
    return dict(energy=e,peak=float(us.max()*P_MAX),mean=float(tsk.mean()),
                disc=int((tsk>DISC).sum()),
                out_early=float(tsk[IN_PRE:IN_PRE+4].mean()))
A,B=IN_PRE,IN_PRE+OUT; PRE,COAST=3,2
prop=lambda tsk: float(np.clip(0.9*(tsk-33.3),0,1))
# ① 적중 — 3분 전 예냉
def hit(t,tsk,s):
    if A-PRE<=t<A: return 0.55
    if A<=t<B-COAST: return prop(tsk)
    return 0.0
# ② 미탐 — 예냉 없음, 외출 후에야 비례제어
def miss(t,tsk,s):
    if A<=t<B-COAST: return prop(tsk)
    return 0.0
# ③ 오경보 1회 — 실내에서 3분 헛예냉 후 정상 적중
def fp(t,tsk,s):
    if 0<=t<PRE: return 0.55
    if A-PRE<=t<A: return 0.55
    if A<=t<B-COAST: return prop(tsk)
    return 0.0
H,M,F=run(hit),run(miss),run(fp)
print(f"{'시나리오':<22}{'에너지':>10}{'피크':>8}{'불쾌':>7}{'진입초반':>10}")
for n,r in [("① 적중 (예냉 성공)",H),("② 미탐 (예냉 놓침)",M),("③ 오경보 1회 포함",F)]:
    print(f"{n:<22}{r['energy']:>8.3f}Wh{r['peak']:>6.1f}W{r['disc']:>5}분{r['out_early']:>9.2f}℃")
TPR,FPR=0.669,0.40     # 측정 ROC의 Youden 근방 동작점
FP_PER = 1.0            # 통근 1회당 기대 오경보 횟수 (실내 구간 1회 판단 가정)
extra_fp=(F['energy']-H['energy'])
for tpr,fpr,lab in [(0.669,0.40,"측정 동작점 (TPR .669 / FPR .40)"),
                    (0.567,0.30,"보수 동작점 (TPR .567 / FPR .30)"),
                    (1.0,0.0,"완전 예측 (기존 가정)")]:
    e=tpr*H['energy']+(1-tpr)*M['energy']+fpr*FP_PER*extra_fp
    pk=tpr*H['peak']+(1-tpr)*M['peak']
    dc=tpr*H['disc']+(1-tpr)*M['disc']
    print(f"\n{lab}\n  기대 에너지 {e:.3f} Wh · 기대 피크 {pk:.2f} W · 기대 불쾌 {dc:.1f}분")
json.dump(dict(hit=H,miss=M,fp=F),open("results/real.json","w"),ensure_ascii=False)
