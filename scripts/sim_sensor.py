"""손목 센서로 머리 냉각을 제어할 수 있나 (JOS-3)

A. 정상 상태  : 무작위 실외 조건 300개 (기온 · 습도 · 풍속 · 일사 · 활동 · 착의), 실외 20분 뒤
               머리 피부온을 손목 공기온도 / 손목 피부온 / 둘 다 로 선형 회귀 → 5겹 교차검증 R²
B. 시간 흐름  : 무작위 통근 60회 (실내 5분 → 실외 11분 → 실내 9분, 1분 간격)
               손목 신호 변화가 머리 피부온 변화보다 앞서는지 — 지연(분)별 상관
C. 머리 냉각  : 머리에 냉풍+송풍(공기 −6 ℃, +1.2 m/s)을 켰을 때 머리 · 손목 신호 변화

손목 공기온도 = 손목(아래팔) 분절의 주변 공기온도 (JOS-3 은 몸 주변 미기후를 모델링하지 않음 — 실제 센서는 체온 영향을 더 받음)
손목 피부온  = JOS-3 아래팔(LArm) 피부온
"""
import jos3, numpy as np, json
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score

HEAD, ARM = 0, 6          # JOS-3 분절: 0 Head, 6 LArm (아래팔)
rng = np.random.default_rng(0)

def base():
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    return m

def env(m, ta, tr, rh, va, icl, par, head_cool=False):
    a = np.full(17, float(ta)); r = np.full(17, float(tr)); v = np.full(17, float(va)); c = np.full(17, float(icl))
    c[HEAD] = 0.0
    if head_cool: a[HEAD] -= 6.0; v[HEAD] += 1.2
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = a, r, float(rh), v, c, float(par)

def draw():
    ta = rng.uniform(24, 36)
    return dict(ta=ta, tr=ta + rng.uniform(0, 12), rh=rng.uniform(40, 85), va=rng.uniform(0.1, 1.5),
                icl=rng.uniform(0.3, 0.8), par=rng.choice([1.2, 1.6, 2.3]))

# ── A. 정상 상태 ──
X_air, X_skin, Y = [], [], []
for _ in range(300):
    p = draw(); m = base(); env(m, **p); m.simulate(20, 60, output=False)
    X_air.append(p['ta']); X_skin.append(float(m.Tsk[ARM])); Y.append(float(m.Tsk[HEAD]))
X_air, X_skin, Y = map(np.array, (X_air, X_skin, Y))
def r2(X): return float(cross_val_score(LinearRegression(), X, Y, cv=5, scoring='r2').mean())
A = {'손목 공기온도': r2(X_air[:, None]), '손목 피부온': r2(X_skin[:, None]), '둘 다': r2(np.c_[X_air, X_skin])}
print("=== A. 무작위 실외 조건 300개 · 실외 20분 뒤 머리 피부온 예측 (5겹 CV R²) ===")
for k, v in A.items(): print(f"  {k:<10} R² {v:.2f}")
print(f"  머리 피부온 범위 {Y.min():.1f} ~ {Y.max():.1f} ℃")

# ── B. 시간 흐름 (통근) ──
IN_PRE, OUT, IN_POST = 5, 11, 9; LAGS = range(0, 6)
d_air, d_skin, d_head = [], [], []
for _ in range(60):
    p = draw(); m = base(); air, skin, head = [], [], []
    for t in range(IN_PRE + OUT + IN_POST):
        if IN_PRE <= t < IN_PRE + OUT: env(m, **p)
        else: env(m, 26, 26, 50, 0.1, p['icl'], 1.2)
        m.simulate(1, 60, output=False)
        air.append(float(m.Ta[ARM])); skin.append(float(m.Tsk[ARM])); head.append(float(m.Tsk[HEAD]))
    d_air.append(np.diff(air)); d_skin.append(np.diff(skin)); d_head.append(np.diff(head))
d_air, d_skin, d_head = map(np.array, (d_air, d_skin, d_head))
def lagcorr(x, k):   # x(t) 와 머리(t+k) 변화의 상관 — k>0 이면 손목 신호가 k분 먼저
    a = x[:, :x.shape[1] - k].ravel(); b = d_head[:, k:].ravel()
    return float(np.corrcoef(a, b)[0, 1])
B = {'손목 공기온도': [lagcorr(d_air, k) for k in LAGS], '손목 피부온': [lagcorr(d_skin, k) for k in LAGS]}
print("\n=== B. 통근 60회 · 1분 변화의 상관 (손목 신호가 k분 먼저) ===")
print("  k(분)        " + "  ".join(f"{k:>5}" for k in LAGS))
for n, v in B.items(): print(f"  {n:<10} " + "  ".join(f"{x:+.2f}" for x in v))

# ── C. 머리 냉각을 켰을 때 ──
C = []
for _ in range(60):
    p = draw()
    m0 = base(); env(m0, **p); m0.simulate(20, 60, output=False)
    m1 = base(); env(m1, **p, head_cool=True); m1.simulate(20, 60, output=False)
    C.append([float(m1.Tsk[HEAD] - m0.Tsk[HEAD]), float(m1.Ta[ARM] - m0.Ta[ARM]), float(m1.Tsk[ARM] - m0.Tsk[ARM])])
C = np.array(C)
Cm = dict(zip(['머리 피부온', '손목 공기온도', '손목 피부온'], [float(x) for x in C.mean(0)]))
print("\n=== C. 머리 냉풍+송풍 켬 · 무작위 실외 60개 평균 변화 (℃) ===")
for k, v in Cm.items(): print(f"  {k:<10} {v:+.2f}")
print("\n→ 손목 신호는 머리를 식혔는지 알 수 없음 — 냉각 효과 확인(폐루프)은 머리 쪽 신호가 필요")

json.dump(dict(steady_r2=A, head_range=[float(Y.min()), float(Y.max())],
               scatter=dict(air=X_air.round(2).tolist(), skin=X_skin.round(2).tolist(), head=Y.round(2).tolist()),
               lag_corr=dict(lags=list(LAGS), **B), head_cooling_delta=Cm),
          open('results/sensor.json', 'w'), ensure_ascii=False, indent=1)
print("저장: results/sensor.json")
