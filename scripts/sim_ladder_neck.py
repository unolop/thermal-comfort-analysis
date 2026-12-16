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

# 실외 11분을 한 가지 조건으로 두면 고정 출력이 이미 최적이라 되먹임이 할 일이 없다.
# 실제 통근은 그렇지 않다 — 그늘과 햇빛을 오가고, 신호에 서고, 언덕에서 숨이 찬다.
# 분 단위 시나리오. SUN 은 복사온도 가산(햇빛), ACT 는 걸음 강도
# (PAR 1.2 = 서 있음, 2.3 = 보행, 3.4 = 급보행 · 오르막).
SUN = [0, 0, 5, 5, 5, 0, 0, 5, 5, 0, 0]
ACT = [2.3, 2.3, 2.3, 3.4, 3.4, 1.2, 1.2, 2.3, 3.4, 2.3, 2.3]
assert len(SUN) == OUT_MIN == len(ACT)

def step(m, t, u):
    e = env(t)
    tb = T_OUT if e == "out" else T_IN
    rh = RH_OUT if e == "out" else RH_IN
    if e == "out":
        i = t - IN_PRE; par = ACT[i]; sun = SUN[i]; vb = 0.3
    else:
        par = 1.2; sun = 0.0; vb = 0.1
    ta = np.full(17, tb); tr = np.full(17, tb + sun); va = np.full(17, vb)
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

# ── 비교 기준 ────────────────────────────────────────────────
# 전판은 통근 한 번만 돌리고 거기에 맞춰 세 정책을 각각 최적화했다. 그러면 고정
# 출력이 이미 최적이라 되먹임이 질 수밖에 없다 — 그 통근을 미리 다 안다고 가정한
# 셈이기 때문이다. 사용자는 매일 다이얼을 다시 맞추지 않는다.
#
# 그래서 여기서는 한 번만 맞추고 여러 날에 걸쳐 평가한다.
#   설정은 가장 더운 날에 쾌적 상한을 지키도록 한 번 정한다 (설계자가 하는 일)
#   그 설정 그대로 선선한 날부터 무더운 날까지 돌려 총 에너지와 불쾌 시간을 본다
# 쾌적 범위는 문헌의 중립 평균 피부온 33~35 ℃ 에서 가져왔다.
CEIL, FLOOR = 35.0, 33.0

# 날씨 시나리오 — 이름 · 기온 ℃ · 햇빛 분수 · 습도 % · 걸음 배속
# 기온과 햇빛을 나란히 올리면 기온 하나로 전부 설명돼 버린다. 실제로는 어긋난다 —
# 선선해도 땡볕에 서 있으면 덥고, 무더워도 흐리면 덜하다. 서두르는 날도 있다.
# 그 어긋남이 기온만 보는 제어가 틀리는 지점이고, 피부온이 메우는 자리다.
DAYS = [("선선 · 흐림",     28.0, 0.0, 55.0, 1.00),
        ("선선 · 땡볕",     28.0, 1.0, 55.0, 1.00),
        ("보통 · 조금 흐림", 31.0, 0.3, 58.0, 1.00),
        ("보통 · 급한 걸음", 31.0, 0.3, 58.0, 1.25),
        ("더움 · 맑음",     33.0, 0.5, 60.0, 1.00),
        ("무더움 · 흐림",   35.0, 0.0, 65.0, 1.00),
        ("무더움 · 땡볕",   35.0, 0.8, 65.0, 1.00)]

def scenario(day):
    _, ta, sunfrac, rh, pace = day
    sun = [5.0 if (i / OUT_MIN) < sunfrac else 0.0 for i in range(OUT_MIN)]
    return ta, sun, rh, pace

def run_day(pol, day):
    ta_out, sun, rh_out, pace = scenario(day)
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = T_IN, T_IN, RH_IN, 0.1, np.array(CLO, float), 1.2
    m.simulate(15, 60, output=False)
    tsk, us, ws = [], [], []; st = {"on": False}; cur = m.Tsk[COOLED]
    for t in range(TOTAL):
        e = env(t)
        tb = ta_out if e == "out" else T_IN
        rh = rh_out if e == "out" else RH_IN
        if e == "out":
            i = t - IN_PRE; par = 1.0 + (ACT[i] - 1.0) * pace; sn = sun[i]; vb = 0.3
        else:
            par = 1.2; sn = 0.0; vb = 0.1
        u = pol(t, cur, tb, st)
        ta = np.full(17, tb); tr = np.full(17, tb + sn); va = np.full(17, vb)
        if u > 0:
            r = R_TH[e]
            q = u * H_C * A_C * max(cur - T_PLATE, 0.0) + (1 - F) * (cur - tb) / r * A_SEG
            ta[COOLED] = cur - q * r / A_SEG; tr[COOLED] = ta[COOLED]
            va[COOLED] = vb + u * (VA_MAX - vb)
        m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, rh, va, np.array(CLO, float), par
        m.simulate(1, 60, output=True)
        cur = m.Tsk[COOLED]
        q = u * H_C * A_C * max(cur - T_PLATE, 0.0)
        tsk.append(cur); us.append(u); ws.append(q / COP + u * FAN_W)
    tsk = np.array(tsk); us = np.array(us); ws = np.array(ws)
    return dict(tsk=tsk, u=us, energy=float(ws.sum() / 60), peak=float(ws.max()),
                hot=int((tsk > CEIL).sum()), cold=int((tsk < FLOOR).sum()),
                mx=float(tsk.max()), mn=float(tsk.min()))

