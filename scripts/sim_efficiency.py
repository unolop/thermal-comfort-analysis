"""냉각 효율을 제대로 정의하고 계산한다 — 분모를 밝힌다.

앞서 채팅에서 '체감 효율 / 방열 효율 / 냉각 분절 수' 라는 말을 썼는데 전부 정의가 없었다.
효율은 출력 ÷ 투입인데 투입을 밝히지 않았으므로 효율이 아니라 그냥 변화량이었다.
여기서 분모를 셋으로 명시하고 다시 센다.

정의
  A_cool  냉각을 건 분절들의 체표면적 합 (m²)            — JOS-3 m.BSA 에서 읽음
  Q_local 그 부위에서 빠져나간 열의 증가분 (W)            — Δ(현열 + 증발), 냉각 건 분절만 합산
          = 실제로 기기가 몸에서 뽑아내야 하는 열에 해당
  ΔT_part 그 부위 피부온 하강 (℃)
  ΔQ_body 전신 방열 변화 (W)

지표
  ① 면적당 체감    ΔT_part / A_cool   (℃/m²)  — 같은 면적을 덮었을 때 체감이 얼마나 내려가나
  ② 열당 체감      ΔT_part / Q_local  (℃/W)   — 몸에서 1 W 뽑을 때 체감이 얼마나 내려가나
  ③ 방열 전달률    ΔQ_body / Q_local  (−)     — 뽑아낸 열이 전신 방열로 얼마나 이어지나
                                                음수면 뽑을수록 몸이 열을 덜 버린다는 뜻
착의는 현실값(머리 맨살 · 몸통 0.45 clo)을 쓴다 — sim_realclo.py 와 같은 조건.
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}
CLO = np.array([0.0, 0.0, 0.45, 0.45, 0.45, 0.35, 0.0, 0.0, 0.35, 0.0, 0.0,
                0.35, 0.0, 0.2, 0.35, 0.0, 0.2])
OUT = dict(ta=33.0, rh=60.0, va=0.3, par=2.3)
DT, DVA, MIN = 6.0, 1.2, 20

_m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
BSA = {s: float(_m.BSA[IX[s]]) for s in SEG}


def run(cool=()):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, CLO + 0.1, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va'])
    for s in cool:
        ta[IX[s]] -= DT; va[IX[s]] += DVA
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, CLO, OUT['par']
    m.simulate(MIN, 60, output=True)
    d = m.dict_results()
    return dict(tsk={s: float(d[f'Tsk{s}'][-1]) for s in SEG},
                loc={s: float(d[f'SHLsk{s}'][-1] + d[f'Esk{s}'][-1]) for s in SEG},
                thl=sum(d[f'THLsk{s}'][-1] for s in SEG))


CASES = [("머리 (헤드셋)", ['Head']),
         ("머리 + 목", ['Head', 'Neck']),
         ("목 (LG 현행 위치)", ['Neck']),
         ("등 + 가슴 (조끼)", ['Back', 'Chest']),
         ("등만", ['Back'])]

b = run()
print("정의 — A_cool 냉각 건 분절의 체표면적 합 · Q_local 그 부위에서 더 빠져나간 열 · ΔT_part 그 부위 피부온 하강")
print(f"조건 — 실외 {OUT['ta']} ℃ · RH {OUT['rh']} % · 보행 {MIN}분 · 착의 현실값(머리 맨살 · 몸통 0.45 clo)")
print(f"냉각 입력 — 해당 분절 공기 −{DT} ℃ · 풍속 +{DVA} m/s\n")
print(f"{'구성':<18}{'A_cool':>9}{'ΔT_part':>10}{'Q_local':>10}{'ΔQ_body':>10}"
      f"{'① ℃/m²':>10}{'② ℃/W':>9}{'③ 전달률':>10}")
print("-" * 86)

rows = []
for lab, cool in CASES:
    r = run(cool)
    A = sum(BSA[s] for s in cool)
    dT = np.mean([r['tsk'][s] - b['tsk'][s] for s in cool])
    Q = sum(r['loc'][s] - b['loc'][s] for s in cool)
    dB = r['thl'] - b['thl']
    e1 = dT / A
    e2 = dT / Q if Q != 0 else float('nan')
    e3 = dB / Q if Q != 0 else float('nan')
    print(f"{lab:<18}{A:>8.3f}㎡{dT:>+9.2f}℃{Q:>+9.1f}W{dB:>+9.1f}W{e1:>+9.1f}{e2:>+8.3f}{e3:>+9.2f}")
    rows.append(dict(case=lab, segs=cool, a_cool_m2=round(A, 3), d_part_c=round(dT, 2),
                     q_local_w=round(Q, 1), d_body_w=round(dB, 1),
                     c_per_m2=round(e1, 1), c_per_w=round(e2, 3), transfer=round(e3, 2)))

print("\n읽는 법")
print("  ① 면적당 체감 — 같은 넓이를 덮었을 때 그 부위가 얼마나 내려가나. 제품 크기 대비 체감.")
print("  ② 열당 체감   — 몸에서 1 W 를 뽑을 때 그 부위가 얼마나 내려가나. 냉각기 용량 대비 체감.")
print("  ③ 방열 전달률 — 뽑아낸 열 1 W 가 전신 방열을 얼마나 바꾸나.")
print("     1 에 가까우면 뽑은 만큼 몸이 열을 버리고, 음수면 뽑을수록 오히려 덜 버린다(발한 억제).")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(definitions=dict(
                 A_cool="냉각을 건 분절들의 체표면적 합 (m²)",
                 Q_local="냉각을 건 분절에서 더 빠져나간 열 = Δ(현열+증발) (W)",
                 dT_part="그 부위 피부온 하강 (℃)",
                 dQ_body="전신 피부 방열 변화 (W)",
                 c_per_m2="ΔT_part / A_cool", c_per_w="ΔT_part / Q_local",
                 transfer="ΔQ_body / Q_local"),
               setup=dict(outdoor=OUT, minutes=MIN, dt_air_c=-DT, dva_ms=DVA,
                          clo="현실 착의 — 머리·목·팔 0, 몸통 0.45, 어깨·허벅지 0.35"),
               bsa_m2={s: round(BSA[s], 4) for s in SEG},
               baseline=dict(thl=round(b['thl'], 1)), rows=rows),
          open(os.path.join(root, 'results', 'efficiency.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/efficiency.json")
