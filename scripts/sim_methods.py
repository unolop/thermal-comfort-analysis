"""냉각 방식 × 부위 비교 (JOS-3) — 머리를 송풍 등으로 식히면 다른 부위·방식보다 나은가

설정은 sim_parts.py 와 같음: 실내 26 ℃ 15분 안정 → 실외 33 ℃ · RH 60 % · 보행(PAR 2.3) 20분.
공정 비교를 위해 냉각 부위는 기준선과 냉각 모두 맨살(clo 0)로 두고, 방식 효과만 차이로 봄.

방식 (README 가정값과 같은 크기)
  송풍      국소 풍속 +1.2 m/s (0.3 → 1.5)           — 강제 대류 (블로워)
  냉풍      국소 공기온도 −6 ℃                       — 냉각된 공기 (TEC 로 식힌 공기 등)
  차양      국소 복사온도 −6 ℃                       — 햇빛 가림 (복사 차단)
  냉풍+송풍 −6 ℃ 공기 + 1.2 m/s
  전부      냉풍 + 송풍 + 차양 (= sim_parts.py 조건)

JOS-3 로 모델링할 수 없는 것: 접촉 전도(냉각판), 상변화 소재(PCM), 증발(젖은 천) — 표에 넣지 않음.
"""
import jos3, numpy as np, json

BODY = ['Head','Neck','Chest','Back','Pelvis','LShoulder','LArm','LHand',
        'RShoulder','RArm','RHand','LThigh','LLeg','LFoot','RThigh','RLeg','RFoot']
PARTS = {'Head': '머리·얼굴', 'Neck': '목', 'Chest': '가슴', 'Back': '등', 'LArm': '팔(한쪽)', 'LThigh': '허벅지(한쪽)'}
METHODS = {'송풍':      dict(dta=0.0, dtr=0.0, dva=1.2),
           '냉풍':      dict(dta=-6.0, dtr=0.0, dva=0.0),
           '차양':      dict(dta=0.0, dtr=-6.0, dva=0.0),
           '냉풍+송풍': dict(dta=-6.0, dtr=0.0, dva=1.2),
           '전부':      dict(dta=-6.0, dtr=-6.0, dva=1.2)}

def base_model():
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    return m

def hot_walk(i, dta=0.0, dtr=0.0, dva=0.0, minutes=20):
    m = base_model()
    ta = np.full(17, 33.0); tr = np.full(17, 33.0); va = np.full(17, 0.3); icl = np.full(17, 0.3)
    icl[i] = 0.0                       # 냉각 부위는 기준선 · 냉각 모두 맨살
    ta[i] += dta; tr[i] += dtr; va[i] += dva
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, 60.0, va, icl, 2.3
    m.simulate(minutes, 60, output=True)
    r = m.dict_results()
    return {'tsk_local': r[f'Tsk{BODY[i]}'][-1], 'tsk_head': r['TskHead'][-1], 'tsk_mean': r['TskMean'][-1],
            'hl_local': r[f'THLsk{BODY[i]}'][-1], 'hl_body': sum(r[f'THLsk{b}'][-1] for b in BODY), 'area': float(m.BSA[i])}

rows = []
for p, ko in PARTS.items():
    i = BODY.index(p); b = hot_walk(i)
    for name, kw in METHODS.items():
        c = hot_walk(i, **kw)
        rows.append(dict(part=p, part_ko=ko, method=name, area=round(c['area'], 4),
                         d_tsk_local=round(c['tsk_local'] - b['tsk_local'], 2),
                         d_hl_local=round(c['hl_local'] - b['hl_local'], 2),
                         d_hl_local_per_m2=round((c['hl_local'] - b['hl_local']) / c['area'], 1),
                         d_hl_body=round(c['hl_body'] - b['hl_body'], 2),
                         d_tsk_head=round(c['tsk_head'] - b['tsk_head'], 2),
                         d_tsk_mean=round(c['tsk_mean'] - b['tsk_mean'], 2)))

print("=== 냉각 방식 × 부위 (실외 33 ℃ · 보행 20분 후, 같은 부위 맨살 기준선 대비) ===")
print(f"{'부위':<10}{'방식':<9}{'국소 피부온Δ':>11}{'국소 방열Δ':>10}{'㎡당':>9}{'전신 방열Δ':>10}{'머리 피부온Δ':>11}")
for r in rows:
    print(f"{r['part_ko']:<10}{r['method']:<9}{r['d_tsk_local']:>9.2f}℃{r['d_hl_local']:>8.1f}W{r['d_hl_local_per_m2']:>7.0f}W{r['d_hl_body']:>8.1f}W{r['d_tsk_head']:>9.2f}℃")

print("\n=== 방식별: 머리 vs 다른 부위 (국소 피부온 하강, ㎡당 국소 방열) ===")
for name in METHODS:
    z = [r for r in rows if r['method'] == name]
    best = min(z, key=lambda r: r['d_tsk_local']); bpm = max(z, key=lambda r: r['d_hl_local_per_m2'])
    h = next(r for r in z if r['part'] == 'Head')
    print(f"{name:<9} 피부온 하강 최대: {best['part_ko']} {best['d_tsk_local']:+.2f}℃ (머리 {h['d_tsk_local']:+.2f}) · "
          f"㎡당 방열 최대: {bpm['part_ko']} {bpm['d_hl_local_per_m2']:+.0f} W/㎡ (머리 {h['d_hl_local_per_m2']:+.0f})")

# ── 복사온도 민감도: 실외 복사온도 33 → 50 ℃ (햇빛) 일 때 머리 피부온 ──
def radiant(tr_all=33.0, tr_head=None, minutes=20):
    m = base_model()
    tr = np.full(17, tr_all)
    if tr_head is not None: tr[0] = tr_head
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = np.full(17, 33.0), tr, 60.0, np.full(17, 0.3), np.full(17, 0.3), 2.3
    m.simulate(minutes, 60, output=True)
    return m.dict_results()['TskHead'][-1]
ref_head = radiant()
rad = dict(whole_body=round(radiant(tr_all=50.0) - ref_head, 2), head_only=round(radiant(tr_head=50.0) - ref_head, 2))
print(f"\n=== 복사온도 33 → 50 ℃ 의 머리 피부온 상승 ===\n전신에 복사 {rad['whole_body']:+.2f} ℃ · 머리에만 복사 {rad['head_only']:+.2f} ℃")

json.dump(dict(methods=rows, radiant_33_to_50=rad), open('results/methods.json', 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/methods.json")