# ── 세 정책 ──────────────────────────────────────────────────
# ① 수동 — 사람이 한 번 맞춘 고정 출력. 아무것도 안 봄.
def mk_manual(u): return lambda t, tsk, ta, s: u if IN_PRE <= t < IN_PRE + OUT_MIN else 0.0

# ② 환경 반응형 — 경쟁사 SMART · Auto 모드의 거친 모사. 기온만 봄.
#    Sony TAG 는 옷 안쪽과 주변 온도를, Torras 는 '주변 온도'를 읽는다고만 공개.
#    임계값도 기울기도 비공개라 비례식 하나로 세웠다. 우리 추정이지 제조사 것이 아니다.
T0 = 28.0
def mk_env(k, t0=28.0): return lambda t, tsk, ta, s: float(np.clip(k * (ta - t0), 0, 1))

# ③ 복합 — 기온으로 밑그림을 깔고 피부온으로 다듬는다.
#    기온은 그날이 얼마나 더운지 알려주지만 햇빛도 걸음도 안 보인다.
#    피부온은 그 전부가 이미 몸에 반영된 결과다. 둘을 합치면 선행과 보정이 함께 된다.
# 전판은 기온 항을 0.25 로 묶고 피부온 항이 주도하게 했는데, 그러면 기온이 이미
# 알려주는 것을 피부온으로 다시 벌충하느라 ② 보다 더 쓴다. 기온은 그날이 얼마나
# 더운지에 대해 공짜로 얻는 정보다 — 버릴 이유가 없다.
# 그래서 ② 의 식을 그대로 깔고, 피부온으로 가감만 한다. 이 보정 항은 음수가 될 수
# 있다 — 피부가 목표보다 차가우면 기온이 시키는 것보다 덜 켠다. 거기서 전력을 번다.
KP_MIX = 0.9
def mk_mix(margin, k_env=None):
    """margin = 상한에서 목표를 얼마나 내릴지. k_env 는 ② 가 찾은 기온 기울기."""
    tgt = CEIL - margin
    def f(t, tsk, ta, s):
        if tsk <= FLOOR: return 0.0
        base = k_env[0] * (ta - k_env[1])        # ② 와 같은 밑그림
        trim = KP_MIX * (tsk - tgt)              # 피부온이 더하거나 빼는 보정
        return float(np.clip(base + trim, 0, 1))
    return f

def worst(pol):
    """7일 중 가장 높이 올라간 피부온과 총 에너지."""
    per = [run_day(pol, d) for d in DAYS]
    return max(r['mx'] for r in per), sum(r['energy'] for r in per)

def tune(make, lo, hi, name, quiet=False):
    """7일 전부에서 상한을 지키는 최소 설정. 한 날이 아니라 모든 날이 기준이다."""
    for _ in range(14):
        mid = (lo + hi) / 2
        if worst(make(mid))[0] <= CEIL + 1e-6: hi = mid
        else: lo = mid
    mx, e = worst(make(hi))
    if not quiet:
        bad = "" if mx <= CEIL + 1e-6 else "  ← 어떤 설정으로도 상한 못 지킴"
        print(f"  {name}: param = {hi:.3f} · 7일 최고 {mx:.2f} ℃{bad}")
    return make(hi), hi

def tune_env():
    """② 는 기울기와 작동 시작 기온을 함께 — T0 을 우리가 못 박으면 불공정하다."""
    best = None
    for t0 in (18.0, 20.0, 22.0, 24.0, 26.0, 28.0):
        pol, k = tune(lambda kk: mk_env(kk, t0), 0.0, 1.0, "", quiet=True)
        mx, e = worst(pol)
        ok_ = mx <= CEIL + 1e-6
        print(f"    T0={t0:.0f} ℃ · 기울기 {k:.3f} · 7일 최고 {mx:.2f} ℃ · {e*1000:6.1f} mWh"
              f"{'' if ok_ else '  ← 상한 초과'}")
        if ok_ and (best is None or e < best[2]): best = (pol, (k, t0), e)
    if best is None:
        print("    → 어떤 (기울기, T0) 조합으로도 7일 상한을 못 지킨다. 기온만으로는 불가능하다는 뜻.")
        pol, k = tune(lambda kk: mk_env(kk, 28.0), 0.0, 1.0, "", quiet=True)
        return pol, (k, 28.0)
    print(f"    → 채택 기울기 {best[1][0]:.3f} · T0 {best[1][1]:.0f} ℃")
    return best[0], best[1]

