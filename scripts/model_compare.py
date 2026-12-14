"""모델을 바꿔 가며 AUC 와 플래시 용량을 같이 잰다 — nRF52840 은 플래시가 1 MB 뿐이다.

특징은 '제품이 실제로 가질 수 있는 것'만 쓴다. 자가보고(met · clothing · air-vel)는
라벨 thermal 과 같은 설문 제출이라 제외했고, 실내 고정 설비(t-env · rh-env)는
집 · 직장에 설치하는 장비라 제외했다.

용량 산정 — 펌웨어에 상수 배열로 구워 넣는다고 보고
  트리 노드 1개 = 8 B (특징 인덱스 1 B + 임계값 float32 4 B + 자식 오프셋 2 B + 패딩)
  부동소수 가중치 1개 = 4 B (float32)
실제 구현은 양자화로 더 줄일 수 있으니 이 값은 상한에 가깝다.
"""
import json, os, time, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_curve, roc_auc_score
from lightgbm import LGBMClassifier

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d = d.dropna(subset=['thermal'])
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d['hour'] = d.time.dt.hour; d['dow'] = d.time.dt.dayofweek
d['out'] = (d.indoorOutdoor == 'Outdoor').astype(int)
d['loc_n'] = d.location.astype('category').cat.codes
d['y'] = (d.thermal == 'Cooler').astype(int)

F = ['t-skin', 't-nb', 't-bag', 'heartRate', 'restingHR', 'hour', 'dow', 'out', 'loc_n']
sub = d.dropna(subset=F + ['y']).copy()
print(f"행 {len(sub):,} · 사용자 {sub.userid.nunique()}명 · 요구율 {sub.y.mean()*100:.1f} % · 특징 {len(F)}개")
print("자가보고 · 실내 고정 설비 제외 — 제품이 가질 수 있는 신호만\n")

NODE_B, FLOAT_B = 8, 4
def size_kb(m):
    """학습된 모델 하나의 플래시 용량(kB)."""
    if hasattr(m, 'steps'): m = m.steps[-1][1]
    if isinstance(m, RandomForestClassifier):
        return sum(t.tree_.node_count for t in m.estimators_) * NODE_B / 1024
    if isinstance(m, DecisionTreeClassifier):
        return m.tree_.node_count * NODE_B / 1024
    if isinstance(m, LGBMClassifier):
        dump = m.booster_.dump_model()
        n = sum(str(t).count("'split_index'") + str(t).count("'leaf_index'") for t in dump['tree_info'])
        return n * NODE_B / 1024
    if isinstance(m, HistGradientBoostingClassifier):
        return sum(p[0].nodes.shape[0] for p in m._predictors) * NODE_B / 1024
    if isinstance(m, LogisticRegression):
        return (m.coef_.size + m.intercept_.size) * FLOAT_B / 1024
    if isinstance(m, MLPClassifier):
        return (sum(w.size for w in m.coefs_) + sum(b.size for b in m.intercepts_)) * FLOAT_B / 1024
    return float('nan')

MODELS = [
 ("로지스틱 회귀",                 lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
 ("결정 트리 (깊이 6)",            lambda: DecisionTreeClassifier(max_depth=6, min_samples_leaf=20, random_state=0)),
 ("신경망 MLP (16 · 8)",          lambda: make_pipeline(StandardScaler(), MLPClassifier((16, 8), max_iter=600, random_state=0))),
 ("랜덤 포레스트 200 · 잎5 (현행)",  lambda: RandomForestClassifier(200, min_samples_leaf=5, n_jobs=-1, random_state=0)),
 ("랜덤 포레스트 50 · 잎20 · 깊이8", lambda: RandomForestClassifier(50, min_samples_leaf=20, max_depth=8, n_jobs=-1, random_state=0)),
 ("랜덤 포레스트 20 · 잎20 · 깊이6", lambda: RandomForestClassifier(20, min_samples_leaf=20, max_depth=6, n_jobs=-1, random_state=0)),
 ("LightGBM 200 · 잎31",         lambda: LGBMClassifier(n_estimators=200, num_leaves=31, verbose=-1, random_state=0)),
 ("LightGBM 50 · 잎8",           lambda: LGBMClassifier(n_estimators=50, num_leaves=8, verbose=-1, random_state=0)),
 ("LightGBM 20 · 잎4",           lambda: LGBMClassifier(n_estimators=20, num_leaves=4, verbose=-1, random_state=0)),
 ("히스토그램 GBM (기본)",          lambda: HistGradientBoostingClassifier(random_state=0)),
]

grid = np.linspace(0, 1, 101)
users = sorted(sub.userid.unique())
out = {}
print(f"{'모델':<28}{'AUC':>8}{'SD':>7}{'플래시':>11}{'1MB':>6}{'학습s':>7}")
print("-" * 68)
for name, mk in MODELS:
    t0 = time.time(); tprs, aucs, kbs = [], [], []
    for u in users:
        tr = sub[sub.userid != u]; te = sub[sub.userid == u]
        if te.y.nunique() < 2 or len(te) < 20: continue
        m = mk(); m.fit(tr[F], tr.y); p = m.predict_proba(te[F])[:, 1]
        fpr, tpr, _ = roc_curve(te.y, p)
        tprs.append(np.interp(grid, fpr, tpr)); aucs.append(roc_auc_score(te.y, p)); kbs.append(size_kb(m))
    T = np.array(tprs); mt = T.mean(0); mt[0] = 0; mt[-1] = 1
    auc, sd, kb = float(np.mean(aucs)), float(np.std(aucs)), float(np.mean(kbs))
    fits = "O" if kb < 1024 else "X"
    print(f"{name:<28}{auc:>8.3f}{sd:>7.3f}{kb:>9.1f}kB{fits:>6}{time.time()-t0:>7.1f}")
    out[name] = dict(auc=round(auc, 3), sd=round(sd, 3), flash_kb=round(kb, 1),
                     fits_1mb=bool(kb < 1024), folds=len(aucs),
                     tpr=[round(float(x), 3) for x in mt], fpr=[round(float(x), 3) for x in grid])

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(rows=len(sub), users=int(sub.userid.nunique()), features=F,
               cooler_rate=round(float(sub.y.mean()), 3),
               node_bytes=NODE_B, float_bytes=FLOAT_B,
               note="제품 가용 신호만 · LOSO 19폴드 · 플래시는 노드 8B / 가중치 4B 가정",
               models=out),
          open(os.path.join(root, 'results', 'model_compare.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/model_compare.json")
