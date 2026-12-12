"""사용자별 쾌적 온도대와 냉방 임계 온도 (Dorn CSV, 몸 근처 온도 = 손목 밴드 바깥 공기)

쾌적 온도대 : '그대로(No Change)' 응답 시점의 몸 근처 온도 25 ~ 75 % (중앙값 = 중립 온도)
냉방 임계   : 사용자별 로지스틱 회귀 P(Cooler | 몸 근처 온도) = 50 % 가 되는 온도, 부트스트랩 200회 90 % 구간
관측 범위   : 전체 응답 몸 근처 온도 1 ~ 99 % — 이 밖의 임계는 외삽
"""
import pandas as pd, numpy as np, json
from sklearn.linear_model import LogisticRegression

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False).dropna(subset=['thermal'])
d['u'] = d.userid.astype(str).str.zfill(2); d['t'] = pd.to_numeric(d['t-nb'], errors='coerce'); d['cool'] = (d.thermal == 'Cooler').astype(int)
d = d.dropna(subset=['t'])
obs_lo, obs_hi = d.t.quantile([.01, .99])
rng = np.random.default_rng(0)

def t50(z):
    if z.cool.nunique() < 2: return np.nan
    m = LogisticRegression(C=1e4).fit(z[['t']], z.cool); b0, b1 = m.intercept_[0], m.coef_[0][0]
    return -b0 / b1 if b1 > 0 else np.nan

rows = []
for u, z in d.groupby('u'):
    nc = z[z.thermal == 'No Change'].t
    est = t50(z)
    bs = np.array([t50(z.sample(len(z), replace=True, random_state=int(rng.integers(1e9)))) for _ in range(200)], dtype=float)
    ok = np.isfinite(bs).sum() > 100
    rows.append(dict(user=u, n=len(z), n_nochange=len(nc), cooler_pct=round(z.cool.mean() * 100, 1),
                     comfort_lo=round(nc.quantile(.25), 2), neutral=round(nc.median(), 2), comfort_hi=round(nc.quantile(.75), 2),
                     t50=round(est, 2) if np.isfinite(est) else None,
                     t50_lo=round(np.nanpercentile(bs, 5), 2) if ok else None, t50_hi=round(np.nanpercentile(bs, 95), 2) if ok else None,
                     t50_in_range=bool(np.isfinite(est) and obs_lo <= est <= obs_hi)))
R = pd.DataFrame(rows).sort_values('neutral')
print(f"관측 범위 (1 ~ 99 %): {obs_lo:.1f} ~ {obs_hi:.1f} ℃ · 응답 {len(d):,}건 · {d.u.nunique()}명\n")
print(f"{'사용자':<5}{'응답':>6}{'쾌적대 (25~75 %)':>18}{'중립':>7}{'냉방 임계':>10}{'90 % 구간':>16}{'Cooler %':>10}")
for _, r in R.iterrows():
    th = f"{r.t50:.1f}" if r.t50 is not None else '—'; th += '' if r.t50_in_range else '*'
    ci = f"{r.t50_lo:.1f}~{r.t50_hi:.1f}" if r.t50_lo is not None else '—'
    print(f"{r.user:<5}{r.n:>6}{r.comfort_lo:>10.1f} ~ {r.comfort_hi:<5.1f}{r.neutral:>7.1f}{th:>10}{ci:>16}{r.cooler_pct:>9.1f}")
inr = R[R.t50_in_range]
print(f"\n중립 온도 {R.neutral.min():.1f} ~ {R.neutral.max():.1f} ℃ (폭 {R.neutral.max() - R.neutral.min():.1f} ℃)")
print(f"냉방 임계 (관측 범위 안 {len(inr)}명) {inr.t50.min():.1f} ~ {inr.t50.max():.1f} ℃ · * = 관측 범위 밖 (외삽)")
json.dump(dict(obs_range=[round(obs_lo, 2), round(obs_hi, 2)], users=R.to_dict('records')), open('results/comfort_band.json', 'w'), ensure_ascii=False, indent=1)
print("저장: results/comfort_band.json")
