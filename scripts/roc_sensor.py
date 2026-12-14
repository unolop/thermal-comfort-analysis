"""센서마다 혼자서 얼마나 맞추는지 — 자가보고를 모두 뺀 독립 비교.

Dorn 데이터셋은 iButton 을 세 곳에 동시에 달았다.
  t-skin  손목 피부 (Fitbit 밴드 안쪽, 피부에 닿음)
  t-nb    몸 근처 공기 (Fitbit 화면 위쪽, 착용부 바깥 공기)
  t-bag   가방 속 (몸에서 떨어진 곳)

이전 판(roc2.py 와 이 파일의 첫 판)은 두 가지가 잘못돼 있었다.

1) 특징에 met · clothing · air-vel 이 들어가 있었다. 이 셋은 Cozie 시계 설문의
   답이고, 라벨 thermal 과 **같은 제출**에서 나온다 — 세 열과 thermal 의 결측
   패턴이 완전히 일치한다(어긋나는 행 0개). "운동 중"이라고 탭한 사람이 바로
   다음 화면에서 "시원하게"를 누른 것이라, 예측이 아니라 같은 순간의 자기
   인식을 두 번 받아적은 것에 가깝다. 제품도 저 탭을 받을 수 없다. 전부 뺀다.

2) 모든 곡선이 '기준선 + 센서 하나' 였다. 그러면 센서의 몫이 기준선에 섞여
   보이지 않는다. 여기서는 센서 하나만으로도 돌려 각각을 독립적으로 잰다.

비교가 성립하도록 모든 세트가 같은 행(세 iButton 과 심박이 모두 있는 행)을 쓴다.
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
d['loc_n'] = d.location.astype('category').cat.codes
d['y'] = (d.thermal == 'Cooler').astype(int)

SKIN, NB, BAG = 't-skin', 't-nb', 't-bag'
HR = ['heartRate', 'restingHR']
IB = [SKIN, NB, BAG]
CLOCK = ['hour', 'dow']            # 시계만 보면 아는 것 — 센서도 설문도 아님
PLACE = ['out', 'loc_n']           # 설문 응답이지만 객관 사실(어디 있나)이라 따로 둔다

sub = d.dropna(subset=IB + HR + ['y']).copy()
print(f"사용 행 {len(sub):,} / 전체 투표 {len(d):,}  (세 iButton + 심박이 모두 있는 행)")
print(f"사용자 {sub.userid.nunique()}명 · 요구율 {sub.y.mean()*100:.1f} %")
print("자가보고(활동 · 착의 · 기류)는 라벨과 같은 설문 제출이라 전부 제외했다.\n")

SETS = [
    ("손목 피부온 단독 (iButton · 밴드 안쪽)",   [SKIN],            "단독"),
    ("몸 근처 공기 단독 (iButton · 화면 위쪽)",  [NB],              "단독"),
    ("가방 속 단독 (iButton · 가방 부착)",      [BAG],             "단독"),
    ("심박 단독 (Fitbit · 광학 PPG)",          HR,                "단독"),
    ("시각 · 요일 단독 (센서 없음)",            CLOCK,             "맥락"),
    ("실내외 · 장소 단독 (센서 없음)",          PLACE,             "맥락"),
    ("세 iButton",                           IB,                "조합"),
    ("세 iButton + 심박",                     IB + HR,           "조합"),
    ("세 iButton + 시각 · 요일",               IB + CLOCK,        "제품"),
    ("세 iButton + 시각 · 요일 + 실내외 · 장소", IB + CLOCK + PLACE, "제품"),
]

grid = np.linspace(0, 1, 101)
out = {}
print(f"{'특징 세트':<40}{'구분':>5}{'AUC':>8}{'SD':>7}{'폴드':>6}")
print("-" * 68)
for name, feats, kind in SETS:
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
    print(f"{name:<40}{kind:>5}{auc:>8.3f}{sd:>7.3f}{len(aucs):>6}")
    out[name] = dict(auc=round(auc, 3), sd=round(sd, 3), folds=len(aucs),
                     kind=kind, features=feats,
                     tpr=[round(float(x), 3) for x in mt],
                     fpr=[round(float(x), 3) for x in grid])

print("\n주 — 모든 세트가 같은 행 · 같은 LOSO 분할을 쓴다. 무작위는 0.500.")
print("     HRV(심박 변이도)는 이 데이터셋에 없다 — heartRate 와 restingHR 뿐.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(rows=len(sub), users=int(sub.userid.nunique()),
               cooler_rate=round(float(sub.y.mean()), 3),
               note="센서 단독 비교 — 자가보고(met · clothing · air-vel) 전부 제외, 라벨과 같은 설문 제출이라 누수",
               sets=out),
          open(os.path.join(root, 'results', 'roc_sensor.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/roc_sensor.json")
