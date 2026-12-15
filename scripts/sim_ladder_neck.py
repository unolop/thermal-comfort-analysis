# -*- coding: utf-8 -*-
"""제어 단계별 소비 전력 — 넥밴드 · 전도 + 대류. sim_ladder_vest.py 의 조끼판을 옮긴 것.

조끼판과 다른 점 셋.
 ① 냉각 부위  등 + 가슴 → 목 1분절 (JOS-3 의 Neck, 체표면적 280 ㎠)
 ② 냉각 방식  냉풍 −6 ℃ → 전도(접촉판) + 대류(송풍). 냉풍은 근거 없는 −6 ℃ 였고
              접촉 면적을 다루지 못했다. 전도는 sim_head_ear.py 와 같은 등가 작용온도 역산.
 ③ 착의       전 분절 0.3 clo → 현실적 착의 (목·머리·팔·손은 맨살)

듀티 u 에 따라 열전소자 출력과 송풍이 함께 비례한다고 본다.
  전도  q = u · h_c · A_c · (Tsk − T_plate)
  대류  Va = Va_base + u · (Va_max − Va_base)
"""
import numpy as np, json, os
import jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}
COOLED = IX['Neck']; TRACK = IX['Neck']
CLO = [0, 0, .45, .45, .45, .35, 0, 0, .35, 0, 0, .35, 0, .2, .35, 0, .2]

IN_PRE, OUT_MIN, IN_POST = 5, 11, 9
T_IN, T_OUT, RH_IN, RH_OUT = 26.0, 33.0, 50.0, 60.0
TOTAL = IN_PRE + OUT_MIN + IN_POST
BATT_WH = 3.7
A_C = 24.75e-4          # LG Plate 24.75 ㎠
H_C = 100.0             # 접촉열전달계수 — 가정 (sim_head_ear.py 와 동일)
T_PLATE = 28.0          # 냉각판 표면
COP = 3.07              # TEC1-12706 (sim_tec.py)
FAN_W = 0.35            # 송풍기 — 가정
VA_MAX = 1.5

_m0 = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
A_SEG = _m0.BSA[COOLED]; F = min(A_C / A_SEG, 1.0)
R_TH = {}               # 환경별 유효 열저항, 첫 실행 때 채움

def env(t):
    return "out" if IN_PRE <= t < IN_PRE + OUT_MIN else "in"

def step(m, t, u):
    e = env(t)
    tb = T_OUT if e == "out" else T_IN
    rh = RH_OUT if e == "out" else RH_IN
    par = 2.3 if e == "out" else 1.2
    vb = 0.3 if e == "out" else 0.1
    ta = np.full(17, tb); tr = np.full(17, tb); va = np.full(17, vb)
    if u > 0:
        tsk = m.Tsk[COOLED]
        r = R_TH.get(e, 0.2)
        q_cond = u * H_C * A_C * max(tsk - T_PLATE, 0.0)
        q_amb = (1 - F) * (tsk - tb) / r * A_SEG
        ta[COOLED] = tsk - (q_amb + q_cond) * r / A_SEG
        tr[COOLED] = ta[COOLED]
        va[COOLED] = vb + u * (VA_MAX - vb)
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, rh, va, np.array(CLO, float), par
    m.simulate(1, 60, output=True)
    # 전력: 열전소자 흡열 / COP + 송풍기
    q = u * H_C * A_C * max(m.Tsk[COOLED] - T_PLATE, 0.0)
    return m.Tsk[COOLED], q / COP + u * FAN_W

def calibrate():
    """냉각 없이 돌려 환경별 유효 열저항 R 을 얻는다."""
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = T_IN, T_IN, RH_IN, 0.1, np.array(CLO, float), 1.2
    m.simulate(15, 60, output=True); d = m.dict_results()
    R_TH['in'] = (d['TskNeck'][-1] - T_IN) * A_SEG / d['SHLskNeck'][-1]
    m.Ta, m.Tr, m.RH, m.Va, m.PAR = T_OUT, T_OUT, RH_OUT, 0.3, 2.3
    m.simulate(11, 60, output=True); d = m.dict_results()
    R_TH['out'] = (d['TskNeck'][-1] - T_OUT) * A_SEG / d['SHLskNeck'][-1]
    print(f"유효 열저항 — 실내 {R_TH['in']:.4f} · 실외 {R_TH['out']:.4f} ㎡·K/W")
    return d['TskNeck'][-1]

