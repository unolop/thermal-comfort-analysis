"""등·가슴 조끼 — LG 넥밴드 대비 얼마나 나은가, 그리고 전도만으로 되는 면적은 얼마인가.

머리(헤드셋)에서 등·가슴(조끼)으로 폼팩터를 옮기는 근거를 만든다.
① 기준선 비교 — LG Plate(목 25 cm²) vs 조끼 각 구성
② 면적 스윕    — 등에 전도만 걸고 접촉면적을 25 → 800 cm² 로 늘리면 어디서 쓸 만해지나
전도 모델링은 sim_baseline_lg.py 와 같은 피복률 근사임 (JOS-3 에 전도 입력이 없음).
"""
import json, os
import numpy as np, jos3

SEG=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
     'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX={s:i for i,s in enumerate(SEG)}
PLATE_DT=6.0; MIN=20
OUT=dict(ta=33.0,rh=60.0,va=0.3,clo=0.3,par=2.3)

_m0=jos3.JOS3(height=1.72,weight=68,age=25,sex='male')
BSA={s:_m0.BSA[IX[s]] for s in SEG}

def run(mods):
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male',ex_output='all')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
    m.simulate(15,60,output=False)
    ta=np.full(17,OUT['ta']); tr=np.full(17,OUT['ta'])
    va=np.full(17,OUT['va']); clo=np.full(17,OUT['clo'])
    for seg,d in mods.items():
        i=IX[seg]
        ta[i]+=d.get('dta',0.); tr[i]+=d.get('dtr',0.); va[i]+=d.get('dva',0.)
        if 'clo' in d: clo[i]=d['clo']
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,OUT['rh'],va,clo,OUT['par']
    m.simulate(MIN,60,output=True); d=m.dict_results()
    return dict(back=d['TskBack'][-1], chest=d['TskChest'][-1], neck=d['TskNeck'][-1],
                head=d['TskHead'][-1], mean=d['TskMean'][-1],
                thl=sum(d[f'THLsk{s}'][-1] for s in SEG))

def cond(seg, area_cm2):
    f=min((area_cm2*1e-4)/BSA[seg],1.0)
    return dict(dta=-PLATE_DT*f, dtr=-PLATE_DT*f), f

base=run({})
lg,_=cond('Neck',24.75); LG=run({'Neck':lg})

print(f"분절 면적 — 등 {BSA['Back']*1e4:.0f} cm² · 가슴 {BSA['Chest']*1e4:.0f} cm² · 목 {BSA['Neck']*1e4:.0f} cm²")
print(f"실외 {OUT['ta']} ℃ · RH {OUT['rh']} % · 보행 PAR {OUT['par']} · 착의 {OUT['clo']} clo · {MIN}분\n")
print("=== ① 구성별 비교 (기준선 = 아무것도 안 함) ===")
print(f"{'구성':<36}{'등':>9}{'가슴':>9}{'평균 피부온':>12}{'전신 방열':>11}   {'LG 대비':>9}")

c_back200,_=cond('Back',200.); c_chest200,_=cond('Chest',200.)
CASES=[
 ("아무것도 안 함",{}),
 ("LG Plate (목 25 cm²)",{'Neck':lg}),
 ("조끼 전도만 (등+가슴 각 200 cm²)",{'Back':c_back200,'Chest':c_chest200}),
 ("조끼 송풍만 (등+가슴 +1.2 m/s)",{'Back':{'dva':1.2},'Chest':{'dva':1.2}}),
 ("조끼 전도+송풍",{'Back':{**c_back200,'dva':1.2},'Chest':{**c_chest200,'dva':1.2}}),
 ("조끼 냉풍+송풍 (등+가슴)",{'Back':{'dta':-6.,'dva':1.2},'Chest':{'dta':-6.,'dva':1.2}}),
 ("조끼 냉풍+송풍 (등만)",{'Back':{'dta':-6.,'dva':1.2}}),
]
rows=[]
for lab,mods in CASES:
    r=run(mods)
    print(f"{lab:<36}{r['back']:>8.2f}℃{r['chest']:>8.2f}℃{r['mean']:>11.2f}℃{r['thl']:>9.1f}W   {r['thl']-LG['thl']:>+8.1f}W")
    rows.append(dict(case=lab,back=round(r['back'],2),chest=round(r['chest'],2),
                     mean=round(r['mean'],2),thl=round(r['thl'],1),
                     d_thl_vs_lg=round(r['thl']-LG['thl'],1),
                     d_back_vs_bare=round(r['back']-base['back'],2),
                     d_mean_vs_bare=round(r['mean']-base['mean'],2)))

print("\n=== ② 전도 면적 스윕 — 등에 전도만 ===")
print(f"{'접촉 면적':>10}{'피복률':>8}{'등 피부온':>11}{'기준선 대비':>11}{'전신 방열':>11}")
sweep=[]
for a in [25,50,100,200,400,800,1554]:
    c,f=cond('Back',a); r=run({'Back':c})
    print(f"{a:>8} cm²{f*100:>7.1f}%{r['back']:>10.2f}℃{r['back']-base['back']:>+10.2f}℃{r['thl']:>9.1f}W")
    sweep.append(dict(area_cm2=a,coverage=round(f,3),back=round(r['back'],2),
                      d_back=round(r['back']-base['back'],2),thl=round(r['thl'],1)))

json.dump(dict(setup=dict(outdoor=OUT,minutes=MIN,plate_dt_c=PLATE_DT,
                          bsa_cm2={k:round(v*1e4) for k,v in BSA.items()}),
               bare=dict(back=round(base['back'],2),chest=round(base['chest'],2),
                         mean=round(base['mean'],2),thl=round(base['thl'],1)),
               lg_plate=dict(thl=round(LG['thl'],1),neck=round(LG['neck'],2)),
               cases=rows,area_sweep=sweep),
          open(os.path.join(os.path.dirname(__file__),'..','results','vest.json'),'w'),
          ensure_ascii=False,indent=1)
print("\n저장: results/vest.json")
