import pandas as pd, numpy as np, json
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_curve, roc_auc_score
d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d = d.dropna(subset=['thermal'])
d['time']=pd.to_datetime(d['time'],format='mixed',utc=True).dt.tz_convert('Asia/Singapore')
d['hour']=d.time.dt.hour; d['dow']=d.time.dt.dayofweek
d['out']=(d.indoorOutdoor=='Outdoor').astype(int); d['y']=(d.thermal=='Cooler').astype(int)
d['met_n']=d.met.map({'resting':0.8,'sitting':1.0,'standing':1.4,'exercising':3.0})   # CSV 값: resting · sitting · standing · exercising
d['clo_n']=d.clothing.map({'Very light':0.3,'Light':0.5,'Medium':0.7,'Heavy':1.0})
d['airvel']=(d['air-vel']=='Yes').astype(int); d['loc_n']=d.location.astype('category').cat.codes
B=['heartRate','restingHR','hour','dow','out','loc_n']
NOHR=['hour','dow','out','loc_n']
SETS={'시간 · 장소만 (심박 제외)':NOHR,'기준선 (심박 + 시간 · 장소)':B,'+ 손목 피부온':B+['t-skin'],
      '+ 몸 근처 온도':B+['t-skin','t-nb','t-bag'],
      '+ 환경 · 활동 (전체)':B+['t-skin','t-nb','t-bag','t-env','rh-env','met_n','clo_n','airvel']}
grid=np.linspace(0,1,101); out={}
for name,feats in SETS.items():
    # 심박 제외 세트는 기준선과 같은 행을 씀 — 두 곡선의 차이가 심박의 기여만 되도록
    sub=d.dropna(subset=(B if feats is NOHR else feats)+['y']); tprs=[];aucs=[]
    for u in sorted(sub.userid.unique()):
        tr=sub[sub.userid!=u]; te=sub[sub.userid==u]
        if te.y.nunique()<2 or len(te)<20: continue
        m=RandomForestClassifier(n_estimators=200,min_samples_leaf=5,n_jobs=-1,random_state=0)
        m.fit(tr[feats],tr.y); p=m.predict_proba(te[feats])[:,1]
        fpr,tpr,_=roc_curve(te.y,p)
        tprs.append(np.interp(grid,fpr,tpr)); aucs.append(roc_auc_score(te.y,p))
    T=np.array(tprs); mt=T.mean(0); sd=T.std(0); mt[0]=0; mt[-1]=1
    out[name]={'auc':round(float(np.mean(aucs)),3),'sd':round(float(np.std(aucs)),3),
               'folds':len(aucs),'fpr':[round(float(x),3) for x in grid],
               'tpr':[round(float(x),4) for x in mt],
               'lo':[round(float(max(0,a-b)),4) for a,b in zip(mt,sd)],
               'hi':[round(float(min(1,a+b)),4) for a,b in zip(mt,sd)]}
    print(f"{name:<28} AUC {np.mean(aucs):.3f} ± {np.std(aucs):.3f}  ({len(aucs)} folds)")
json.dump(out,open('results/roc2.json','w'),ensure_ascii=False)
