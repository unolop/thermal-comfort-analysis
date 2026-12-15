"""Feature definitions shared by the original Q2 ROC and classifier comparison."""
import pandas as pd

BASE=['hour','dow','out','loc_n']
HR=['heartRate','restingHR']  # Heart rate and resting heart rate; no HRV field in this CSV.
B=HR+BASE
SETS={'기준선 (시간 · 장소)':BASE,'+ 심박 (HR · 안정 심박)':B,'+ 손목 피부온':B+['t-skin'],
      '+ 몸 근처 온도':B+['t-skin','t-nb','t-bag'],
      '+ 환경 · 활동 (전체)':B+['t-skin','t-nb','t-bag','t-env','rh-env','met_n','clo_n','airvel']}

def load_q2_data():
    d = pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv', low_memory=False)
    d = d.dropna(subset=['thermal'])
    d['time']=pd.to_datetime(d['time'],format='mixed',utc=True).dt.tz_convert('Asia/Singapore')
    d['hour']=d.time.dt.hour; d['dow']=d.time.dt.dayofweek
    d['out']=(d.indoorOutdoor=='Outdoor').astype(int); d['y']=(d.thermal=='Cooler').astype(int)
    d['met_n']=d.met.map({'resting':0.8,'sitting':1.0,'standing':1.4,'exercising':3.0})   # CSV 값: resting · sitting · standing · exercising
    d['clo_n']=d.clothing.map({'Very light':0.3,'Light':0.5,'Medium':0.7,'Heavy':1.0})
    d['airvel']=(d['air-vel']=='Yes').astype(int); d['loc_n']=d.location.astype('category').cat.codes
    return d
