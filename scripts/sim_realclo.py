"""현실적 착의로 머리 vs 조끼 재비교 — 헤드셋 복귀 검토용.

지금까지의 비교(sim_bodymap.py · sim_vest.py)는 전 분절에 0.3 clo 를 똑같이 입혔다.
그런데 머리는 실제로 맨살(0 clo)이고 등 · 가슴은 옷 안(0.45 clo)이다. 옷은 냉각을 막으므로
균일 착의 가정은 **머리에 불리하고 조끼에 유리**하다. 그 편향을 걷어내고 다시 센다.

여름 보행 복장 (반팔 셔츠 + 반바지 가정):
  머리 · 목 · 팔 · 손 0 clo | 어깨 0.35 | 가슴 · 등 · 골반 0.45 | 허벅지 0.35 | 종아리 0 | 발 0.2
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}

CLO_REAL = np.array([0.0, 0.0, 0.45, 0.45, 0.45,
                     0.35, 0.0, 0.0, 0.35, 0.0, 0.0,
                     0.35, 0.0, 0.2, 0.35, 0.0, 0.2])
CLO_FLAT = np.full(17, 0.3)
OUT = dict(ta=33.0, rh=60.0, va=0.3, par=2.3)
DT, DVA, MIN = 6.0, 1.2, 20


def run(clo_base, cool=()):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, clo_base + 0.1, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va']); clo = clo_base.copy()
    for s in cool:
        ta[IX[s]] -= DT; va[IX[s]] += DVA
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, clo, OUT['par']
    m.simulate(MIN, 60, output=True)
    d = m.dict_results()
    return dict(tsk={s: float(d[f'Tsk{s}'][-1]) for s in SEG},
                thl=sum(d[f'THLsk{s}'][-1] for s in SEG),
                sweat=sum(d[f'Esweat{s}'][-1] for s in SEG),
                mean=float(d['TskMean'][-1]))


CASES = [("머리 냉풍 + 송풍 (헤드셋)", ['Head'], 'Head'),
         ("머리 + 목 (헤드셋 + 넥밴드)", ['Head', 'Neck'], 'Head'),
         ("목만 (LG 현행 위치)", ['Neck'], 'Neck'),
         ("등 + 가슴 (조끼)", ['Back', 'Chest'], 'Back')]

out = {}
for tag, clo in [("균일 0.3 clo (지금까지의 비교)", CLO_FLAT),
                 ("현실 착의 (머리 맨살 · 몸통 0.45)", CLO_REAL)]:
    base = run(clo)
    print(f"\n=== {tag} ===")
    print(f"기준선 — 머리 {base['tsk']['Head']:.2f} · 등 {base['tsk']['Back']:.2f} ℃ · "
          f"전신 방열 {base['thl']:.1f} W · 발한 {base['sweat']:.1f} W")
    print(f"{'구성':<26}{'그 부위 하강':>13}{'전신 평균':>11}{'전신 방열':>11}{'발한':>10}")
    rows = []
    for lab, cool, track in CASES:
        r = run(clo, cool)
        d_part = r['tsk'][track] - base['tsk'][track]
        print(f"{lab:<26}{d_part:>+12.2f}℃{r['mean']-base['mean']:>+10.2f}℃"
              f"{r['thl']-base['thl']:>+10.1f}W{r['sweat']-base['sweat']:>+9.1f}W")
        rows.append(dict(case=lab, track=track, d_part=round(d_part, 2),
                         d_mean=round(r['mean'] - base['mean'], 2),
                         d_thl=round(r['thl'] - base['thl'], 1),
                         d_sweat=round(r['sweat'] - base['sweat'], 1)))
    out[tag] = dict(baseline=dict(head=round(base['tsk']['Head'], 2), back=round(base['tsk']['Back'], 2),
                                  thl=round(base['thl'], 1), sweat=round(base['sweat'], 1)), rows=rows)

f = out["균일 0.3 clo (지금까지의 비교)"]['rows']
r = out["현실 착의 (머리 맨살 · 몸통 0.45)"]['rows']
print("\n=== 착의 가정을 바꾸면 순위가 바뀌는가 ===")
print(f"{'구성':<26}{'균일 0.3':>11}{'현실 착의':>11}{'차이':>10}")
for a, b in zip(f, r):
    print(f"{a['case']:<26}{a['d_part']:>+10.2f}℃{b['d_part']:>+10.2f}℃{b['d_part']-a['d_part']:>+9.2f}")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(clo_real=CLO_REAL.tolist(), seg=SEG, setup=dict(outdoor=OUT, minutes=MIN),
               results=out),
          open(os.path.join(root, 'results', 'realclo.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/realclo.json")
