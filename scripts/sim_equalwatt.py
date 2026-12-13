"""같은 냉각 와트로 맞춰 부위를 비교한다 — 지금까지의 비교는 '같은 조건'이지 '같은 와트'가 아니었다.

sim_bodymap.py · fig_bodymap.png 는 모든 부위에 똑같은 경계조건(공기 −6 ℃ + 풍속 +1.2 m/s)을 건다.
그런데 부위마다 면적 · 착의 · 피부온이 달라서 **실제로 뽑히는 열은 부위마다 다르다**
(머리 7.3 W · 목 2.4 W · 등+가슴 6.9 W). 그래서 그 비교는 '같은 기기를 댔을 때'에 가깝지
'같은 냉각 용량을 썼을 때'가 아니다.

여기서는 부위마다 공기 온도 강하를 이분탐색으로 조절해 **뽑히는 열 Q_local 을 같게** 맞춘 뒤
그 부위 피부온 하강과 전신 방열 변화를 비교한다. 냉각기 용량이 정해져 있을 때
어디에 쓰는 것이 가장 이득인가 — 제품 관점의 질문에 답하는 비교다.
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}
CLO = np.array([0.0, 0.0, 0.45, 0.45, 0.45, 0.35, 0.0, 0.0, 0.35, 0.0, 0.0,
                0.35, 0.0, 0.2, 0.35, 0.0, 0.2])
OUT = dict(ta=33.0, rh=60.0, va=0.3, par=2.3)
DVA, MIN = 1.2, 20
Q_TARGET = 4.0          # 맞출 냉각량 (W) — 전 부위가 도달 가능한 수준
DTA_MAX = 25.0          # 공기 온도 강하 상한 (이보다 크면 비현실적으로 본다)


def run(cool, dta):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, CLO + 0.1, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta']); va = np.full(17, OUT['va'])
    for s in cool:
        ta[IX[s]] -= dta; va[IX[s]] += DVA
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, CLO, OUT['par']
    m.simulate(MIN, 60, output=True)
    d = m.dict_results()
    return dict(tsk={s: float(d[f'Tsk{s}'][-1]) for s in SEG},
                loc={s: float(d[f'SHLsk{s}'][-1] + d[f'Esk{s}'][-1]) for s in SEG},
                thl=sum(d[f'THLsk{s}'][-1] for s in SEG),
                mean=float(d['TskMean'][-1]))


CASES = [("머리 (헤드셋)", ['Head']),
         ("목 (LG 현행 위치)", ['Neck']),
         ("등 + 가슴 (조끼)", ['Back', 'Chest']),
         ("등만", ['Back']),
         ("허벅지", ['LThigh', 'RThigh'])]

b = run([], 0.0)
print(f"같은 냉각량 Q_local = {Q_TARGET:.1f} W 로 맞춘 뒤 비교 (풍속은 +{DVA} m/s 고정, 공기 강하만 조절)")
print(f"실외 {OUT['ta']} ℃ · RH {OUT['rh']} % · 보행 {MIN}분 · 현실 착의 (머리 맨살 · 몸통 0.45 clo)")
print(f"기준선 — 전신 방열 {b['thl']:.1f} W · 전신 평균 피부온 {b['mean']:.2f} ℃\n")
print(f"{'냉각 부위':<18}{'필요 공기강하':>13}{'실제 Q':>9}{'그 부위':>10}{'전신 평균':>11}{'전신 방열':>11}")
print("-" * 74)

rows = []
for lab, cool in CASES:
    lo, hi = 0.0, DTA_MAX
    for _ in range(12):                      # 이분탐색: Q_local 을 목표에 맞춘다
        mid = (lo + hi) / 2
        r = run(cool, mid)
        q = sum(r['loc'][s] - b['loc'][s] for s in cool)
        if q < Q_TARGET: lo = mid
        else: hi = mid
    dta = (lo + hi) / 2
    r = run(cool, dta)
    q = sum(r['loc'][s] - b['loc'][s] for s in cool)
    dT = float(np.mean([r['tsk'][s] - b['tsk'][s] for s in cool]))
    dB = r['thl'] - b['thl']
    flag = "  ← 상한 도달, 도달 불가" if dta > DTA_MAX - 0.5 else ""
    print(f"{lab:<18}{-dta:>12.1f}℃{q:>8.1f}W{dT:>+9.2f}℃"
          f"{r['mean']-b['mean']:>+10.2f}℃{dB:>+10.1f}W{flag}")
    rows.append(dict(case=lab, segs=cool, dta_c=round(-dta, 1), q_local_w=round(q, 1),
                     d_part_c=round(dT, 2), d_mean_c=round(r['mean'] - b['mean'], 2),
                     d_body_w=round(dB, 1), feasible=dta <= DTA_MAX - 0.5))

print("\n같은 열을 뽑아도 부위마다 결과가 다른 이유 — 면적이 작으면 더 세게 식혀야 같은 열이 나오고,")
print("그만큼 그 부위 피부온은 더 내려간다. 전신 방열은 발한 억제 경로를 얼마나 타느냐로 갈린다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(q_target_w=Q_TARGET, setup=dict(outdoor=OUT, minutes=MIN, dva_ms=DVA,
               clo="현실 착의 — 머리·목·팔 0, 몸통 0.45, 어깨·허벅지 0.35"),
               baseline=dict(thl=round(b['thl'], 1), mean=round(b['mean'], 2)), rows=rows),
          open(os.path.join(root, 'results', 'equalwatt.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/equalwatt.json")