def run(pol):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = T_IN, T_IN, RH_IN, 0.1, np.array(CLO, float), 1.2
    m.simulate(15, 60, output=False)
    tsk, us, ws = [], [], []; st = {"on": False}; cur = m.Tsk[COOLED]
    for t in range(TOTAL):
        u = pol(t, cur, st); cur, w = step(m, t, u)
        tsk.append(cur); us.append(u); ws.append(w)
    tsk = np.array(tsk); us = np.array(us); ws = np.array(ws)
    e = float(ws.sum() / 60)
    return dict(tsk=tsk, u=us, w=ws, energy=e, peak=float(ws.max()),
                mean_tsk=float(tsk.mean()), min_tsk=float(tsk.min()),
                disc=int((tsk > DISC).sum()), cold=int((tsk < T_FLOOR).sum()),
                commutes=(BATT_WH / e if e > 0 else float('inf')))

base_out = calibrate()
DISC = base_out - 0.15      # 불쾌 임계 — 냉각 없이 실외 11분 뒤 피부온 근처
T_FLOOR = base_out - 2.2    # 과냉 바닥
T_SET = base_out - 1.4
print(f"냉각 없이 실외 11분 목 피부온 {base_out:.2f} ℃ → 불쾌 {DISC:.2f} · 목표 {T_SET:.2f} · 과냉 바닥 {T_FLOOR:.2f}\n")

# ── 제어 정책 두 가지 ────────────────────────────────────────
# 비교 기준은 '같은 평균 목 피부온'. 수동을 먼저 목표 피부온에 맞추고,
# 반응형을 거기에 맞춘 뒤 전력·피크·과냉을 비교한다.

def mk_manual(u):
    return lambda t, tsk, s: u if IN_PRE <= t < IN_PRE + OUT_MIN else 0.0

def mk_env(k):
    """경쟁사 SMART · Auto 모드의 거친 모사 — 주변 기온으로 세기를 정한다.

    Sony REON POCKET TAG 는 옷 안쪽과 기기 주변 온도를 읽어 환경에 맞춰 자동
    조절하고, Torras Auto 모드는 '주변 온도에 따라 냉각 세기 조절'이라고만
    공개돼 있다. 임계값도 기울기도 공개되지 않아 비례식 하나로 세웠다.
    피부는 보지 않는다 — 이것이 반응형과의 차이다. 제조사 알고리즘이 아니라
    공개 설명에서 세운 우리 추정이다.
    """
    T0 = 28.0                               # 작동 시작 기온 — 가정
    def f(t, tsk, s):
        ta = T_OUT if env(t) == "out" else T_IN
        return float(np.clip(k * (ta - T0), 0, 1))
    return f

def mk_react(c):
    def f(t, tsk, s):
        if tsk > c + 0.3: s["on"] = True
        elif tsk < c - 0.3: s["on"] = False
        return 1.0 if s["on"] else 0.0
    return f

def tune(make, lo, hi, name, up=True):
    for _ in range(15):
        mid = (lo + hi) / 2; r = run(make(mid))
        if (r['mean_tsk'] > target) == up: lo = mid
        else: hi = mid
    r = run(make((lo + hi) / 2)); r['param'] = (lo + hi) / 2
    print(f"  {name}: param = {r['param']:.3f} · 평균 {r['mean_tsk']:.3f} ℃")
    return r

target = T_SET
print(f"비교 기준 — 평균 목 피부온 {target:.2f} ℃ (냉각 없이 실외 11분 뒤 {base_out:.2f} ℃ 에서 1.4 ℃ 아래)\n")
M = tune(mk_manual, 0.0, 1.0, "① 수동 정출력")
R = tune(mk_react, base_out - 2.6, base_out + 0.1, "② 자동 반응형", up=False)
E = tune(mk_env, 0.0, 0.5, "③ 환경 반응형 (경쟁사 추정)")

