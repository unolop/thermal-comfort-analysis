import pandas as pd, numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d = d.dropna(subset=['thermal'])
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d['hour'] = d.time.dt.hour
d['dow']  = d.time.dt.dayofweek
d['out']  = (d.indoorOutdoor == 'Outdoor').astype(int)
d['y']    = (d.thermal == 'Cooler').astype(int)      # "더 시원했으면" vs 나머지

# ── 실외 효과: 사용자별 within-subject ──
g = d.groupby(['userid','out']).y.mean().unstack()
g = g.dropna()
print(f"사용자별 실외−실내 'Cooler' 차이: 평균 {100*(g[1]-g[0]).mean():+.1f} %p "
      f"(중앙값 {100*(g[1]-g[0]).median():+.1f} %p, n={len(g)}명)")
print(f"전체 풀링: 실내 {100*d[d.out==0].y.mean():.1f} % → 실외 {100*d[d.out==1].y.mean():.1f} % "
      f"({100*(d[d.out==1].y.mean()-d[d.out==0].y.mean()):+.1f} %p)")

# ── 센서 조합별 LOSO AUC ──
d['met_n']  = d.met.map({'resting':0.8,'sitting':1.0,'standing':1.4,'exercising':3.0})   # CSV 값: resting · sitting · standing · exercising
d['clo_n']  = d.clothing.map({'Very light':0.3,'Light':0.5,'Medium':0.7,'Heavy':1.0})
d['airvel'] = (d['air-vel']=='Yes').astype(int)
d['loc_n']  = d.location.astype('category').cat.codes

SETS = {
 '심박만'          : ['heartRate','restingHR'],
 '+ 시간 · 장소'   : ['heartRate','restingHR','hour','dow','out','loc_n'],
 '+ 손목 피부온'   : ['heartRate','restingHR','hour','dow','out','loc_n','t-skin'],
 '+ 몸 근처 온도'  : ['heartRate','restingHR','hour','dow','out','loc_n','t-skin','t-nb','t-bag'],
 '+ 환경 · 활동'   : ['heartRate','restingHR','hour','dow','out','loc_n','t-skin','t-nb','t-bag',
                      't-env','rh-env','met_n','clo_n','airvel'],
}

users = sorted(d.userid.unique())
print(f"\n{'센서 조합':<16}{'AUC':>8}{'10쌍 중':>9}   (LOSO, 20 폴드)")
results={}
for name, feats in SETS.items():
    sub = d.dropna(subset=feats+['y'])
    aucs=[]
    for u in users:
        tr, te = sub[sub.userid!=u], sub[sub.userid==u]
        if len(te)<30 or te.y.nunique()<2: continue
        m = RandomForestClassifier(n_estimators=150, min_samples_leaf=5, n_jobs=-1, random_state=0)
        m.fit(tr[feats], tr.y)
        aucs.append(roc_auc_score(te.y, m.predict_proba(te[feats])[:,1]))
    a=float(np.mean(aucs)); results[name]=a
    print(f"{name:<16}{a:>8.3f}{a*10:>8.1f}쌍   (n={len(aucs)}명, 표본 {len(sub):,})")
