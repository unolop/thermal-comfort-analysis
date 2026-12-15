"""절감의 출처 분해: 수동 정출력 → 자동 반응형 → 예측형 (평균 머리 피부온 근사 보정 조건)"""
import numpy as np, json, importlib.util as iu
spec=iu.spec_from_file_location("se","sim_energy_core.py")
import jos3
from _commute import initial_model
IN_PRE,OUT,IN_POST=5,11,9
T_IN,T_OUT,RH_IN,RH_OUT=26.0,33.0,50.0,60.0
TOTAL=IN_PRE+OUT+IN_POST
P_MAX=5.5; BATT_WH=3.7; DISC=34.5
def env(t): return "out" if IN_PRE<=t<IN_PRE+OUT else "in"
def step(m,t,u):
    tb=T_OUT if env(t)=="out" else T_IN; rh=RH_OUT if env(t)=="out" else RH_IN
    par=2.3 if env(t)=="out" else 1.2
    ta=np.full(17,tb); tr=np.full(17,tb); va=np.full(17,0.3 if env(t)=="out" else 0.1)
    icl=np.full(17,0.3); icl[0]=0.0
    ta[0]-=6.0*u; va[0]+=1.2*u   # 냉풍 + 송풍 (복사 냉각 없음)
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,rh,va,icl,par
    m.simulate(1,60,output=True); return m.Tsk[0]
def run(pol):
    m=initial_model()
    initial_tsk=float(m.Tsk[0])
    tsk=[];us=[];st={"on":False};cur=m.Tsk[0]
    for t in range(TOTAL):
        u=pol(t,cur,st); cur=step(m,t,u); tsk.append(cur); us.append(u)
    tsk=np.array(tsk); us=np.array(us)
    return dict(initial_tsk=initial_tsk,tsk=tsk,u=us,energy=float(us.sum()*P_MAX/60),
                peak=float(us.max()*P_MAX),mean_tsk=float(tsk.mean()),
                out_tsk=float(tsk[IN_PRE:IN_PRE+OUT].mean()),
                disc=int((tsk>DISC).sum()),commutes=(BATT_WH/float(us.sum()*P_MAX/60) if us.sum()>0 else None))

# 기준: 예측형
PRE,COAST=3,2
def predictive(t,tsk,s):
    a,b=IN_PRE,IN_PRE+OUT
    if a-PRE<=t<a: return 0.55
    if a<=t<b-COAST: return float(np.clip(0.9*(tsk-33.3),0,1))
    return 0.0
N=run(lambda t,tsk,s: 0.0)
print(f"냉각 없음: 초기 {N['initial_tsk']:.3f} ℃ · 실내 5분 뒤 {N['tsk'][4]:.3f} ℃ · 보행 종료 {N['tsk'][15]:.3f} ℃")
P=run(predictive); target=P['mean_tsk']
print(f"기준(예측형) 평균 머리 피부온 {target:.3f} ℃ — 이 값에 맞춰 나머지 두 정책을 보정\n")

def tune(make,lo,hi,name,up=True):
    # up=True : 파라미터가 클수록 더 시원해짐 (수동 출력)
    # up=False: 파라미터가 클수록 덜 시원해짐 (반응형 임계 중심값)
    for _ in range(14):
        mid=(lo+hi)/2; r=run(make(mid))
        too_warm = r['mean_tsk']>target
        if too_warm == up: lo=mid
        else: hi=mid
    r=run(make((lo+hi)/2)); r['param']=(lo+hi)/2
    print(f"  {name} 보정 완료: param={r['param']:.3f}, 평균 피부온 {r['mean_tsk']:.3f} ℃")
    return r

# ① 수동 정출력: 외출 내내 일정 출력으로 켜 둠 (자동화 없음)
mk_manual=lambda u:(lambda t,tsk,s: u if IN_PRE<=t<IN_PRE+OUT else 0.0)
M=tune(mk_manual,0.0,1.0,"수동 정출력")
# ② 자동 반응형: 히스테리시스 중심값 보정
def mk_react(c):
    def f(t,tsk,s):
        if tsk>c+0.3: s["on"]=True
        elif tsk<c-0.3: s["on"]=False
        return 1.0 if s["on"] else 0.0
    return f
R=tune(mk_react,33.0,35.6,"자동 반응형",up=False)

print("\n=== 평균 머리 피부온 근사 보정 조건에서 통근 1회 ===")
print(f"{'제어 단계':<26}{'에너지':>10}{'피크':>9}{'평균 피부온':>12}{'충전당':>9}")
for lab,r in [("① 수동 정출력 (보행 내내 켬)",M),("② 자동 반응형 (임계값 제어)",R),("③ 예측형 (선행 + 비례 + 조기종료)",P)]:
    print(f"{lab:<26}{r['energy']:>8.3f}Wh{r['peak']:>7.1f}W{r['mean_tsk']:>10.2f}℃{r['commutes']:>7.1f}회")

aut=M['energy']-R['energy']; pred=R['energy']-P['energy']; tot=M['energy']-P['energy']
print(f"\n--- 절감의 출처 (통근 1회 = {TOTAL}분) ---")
print(f"자동화 몫  ① → ②  {aut*1000:6.1f} mWh  ({100*aut/M['energy']:+.1f}%)  평균 {aut*60/TOTAL*1000:5.1f} mW")
print(f"예측 몫    ② → ③  {pred*1000:6.1f} mWh  ({100*pred/M['energy']:+.1f}%)  평균 {pred*60/TOTAL*1000:5.1f} mW")
print(f"합계       ① → ③  {tot*1000:6.1f} mWh  ({100*tot/M['energy']:+.1f}%)  평균 {tot*60/TOTAL*1000:5.1f} mW")
print(f"\n피크 전력  ①{M['peak']:.1f}W → ②{R['peak']:.1f}W → ③{P['peak']:.1f}W")
print(f"예측부 소비 6.2 mW 대비 회수 배수: {tot*60/TOTAL*1000/6.2:.0f}배")
json.dump({k:dict(initial_tsk=v['initial_tsk'],energy=v['energy'],peak=v['peak'],
                  mean_tsk=round(v['mean_tsk'],3),commutes=v['commutes'],
                  u=[float(x) for x in v['u']],
                  tsk=[float(x) for x in v['tsk']])
           for k,v in [("no_cooling",N),("manual",M),("reactive",R),("predictive",P)]},
          open("results/ladder.json","w"),ensure_ascii=False)