print(f"쾌적 범위 {FLOOR}~{CEIL} ℃ · 설정은 7일 전부에서 상한을 지키도록 한 번만 맞추고 그대로 적용\n")
POLS = []
p, v = tune(mk_manual, 0.0, 1.0, "① 수동 정출력        ");  POLS.append(("① 수동 정출력", p, "없음", v))
print("  ② 환경 반응형 — 기울기와 T0 을 함께 탐색")
p, k_env = tune_env()
POLS.append(("② 환경 반응형", p, "기온", k_env[0]))
p, v = tune(lambda m: mk_mix(m, k_env), 0.0, 2.5, "③ 복합               ")
POLS.append(("③ 복합 — 기온 + 피부온", p, "기온 + 피부온", v))

print(f"\n=== 같은 설정으로 일곱 가지 날씨를 통근 · 1회 {TOTAL}분 ===")
rows = {}
for lab, pol, sees, prm in POLS:
    per = [run_day(pol, d) for d in DAYS]
    tot = sum(r['energy'] for r in per)
    hot = sum(r['hot'] for r in per); cold = sum(r['cold'] for r in per)
    rows[lab] = dict(sees=sees, param=round(prm, 3), total_wh=round(tot, 4),
                     peak=round(max(r['peak'] for r in per), 3),
                     hot_min=hot, cold_min=cold,
                     days=[dict(name=d[0], ta=d[1], sun_frac=d[2], pace=d[4], energy_wh=round(r['energy'], 4),
                                duty=round(float(np.mean(r['u'][IN_PRE:IN_PRE+OUT_MIN])), 3),
                                mx=round(r['mx'], 2), mn=round(r['mn'], 2),
                                hot=r['hot'], cold=r['cold'],
                                tsk=[round(float(x), 3) for x in r['tsk']],
                                u=[round(float(x), 3) for x in r['u']]) for d, r in zip(DAYS, per)])
    print(f"\n{lab}   (보는 것: {sees})")
    print(f"  {'날씨':<17}{'에너지':>10}{'평균듀티':>9}{'최고':>8}{'최저':>8}{'더움':>7}{'과냉':>7}")
    for d, r in zip(DAYS, per):
        print(f"  {d[0]:<17}{r['energy']*1000:>8.1f}mWh{np.mean(r['u'][IN_PRE:IN_PRE+OUT_MIN]):>9.2f}"
              f"{r['mx']:>7.2f}℃{r['mn']:>7.2f}℃{r['hot']:>5}분{r['cold']:>6}분")
    print(f"  {'7일 합계':<16}{tot*1000:>8.1f}mWh{'':>9}{'':>8}{'':>8}{hot:>5}분{cold:>6}분")

base = rows["② 환경 반응형"]['total_wh']
mix = rows["③ 복합 — 기온 + 피부온"]['total_wh']
man = rows["① 수동 정출력"]['total_wh']
print(f"\n③ 복합 → ② 경쟁사 추정 대비 {100*(mix-base)/base:+.1f} % · ① 수동 대비 {100*(mix-man)/man:+.1f} %")
print("주 — ②는 공개 설명에서 세운 우리 추정이며 제조사 알고리즘이 아니다.")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(conditions=dict(ta_in=T_IN, rh_in=RH_IN, in_pre=IN_PRE, out=OUT_MIN, in_post=IN_POST,
                               area_cm2=A_C*1e4, h_c=H_C, t_plate=T_PLATE, cop=COP, fan_w=FAN_W,
                               va_max=VA_MAX, clo=CLO, comfort_band=[FLOOR, CEIL],
                               activity_par=ACT, tuned_on="7일 전부에서 상한 준수"),
               days=[dict(name=d[0], ta=d[1], sun_frac=d[2], rh=d[3], pace=d[4]) for d in DAYS],
               policies=rows,
               note="넥밴드 전도+대류 · 설정은 가장 더운 날에 한 번만 맞추고 네 날씨에 그대로 적용 · "
                    "h_c 와 송풍기 전력은 가정 · ②는 경쟁사 공개 설명에서 세운 추정이며 제조사 알고리즘 아님 · "
                    "날씨 시나리오는 기온과 햇빛·걸음이 어긋나는 날을 포함하도록 우리가 구성한 것"),
          open(os.path.join(root, 'results', 'ladder_neck.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/ladder_neck.json")
