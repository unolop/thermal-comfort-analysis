"""17분절 냉각 효과 순위 (JOS-3)

정책별 에너지·피크 비교는 sim_ladder.py 를 쓰세요 (동일 쾌적 이분 탐색 보정).
이 파일에 있던 반응형 vs 예측형 표는 보정이 거칠어(0.1℃ 격자 · 실외 구간만 일치)
반응형 에너지를 0.733 Wh 로 과대평가했고, 예측형이 에너지를 아낀다는 잘못된 결론을 냈으므로 제거했습니다."""
import jos3, numpy as np

BODY = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
        'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
KO = {'Head':'머리·얼굴','Neck':'목','Chest':'가슴','Back':'등','Pelvis':'골반',
      'LShoulder':'어깨','LArm':'팔','LHand':'손','LThigh':'허벅지','LLeg':'종아리','LFoot':'발'}

def base_model():
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    return m

def hot_walk(m, cool_idx=None, u=1.0, minutes=20):
    ta = np.full(17, 33.0); tr = np.full(17, 33.0)
    va = np.full(17, 0.3);  icl = np.full(17, 0.3)
    if cool_idx is not None:
        ta[cool_idx] -= 6.0*u; tr[cool_idx] -= 6.0*u
        va[cool_idx] += 1.2*u; icl[cool_idx] = 0.0
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, 60.0, va, icl, 2.3
    m.simulate(minutes, 60, output=True)
    r = m.dict_results()
    return r

# ── 부위별 냉각 효과 ──
ref = hot_walk(base_model(), None)
ref_mean = ref['TskMean'][-1]
ref_hl   = sum(ref[f'THLsk{b}'][-1] for b in BODY)

rows = []
for i, b in enumerate(BODY):
    if b.startswith('R'):            # 좌우 대칭이므로 좌측만
        continue
    r = hot_walk(base_model(), i)
    d_local = r[f'Tsk{b}'][-1] - ref[f'Tsk{b}'][-1]
    d_mean  = r['TskMean'][-1] - ref_mean
    hl      = sum(r[f'THLsk{x}'][-1] for x in BODY) - ref_hl
    rows.append((b, d_local, d_mean, hl))

rows.sort(key=lambda x: -x[3])
print("=== 같은 국소 냉각을 부위별로 적용했을 때 (외기 33℃·보행 20분) ===")
print(f"{'부위':<12}{'국소 피부온Δ':>13}{'전신 평균Δ':>12}{'전신 방열 증가':>14}")
for b, dl, dm, hl in rows:
    print(f"{KO.get(b,b):<12}{dl:>11.2f}℃{dm:>10.2f}℃{hl:>12.1f} W")
