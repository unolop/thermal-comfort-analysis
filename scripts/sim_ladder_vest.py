"""절감의 출처 분해 — 조끼(등·가슴) 버전. sim_ladder.py 의 머리 기준판을 폼팩터 전환에 맞춰 옮긴 것.

sim_ladder.py 와 다른 점은 셋뿐이다.
 ① 냉각 부위  머리 1분절 → 등 + 가슴 2분절 (조끼)
 ② 착의       머리는 맨살(icl 0)이었으나 조끼는 옷 위에 입으므로 전 분절 0.3 clo
 ③ 추적 온도  머리 피부온 → 등 피부온
정책 세 가지(수동 정출력 · 자동 반응형 · 예측형)와 동일 쾌적 보정 방식은 그대로 두어
머리판과 비교가 되게 했다. P_MAX 는 같은 5.5 W 로 고정 — 절대 에너지는 이 값에 비례한다.
"""
import numpy as np, json, os
import jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}
COOLED = [IX['Back'], IX['Chest']]      # 조끼가 덮는 분절
TRACK = IX['Back']                      # 추적 온도 = 등 피부온

IN_PRE, OUT, IN_POST = 5, 11, 9
T_IN, T_OUT, RH_IN, RH_OUT = 26.0, 33.0, 50.0, 60.0
TOTAL = IN_PRE + OUT + IN_POST
P_MAX = 5.5; BATT_WH = 3.7; DISC = 34.5
DT_AIR = 6.0; DVA = 1.2                 # 냉풍 −6 ℃ · 송풍 +1.2 m/s (듀티 u 에 비례)


def env(t):
    return "out" if IN_PRE <= t < IN_PRE + OUT else "in"


def step(m, t, u):
    tb = T_OUT if env(t) == "out" else T_IN
    rh = RH_OUT if env(t) == "out" else RH_IN
    par = 2.3 if env(t) == "out" else 1.2
    ta = np.full(17, tb); tr = np.full(17, tb)
    va = np.full(17, 0.3 if env(t) == "out" else 0.1)
    icl = np.full(17, 0.3)              # 조끼는 옷 위 — 맨살 분절 없음
    for i in COOLED:
        ta[i] -= DT_AIR * u          # 냉풍 = 공기만 (sim_metric.py · sim_vest.py 와 동일 정의)
        va[i] += DVA * u
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, rh, va, icl, par
    m.simulate(1, 60, output=True)
    return m.Tsk[TRACK]


def run(pol):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = T_IN, T_IN, RH_IN, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    tsk = []; us = []; st = {"on": False}; cur = m.Tsk[TRACK]
    for t in range(TOTAL):
        u = pol(t, cur, st); cur = step(m, t, u); tsk.append(cur); us.append(u)
    tsk = np.array(tsk); us = np.array(us)
    return dict(tsk=tsk, u=us, energy=float(us.sum() * P_MAX / 60),
                peak=float(us.max() * P_MAX), mean_tsk=float(tsk.mean()),
                out_tsk=float(tsk[IN_PRE:IN_PRE + OUT].mean()),
                disc=int((tsk > DISC).sum()),
                commutes=(BATT_WH / float(us.sum() * P_MAX / 60) if us.sum() > 0 else float('inf')))


# 기준: 예측형 (선행 가동 3분 · 비례 제어 · 복귀 2분 전 종료)
PRE, COAST = 3, 2


def predictive(t, tsk, s):
    a, b = IN_PRE, IN_PRE + OUT
    if a - PRE <= t < a: return 0.55
    if a <= t < b - COAST: return float(np.clip(0.9 * (tsk - 33.5), 0, 1))
    return 0.0


P = run(predictive); target = P['mean_tsk']
print(f"기준(예측형) 평균 등 피부온 {target:.3f} ℃ — 이 값에 맞춰 나머지 두 정책을 보정\n")


def tune(make, lo, hi, name, up=True):
    for _ in range(14):
        mid = (lo + hi) / 2; r = run(make(mid))
        too_warm = r['mean_tsk'] > target
        if too_warm == up: lo = mid
        else: hi = mid
    r = run(make((lo + hi) / 2)); r['param'] = (lo + hi) / 2
    print(f"  {name} 보정 완료: param={r['param']:.3f}, 평균 피부온 {r['mean_tsk']:.3f} ℃")
    return r


mk_manual = lambda u: (lambda t, tsk, s: u if IN_PRE <= t < IN_PRE + OUT else 0.0)
M = tune(mk_manual, 0.0, 1.0, "수동 정출력")


def mk_react(c):
    def f(t, tsk, s):
        if tsk > c + 0.3: s["on"] = True
        elif tsk < c - 0.3: s["on"] = False
        return 1.0 if s["on"] else 0.0
    return f


R = tune(mk_react, 33.0, 35.6, "자동 반응형", up=False)

print("\n=== 동일 쾌적(평균 등 피부온) 조건에서 통근 1회 ===")
print(f"{'제어 단계':<26}{'에너지':>10}{'피크':>9}{'평균 피부온':>12}{'충전당':>9}{'불쾌분':>8}")
for lab, r in [("① 수동 정출력 (사람이 켬)", M), ("② 자동 반응형 (임계값 제어)", R),
               ("③ 예측형 (선행 + 비례 + 조기종료)", P)]:
    print(f"{lab:<26}{r['energy']:>8.3f}Wh{r['peak']:>7.1f}W{r['mean_tsk']:>10.2f}℃"
          f"{r['commutes']:>7.1f}회{r['disc']:>6}분")

aut = M['energy'] - R['energy']; pred = R['energy'] - P['energy']; tot = M['energy'] - P['energy']
print(f"\n--- 절감의 출처 (통근 1회 = {TOTAL}분) ---")
print(f"자동화 몫  ① → ②  {aut*1000:6.1f} mWh  ({100*aut/M['energy']:+.1f}%)")
print(f"예측 몫    ② → ③  {pred*1000:6.1f} mWh  ({100*pred/M['energy']:+.1f}%)")
print(f"합계       ① → ③  {tot*1000:6.1f} mWh  ({100*tot/M['energy']:+.1f}%)")
print(f"\n피크 전력  ①{M['peak']:.1f}W → ②{R['peak']:.1f}W → ③{P['peak']:.1f}W "
      f"({100*(P['peak']-M['peak'])/M['peak']:+.1f}%)")
print("주: 에너지 절감은 자동화(①→②) 몫이고 예측(②→③)은 에너지를 더 쓸 수 있다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump({"setup": dict(cooled=['Back', 'Chest'], track='Back', p_max_w=P_MAX,
                         dt_air_c=-DT_AIR, dva_ms=DVA, clo=0.3, disc_c=DISC,
                         minutes=TOTAL, phases=[IN_PRE, OUT, IN_POST]),
           **{k: dict(energy=round(v['energy'], 4), peak=round(v['peak'], 2),
                      mean_tsk=round(v['mean_tsk'], 3), commutes=round(v['commutes'], 1),
                      disc=v['disc'],
                      u=[round(float(x), 3) for x in v['u']],
                      tsk=[round(float(x), 2) for x in v['tsk']])
              for k, v in [("manual", M), ("reactive", R), ("predictive", P)]}},
          open(os.path.join(root, 'results', 'ladder_vest.json'), 'w'),
          ensure_ascii=False, indent=1)
print("\n저장: results/ladder_vest.json")
