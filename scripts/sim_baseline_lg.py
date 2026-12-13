"""LG Plate 를 기준선으로 두고, 그 위에 무엇을 더하면 얼마나 더 식는가.

지금까지의 표는 전부 '맨살'이 기준선이었음. LG 입장에서는 이미 만든 넥밴드가 기준선이므로
'그 위에 무엇을 더하느냐'가 실제 질문임. 이 스크립트가 그 질문에 답함.

LG Plate 모델링 — JOS-3 에는 접촉 전도 입력이 없음. 차가운 판이 피부에 닿는 것을
'닿은 면적만큼 국소 작용온도를 낮추는 것'으로 근사함:
    피복률 f = 접촉면적 / 분절 체표면적
    ΔTa = ΔTr = -PLATE_DT * f
판 표면온도는 Sony REON POCKET 5 공개 스펙(냉감 26.9 ~ 29.9 ℃)을 참고해
피부(약 34 ℃) 대비 -6 ℃ 로 둠. 이 근사가 이 스크립트의 가장 큰 가정임.

출력: results/baseline_lg.json · 로그는 stdout
"""
import json, os
import numpy as np
import jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}

PLATE_AREA = 2475e-6     # m^2 — LG PoC Plate 2,475 mm^2
PLATE_DT   = 6.0         # ℃ — 판 표면이 피부보다 낮은 정도 (가정)
OUT_T, OUT_RH, OUT_VA, OUT_CLO, OUT_PAR = 33.0, 60.0, 0.3, 0.3, 2.3
MINUTES = 20


def run(mods):
    """mods: {segment: dict(dta=, dtr=, dva=, clo=)} — 기준 실외 조건에 얹는 변화량."""
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT_T); tr = np.full(17, OUT_T)
    va = np.full(17, OUT_VA); clo = np.full(17, OUT_CLO)
    for seg, d in mods.items():
        i = IX[seg]
        ta[i] += d.get('dta', 0.0); tr[i] += d.get('dtr', 0.0)
        va[i] += d.get('dva', 0.0)
        if 'clo' in d:
            clo[i] = d['clo']
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT_RH, va, clo, OUT_PAR
    m.simulate(MINUTES, 60, output=True)
    d = m.dict_results()
    tsk = np.array([d[f'TskMean'][-1]])
    head = d['TskHead'][-1]; neck = d['TskNeck'][-1]
    # 전신 피부 방열 = 현열 + 증발, 17분절 합
    thl = sum(d[f'THLsk{s}'][-1] for s in SEG)
    return dict(head=head, neck=neck, mean=float(tsk[0]), thl=thl)


def plate(seg):
    """LG Plate 를 해당 분절에 붙였을 때의 근사 — 피복률만큼 국소 온도를 낮춤."""
    m0 = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    f = PLATE_AREA / m0.BSA[IX[seg]]
    return dict(dta=-PLATE_DT * f, dtr=-PLATE_DT * f), f


BARE = run({})
p_neck, f_neck = plate('Neck')
p_head, f_head = plate('Head')

