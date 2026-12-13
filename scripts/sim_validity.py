"""시뮬레이션 결과 타당성 점검 (JOS-3)

A. 시간 간격    : 1분(기본) vs 10초 간격으로 같은 결과가 나오는가
B. Q4 민감도    : 냉각 크기 · 외기 · 습도 · 피험체 · 기준선 · 시간을 바꿔도
                 ① 1 W당 전신 방열 효과가 머리에서 가장 음수인가  ② 머리 피부온을 낮추는 것이 머리 냉각뿐인가
C. Q5 크기 의존  : 송풍 · 냉풍 · 차양의 강도를 바꾸면 "머리에는 송풍이 가장 효과적" 이 유지되는가
D. Q6 민감도    : 외기 30 · 33 · 36 ℃ 에서 "에너지는 자동화가, 피크는 예측이 줄임" 이 유지되는가
"""
import jos3, numpy as np, json

BODY = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand','RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
PARTS = ['Head', 'Neck', 'Chest', 'Back', 'Pelvis', 'LThigh']
KO = {'Head': '머리', 'Neck': '목', 'Chest': '가슴', 'Back': '등', 'Pelvis': '골반', 'LThigh': '허벅지'}

def model(sub):
    m = jos3.JOS3(**sub)
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    return m

def walk(cool=None, k=1.0, ta=33.0, rh=60.0, sub=None, minutes=20, bare=None, dt=60, dta=-6.0, dtr=-6.0, dva=1.2):
    sub = sub or dict(height=1.72, weight=68, age=25, sex='male')
    m = model(sub)
    a = np.full(17, ta); r = np.full(17, ta); v = np.full(17, 0.3); c = np.full(17, 0.3)
    for i in ([bare] if bare is not None else []): c[i] = 0.0
    if cool is not None:
        c[cool] = 0.0; a[cool] += dta * k; r[cool] += dtr * k; v[cool] += dva * k
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = a, r, rh, v, c, 2.3
    m.simulate(int(minutes * 60 / dt), dt, output=True)
    d = m.dict_results()
    return {'thl': np.array([d[f'THLsk{b}'][-1] for b in BODY]), 'tsk_head': d['TskHead'][-1], 'tcr': d['TcrHead'][-1], 'tsk_mean': d['TskMean'][-1]}

out = {}
# ── A. 시간 간격 ──
A = {}
for dt in (60, 10):
    b, h = walk(dt=dt), walk(cool=0, dt=dt)
    A[f'{dt}s'] = dict(head_whole_body_W=round(float(h['thl'].sum() - b['thl'].sum()), 2), head_skin_C=round(float(h['tsk_head'] - b['tsk_head']), 2))
print("=== A. 시간 간격 (머리 냉각: 전신 방열 변화 · 머리 피부온 변화) ===")
for k, v in A.items(): print(f"  {k:>4}: {v['head_whole_body_W']:+.2f} W · {v['head_skin_C']:+.2f} ℃")
out['A_timestep'] = A
b0 = walk(); print(f"  기준선 타당성: 머리 피부온 {b0['tsk_head']:.2f} ℃ · 평균 피부온 {b0['tsk_mean']:.2f} ℃ · 머리 심부 {b0['tcr']:.2f} ℃")
out['A_baseline'] = dict(head_skin=round(float(b0['tsk_head']), 2), mean_skin=round(float(b0['tsk_mean']), 2), core=round(float(b0['tcr']), 2))

# ── B. Q4 민감도 ──
SCEN = {'기본': {}, '냉각 ×0.5': dict(k=0.5), '냉각 ×1.5': dict(k=1.5), '외기 30 ℃': dict(ta=30.0), '외기 36 ℃': dict(ta=36.0),
        '습도 80 %': dict(rh=80.0), '여성 160 cm 55 kg': dict(sub=dict(height=1.60, weight=55, age=25, sex='female')),
        '남성 60세': dict(sub=dict(height=1.72, weight=68, age=60, sex='male')), '10분': dict(minutes=10), '40분': dict(minutes=40),
        '맨살 기준선': dict(bare=True)}
