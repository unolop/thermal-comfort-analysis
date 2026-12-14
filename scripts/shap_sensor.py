"""어느 신호가 판단을 끌고 가는지 — SHAP 과 로지스틱 계수를 나란히 본다."""
import json, os, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
import shap
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
d = d.dropna(subset=['thermal'])
d['time'] = pd.to_datetime(d['time'], format='mixed', utc=True).dt.tz_convert('Asia/Singapore')
d['hour'] = d.time.dt.hour; d['dow'] = d.time.dt.dayofweek
d['out'] = (d.indoorOutdoor == 'Outdoor').astype(int)
d['loc_n'] = d.location.astype('category').cat.codes
d['y'] = (d.thermal == 'Cooler').astype(int)

F = ['t-skin', 't-nb', 't-bag', 'heartRate', 'restingHR', 'hour', 'dow', 'out', 'loc_n']
KO = {'t-skin':'손목 피부온 (iButton 밴드 안쪽)', 't-nb':'몸 근처 공기 (iButton 화면 위쪽)',
      't-bag':'가방 속 (iButton 가방 부착)', 'heartRate':'심박 (Fitbit 광학 PPG)',
      'restingHR':'안정 심박 (Fitbit)', 'hour':'시각', 'dow':'요일',
      'out':'실내외', 'loc_n':'장소'}
sub = d.dropna(subset=F + ['y']).copy()
X, y = sub[F], sub.y
print(f"행 {len(sub):,} · 사용자 {sub.userid.nunique()}명 · 요구율 {y.mean()*100:.1f} %\n")

# --- SHAP (LightGBM, 전체 데이터로 1회 학습) -------------------------------
m = LGBMClassifier(n_estimators=50, num_leaves=8, verbose=-1, random_state=0).fit(X, y)
sv = shap.TreeExplainer(m).shap_values(X)
if isinstance(sv, list): sv = sv[1]
imp = np.abs(sv).mean(0)
# 방향: 특징값과 SHAP 의 상관 (양수 = 값이 클수록 '시원하게' 쪽)
sgn = [float(np.corrcoef(X[f], sv[:, i])[0, 1]) for i, f in enumerate(F)]

# --- 로지스틱 계수 (표준화) -------------------------------------------------
Z = StandardScaler().fit_transform(X)
lr = LogisticRegression(max_iter=2000).fit(Z, y)
coef = lr.coef_[0]

order = np.argsort(-imp)
print(f"{'신호':<30}{'SHAP 평균|기여|':>14}{'방향':>6}{'로지스틱 계수':>14}")
print("-" * 66)
rows = []
for i in order:
    arrow = "↑시원" if sgn[i] > 0.15 else ("↓" if sgn[i] < -0.15 else "—")
    print(f"{KO[F[i]]:<30}{imp[i]:>14.4f}{arrow:>6}{coef[i]:>14.3f}")
    rows.append(dict(feature=F[i], label=KO[F[i]], shap=round(float(imp[i]), 4),
                     dir=round(sgn[i], 3), logit_coef=round(float(coef[i]), 3)))

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(rows=len(sub), users=int(sub.userid.nunique()),
               model="LightGBM 50 · 잎8 (SHAP) + 표준화 로지스틱 회귀 (계수)",
               note="제품 가용 신호만 · 자가보고 · 실내 고정 설비 제외 · 전체 데이터 1회 학습(SHAP 설명용)",
               features=rows),
          open(os.path.join(root, 'results', 'shap_sensor.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/shap_sensor.json")
