# -*- coding: utf-8 -*-
"""10분 뒤 피부온을 예측할 수 있나 — 제어기가 쓸 수 있는 형태인지 확인한다.

지금 '예측형 제어'는 예측을 하지 않는다. 통근 일정(실외 3분 전)이 하드코딩돼 있고,
제어식 u = 0.45 + 0.9·(Tsk − 34.4) 는 '현재' 피부온의 비례 제어다. 미래를 안 본다.

여기서는 t 시점의 센서값으로 t+10분 피부온을 맞출 수 있는지 본다.
이길 상대는 지속성 persistence — "10분 뒤에도 지금과 같다"고 찍는 것. MAE 0.605 ℃.
"""
import warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d = d.sort_values(['userid', 'time'])
d['hour'] = d.time.dt.hour
d['out'] = (d.indoorOutdoor == 'Outdoor').astype(int)
d['gap'] = -d.groupby('userid')['time'].diff(-1).dt.total_seconds()
d['y'] = d.groupby('userid')['t-skin'].shift(-1)          # 다음 관측의 피부온
# 직전 관측 대비 변화율 — 제어기가 쓸 수 있는 유일한 추세 정보
d['prev'] = d.groupby('userid')['t-skin'].shift(1)
d['prev_gap'] = d.groupby('userid')['time'].diff().dt.total_seconds()
d['slope'] = (d['t-skin'] - d['prev']) / (d['prev_gap'] / 60)   # ℃/분
d.loc[(d.prev_gap > 1800) | (d.prev_gap.isna()), 'slope'] = 0.0

F = ['t-skin', 't-nb', 't-bag', 'heartRate', 'restingHR', 'slope', 'out', 'hour', 'gap']
sub = d[(d.gap >= 480) & (d.gap <= 900)].dropna(subset=F + ['y']).copy()
print(f"쌍 {len(sub):,} · 사용자 {sub.userid.nunique()}명 · 예측 간격 중앙 {sub.gap.median()/60:.1f}분\n")

def loso(fit_pred):
    e, n = [], []
    for u in sorted(sub.userid.unique()):
        tr = sub[sub.userid != u]; te = sub[sub.userid == u]
        if len(te) < 8: continue
        p = fit_pred(tr, te)
        e.append(mean_absolute_error(te.y, p)); n.append(len(te))
    return float(np.average(e, weights=n)), len(e)

MODELS = [
    ("지속성 — 지금 값 그대로", lambda tr, te: te['t-skin'].values),
    ("선형 외삽 — 추세 연장",   lambda tr, te: te['t-skin'].values + te['slope'].values * te['gap'].values / 60),
    ("릿지 회귀",              lambda tr, te: make_pipeline(StandardScaler(), Ridge(1.0)).fit(tr[F], tr.y).predict(te[F])),
    ("랜덤 포레스트 100",       lambda tr, te: RandomForestRegressor(100, min_samples_leaf=10, n_jobs=-1,
                                                                   random_state=0).fit(tr[F], tr.y).predict(te[F])),
]
print(f"{'방법':<26}{'MAE ℃':>9}{'지속성 대비':>12}{'폴드':>6}")
print("-" * 55)
base = None
for nm, f in MODELS:
    mae, k = loso(f)
    if base is None: base = mae
    print(f"{nm:<26}{mae:>9.3f}{(mae-base)/base*100:>+11.1f}%{k:>6}")

print("\n변화량만 따로 — 방향이라도 맞추나")
tr_all = sub
for nm, f in MODELS[2:]:
    errs, hits, tot = [], 0, 0
    for u in sorted(sub.userid.unique()):
        tr = sub[sub.userid != u]; te = sub[sub.userid == u]
        if len(te) < 8: continue
        p = f(tr, te)
        pd_ = p - te['t-skin'].values; ad = (te.y - te['t-skin']).values
        m = np.abs(ad) > 0.3
        hits += int((np.sign(pd_[m]) == np.sign(ad[m])).sum()); tot += int(m.sum())
    print(f"  {nm:<24}0.3 ℃ 넘게 변한 경우 방향 적중 {100*hits/tot:.1f}%  (무작위 50 %)")