B = {}
print("\n=== B. Q4 민감도 — 1 W당 전신 방열 (머리 · 최저 다른 부위) · 머리 피부온 (머리 냉각 · 최대 다른 부위) ===")
for name, kw in SCEN.items():
    kw = dict(kw); bare = kw.pop('bare', False); perw, head_eff = {}, {}
    for p in PARTS:
        i = BODY.index(p)
        base = walk(bare=i if bare else None, **kw); c = walk(cool=i, **kw)
        local = c['thl'][i] - base['thl'][i]
        perw[p] = (c['thl'].sum() - base['thl'].sum()) / local if local > 0 else float('nan')
        head_eff[p] = c['tsk_head'] - base['tsk_head']
    others = {p: v for p, v in perw.items() if p != 'Head'}
    om = min(others, key=others.get); oh = min((p for p in PARTS if p != 'Head'), key=lambda p: head_eff[p])
    ok1 = perw['Head'] < min(others.values()); ok2 = head_eff['Head'] < -0.3 and max(abs(head_eff[p]) for p in PARTS if p != 'Head') < 0.1
    B[name] = dict(head_per_w=round(float(perw['Head']), 2), lowest_other=f"{KO[om]} {others[om]:+.2f}", head_skin_head_cool=round(float(head_eff['Head']), 2),
                   max_other_head_skin=round(float(max(abs(head_eff[p]) for p in PARTS if p != 'Head')), 2), q4a_holds=bool(ok1), q4b_holds=bool(ok2))
    print(f"  {name:<16} 머리 {perw['Head']:+.2f} · {KO[om]} {others[om]:+.2f} {'✓' if ok1 else '✗'}   |   머리 냉각 {head_eff['Head']:+.2f} ℃ · 다른 부위 최대 ±{B[name]['max_other_head_skin']:.2f} ℃ {'✓' if ok2 else '✗'}")
out['B_q4_sensitivity'] = B

# ── C. Q5 강도 의존 ──
C = {}
print("\n=== C. Q5 — 머리 단일 방식의 강도별 머리 피부온 변화 ===")
base = walk(bare=0)
for name, grid in [('송풍 (m/s)', [('+0.6', dict(dta=0, dtr=0, dva=0.6)), ('+1.2', dict(dta=0, dtr=0, dva=1.2)), ('+2.0', dict(dta=0, dtr=0, dva=2.0))]),
                   ('냉풍 (℃)', [('−3', dict(dta=-3, dtr=0, dva=0)), ('−6', dict(dta=-6, dtr=0, dva=0)), ('−9', dict(dta=-9, dtr=0, dva=0))]),
                   ('차양 (℃)', [('−3', dict(dta=0, dtr=-3, dva=0)), ('−6', dict(dta=0, dtr=-6, dva=0)), ('−9', dict(dta=0, dtr=-9, dva=0))])]:
    C[name] = {lab: round(float(walk(cool=0, **kw)['tsk_head'] - base['tsk_head']), 2) for lab, kw in grid}
    print(f"  {name:<10} " + " · ".join(f"{lab}: {v:+.2f} ℃" for lab, v in C[name].items()))
# 조합 효과가 강도와 무관하게 유지되는가 (냉풍 + 송풍 vs 단독 합)
CS = {}
for k in (0.5, 1.0, 1.5):
    f = walk(cool=0, dta=-6 * k, dtr=0, dva=0)['tsk_head'] - base['tsk_head']; w = walk(cool=0, dta=0, dtr=0, dva=1.2 * k)['tsk_head'] - base['tsk_head']
    both = walk(cool=0, dta=-6 * k, dtr=0, dva=1.2 * k)['tsk_head'] - base['tsk_head']
    CS[f'x{k}'] = dict(single_sum=round(float(f + w), 2), combined=round(float(both), 2), ratio=round(float(both / (f + w)), 2))
    print(f"  조합 ×{k}: 냉풍+송풍 {both:+.2f} ℃ vs 단독 합 {f + w:+.2f} ℃ → {both / (f + w):.1f}배")
