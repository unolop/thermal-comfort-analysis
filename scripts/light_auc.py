"""조도(Light)를 넣으면 냉방 요구 예측이 좋아지나 — LOSO AUC.

조도는 근무지 Ubibot 고정 설비 값이라 실외 응답에는 거의 없음.
roc2.py 의 '+ 몸 근처 온도' 세트를 기준으로, 조도 추가 전후를 두 가지로 비교:
  A. 전체 응답 — 조도 결측은 그대로 둠 (랜덤 포레스트가 결측을 직접 처리, sklearn ≥ 1.4)
  B. 조도가 있는 응답만 — 같은 행에서 조도 유무만 바꿈
집계는 roc2.py 와 같은 폴드별 평균 (풀링 금지).
"""
import json
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False).dropna(subset=['thermal'])
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d['hour'] = d.time.dt.hour; d['dow'] = d.time.dt.dayofweek
d['out'] = (d.indoorOutdoor == 'Outdoor').astype(int); d['y'] = (d.thermal == 'Cooler').astype(int)
d['loc_n'] = d.location.astype('category').cat.codes
B = ['heartRate', 'restingHR', 'hour', 'dow', 'out', 'loc_n']
BASE = B + ['t-skin', 't-nb', 't-bag']          # roc2.py '+ 몸 근처 온도'

o = d[d.out == 1]
cov = {'전체 응답': len(d), '조도 있음': int(d.Light.notna().sum()),
       '실외 응답': len(o), '실외 중 조도 있음': int(o.Light.notna().sum())}
print("=== 조도 결측 ===")
for k, v in cov.items(): print(f"  {k:<14}{v:>7,}")
print()

def loso(sub, feats):
    aucs = []
    for u in sorted(sub.userid.unique()):
        tr, te = sub[sub.userid != u], sub[sub.userid == u]
        if te.y.nunique() < 2 or len(te) < 20: continue
        m = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, n_jobs=-1, random_state=0)
        m.fit(tr[feats], tr.y); aucs.append(roc_auc_score(te.y, m.predict_proba(te[feats])[:, 1]))
    return float(np.mean(aucs)), float(np.std(aucs)), len(aucs)

out = {'결측': cov}
for label, sub in [('A. 전체 응답 (조도 결측 유지)', d.dropna(subset=BASE + ['y'])),
                   ('B. 조도 있는 응답만', d.dropna(subset=BASE + ['y', 'Light']))]:
    a0, s0, f0 = loso(sub, BASE)
    a1, s1, f1 = loso(sub, BASE + ['Light'])
    print(f"=== {label} · 표본 {len(sub):,} ===")
    print(f"  조도 없음   AUC {a0:.3f} ± {s0:.3f}  ({f0} folds)")
    print(f"  조도 추가   AUC {a1:.3f} ± {s1:.3f}  ({f1} folds)   변화 {a1 - a0:+.3f}")
    print()
    out[label] = {'n': len(sub), '조도 없음': round(a0, 3), '조도 추가': round(a1, 3),
                  '변화': round(a1 - a0, 3), 'folds': [f0, f1]}
json.dump(out, open('results/light_auc.json', 'w'), ensure_ascii=False, indent=1)
