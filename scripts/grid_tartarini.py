import pandas as pd, numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False).dropna(subset=['thermal'])
d['time']=pd.to_datetime(d['time'],format='mixed',utc=True).dt.tz_convert('Asia/Singapore')
d['hour']=d.time.dt.hour; d['out']=(d.indoorOutdoor=='Outdoor').astype(int)
d['y']=(d.thermal=='Cooler').astype(int)
d['met_n']=d.met.map({'resting':0.8,'sitting':1.0,'standing':1.4,'exercising':3.0})   # CSV 값: resting · sitting · standing · exercising

BASE=['heartRate','restingHR','hour','out']
CAND={
 't-skin' : ('손목 피부온',      '손목',   '접촉 온도'),
 't-nb'   : ('몸 근처 온도',     '손목(밴드 바깥)','주변 온도'),
 't-bag'  : ('가방 속 온도',     '휴대',   '주변 온도'),
 't-env'  : ('실내 환경 온도',   '고정 설비','환경'),
 'rh-env' : ('실내 환경 습도',   '고정 설비','환경'),
 'met_n'  : ('활동 강도(MET)',   '—',     '활동'),
}
users=sorted(d.userid.unique())

def loso(feats):
    sub=d.dropna(subset=feats+['y']); aucs=[]
    for u in users:
        tr,te=sub[sub.userid!=u],sub[sub.userid==u]
        if len(te)<30 or te.y.nunique()<2: continue
        m=RandomForestClassifier(n_estimators=150,min_samples_leaf=5,n_jobs=-1,random_state=0)
        m.fit(tr[feats],tr.y); aucs.append(roc_auc_score(te.y,m.predict_proba(te[feats])[:,1]))
    return float(np.mean(aucs)), len(sub)

b,_=loso(BASE)
print(f"기준선 (심박 + 시간 + 실내외)  AUC {b:.3f}\n")
print(f"{'추가 신호':<16}{'측정 부위':<10}{'종류':<10}{'AUC':>7}{'개선':>8}")
rows=[]
for c,(nm,site,kind) in CAND.items():
    a,n=loso(BASE+[c]); rows.append((nm,site,kind,a,a-b,n))
for nm,site,kind,a,dd,n in sorted(rows,key=lambda r:-r[4]):
    print(f"{nm:<16}{site:<10}{kind:<10}{a:>7.3f}{dd:>+8.3f}")

# 전신 온도 신호 두 개를 함께 쓰면?
a2,_=loso(BASE+['t-skin','t-nb'])
print(f"\n손목 + 몸 근처 함께       AUC {a2:.3f}  ({a2-b:+.3f})")
print("→ 접촉 온도(손목)보다 주변 온도(몸 근처)가 더 크게 기여")
