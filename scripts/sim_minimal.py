"""LG 현행 넥밴드를 최소로 바꾸는 방안들 — 조끼로 가기 전에 따져볼 것.

질문 셋에 답한다.
 ① 넥밴드에 송풍만 더하면? (부품 1개 추가)
 ② 넥밴드에서 등까지 전도를 끌고 가면? (열적으로 가능한가가 먼저)
 ③ 헤드셋으로 되돌아가면?
전도는 sim_contact.py 와 같은 접촉열전달 모델 (등가 작용온도 반복 계산) 을 쓴다.
발한량도 같이 낸다 — '열을 더 버리는가' 와 '덜 젖는가' 는 다른 목표이기 때문.
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}
OUT = dict(ta=33.0, rh=60.0, va=0.3, clo=0.3, par=2.3)
MIN = 20
T_PLATE = 28.0
_m0 = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
BSA = {s: _m0.BSA[IX[s]] for s in SEG}


def run(dTa=None, dVa=None):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va']); clo = np.full(17, OUT['clo'])
    for seg, d in (dTa or {}).items():
        ta[IX[seg]] += d                      # 냉풍·등가전도는 공기만 (복사는 건드리지 않음)
    for seg, d in (dVa or {}).items():
        va[IX[seg]] += d
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, clo, OUT['par']
    m.simulate(MIN, 60, output=True)
    return m.dict_results()


def totals(d):
    return dict(thl=sum(d[f'THLsk{s}'][-1] for s in SEG),
                sweat=sum(d[f'Esweat{s}'][-1] for s in SEG),
                tsk_mean=float(d['TskMean'][-1]),
                neck=float(d['TskNeck'][-1]), back=float(d['TskBack'][-1]),
                head=float(d['TskHead'][-1]))


base = run(); B = totals(base)
# 각 분절의 유효 열저항 (기준선에서 역산)
Rth = {}
for s in SEG:
    shl = base[f'SHLsk{s}'][-1]
    Rth[s] = ((base[f'Tsk{s}'][-1] - OUT['ta']) * BSA[s] / shl) if shl > 0 else 0.2


def solve(cond=(), air=(), vent=(), iters=4):
    """cond: (분절, 접촉면적 cm², h_c) · air: (분절, 공기 ΔT) · vent: (분절, 풍속 Δ)"""
    dTa = {s: dt for s, dt in air}
    dVa = {s: dv for s, dv in vent}
    tsk = {s: base[f'Tsk{s}'][-1] for s, _, _ in cond}
    d = base
    for _ in range(iters):
        for s, a_cm2, h in cond:
            A_c = a_cm2 * 1e-4; A = BSA[s]; f = min(A_c / A, 1.0)
            amb = OUT['ta'] + dict(air).get(s, 0.0)
            q = (1 - f) * (tsk[s] - amb) / Rth[s] * A + h * A_c * (tsk[s] - T_PLATE)
            dTa[s] = (tsk[s] - q * Rth[s] / A) - OUT['ta']
        d = run(dTa, dVa)
        for s, _, _ in cond:
            tsk[s] = d[f'Tsk{s}'][-1]
    return totals(d)


H = 50   # 접촉열전달계수 기본값 (옷 너머~맨살 느슨). 20/150 은 아래에서 따로 스윕
CASES = [
    ("① 현행 LG 넥밴드 (목 25 cm² 전도)",        dict(cond=[('Neck', 24.75, H)]),                                    "0 — 현행"),
    ("② 넥밴드 + 송풍 (목)",                    dict(cond=[('Neck', 24.75, H)], vent=[('Neck', 1.2)]),              "블로워 1"),
    ("③ 넥밴드 + 냉풍 + 송풍 (목)",              dict(cond=[('Neck', 24.75, H)], air=[('Neck', -6.)], vent=[('Neck', 1.2)]), "블로워 1 + 덕트"),
    ("④ 넥밴드 연장 — 목 25 + 등 100 cm² 전도",  dict(cond=[('Neck', 24.75, H), ('Back', 100, H)]),                  "열수송 경로 + 패드"),
    ("⑤ 넥밴드 연장 — 목 25 + 등 200 cm² 전도",  dict(cond=[('Neck', 24.75, H), ('Back', 200, H)]),                  "열수송 경로 + 패드"),
    ("⑥ ⑤ + 등 송풍",                          dict(cond=[('Neck', 24.75, H), ('Back', 200, H)], vent=[('Back', 1.2)]), "경로 + 패드 + 블로워"),
    ("⑦ 헤드셋 — 머리 냉풍 + 송풍",              dict(air=[('Head', -6.)], vent=[('Head', 1.2)]),                    "신규 폼팩터"),
    ("⑧ 조끼 — 등·가슴 냉풍 + 송풍",             dict(air=[('Back', -6.), ('Chest', -6.)], vent=[('Back', 1.2), ('Chest', 1.2)]), "신규 폼팩터"),
    ("⑨ 조끼 — 등·가슴 전도 200 cm² + 송풍",     dict(cond=[('Back', 200, H), ('Chest', 200, H)], vent=[('Back', 1.2), ('Chest', 1.2)]), "신규 폼팩터"),
]

print(f"기준선 (아무것도 안 함) — 목 {B['neck']:.2f} ℃ · 등 {B['back']:.2f} ℃ · 머리 {B['head']:.2f} ℃")
print(f"  전신 평균 피부온 {B['tsk_mean']:.2f} ℃ · 전신 방열 {B['thl']:.1f} W · 발한 {B['sweat']:.1f} W")
print(f"실외 {OUT['ta']} ℃ · RH {OUT['rh']} % · 보행 PAR {OUT['par']} · 착의 {OUT['clo']} clo · {MIN}분 · 냉각판 {T_PLATE} ℃ · h_c {H} W/㎡K\n")
print(f"{'방안':<34}{'목':>8}{'등':>8}{'머리':>8}{'전신평균':>10}{'전신방열':>10}{'발한':>10}   추가 부품")
print("-" * 118)

rows = []
for lab, kw, parts in CASES:
    r = solve(**kw)
    print(f"{lab:<34}{r['neck']-B['neck']:>+7.2f}℃{r['back']-B['back']:>+7.2f}℃{r['head']-B['head']:>+7.2f}℃"
          f"{r['tsk_mean']-B['tsk_mean']:>+9.2f}℃{r['thl']-B['thl']:>+9.1f}W{r['sweat']-B['sweat']:>+9.1f}W   {parts}")
    rows.append(dict(case=lab, parts=parts,
                     d_neck=round(r['neck'] - B['neck'], 2), d_back=round(r['back'] - B['back'], 2),
                     d_head=round(r['head'] - B['head'], 2),
                     d_tsk_mean=round(r['tsk_mean'] - B['tsk_mean'], 2),
                     d_thl=round(r['thl'] - B['thl'], 1), d_sweat=round(r['sweat'] - B['sweat'], 1)))

# ── 넥밴드 → 등 열수송 경로가 성립하는가 ──────────────────────────────
print("\n=== ④⑤ 의 전제: 목에서 등까지 열을 끌고 갈 수 있는가 ===")
L = 0.20          # 목 뒤 → 등 가운데 경로 길이 m
Wd, Th = 0.010, 0.0005   # 스트립 폭 10 mm · 두께 0.5 mm
A_x = Wd * Th
Q = 2.0           # 옮기려는 열 W (등 200 cm², h_c 50 에서 필요한 수준)
print(f"경로 {L*100:.0f} cm · 단면 {Wd*1000:.0f} × {Th*1000:.1f} mm = {A_x*1e6:.0f} mm² · 옮길 열 {Q:.1f} W")
print(f"{'열수송 수단':<30}{'유효 k (W/mK)':>14}{'열저항 (K/W)':>14}{'필요 온도차':>14}   판정")
for nm, k in [("구리 스트립", 400), ("그래파이트 시트", 1500),
              ("플렉시블 히트파이프 (하한)", 5000), ("플렉시블 히트파이프 (상한)", 40000)]:
    R = L / (k * A_x); dT = Q * R
    verdict = "불가 — 온도차가 비현실적" if dT > 20 else ("가능" if dT < 6 else "경계 — 설계 여유 없음")
    print(f"{nm:<30}{k:>14,}{R:>14.1f}{dT:>13.1f}℃   {verdict}")
print("  → 수동 전도(구리·그래파이트)로는 불가. 플렉시블 히트파이프를 쓰거나 등에 TEC 를 하나 더 달아야 함.")
print("    목을 굽히고 펴는 경로라 히트파이프는 굽힘 피로와 밀착 유지가 별도 과제임.")

# ── h_c 민감도 (④⑤ 결론이 접촉 가정에 얼마나 기대는가) ───────────────
print("\n=== ⑤ 의 h_c 민감도 (목 25 + 등 200 cm² 전도) ===")
print(f"{'h_c':>8}{'등 피부온':>12}{'전신 방열':>12}")
sens = []
for h in (20, 50, 100, 150):
    r = solve(cond=[('Neck', 24.75, h), ('Back', 200, h)])
    print(f"{h:>5} W/㎡K{r['back']-B['back']:>+11.2f}℃{r['thl']-B['thl']:>+11.1f}W")
    sens.append(dict(h_c=h, d_back=round(r['back'] - B['back'], 2), d_thl=round(r['thl'] - B['thl'], 1)))

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(setup=dict(outdoor=OUT, minutes=MIN, plate_c=T_PLATE, h_c_default=H),
               baseline=dict(neck=round(B['neck'], 2), back=round(B['back'], 2), head=round(B['head'], 2),
                             tsk_mean=round(B['tsk_mean'], 2), thl=round(B['thl'], 1), sweat=round(B['sweat'], 1)),
               cases=rows, h_c_sensitivity=sens,
               transport=dict(length_m=L, cross_section_mm2=A_x * 1e6, heat_w=Q)),
          open(os.path.join(root, 'results', 'minimal.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/minimal.json")
