"""심박으로 온도를 추정할 수 있나 — LOSO 회귀 R².

대상은 손목 피부온(t-skin)과 몸 근처 온도(t-nb). 심부 체온은 데이터에 없음.
비교 기준: 학습 사용자 평균을 그대로 예측 (평균값 예측). 같은 LOSO 폴드, 폴드별 평균.
R² 가 평균값 예측과 같거나 낮으면 심박은 온도 정보를 주지 못한다는 뜻.
"""
import json
import numpy as np, pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False).dropna(subset=['thermal'])

MODELS = {
    '선형 회귀': lambda: LinearRegression(),
    '랜덤 포레스트': lambda: RandomForestRegressor(n_estimators=150, min_samples_leaf=20, n_jobs=-1, random_state=0),
}
FEATS = {'심박': ['heartRate'], '심박 + 안정 심박': ['heartRate', 'restingHR']}
TARGETS = {'t-skin': '손목 피부온', 't-nb': '몸 근처 온도'}

out = {}
for tgt, tname in TARGETS.items():
    print(f"=== 대상: {tname} ({tgt}) ===")
    for fname, feats in FEATS.items():
        s = d.dropna(subset=feats + [tgt])
        users = sorted(s.userid.unique())
        base = []; res = {m: [] for m in MODELS}
        for u in users:
            tr, te = s[s.userid != u], s[s.userid == u]
            if len(te) < 30: continue
            base.append(r2_score(te[tgt], np.full(len(te), tr[tgt].mean())))
            for m, mk in MODELS.items():
                res[m].append(r2_score(te[tgt], mk().fit(tr[feats], tr[tgt]).predict(te[feats])))
        row = {'n': len(s), 'folds': len(base), '평균값 예측': round(float(np.mean(base)), 2)}
        print(f"  입력 {fname:<12} 표본 {len(s):>6} · {len(base)} folds")
        print(f"    평균값 예측 (기준)   R² {np.mean(base):+.2f}")
        for m in MODELS:
            row[m] = round(float(np.mean(res[m])), 2)
            print(f"    {m:<14} R² {np.mean(res[m]):+.2f}  (기준 대비 {np.mean(res[m]) - np.mean(base):+.2f})")
        out[f'{tgt} | {fname}'] = row
    print()
print("→ R² 가 음수인 것은 사용자 간 평균 피부온 차이 때문 (평균값 예측도 음수).")
print("  심박을 넣어도 평균값 예측보다 나아지지 않으면 심박에는 온도 정보가 없음.")
json.dump(out, open('results/r2_hr.json', 'w'), ensure_ascii=False, indent=1)
