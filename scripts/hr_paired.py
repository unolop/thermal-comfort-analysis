"""심박을 더하는 게 정말 효과인가, 폴드 잡음인가 — 같은 19명에 대해 짝지어 비교한다."""
import warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from scipy.stats import wilcoxon, ttest_rel

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d = d.dropna(subset=['thermal'])
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d['hour'] = d.time.dt.hour; d['dow'] = d.time.dt.dayofweek
d['out'] = (d.indoorOutdoor == 'Outdoor').astype(int)
d['loc_n'] = d.location.astype('category').cat.codes
d['y'] = (d.thermal == 'Cooler').astype(int)
IB = ['t-skin', 't-nb', 't-bag']; HR = ['heartRate', 'restingHR']
sub = d.dropna(subset=IB + HR + ['y']).copy()
users = sorted(sub.userid.unique())

def loso(feats, mk):
    a = {}
    for u in users:
        tr = sub[sub.userid != u]; te = sub[sub.userid == u]
        if te.y.nunique() < 2 or len(te) < 20: continue
        m = mk(); m.fit(tr[feats], tr.y)
        a[u] = roc_auc_score(te.y, m.predict_proba(te[feats])[:, 1])
    return a

RF = lambda: RandomForestClassifier(200, min_samples_leaf=5, n_jobs=-1, random_state=0)
LR = lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))

for tag, mk in [("랜덤 포레스트 200", RF), ("로지스틱 회귀", LR)]:
    base = loso(IB, mk); plus = loso(IB + HR, mk)
    u = sorted(set(base) & set(plus))
    b = np.array([base[k] for k in u]); p = np.array([plus[k] for k in u]); dd = p - b
    w = wilcoxon(p, b); t = ttest_rel(p, b)
    print(f"\n=== {tag} · 특징 = 세 iButton (±심박) · 폴드 {len(u)} ===")
    print(f"  세 iButton        {b.mean():.3f}")
    print(f"  + 심박            {p.mean():.3f}")
    print(f"  차이 평균          {dd.mean():+.3f}   (폴드별 SD {dd.std(ddof=1):.3f})")
    print(f"  좋아진 사람        {(dd > 0).sum()} / {len(u)}")
    print(f"  Wilcoxon p = {w.pvalue:.4f}   ·   짝지은 t-검정 p = {t.pvalue:.4f}")
    print(f"  폴드별 차이: " + " ".join(f"{x:+.2f}" for x in dd))
