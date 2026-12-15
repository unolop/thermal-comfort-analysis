import jos3, numpy as np
BODY=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
      'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
def base():
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male',ex_output='all')   # 현열·증발 분해 출력에 필요
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
    m.simulate(15,60,output=False); return m
def run(ci):
    m=base(); ta=np.full(17,33.0);tr=np.full(17,33.0);va=np.full(17,0.3);icl=np.full(17,0.3)
    if ci is not None:
        ta[ci]-=6.0; va[ci]+=1.2; icl[ci]=0.0   # 냉풍 + 송풍 (복사 냉각 없음)
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,60.0,va,icl,2.3
    m.simulate(20,60,output=True); return m.dict_results()
def tot(r,pre): return sum(r[f'{pre}{b}'][-1] for b in BODY)
ref=run(None)
for lab,ci in [('머리',0),('골반',4)]:
    r=run(ci)
    print(f"--- {lab} 냉각 ---")
    for pre,nm in [('THLsk','총 피부 방열'),('SHLsk','현열(전도+복사+대류)'),('Esk','증발(발한)'),('Esweat','발한량 (증발 열 환산)')]:
        try: print(f"  {nm:<22}{tot(r,pre)-tot(ref,pre):+7.2f} W")
        except KeyError: print(f"  {nm:<22} n/a")
    print(f"  해당 부위 단독 방열      {r[f'THLsk{BODY[ci]}'][-1]-ref[f'THLsk{BODY[ci]}'][-1]:+7.2f} W")
    for pre,nm in [('SHLsk','  └ 나머지 현열'),('Esk','  └ 나머지 증발')]:
        own=r[f'{pre}{BODY[ci]}'][-1]-ref[f'{pre}{BODY[ci]}'][-1]
        print(f"  {nm:<22}{tot(r,pre)-tot(ref,pre)-own:+7.2f} W")
    print(f"  심부 온도 변화           {r['TcrPelvis'][-1]-ref['TcrPelvis'][-1]:+7.3f} ℃")
    print(f"  나머지 16분절 합계       {(tot(r,'THLsk')-tot(ref,'THLsk'))-(r[f'THLsk{BODY[ci]}'][-1]-ref[f'THLsk{BODY[ci]}'][-1]):+7.2f} W")