CASES = [
    ("기준선 — 아무것도 안 함",                 {}),
    ("LG Plate 만 (목, 접촉 25 cm²)",          {'Neck': p_neck}),
    ("+ 송풍 (목, 국소 +1.2 m/s)",             {'Neck': {**p_neck, 'dva': 1.2}}),
    ("+ 송풍 (머리, 국소 +1.2 m/s)",           {'Neck': p_neck, 'Head': {'dva': 1.2}}),
    ("+ 차양 (머리, 복사 −6 ℃)",                {'Neck': p_neck, 'Head': {'dtr': -6.0}}),
    ("+ 송풍 + 차양 (머리)",                    {'Neck': p_neck, 'Head': {'dva': 1.2, 'dtr': -6.0}}),
    ("+ 냉풍 (머리, 공기 −6 ℃)",                {'Neck': p_neck, 'Head': {'dta': -6.0}}),
    ("+ 냉풍 + 송풍 (머리)",                    {'Neck': p_neck, 'Head': {'dta': -6.0, 'dva': 1.2}}),
    ("+ 송풍 (머리, 맨살)",                      {'Neck': p_neck, 'Head': {'dva': 1.2, 'clo': 0.0}}),
    ("+ 송풍 + 차양 (머리, 맨살)",                {'Neck': p_neck, 'Head': {'dva': 1.2, 'dtr': -6.0, 'clo': 0.0}}),
    ("+ 냉풍 + 송풍 (머리, 맨살)",                {'Neck': p_neck, 'Head': {'dta': -6.0, 'dva': 1.2, 'clo': 0.0}}),
    ("[참고] Plate 를 머리에 (접촉 25 cm²)",     {'Head': p_head}),
    ("[참고] Plate 면적 4배 (목, 100 cm²)",     {'Neck': {'dta': -PLATE_DT * f_neck * 4,
                                                        'dtr': -PLATE_DT * f_neck * 4}}),
]

print(f"피복률 — 목 {f_neck*100:.1f} % (접촉 {PLATE_AREA*1e4:.1f} cm² / 분절 {1/f_neck*PLATE_AREA*1e4:.0f} cm²)"
      f" · 머리 {f_head*100:.1f} %")
print(f"기준 실외 {OUT_T} ℃ · RH {OUT_RH} % · 풍속 {OUT_VA} m/s · 착의 {OUT_CLO} clo · 보행 PAR {OUT_PAR} · {MINUTES}분\n")

base = run({})
lg = run({'Neck': p_neck})
print(f"{'조건':<34}{'머리 피부온':>11}{'목 피부온':>11}{'전신 방열':>11}   {'LG 대비 머리':>12}{'LG 대비 방열':>12}")
rows = []
for lab, mods in CASES:
    r = run(mods)
    d_head_lg = r['head'] - lg['head']
    d_thl_lg = r['thl'] - lg['thl']
    print(f"{lab:<34}{r['head']:>10.2f}℃{r['neck']:>10.2f}℃{r['thl']:>9.1f}W   "
          f"{d_head_lg:>+11.2f}℃{d_thl_lg:>+11.1f}W")
    rows.append(dict(case=lab, head=round(r['head'], 2), neck=round(r['neck'], 2),
                     thl=round(r['thl'], 1), d_head_vs_lg=round(d_head_lg, 2),
                     d_thl_vs_lg=round(d_thl_lg, 1),
                     d_head_vs_bare=round(r['head'] - base['head'], 2),
                     d_neck_vs_bare=round(r['neck'] - base['neck'], 2)))

print(f"\nLG Plate 단독 효과 (아무것도 안 함 대비) — 머리 {lg['head']-base['head']:+.2f} ℃ · "
      f"목 {lg['neck']-base['neck']:+.2f} ℃ · 전신 방열 {lg['thl']-base['thl']:+.1f} W")

out = os.path.join(os.path.dirname(__file__), '..', 'results', 'baseline_lg.json')
json.dump(dict(assumptions=dict(plate_area_m2=PLATE_AREA, plate_dt_c=PLATE_DT,
                                coverage_neck=round(f_neck, 4), coverage_head=round(f_head, 4),
                                outdoor=dict(ta=OUT_T, rh=OUT_RH, va=OUT_VA, clo=OUT_CLO,
                                             par=OUT_PAR, minutes=MINUTES)),
               bare=dict(head=round(base['head'], 2), neck=round(base['neck'], 2),
                         thl=round(base['thl'], 1)),
               lg_plate=dict(head=round(lg['head'], 2), neck=round(lg['neck'], 2),
                             thl=round(lg['thl'], 1)),
               rows=rows),
          open(out, 'w'), ensure_ascii=False, indent=1)
print("저장:", out)
