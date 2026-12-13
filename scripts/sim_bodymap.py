"""부위별 전신 방열 변화 — 전 부위 스윕 → results/bodymap.json

thl.py 의 구판은 냉각 부위의 옷을 벗겨버렸다 (icl[ci]=0). 그래서 '머리 냉각 −10.8 W' 에는
'머리를 식힌 효과' 와 '머리 옷을 벗긴 효과' 가 섞여 있었고, 옷 안에 있는 등·허벅지에는
현실에 없는 조건이었다. 여기서는 착의를 건드리지 않고 냉각만 걸어 sim_metric.py 와 조건을 맞춘다.
좌우 대칭 부위는 양쪽에 동시에 건다.
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}

# 화면 표시 이름 → JOS-3 분절 (좌우 대칭은 양쪽)
PARTS = [("머리", ['Head']), ("목", ['Neck']), ("가슴", ['Chest']), ("등", ['Back']),
         ("골반", ['Pelvis']), ("어깨", ['LShoulder', 'RShoulder']),
         ("팔", ['LArm', 'RArm']), ("손", ['LHand', 'RHand']),
         ("허벅지", ['LThigh', 'RThigh']), ("종아리", ['LLeg', 'RLeg']),
         ("발", ['LFoot', 'RFoot'])]

OUT = dict(ta=33.0, rh=60.0, va=0.3, clo=0.3, par=2.3)
DT, DVA, MIN = 6.0, 1.2, 20


def run(names):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va']); clo = np.full(17, OUT['clo'])   # 착의는 건드리지 않는다
    for nm in names:
        i = IX[nm]; ta[i] -= DT; va[i] += DVA   # 냉풍 = 공기만 · 복사는 그대로
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, clo, OUT['par']
    m.simulate(MIN, 60, output=True)
    d = m.dict_results()
    return dict(thl=sum(d[f'THLsk{s}'][-1] for s in SEG),
                shl=sum(d[f'SHLsk{s}'][-1] for s in SEG),
                esk=sum(d[f'Esk{s}'][-1] for s in SEG),
                tsk_mean=float(d['TskMean'][-1]),
                tsk_all={s: float(d[f'Tsk{s}'][-1]) for s in SEG},
                tsk_part=float(np.mean([d[f'Tsk{n}'][-1] for n in names])) if names else float('nan'),
                tcr=float(d['TcrPelvis'][-1]))


ref = run([])
print(f"기준선 — 전신 방열 {ref['thl']:.1f} W · 평균 피부온 {ref['tsk_mean']:.2f} ℃")
print(f"냉각 = 공기 −{DT} ℃ + 풍속 +{DVA} m/s · 착의 {OUT['clo']} clo 유지 (벗기지 않음)\n")
print(f"{'부위':<6}{'그 부위 하강':>13}{'전신 평균':>11}{'전신 방열':>11}{'현열':>10}{'증발':>10}")

rows = []
for lab, names in PARTS:
    r = run(names)
    d_thl = r['thl'] - ref['thl']
    base_part = float(np.mean([ref['tsk_all'][n] for n in names]))
    rows.append(dict(part=lab, segs=names,
                     part_tsk=round(r['tsk_part'], 2),
                     base_part_tsk=round(base_part, 2),
                     d_part_tsk=round(r['tsk_part'] - base_part, 2),
                     d_tsk_mean=round(r['tsk_mean'] - ref['tsk_mean'], 3),
                     d_thl=round(d_thl, 1),
                     d_shl=round(r['shl'] - ref['shl'], 1),
                     d_esk=round(r['esk'] - ref['esk'], 1),
                     d_tcr=round(r['tcr'] - ref['tcr'], 3)))
    print(f"{lab:<6}{r['tsk_part']-base_part:>+12.2f}℃{r['tsk_mean']-ref['tsk_mean']:>10.2f}℃"
          f"{d_thl:>+10.1f}W{r['shl']-ref['shl']:>+9.1f}W{r['esk']-ref['esk']:>+9.1f}W")

# 참고용: 구판 thl.py 처럼 냉각 부위의 옷을 벗겼을 때의 머리 값 (차이의 출처를 남겨 둔다)
def run_bare_head():
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va']); clo = np.full(17, OUT['clo'])
    ta[0] -= DT; va[0] += DVA; clo[0] = 0.0
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, clo, OUT['par']
    m.simulate(MIN, 60, output=True); d = m.dict_results()
    return sum(d[f'THLsk{s}'][-1] for s in SEG) - ref['thl']


bare = run_bare_head()
print(f"\n구판 대조 — 머리 냉각 + 머리 착의 제거: {bare:+.1f} W "
      f"(착의 유지판 {[r['d_thl'] for r in rows if r['part']=='머리'][0]:+.1f} W)")
print("  → 구판 thl.py 의 −10.8 W 는 여기에 복사온도까지 −6 ℃ 내린 값으로, "
      "'식힌 효과'·'벗긴 효과'·'복사까지 내린 효과' 가 섞여 있었다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(setup=dict(outdoor=OUT, minutes=MIN, dt_air_c=-DT, dva_ms=DVA,
                          clothing="냉각 부위 포함 전 분절 0.3 clo 유지"),
               baseline=dict(thl=round(ref['thl'], 1), tsk_mean=round(ref['tsk_mean'], 2)),
               rows=[{k: v for k, v in r.items() if v is not None} for r in rows],
               legacy_bare_head_d_thl=round(bare, 1)),
          open(os.path.join(root, 'results', 'bodymap.json'), 'w'),
          ensure_ascii=False, indent=1)
print("\n저장: results/bodymap.json")
