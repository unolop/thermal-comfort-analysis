"""센싱 + AI + 냉각 전력 예산"""
COMMUTE_H = 25/60
BATT_WH   = 3.7      # 1000 mAh @ 3.7 V

# (항목, 평균 전력 mW, 근거)
SENSE_AI = [
 ("PPG 센서 (MAX86141, 25 Hz 듀티)", 0.60, "데이터시트 저전력 모드 범위 0.1~1 mW"),
 ("외이도·접촉 피부온 NTC × 4",       0.05, "분압 샘플링 1 Hz"),
 ("IMU (6축, 50 Hz)",               0.50, "저전력 모드 통상치"),
 ("온습도 센서",                      0.05, "1 Hz 샘플링"),
 ("MCU + AI 추론 (Cortex-M33, 5초 주기)", 3.00, "경량 모델 상시 대기 + 간헐 추론"),
 ("BLE 연결 유지 (저빈도)",            2.00, "connection interval 길게"),
]
AUDIO = 25.0   # 블루투스 오디오 재생 (제품 기본 기능)

s_ai = sum(p for _, p, _ in SENSE_AI)
print("=== 센싱 + AI 모듈 전력 (추정) ===")
for n, p, why in SENSE_AI:
    print(f"  {n:<36}{p:>6.2f} mW   {why}")
print(f"  {'소계':<36}{s_ai:>6.2f} mW")
print(f"  {'(참고) 오디오 재생':<36}{AUDIO:>6.1f} mW\n")

# 시뮬레이션 결과 — sim_ladder.py (동일 쾌적 보정) · sim_real.py (실측 정확도)
import json
L = json.load(open("results/ladder.json"))
R = json.load(open("results/real.json"))
E_REACT, PEAK_R = L["reactive"]["energy"],   L["reactive"]["peak"]
E_PRED,  PEAK_P = L["predictive"]["energy"], L["predictive"]["peak"]
TPR, FPR = 0.669, 0.40   # roc2.json '+ 몸 근처 온도' 곡선의 FPR .40 지점 (sim_real.py 와 동일)
H, M, F = R["hit"], R["miss"], R["fp"]
E_REAL  = TPR*H["energy"] + (1-TPR)*M["energy"] + FPR*(F["energy"]-H["energy"])
PEAK_REAL = TPR*H["peak"] + (1-TPR)*M["peak"]
cool_avg = E_PRED / COMMUTE_H * 1000

print("=== 냉각 대비 비중 ===")
print(f"  냉각 평균 전력(예측형)   {cool_avg:>8.0f} mW")
print(f"  센싱+AI                {s_ai:>8.2f} mW  = 냉각의 {100*s_ai/cool_avg:.2f} %\n")

e_ai = s_ai/1000 * COMMUTE_H
print("=== 통근 1회(25분) 에너지 수지 — 반응형 대비 (동일 쾌적) ===")
print(f"  AI 자체 소비              {e_ai*1000:>8.2f} mWh")
for nm, e in [("완전 예측", E_PRED), (f"실측 정확도 (TPR {TPR}/FPR {FPR})", E_REAL)]:
    d = e + e_ai - E_REACT
    print(f"  {nm:<34}냉각+AI {(e+e_ai)*1000:6.1f} mWh  반응형 대비 {d*1000:+6.1f} mWh ({100*d/E_REACT:+.1f} %)")
print("  → 예측은 에너지를 아끼지 않는다. 에너지 절감은 자동화(수동→반응형)에서 나온다 (sim_ladder.py)\n")

print("=== 1회 충전당 통근 횟수 (냉각만 기준, 오디오 제외) ===")
for nm, e in [("반응형", E_REACT), ("예측형 + AI (완전)", E_PRED + e_ai), ("예측형 + AI (실측)", E_REAL + e_ai)]:
    print(f"  {nm:<20}{BATT_WH/e:>6.1f} 회")
e_audio = AUDIO/1000 * COMMUTE_H
print(f"\n  오디오 동시 재생 시 예측형(실측): {BATT_WH/(E_REAL+e_ai+e_audio):.1f} 회")

print("\n=== 예측이 버는 것: 피크 전력 ===")
print(f"  반응형 {PEAK_R:.1f} W → 예측형 실측 {PEAK_REAL:.2f} W ({100*(PEAK_REAL-PEAK_R)/PEAK_R:+.0f} %)"
      f" · 완전 예측 {PEAK_P:.1f} W ({100*(PEAK_P-PEAK_R)/PEAK_R:+.0f} %)")
print("  → 피크가 낮으면 배터리 내부저항 손실·발열·셀 용량 요구가 함께 내려간다")
