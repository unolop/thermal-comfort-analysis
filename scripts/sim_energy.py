"""예측형 제어 vs 반응형 제어 — 에너지·쾌적 시뮬레이션 (JOS-3, 머리 피부온 34.5 ℃ 불쾌 임계)"""
import jos3, numpy as np, json

# ── 통근 프로파일 (자체 수집 데이터 기준: 보행 중앙값 11분) ──
IN_PRE, OUT, IN_POST = 5, 11, 9        # 실내 → 실외 보행 → 실내
T_IN, T_OUT, RH_IN, RH_OUT = 26.0, 33.0, 50.0, 60.0
TOTAL = IN_PRE + OUT + IN_POST

# ── 냉각 전력 모델 ──
# u ∈ [0,1] : 머리 등가 외기 −6℃ · 풍속 +1.2 m/s 까지 선형
P_MAX = 5.5        # W (TEC 4.0 + 블로워 1.0 + 제어 0.5)
BATT_WH = 3.7      # 헤드셋 배터리 1000 mAh @ 3.7 V
DISCOMFORT_TSK = 34.5   # 머리 피부온 불쾌 임계 (냉각 없음 정상상태 35.7℃)

def env(minute):
    """해당 분의 실내/실외 여부"""
    return "out" if IN_PRE <= minute < IN_PRE + OUT else "in"

def step_model(m, minute, u):
    ta_base = T_OUT if env(minute) == "out" else T_IN
    rh      = RH_OUT if env(minute) == "out" else RH_IN
    par     = 2.3 if env(minute) == "out" else 1.2
    ta = np.full(17, ta_base); tr = np.full(17, ta_base)
    va = np.full(17, 0.3 if env(minute) == "out" else 0.1)
    icl = np.full(17, 0.3); icl[0] = 0.0
    ta[0] -= 6.0 * u                      # 국소 냉각
    tr[0] -= 6.0 * u
    va[0] += 1.2 * u
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, rh, va, icl, par
    m.simulate(1, 60, output=True)
    return m.Tsk[0]

def run(policy, label):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = T_IN, T_IN, RH_IN, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)      # 실내 적응
    tsk, us, state = [], [], {"on": False}
    cur = m.Tsk[0]
    for t in range(TOTAL):
        u = policy(t, cur, state)
        cur = step_model(m, t, u)
        tsk.append(cur); us.append(u)
    tsk, us = np.array(tsk), np.array(us)
    energy_wh = float(us.sum() * P_MAX / 60)          # W·min → Wh
    disc = int((tsk > DISCOMFORT_TSK).sum())
    return dict(label=label, tsk=tsk, u=us, energy=energy_wh,
                disc=disc, peak=float(us.max() * P_MAX),
                commutes=BATT_WH / energy_wh if energy_wh > 0 else float('inf'))

# ── 정책 1: 상시 ON (제어 없음) ──
def p_always(t, tsk, s):
    return 1.0

# ── 정책 2: 반응형 (현행 시판 제품) — 더워진 뒤 감지해 최대 출력 ──
def p_reactive(t, tsk, s):
    if tsk > 34.8: s["on"] = True
    elif tsk < 34.2: s["on"] = False
    return 1.0 if s["on"] else 0.0

# ── 정책 3: 예측형 (제안) — 3분 선행 예냉 + 비례 제어 + 2분 조기 종료 ──
PRECOOL_LEAD, COAST = 3, 2
def p_predictive(t, tsk, s):
    out_start, out_end = IN_PRE, IN_PRE + OUT
    if out_start - PRECOOL_LEAD <= t < out_start:
        return 0.55                                   # 선행 예냉 (중출력)
    if out_start <= t < out_end - COAST:
        return float(np.clip(0.9 * (tsk - 33.3), 0, 1))  # 목표 유지 비례 제어
    return 0.0                                        # 조기 종료 · 실내 OFF

res = [run(p_always, "상시 ON (제어 없음)"),
       run(p_reactive, "반응형 (현행 시판)"),
       run(p_predictive, "예측형 (제안)")]

print("=== 통근 1회 (실내 5분 → 실외 보행 11분 → 실내 9분) ===\n")
print(f"{'제어 방식':<22}{'에너지':>10}{'피크':>9}{'불쾌 시간':>11}{'1회 충전당':>12}")
for r in res:
    print(f"{r['label']:<22}{r['energy']:>8.3f}Wh{r['peak']:>7.1f}W{r['disc']:>9}분{r['commutes']:>10.1f}회")

a, rx, p = res
print(f"\n예측형 vs 반응형 : 에너지 {100*(rx['energy']-p['energy'])/rx['energy']:+.1f}% · 불쾌 {p['disc']-rx['disc']:+d}분 · 충전당 {p['commutes']-rx['commutes']:+.1f}회")
print(f"예측형 vs 상시ON : 에너지 {100*(a['energy']-p['energy'])/a['energy']:+.1f}% · 불쾌 {p['disc']-a['disc']:+d}분")

print("\n=== 실외 구간 머리 피부온 (℃) ===")
print("분      ", " ".join(f"{IN_PRE+i:>5}" for i in range(OUT)))
for r in res:
    print(f"{r['label'][:10]:<10}", " ".join(f"{r['tsk'][IN_PRE+i]:5.2f}" for i in range(OUT)))

json.dump({r['label']: dict(tsk=[round(float(x),2) for x in r['tsk']],
                            u=[round(float(x),2) for x in r['u']],
                            energy=round(r['energy'],3), disc=r['disc'],
                            commutes=round(r['commutes'],1)) for r in res},
          open("results/energydata.json","w"), ensure_ascii=False)
