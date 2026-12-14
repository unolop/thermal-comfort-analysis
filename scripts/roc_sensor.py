"""iButton 3개를 하나씩 떼어 비교한다 — 센서를 어디에 둘 것인가에 대한 우리 자신의 근거.

Dorn 데이터셋은 iButton 을 세 곳에 동시에 달았다.
  t-skin  손목 피부 (Fitbit 밴드 안쪽, 피부에 닿음)
  t-nb    몸 근처 공기 (Fitbit 화면 위쪽, 착용부 바깥 공기)
  t-bag   가방 속 (몸에서 떨어진 곳)
roc2.py 는 이 셋을 '+ 몸 근처 온도' 한 곡선에 묶어 버려서, 어느 센서가 신호를 끌고 가는지
우리 LOSO AUC 로는 알 수 없었다. 지금까지 '착용부 바깥 공기가 최강'이라고 말한 근거는
Tartarini 저자들이 공개한 SHAP 이었지 우리 측정이 아니다.

여기서는 기준선에 센서를 하나씩만 더해 각각의 몫을 따로 잰다. 비교가 성립하도록
모든 세트가 같은 행(세 센서가 모두 있는 행)을 쓴다.
"""
import json, os
import pandas as pd, numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_curve, roc_auc_score

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d = d.dropna(subset=['thermal'])
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d['hour'] = d.time.dt.hour; d['dow'] = d.time.dt.dayofweek
d['out'] = (d.indoorOutdoor == 'Outdoor').astype(int)
d['y'] = (d.thermal == 'Cooler').astype(int)
d['loc_n'] = d.location.astype('category').cat.codes
# roc2.py 의 '환경 · 활동 (전체)' 를 풀어 쓴다 — 아래 셋은 설문 응답을 숫자로 바꾼 것이고
# 그 매핑 자체가 우리 가정이다. t-env · rh-env 는 집·직장에 설치한 고정 설비 값이라
# 착용 기기로는 얻을 수 없다.
d['met_n'] = d.met.map({'resting':0.8,'sitting':1.0,'standing':1.4,'exercising':3.0})
d['clo_n'] = d.clothing.map({'Very light':0.3,'Light':0.5,'Medium':0.7,'Heavy':1.0})
d['airvel'] = (d['air-vel'] == 'Yes').astype(int)

B = ['hour', 'dow', 'out', 'loc_n']          # 심박은 뺀다 (기여 없음이 이미 확인됨)
SENSORS = [('t-skin', '손목 피부온 (iButton · 밴드 안쪽)'),
           ('t-nb', '몸 근처 공기 (iButton · 화면 위쪽)'),
           ('t-bag', '가방 속 (iButton · 가방 부착)')]
# 심박은 광학 PPG — 온도 센서가 아니다. 데이터셋에 HRV(변이도)는 없고 heartRate·restingHR 뿐.
HRCOLS = ['heartRate', 'restingHR']

# 세 센서가 모두 있는 행만 — 세트끼리 같은 표본이라야 AUC 차이가 센서 차이가 된다
sub = d.dropna(subset=B + [s for s, _ in SENSORS] + HRCOLS + ['met_n','clo_n','airvel','t-env','rh-env'] + ['y']).copy()
print(f"사용 행 {len(sub):,} / 전체 투표 {len(d):,}  (세 센서가 모두 있는 행만)")
print(f"사용자 {sub.userid.nunique()}명 · 요구율 {sub.y.mean()*100:.1f} %\n")

SETS = [("기준선 (시각 · 요일 · 실내외 · 장소)", B)]
SETS.append(("+ 심박 (Fitbit · 광학 PPG)", B + HRCOLS))
for s, lab in SENSORS:
    SETS.append((f"+ {lab}", B + [s]))
SETS.append(("+ 세 iButton 모두", B + ['t-skin', 't-nb', 't-bag']))
SETS.append(("+ 세 iButton + 심박", B + ['t-skin', 't-nb', 't-bag'] + HRCOLS))
IB = B + ['t-skin', 't-nb', 't-bag']
SETS.append(("+ iButton + 자가보고 (활동 · 착의 · 기류)", IB + ['met_n', 'clo_n', 'airvel']))
SETS.append(("+ iButton + 실내 고정 설비 (온 · 습도)", IB + ['t-env', 'rh-env']))
SETS.append(("+ 전체 (roc2.py 의 '환경 · 활동')", IB + ['t-env', 'rh-env', 'met_n', 'clo_n', 'airvel'] + HRCOLS))

grid = np.linspace(0, 1, 101)
out = {}
print(f"{'특징 세트':<34}{'AUC':>8}{'SD':>7}{'폴드':>6}{'기준선 대비':>12}")
print("-" * 70)
base_auc = None
for name, feats in SETS:
    tprs, aucs = [], []
    for u in sorted(sub.userid.unique()):
        tr = sub[sub.userid != u]; te = sub[sub.userid == u]
        if te.y.nunique() < 2 or len(te) < 20: continue
        m = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, n_jobs=-1, random_state=0)
        m.fit(tr[feats], tr.y); p = m.predict_proba(te[feats])[:, 1]
        fpr, tpr, _ = roc_curve(te.y, p)
        tprs.append(np.interp(grid, fpr, tpr)); aucs.append(roc_auc_score(te.y, p))
    T = np.array(tprs); mt = T.mean(0); mt[0] = 0; mt[-1] = 1
    auc = float(np.mean(aucs)); sd = float(np.std(aucs))
    if base_auc is None: base_auc = auc; delta = ""
    else: delta = f"{auc - base_auc:+.3f}"
    print(f"{name:<34}{auc:>8.3f}{sd:>7.3f}{len(aucs):>6}{delta:>12}")
    out[name] = dict(auc=round(auc, 3), sd=round(sd, 3), folds=len(aucs),
                     features=feats, d_vs_base=round(auc - base_auc, 3),
                     tpr=[round(float(x), 3) for x in mt],
                     fpr=[round(float(x), 3) for x in grid])

print("\n주 — 모든 세트가 같은 행을 쓰므로 AUC 차이는 센서 차이만 반영한다.")
print("     심박은 광학 PPG 라 온도 센서와 다른 기기다. HRV(변이도)는 이 데이터셋에 없다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(rows=len(sub), users=int(sub.userid.nunique()),
               cooler_rate=round(float(sub.y.mean()), 3),
               note="세 iButton 을 하나씩 분리해 비교 — 같은 행, 같은 LOSO 분할",
               sets=out),
          open(os.path.join(root, 'results', 'roc_sensor.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/roc_sensor.json")