print(f"\n=== 동일 쾌적(평균 목 피부온 {target:.2f} ℃) · 통근 1회 {TOTAL}분 ===")
print(f"{'제어':<22}{'에너지':>10}{'피크':>9}{'평균':>9}{'최저':>8}{'진폭':>8}{'충전당':>9}{'더움':>7}{'과냉':>7}")
LAB = [("① 수동 정출력 (사람이 켬)", M),
       ("② 자동 반응형 (피부온 임계값 ± 0.3 ℃)", R),
       ("③ 환경 반응형 (경쟁사 SMART 추정)", E)]
for lab, r in LAB:
    amp = r['tsk'].max() - r['tsk'].min()
    print(f"{lab:<22}{r['energy']*1000:>8.1f}mWh{r['peak']:>7.2f}W{r['mean_tsk']:>7.2f}℃"
          f"{r['min_tsk']:>7.2f}℃{amp:>7.2f}℃{r['commutes']:>7.1f}회{r['disc']:>5}분{r['cold']:>6}분")
dE = R['energy'] - M['energy']; dP = R['peak'] - M['peak']
print(f"\n①→② 피부온 반응  에너지 {100*dE/M['energy']:+.1f} % · 피크 {100*dP/M['peak']:+.0f} % · 과냉 {M['cold']}→{R['cold']}분")
print(f"①→③ 환경 반응    에너지 {100*(E['energy']-M['energy'])/M['energy']:+.1f} % · "
      f"피크 {100*(E['peak']-M['peak'])/M['peak']:+.0f} % · 과냉 {M['cold']}→{E['cold']}분")
print("\n주 — ③은 제조사 알고리즘이 아니라 공개 설명(‘주변 온도에 따라 자동 조절’)에서 세운 거친 추정이다.")
print("     통근 한 번은 실외 기온이 하나뿐이라 ③은 ①과 거의 같아진다 — 차이는 날씨가 바뀔 때 드러난다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(conditions=dict(ta_in=T_IN, ta_out=T_OUT, rh_in=RH_IN, rh_out=RH_OUT,
                               in_pre=IN_PRE, out=OUT_MIN, in_post=IN_POST,
                               area_cm2=A_C*1e4, h_c=H_C, t_plate=T_PLATE, cop=COP,
                               fan_w=FAN_W, va_max=VA_MAX, clo=CLO,
                               disc=round(DISC,2), t_set=round(T_SET,2), t_floor=round(T_FLOOR,2)),
               baseline_out_tsk=round(float(base_out),2),
               target_mean_tsk=round(float(target),2),
               policies={lab: dict(energy_wh=round(r['energy'],4), peak_w=round(r['peak'],3),
                                   mean_tsk=round(r['mean_tsk'],2), min_tsk=round(r['min_tsk'],2),
                                   amp_c=round(float(r['tsk'].max()-r['tsk'].min()),2),
                                   param=round(r['param'],3),
                                   commutes=round(r['commutes'],1), disc_min=r['disc'], cold_min=r['cold'],
                                   tsk=[round(float(x),3) for x in r['tsk']],
                                   u=[round(float(x),3) for x in r['u']],
                                   w=[round(float(x),4) for x in r['w']]) for lab, r in LAB},
               savings=dict(energy_pct=round(100*dE/M['energy'],1),
                            peak_pct=round(100*dP/M['peak'],1),
                            env_energy_pct=round(100*(E['energy']-M['energy'])/M['energy'],1),
                            env_peak_pct=round(100*(E['peak']-M['peak'])/M['peak'],1)),
               note="넥밴드 · 전도+대류 · 세 정책을 같은 평균 목 피부온으로 맞춘 뒤 비교 · h_c 와 송풍기 전력은 가정 · ③은 경쟁사 공개 설명에서 세운 추정이며 제조사 알고리즘 아님"),
          open(os.path.join(root, 'results', 'ladder_neck.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/ladder_neck.json")
