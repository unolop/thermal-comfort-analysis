"""부위별: 실제로 투입된 국소 냉각량(W)과 전신 방열 변화를 함께 산출"""
import jos3, numpy as np, json
BODY=['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
      'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
KO={'Head':'머리·얼굴','Neck':'목','Chest':'가슴','Back':'등','Pelvis':'골반',
    'LShoulder':'어깨','LArm':'팔','LHand':'손','LThigh':'허벅지','LLeg':'종아리','LFoot':'발'}
def base():
    m=jos3.JOS3(height=1.72,weight=68,age=25,sex='male')
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=26,26,50,0.1,0.4,1.2
    m.simulate(15,60,output=False); return m
def hot(ci):
    m=base(); ta=np.full(17,33.0);tr=np.full(17,33.0);va=np.full(17,0.3);icl=np.full(17,0.3)
    if ci is not None:
        ta[ci]-=6.0; va[ci]+=1.2; icl[ci]=0.0   # 냉풍 + 송풍 (복사 냉각 없음)
    m.Ta,m.Tr,m.RH,m.Va,m.Icl,m.PAR=ta,tr,60.0,va,icl,2.3
    m.simulate(20,60,output=True); return m,m.dict_results()
m0,ref=hot(None)
area=dict(zip(BODY,m0.BSA))
ref_tot=sum(ref[f'THLsk{b}'][-1] for b in BODY)
print(f"{'부위':<9}{'면적':>7}{'투입 국소 냉각':>14}{'전신 방열 변화':>15}{'W당 전신효과':>14}")
rows=[]
for i,b in enumerate(BODY):
    if b.startswith('R'): continue
    _,r=hot(i)
    local=r[f'THLsk{b}'][-1]-ref[f'THLsk{b}'][-1]
    tot=sum(r[f'THLsk{x}'][-1] for x in BODY)-ref_tot
    per=tot/local if local>0 else float('nan')
    rows.append((KO[b],area[b],local,tot,per))
    print(f"{KO[b]:<9}{area[b]:>6.3f}㎡{local:>12.2f}W{tot:>13.2f}W{per:>12.2f}")
json.dump([dict(part=p,area=round(float(a),4),local=round(float(l),2),
                total=round(float(t),2),per_w=round(float(pw),3)) for p,a,l,t,pw in rows],
          open("results/norm.json","w"),ensure_ascii=False)