C['combination'] = CS
out['C_q5_magnitude'] = C

# ── D. Q6 민감도 (sim_ladder.py 와 같은 정책 · 같은 보정 방식) ──
IN_PRE, OUT, IN_POST = 5, 11, 9; TOTAL = IN_PRE + OUT + IN_POST; P_MAX = 5.5
def ladder(t_out):
    def step(m, t, u):
        o = IN_PRE <= t < IN_PRE + OUT; tb = t_out if o else 26.0
        a = np.full(17, tb); r = np.full(17, tb); v = np.full(17, 0.3 if o else 0.1); c = np.full(17, 0.3); c[0] = 0.0
        a[0] -= 6.0 * u; r[0] -= 6.0 * u; v[0] += 1.2 * u
        m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = a, r, 60.0 if o else 50.0, v, c, 2.3 if o else 1.2
        m.simulate(1, 60, output=True); return m.Tsk[0]
    def run(pol):
        m = model(dict(height=1.72, weight=68, age=25, sex='male')); cur = m.Tsk[0]; ts, us, st = [], [], {'on': False}
        for t in range(TOTAL): u = pol(t, cur, st); cur = step(m, t, u); ts.append(cur); us.append(u)
        us = np.array(us); return dict(energy=us.sum() * P_MAX / 60, peak=us.max() * P_MAX, mean=float(np.mean(ts)))
    def pred(t, tsk, s):
        if IN_PRE - 3 <= t < IN_PRE: return 0.55
        if IN_PRE <= t < IN_PRE + OUT - 2: return float(np.clip(0.9 * (tsk - 33.3), 0, 1))
        return 0.0
    P = run(pred); target = P['mean']
    def tune(make, lo, hi, up):
        for _ in range(14):
            mid = (lo + hi) / 2; r = run(make(mid))
            if (r['mean'] > target) == up: lo = mid
            else: hi = mid
        return run(make((lo + hi) / 2))
    M = tune(lambda u: (lambda t, tsk, s: u if IN_PRE <= t < IN_PRE + OUT else 0.0), 0.0, 1.0, True)
    def mk(c):
        def f(t, tsk, s):
            if tsk > c + 0.3: s['on'] = True
            elif tsk < c - 0.3: s['on'] = False
            return 1.0 if s['on'] else 0.0
        return f
    R = tune(mk, 33.0, 35.6, False)
    return M, R, P
D = {}
print("\n=== D. Q6 민감도 — 같은 평균 머리 피부온에서 에너지 (Wh) · 피크 (W) ===")
for t_out in (30.0, 33.0, 36.0):
    M, R, P = ladder(t_out)
    ok_e = R['energy'] < M['energy']; ok_p = P['peak'] < R['peak']; ok_cost = P['energy'] > R['energy']
    D[f'{t_out:.0f}'] = dict(manual=[round(M['energy'], 3), round(M['peak'], 2)], reactive=[round(R['energy'], 3), round(R['peak'], 2)],
                             predictive=[round(P['energy'], 3), round(P['peak'], 2)], automation_saves=bool(ok_e), prediction_lowers_peak=bool(ok_p), prediction_costs_energy=bool(ok_cost))
    print(f"  외기 {t_out:.0f} ℃  수동 {M['energy']:.3f}/{M['peak']:.1f} · 반응형 {R['energy']:.3f}/{R['peak']:.1f} · 예측형 {P['energy']:.3f}/{P['peak']:.1f}"
          f"   자동화 절약 {'✓' if ok_e else '✗'} · 예측 피크↓ {'✓' if ok_p else '✗'} · 예측 에너지↑ {'✓' if ok_cost else '✗'}")
out['D_q6_sensitivity'] = D
json.dump(out, open('results/validity.json', 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/validity.json")
