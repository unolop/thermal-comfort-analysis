"""센싱 + AI + 냉각 전력 예산 — 조끼(등·가슴) 버전.

sim_power.py 의 머리 기준판에서 둘이 바뀐다.
 ① 센서 구성 — 귀 PPG 와 외이도 NTC 를 뺐다 (폼팩터가 헤드셋이 아니고, PPG 는 기여도도 없었음).
    대신 서미스터 3개 (어깨 = 가장 먼저 더워지는 곳 · 옷깃 = 착용부 바깥 공기 · 등 안쪽 = 냉각 확인).
    착용부 바깥 공기 온도가 최강 신호였다는 실측 결과 (roc2.log) 를 그대로 반영한 배치임.
 ② 냉각 수치 — results/ladder_vest.json 을 읽는다.
"""
import json, os

COMMUTE_H = 25 / 60
BATT_WH = 3.7            # 1000 mAh @ 3.7 V

# (항목, 평균 전력 mW, 근거)
SENSE_AI = [
    ("서미스터 × 3 (어깨 · 옷깃 · 등 안쪽)", 0.05, "분압 샘플링 1 Hz — 품번 미확정"),
    ("IMU (6축, 50 Hz)",                   0.50, "저전력 모드 통상치"),
    ("온습도 센서",                          0.05, "1 Hz 샘플링"),
    ("MCU + AI 추론 (nRF52840, 5초 주기)",   3.00, "경량 모델 상시 대기 + 간헐 추론"),
    ("BLE 연결 유지 (저빈도)",                2.00, "connection interval 길게"),
]

s_ai = sum(p for _, p, _ in SENSE_AI)
print("=== 센싱 + AI 모듈 전력 (추정) — 조끼 ===")
for n, p, why in SENSE_AI:
    print(f"  {n:<38}{p:>6.2f} mW   {why}")
print(f"  {'소계':<38}{s_ai:>6.2f} mW")
print("  (머리판 6.20 mW 에서 귀 PPG 0.60 mW 를 뺀 값 — 폼팩터 전환으로 PPG 제거)\n")

R = os.path.join(os.path.dirname(__file__), '..', 'results')
L = json.load(open(os.path.join(R, 'ladder_vest.json')))
E_MAN, PEAK_M = L["manual"]["energy"], L["manual"]["peak"]
E_REACT, PEAK_R = L["reactive"]["energy"], L["reactive"]["peak"]
E_PRED, PEAK_P = L["predictive"]["energy"], L["predictive"]["peak"]

cool_avg = E_PRED / COMMUTE_H * 1000
e_ai = s_ai / 1000 * COMMUTE_H

print("=== 냉각 대비 비중 ===")
print(f"  냉각 평균 전력 (예측형)   {cool_avg:>8.0f} mW")
print(f"  센싱 + AI               {s_ai:>8.2f} mW  = 냉각의 {100*s_ai/cool_avg:.2f} %\n")

print("=== 통근 1회(25분) 에너지 — 동일 쾌적(평균 등 피부온) 조건 ===")
print(f"  AI 자체 소비              {e_ai*1000:>8.2f} mWh")
for nm, e in [("① 수동 정출력", E_MAN), ("② 자동 반응형", E_REACT), ("③ 예측형 + AI", E_PRED + e_ai)]:
    d = e - E_MAN
    print(f"  {nm:<22}냉각(+AI) {e*1000:6.1f} mWh   수동 대비 {d*1000:+7.1f} mWh ({100*d/E_MAN:+.1f} %)")
aut = E_MAN - E_REACT; pred = E_REACT - E_PRED
print(f"\n  절감의 출처 — 자동화 ①→② {aut*1000:+.1f} mWh ({100*aut/E_MAN:+.1f} %) · "
      f"예측 ②→③ {pred*1000:+.1f} mWh ({100*pred/E_MAN:+.1f} %)")
print("  → 머리판과 반대다. 등은 옷 안이라 열관성이 커서 임계값 제어가 항상 늦고 항상 풀출력을 쓴다.")
print("    단, ②→③ 에는 선행 가동 외에 비례 제어와 조기 종료도 들어 있어 예측 단독 몫이 아니다.\n")

print("=== 1회 충전당 통근 횟수 (냉각 + AI) ===")
for nm, e in [("① 수동 정출력", E_MAN), ("② 자동 반응형", E_REACT),
              ("③ 예측형 + AI", E_PRED + e_ai), ("③ 예측형 (AI 제외)", E_PRED)]:
    print(f"  {nm:<22}{BATT_WH/e:>6.1f} 회")

print("\n=== 피크 전력 ===")
print(f"  ① 수동 {PEAK_M:.1f} W → ② 반응형 {PEAK_R:.1f} W → ③ 예측형 {PEAK_P:.1f} W "
      f"(②→③ {100*(PEAK_P-PEAK_R)/PEAK_R:+.0f} % · ①→③ {100*(PEAK_P-PEAK_M)/PEAK_M:+.0f} %)")
print("  → 피크가 낮으면 배터리 내부저항 손실 · 발열 · 셀 용량 요구가 함께 내려간다")

json.dump(dict(sense_ai_mw=round(s_ai, 2), items=[dict(item=n, mw=p, basis=w) for n, p, w in SENSE_AI],
               cool_avg_mw=round(cool_avg, 1), ai_share_pct=round(100 * s_ai / cool_avg, 2),
               energy_wh=dict(manual=round(E_MAN, 4), reactive=round(E_REACT, 4),
                              predictive=round(E_PRED, 4), predictive_plus_ai=round(E_PRED + e_ai, 4)),
               commutes=dict(manual=round(BATT_WH / E_MAN, 1), reactive=round(BATT_WH / E_REACT, 1),
                             predictive_plus_ai=round(BATT_WH / (E_PRED + e_ai), 1)),
               peak_w=dict(manual=PEAK_M, reactive=PEAK_R, predictive=PEAK_P)),
          open(os.path.join(R, 'power_vest.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/power_vest.json")
