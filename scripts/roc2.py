import pandas as pd, numpy as np, json
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_curve, roc_auc_score
from _q2_data import BASE, B, SETS, load_q2_data

d = load_q2_data()
grid=np.linspace(0,1,101); out={}
for name,feats in SETS.items():
    # 심박 제외 세트는 기준선과 같은 행을 씀 — 두 곡선의 차이가 심박의 기여만 되도록
    sub=d.dropna(subset=(B if feats is BASE else feats)+['y']); tprs=[];aucs=[]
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
