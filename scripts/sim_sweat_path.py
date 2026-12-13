"""발한 억제가 어느 경로로 오는가 — 머리 −6.2 W 가 모델 구조의 산물인지 검증.

JOS-3 의 발한 신호는 이렇게 생겼다 (thermoregulation.py L340):
    Sig_sw = 371.2 · Err_cr[Head] + 33.64 · (WRMS − CLDS)
심부 항이 **머리 심부온 하나**로만 들어가고 계수가 10배 크다. 그렇다면 '머리를 식히면
전신 발한이 억제된다' 는 결과는 생리가 아니라 이 구조 때문일 수 있다.

두 항의 기여를 따로 떼어 본다. 머리를 식혔을 때 Δ발한의 몇 %가 371.2 항에서 오는가?
"""
import json, os
import numpy as np, jos3

SEG = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
       'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
IX = {s: i for i, s in enumerate(SEG)}
OUT = dict(ta=33.0, rh=60.0, va=0.3, clo=0.3, par=2.3)
DT, DVA, MIN = 6.0, 1.2, 20


def run(cool=()):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male', ex_output='all')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    ta = np.full(17, OUT['ta']); tr = np.full(17, OUT['ta'])
    va = np.full(17, OUT['va']); clo = np.full(17, OUT['clo'])
    for s in cool:
        ta[IX[s]] -= DT; va[IX[s]] += DVA
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, OUT['rh'], va, clo, OUT['par']
    m.simulate(MIN, 60, output=True)
    d = m.dict_results()
    # 발한 신호의 두 항을 재구성
    tcr_head = d['TcrHead'][-1]
    tsk = np.array([d[f'Tsk{s}'][-1] for s in SEG])
    return dict(d=d, tcr_head=tcr_head, tsk=tsk,
                sweat=sum(d[f'Esweat{s}'][-1] for s in SEG),
                thl=sum(d[f'THLsk{s}'][-1] for s in SEG),
                esk=sum(d[f'Esk{s}'][-1] for s in SEG),
                shl=sum(d[f'SHLsk{s}'][-1] for s in SEG))


# JOS-3 의 설정점과 가중치 (thermoregulation.py: error_signals · params)
import jos3.thermoregulation as threg
import jos3.construction as cons
SETPT_CR = threg.PRE_SHIV if False else None
# 설정점은 중립 환경에서 수렴시킨 체온 (jos3.py 가 내부적으로 쓰는 값)
m0 = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
m0.Ta, m0.Tr, m0.RH, m0.Va, m0.Icl, m0.PAR = 28.8, 28.8, 50, 0.1, 0, 1.0
m0.simulate(60, 60, output=False)
d0 = m0.dict_results()
SET_CR_HEAD = float(d0['TcrHead'][-1])
SET_SK = np.array([float(d0[f'Tsk{s}'][-1]) for s in SEG])

# WRMS/CLDS 가중치 (thermoregulation.error_signals 내부와 동일)
WT = np.array([0.0549, 0.0146, 0.1492, 0.1321, 0.2122,
               0.0227, 0.0117, 0.0923, 0.0227, 0.0117, 0.0923,
               0.0501, 0.0251, 0.0167, 0.0501, 0.0251, 0.0167])
WT = WT / WT.sum()


def signal(r):
    err_cr = r['tcr_head'] - SET_CR_HEAD
    err_sk = r['tsk'] - SET_SK
    wrms = float(np.sum(WT * np.maximum(err_sk, 0)))
    clds = float(np.sum(WT * np.maximum(-err_sk, 0)))
    return err_cr, wrms - clds, 371.2 * err_cr, 33.64 * (wrms - clds)


base = run()
print("=== 발한 신호 두 항의 기여 (실외 33 ℃ · 보행 20분) ===")
print(f"{'조건':<16}{'머리 심부온':>12}{'371.2 항':>11}{'33.64 항':>11}{'합':>9}"
      f"{'발한':>10}{'전신 방열':>11}")
rows = []
for lab, cool in [("기준선 (냉각 없음)", ()), ("머리 냉각", ('Head',)),
                  ("등 냉각", ('Back',)), ("등 + 가슴 (조끼)", ('Back', 'Chest'))]:
    r = run(cool); e, wc, t1, t2 = signal(r)
    print(f"{lab:<16}{r['tcr_head']:>11.3f}℃{t1:>10.1f}{t2:>10.1f}{t1+t2:>9.1f}"
          f"{r['sweat']:>9.1f}W{r['thl']:>10.1f}W")
    rows.append(dict(case=lab, tcr_head=round(r['tcr_head'], 3), term_core=round(t1, 1),
                     term_skin=round(t2, 1), sweat=round(r['sweat'], 1), thl=round(r['thl'], 1),
                     esk=round(r['esk'], 1), shl=round(r['shl'], 1)))

b = rows[0]
print(f"\n{'조건':<16}{'Δ371.2 항':>12}{'Δ33.64 항':>12}{'심부 항 비중':>14}{'Δ발한':>10}{'Δ전신 방열':>12}")
for r in rows[1:]:
    d1 = r['term_core'] - b['term_core']; d2 = r['term_skin'] - b['term_skin']
    share = 100 * abs(d1) / (abs(d1) + abs(d2)) if (abs(d1) + abs(d2)) > 0 else 0
    print(f"{r['case']:<16}{d1:>+11.1f}{d2:>+12.1f}{share:>13.0f}%"
          f"{r['sweat']-b['sweat']:>+9.1f}W{r['thl']-b['thl']:>+11.1f}W")

print("\n현열 · 증발 분해 (전신 방열이 어떻게 갈리는가)")
print(f"{'조건':<16}{'Δ현열':>10}{'Δ증발':>10}{'Δ합':>10}")
for r in rows[1:]:
    print(f"{r['case']:<16}{r['shl']-b['shl']:>+9.1f}W{r['esk']-b['esk']:>+9.1f}W"
          f"{r['thl']-b['thl']:>+9.1f}W")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(note="Sig_sw = 371.2·Err_cr[Head] + 33.64·(WRMS−CLDS) 의 두 항 분해",
               setpoint=dict(tcr_head=round(SET_CR_HEAD, 3)), rows=rows),
          open(os.path.join(root, 'results', 'sweat_path.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/sweat_path.json")
