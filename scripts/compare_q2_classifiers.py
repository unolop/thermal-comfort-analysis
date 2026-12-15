"""Matched-row, leave-one-user-out classifier benchmark for Q2.

All sensor stages use the same complete cases and eligible test users.
Preprocessing is fitted within each training fold. Location is one-hot encoded
for every classifier; numeric features are standardized. This deliberately
keeps the original Q2 ROC results unchanged: its sample varies by stage and
location is integer-coded, so its AUCs need not equal this controlled benchmark.
"""
import os
os.environ.setdefault('OMP_NUM_THREADS', '4')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import json, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import roc_curve, roc_auc_score
from threadpoolctl import threadpool_limits
from _q2_data import SETS, load_q2_data

MODELS = {
    'Random forest': lambda: RandomForestClassifier(n_estimators=200, min_samples_leaf=5, n_jobs=4, random_state=0),
    'Logistic regression': lambda: LogisticRegression(C=1.0, max_iter=2000, random_state=0),
    'Extra trees': lambda: ExtraTreesClassifier(n_estimators=200, min_samples_leaf=5, n_jobs=4, random_state=0),
    'Gradient boosting': lambda: HistGradientBoostingClassifier(max_iter=200, max_leaf_nodes=31, learning_rate=0.1, l2_regularization=1.0, early_stopping=False, random_state=0),
}

def main():
    d=load_q2_data()
    stages={name:['location' if f=='loc_n' else f for f in features] for name,features in SETS.items()}
    required=list(dict.fromkeys(f for features in stages.values() for f in features))
    sub=d.dropna(subset=required+['userid','y']).copy()
    users=[u for u in sorted(sub.userid.unique()) if len(sub[sub.userid==u])>=20 and sub.loc[sub.userid==u,'y'].nunique()==2]
    users=[u.item() if isinstance(u,np.generic) else u for u in users]
    grid=np.linspace(0,1,101)
    result={'metadata': {
        'evaluation':'Leave-one-user-out; equal weight per eligible test user',
        'target':'Cooler versus No Change/Warmer',
        'source':'data/dorn-longitudinal-tc-study/data/df_cozie_env.csv',
        'source_sha256':hashlib.sha256(Path('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv').read_bytes()).hexdigest(),
        'sklearn_version':sklearn.__version__, 'rows_before_complete_cases':len(d),
        'rows_complete_cases':len(sub), 'users_in_complete_cases':int(sub.userid.nunique()),
        'test_users':users, 'test_rows':int(sub[sub.userid.isin(users)].shape[0]),
        'positive_fraction':float(sub.y.mean()), 'features':stages,
        'preprocessing':'Training-fold-only StandardScaler for numeric features and OneHotEncoder(handle_unknown=ignore) for location, shared across models',
        'tuning':'Fixed configurations; no hyperparameter tuning or test-user model selection',
        'uncertainty':'SD across held-out users, not a confidence interval',
        'sample_note':'Same complete-case rows across every stage/model. Ineligible test users remain in training folds, as in the original Q2 protocol.',
        'model_parameters':{name:factory().get_params() for name,factory in MODELS.items()},
    },'stages':{}}
    fold_rows=[]
    print(f'Common complete cases: {len(sub):,}/{len(d):,} rows; {len(users)} eligible held-out users.',flush=True)
    for stage,features in stages.items():
        result['stages'][stage]={}
        for name,factory in MODELS.items():
            aucs=[]; tprs=[]; folds=[]
            for user in users:
                train=sub[sub.userid!=user]; test=sub[sub.userid==user]
                prep=ColumnTransformer([
                    ('numeric',StandardScaler(),[f for f in features if f!='location']),
                    ('location',OneHotEncoder(handle_unknown='ignore',sparse_output=False),['location']),
                ])
                model=make_pipeline(prep,factory())
                with threadpool_limits(limits=4):
                    model.fit(train[features],train.y)
                    probabilities=model.predict_proba(test[features])[:,1]
                assert np.isfinite(probabilities).all()
                fpr,tpr,_=roc_curve(test.y,probabilities)
                auc=float(roc_auc_score(test.y,probabilities)); aucs.append(auc)
                tprs.append(np.interp(grid,fpr,tpr))
                record={'stage':stage,'model':name,'user':user,'n_train':len(train),'n_test':len(test),'auc':auc}
                folds.append(record); fold_rows.append(record)
            tprs=np.array(tprs); mean=tprs.mean(axis=0); sd=tprs.std(axis=0)
            mean[0]=0; mean[-1]=1
            result['stages'][stage][name]={'auc':float(np.mean(aucs)),'sd':float(np.std(aucs)),
                'folds':folds,'fpr':grid.tolist(),'tpr':mean.tolist(),
                'lo':np.clip(mean-sd,0,1).tolist(),'hi':np.clip(mean+sd,0,1).tolist()}
            print(f'{stage} | {name}: AUC {np.mean(aucs):.3f} ± {np.std(aucs):.3f}',flush=True)
    Path('results/q2_classifier_comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    pd.DataFrame(fold_rows).to_csv('results/q2_classifier_folds.csv',index=False)
    print('Saved results/q2_classifier_comparison.json and q2_classifier_folds.csv',flush=True)

if __name__=='__main__': main()
