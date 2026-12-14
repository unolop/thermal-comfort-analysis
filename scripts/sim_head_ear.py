# -*- coding: utf-8 -*-
"""머리 대 귀 — 전도 + 대류를 같이 걸고 여러 지표로 비교한다.

중대한 제약 — JOS-3 의 17분절에 '귀'가 없다. 귀는 Head 분절에 포함된다.
그래서 열적으로는 '귀 냉각 = 접촉 면적이 아주 좁은 머리 냉각'이다. 이 스크립트가
귀와 머리를 가르는 것은 ① 접촉 면적 ② 송풍이 닿는 범위뿐이고, 귓바퀴의 국소
체감이나 귀만의 피부온은 이 모델로 알 수 없다. 센싱 품질 · 착용성은 문헌과
우리 판단이지 시뮬레이션 결과가 아니다.

전도 — Q = h_c · A_c · (T_sk − T_plate) 를 등가 작용온도로 변환 (sim_contact.py 와 동일)
대류 — Va 를 그 분절에만 올린다. JOS-3 의 실제 입력이라 변환이 필요 없다.
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}

# ───────── 조건 (전부 명시된 가정) ─────────
OUT = dict(ta=33.0, rh=60.0, va=0.3, par=2.3)   # 외기 33 ℃ · 습도 60 % · 보행
MIN = 20                                         # 보행 20분
T_PLATE = 28.0        # 냉각판 표면 — Sony REON POCKET 5 공개 스펙 26.9~29.9 ℃ 중간
H_C = 100.0           # 접촉열전달계수 W/㎡K — 맨살 밀착. 머리·귀는 옷이 없다
COP = 3.07            # TEC1-12706, 냉각판 28 ℃ / 방열측 40 ℃ (sim_tec.py)
FAN_W = 0.35          # 소형 송풍기 1개 — 가정, 품번 미확정
# 현실적 착의 — 머리 · 목 · 팔 · 손은 맨살
CLO = [0, 0, .45, .45, .45, .35, 0, 0, .35, 0, 0, .35, 0, .2, .35, 0, .2]

_m0 = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
BSA = {s: _m0.BSA[IX[s]] for s in SEG}

def run(dTa=None, dVa=None):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.5, 1.2
    m.simulate(15, 60, output=False)                       # 실내 15분 적응
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va']); clo = np.array(CLO, dtype=float)
    for d, arr in ((dTa, ta), (dVa, va)):
        if d:
            for seg, v in d.items():
                arr[IX[seg]] = arr[IX[seg]] + v if arr is ta else v
    if dTa:
        for seg, v in dTa.items(): tr[IX[seg]] += v        # 복사는 전도판과 함께 움직임
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, clo, OUT['par']
    m.simulate(MIN, 60, output=True)
    return m.dict_results()

def metrics(d):
    tsk = {s: d[f'Tsk{s}'][-1] for s in SEG}
    mean = sum(tsk[s] * BSA[s] for s in SEG) / sum(BSA.values())
    thl = sum(d[f'THLsk{s}'][-1] for s in SEG)
    dry = sum(d[f'SHLsk{s}'][-1] for s in SEG)          # 건열 방열 (전도·대류·복사)
    evap = sum(d[f'Esk{s}'][-1] for s in SEG)           # 증발 방열 (실제 증발한 분)
    swt = sum(d[f'Esweat{s}'][-1] for s in SEG)         # 발한 요구량 (땀으로 내보내려 한 분)
    tcr = d['TcrHead'][-1] if 'TcrHead' in d else float('nan')
    return tsk, mean, thl, dry, evap, swt, tcr

def solve(seg, area_cm2, va_new, iters=4):
    """접촉 전도(등가 작용온도) + 대류(Va)를 함께 건다."""
    A_c = area_cm2 * 1e-4; A = BSA[seg]; f = min(A_c / A, 1.0)
    d = run(); tsk = d[f'Tsk{seg}'][-1]; shl = d[f'SHLsk{seg}'][-1]
    R = (tsk - OUT['ta']) * A / shl if shl > 0 else 0.2
    dT, q_cond = 0.0, 0.0
    dva = {seg: va_new} if va_new != OUT['va'] else None
    for _ in range(iters):
        q_amb = (1 - f) * (tsk - OUT['ta']) / R * A
        q_cond = H_C * A_c * (tsk - T_PLATE)
        dT = (tsk - (q_amb + q_cond) * R / A) - OUT['ta']
        d = run({seg: dT}, dva); tsk = d[f'Tsk{seg}'][-1]
    return d, q_cond, dT, f

base = run()
b_tsk, b_mean, b_thl, b_dry, b_evap, b_swt, b_tcr = metrics(base)
print(f"기준선 — 외기 {OUT['ta']} ℃ · 습도 {OUT['rh']} % · 보행 {MIN}분 · 현실적 착의")
print(f"  머리 피부온 {b_tsk['Head']:.2f} ℃ · 전신 평균 {b_mean:.2f} ℃ · 방열 {b_thl:.1f} W")
print(f"  그중 건열 {b_dry:.1f} W + 증발 {b_evap:.1f} W · 발한 요구량 {b_swt:.1f} W")
print(f"  접촉열전달계수 {H_C:.0f} W/㎡K (맨살 밀착) · 냉각판 {T_PLATE} ℃ · COP {COP} · 송풍기 {FAN_W} W\n")
print(f"  머리 분절 체표면적 {BSA['Head']*1e4:,.0f} ㎠ · 목 {BSA['Neck']*1e4:,.0f} ㎠\n")

CASES = [
    ("① 현행 넥밴드 (참조)",          'Neck', 24.75, 0.3, 0, "LG Plate 24.75 ㎠ · 송풍 없음"),
    ("② 이어폰 — 접촉만",             'Head',  4.0,  0.3, 0, "귓바퀴 오목부 + 외이도 약 4 ㎠"),
    ("③ 이어폰 + 귀 주변 송풍",        'Head',  4.0,  1.0, 1, "미니 송풍기 1개"),
    ("④ 헤드셋 밴드 접촉만",           'Head', 50.0,  0.3, 0, "측두부 밴드 + 이어컵 테두리"),
    ("⑤ 헤드셋 접촉 + 송풍",          'Head', 50.0,  1.5, 1, "밴드 전도 + 이마·두피 송풍"),
    ("⑥ 헤드셋 넓은 접촉 + 송풍",      'Head', 100.0, 1.5, 1, "접촉면 2배 — 무게·압박 증가"),
]

rows = []
print(f"{'구성':<24}{'면적':>7}{'Va':>6}{'국소Δ':>8}{'전신Δ':>8}{'건열Δ':>8}{'증발Δ':>8}{'총방열Δ':>9}{'발한요구Δ':>10}{'심부Δ':>8}{'전력':>8}")
print("-" * 112)
for name, seg, area, va, nfan, note in CASES:
    d, q_cond, dT, f = solve(seg, area, va)
    tsk, mean, thl, dry, evap, swt, tcr = metrics(d)
    p_tec = q_cond / COP
    p_tot = p_tec + nfan * FAN_W
    r = dict(name=name, seg=seg, area_cm2=area, va=va, fans=nfan, note=note,
             d_local=round(tsk[seg] - b_tsk[seg], 2),
             d_head=round(tsk['Head'] - b_tsk['Head'], 2),
             d_mean=round(mean - b_mean, 3),
             d_thl=round(thl - b_thl, 1),
             d_dry=round(dry - b_dry, 1), d_evap=round(evap - b_evap, 1),
             d_swt=round(swt - b_swt, 1), d_tcr=round(tcr - b_tcr, 3),
             q_cond_w=round(q_cond, 2), p_tec_w=round(p_tec, 2), p_total_w=round(p_tot, 2),
             dT_equiv=round(dT, 1), coverage=round(f, 3))
    rows.append(r)
    print(f"{name:<24}{area:>6.0f}㎠{va:>6.1f}{r['d_local']:>+8.2f}{r['d_mean']:>+8.3f}"
          f"{r['d_dry']:>+8.1f}{r['d_evap']:>+8.1f}{r['d_thl']:>+9.1f}{r['d_swt']:>+10.1f}{r['d_tcr']:>+8.3f}{p_tot:>7.2f}W")

print("\n주 — 국소Δ 는 그 분절(①은 목, 나머지는 머리)의 피부온 변화.")
print("     JOS-3 에 귀 분절이 없어 ②③은 '접촉 면적이 좁은 머리'로 계산된다.")
print("     총방열Δ = 건열Δ + 증발Δ. 양수면 몸이 열을 더 버린 것, 음수면 덜 버린 것.")
print("     발한요구Δ 는 체온조절계가 내보내려 한 땀(Esweat), 증발Δ 는 실제 증발한 분(Esk).")
print("     습도 60 % 라 둘이 다르다 — 요구해도 다 증발하지 못한다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(conditions=dict(OUT, minutes=MIN, h_c=H_C, t_plate=T_PLATE, cop=COP,
                               fan_w=FAN_W, clo=CLO),
               baseline=dict(tsk_head=round(b_tsk['Head'], 2), tsk_neck=round(b_tsk['Neck'], 2),
                             tsk_mean=round(b_mean, 2), thl=round(b_thl, 1), dry=round(b_dry, 1), evap=round(b_evap, 1),
                             sweat=round(b_swt, 1), tcr_head=round(b_tcr, 3)),
               bsa_cm2={s: round(BSA[s]*1e4) for s in SEG},
               limitation="JOS-3 에 귀 분절 없음 — 귀는 Head 에 포함. 접촉 면적 차이로만 구분됨",
               rows=rows),
          open(os.path.join(root, 'results', 'head_ear.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/head_ear.json")
