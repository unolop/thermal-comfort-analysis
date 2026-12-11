import pandas as pd, numpy as np, json
d=pd.read_csv('data/dorn-longitudinal-tc-study/data/df_cozie_env.csv',low_memory=False).dropna(subset=['thermal'])
d['time']=pd.to_datetime(d['time'],format='mixed',utc=True).dt.tz_convert('Asia/Singapore')
d['hour']=d.time.dt.hour; d['date']=d.time.dt.date
d['out']=(d.indoorOutdoor=='Outdoor').astype(int); d['y']=(d.thermal=='Cooler').astype(int)
out={}

print("="*58); print("1. 규모")
out['n']=len(d); out['users']=int(d.userid.nunique())
span=(d.time.max()-d.time.min()).days
out['days']=span; out['per_user_days']=float(d.groupby('userid').date.nunique().median())
print(f"  응답 {len(d):,}건 · 참가자 {d.userid.nunique()}명 · 기간 {span}일")
print(f"  1인당 응답 중앙값 {d.groupby('userid').size().median():.0f}건 · 참여일 중앙값 {out['per_user_days']:.0f}일")

print("\n2. 라벨 분포")
vc=d.thermal.value_counts(); out['label']={k:int(v) for k,v in vc.items()}
for k,v in vc.items(): print(f"  {k:<11}{v:>7,}  ({100*v/len(d):4.1f} %)")

print("\n3. 사용자별 'Cooler' 비율 — 개인차")
pu=d.groupby('userid').y.agg(['mean','size'])
out['per_user']=[{'u':int(i),'rate':round(float(r['mean']),3),'n':int(r['size'])} for i,r in pu.iterrows()]
print(f"  최소 {100*pu['mean'].min():.1f} % · 중앙값 {100*pu['mean'].median():.1f} % · 최대 {100*pu['mean'].max():.1f} %")
print(f"  → 같은 환경에서도 사람마다 {100*(pu['mean'].max()-pu['mean'].min()):.0f} %p 차이 (개인화 모델의 근거)")

print("\n4. 실내 / 실외")
out['io']={k:round(float(v),3) for k,v in d.indoorOutdoor.value_counts(normalize=True).items()}
g=d.groupby(['userid','out']).y.mean().unstack().dropna()
out['out_effect_median']=round(float((g[1]-g[0]).median()*100),1)
print(f"  실내 {100*out['io']['Indoor']:.1f} % · 실외 {100*out['io']['Outdoor']:.1f} %")
print(f"  실외−실내 'Cooler' 차이: 중앙값 {out['out_effect_median']:+.1f} %p (사용자별)")

print("\n5. 시간대별 'Cooler' 비율")
hr=d.groupby('hour').y.mean()
out['hourly']=[{'h':int(h),'rate':round(float(v),3)} for h,v in hr.items() if 6<=h<=23]
print("  " + " ".join(f"{h}시{100*hr[h]:.0f}%" for h in range(8,21,2) if h in hr))

print("\n6. 센서 결측 / 분포")
sens={'heartRate':'심박','t-skin':'손목 피부온','t-nb':'몸 근처 온도','t-bag':'가방 온도','t-env':'환경 온도','rh-env':'환경 습도'}
out['sensors']=[]
for c,nm in sens.items():
    v=d[c].dropna()
    out['sensors'].append({'name':nm,'miss':round(float(d[c].isna().mean()*100),1),
                           'med':round(float(v.median()),1),'p10':round(float(v.quantile(.1)),1),'p90':round(float(v.quantile(.9)),1)})
    print(f"  {nm:<12} 결측 {d[c].isna().mean()*100:4.1f} %   중앙값 {v.median():6.1f}  (10~90 %: {v.quantile(.1):.1f} ~ {v.quantile(.9):.1f})")

print("\n7. 단변량 상관 (Cooler=1 과의 점이연 상관)")
cors=[]
for c,nm in sens.items():
    sub=d.dropna(subset=[c]); r=np.corrcoef(sub[c],sub.y)[0,1]; cors.append((nm,float(r)))
cors.sort(key=lambda x:-abs(x[1])); out['corr']=[{'name':n,'r':round(r,3)} for n,r in cors]
for n,r in cors: print(f"  {n:<12}{r:+.3f}")
print("  → 단변량 상관은 모두 약하다. 조합과 개인화가 필요한 이유.")

json.dump(out,open('results/eda.json','w'),ensure_ascii=False)
print("\n저장: results/eda.json")
