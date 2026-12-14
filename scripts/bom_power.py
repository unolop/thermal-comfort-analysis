# -*- coding: utf-8 -*-
"""전력 · 단가 · 플래시를 품번과 데이터시트에서 다시 계산한다.

이전 판(sim_power.py / sim_power_vest.py)은 모든 항목이 근거 없는 어림수였다.
특히 "PPG 0.60 mW — 데이터시트 저전력 모드 범위 0.1~1 mW" 는 데이터시트에 없는
문장이었고, MCU 3.00 mW 와 BLE 2.00 mW 는 사실상 상시 동작을 가정한 값이었다.

여기서는 ① 품번을 정하고 ② 데이터시트 전류를 인용하고 ③ 샘플링 조건을 명시하고
④ 평균 전력을 조건에서 직접 계산한다. 가정은 ASSUME 에 모아 두었다.

부품 선정 근거 — 모델이 쓰는 특징은 다섯 개뿐이다 (roc_sensor.py):
  t-skin, t-nb, t-bag  → 온도 센서 3개
  heartRate, restingHR → PPG 1개
맥락 변수(시각·요일·실내외·장소)를 빼도 AUC 는 0.734 → 0.732 로 사실상 같다.
그래서 IMU 와 온습도 센서는 BOM 에서 뺀다 — 모델이 쓰지 않는다.
"""
import json, os

# ───────── 가정 (전부 우리가 정한 값) ─────────
ASSUME = {
    "온도 샘플링 주기":      ("10 s",    "제어 사다리가 1분 단위로 돌아 10초면 충분"),
    "PPG 측정 주기":        ("60 s",    "심박은 분 단위로 움직임 — 상시 측정 불필요"),
    "PPG 버스트 길이":       ("10 s",    "25 sps × 10 s = 250 샘플, 심박 추정에 충분"),
    "PPG LED 구동 전류":     ("20 mA",   "손목 녹색 LED 통상 구동값 — 실측 필요"),
    "PPG 노출 적분 시간":     ("58.7 us", "MAX86141 데이터시트 선택지 중 중간값"),
    "LED 개수":             ("1개",     "심박만 — SpO2 안 함"),
    "BLE 연결 간격":         ("1000 ms", "앱 연결 유지용, 데이터는 60초마다"),
    "BLE 이벤트당 무선 시간":  ("2 ms",    "램프업 포함 — Nordic 전력 프로파일러 통상값"),
    "추론 주기":             ("10 s",    "온도 샘플과 동일"),
    "공급 전압 (로직)":       ("1.8 V",   "TMP117 · MAX86141 메인"),
    "공급 전압 (LED · MCU)":  ("3.0 V",   "VLED 3.1~5.5 V 중 최저, MCU DCDC"),
}

V_LOGIC, V_LED, V_MCU = 1.8, 3.0, 3.0

# ───────── 품번과 데이터시트 수치 ─────────
# (값, 출처) — 출처가 "가정" 인 항목은 데이터시트에 없는 우리 값
PARTS = []

# ① 온도 센서 × 3 — TI TMP117M (0~85 'C, 관측 범위 21~46 'C 를 덮음)
#    데이터시트 SNOSD82D: 변환 중 135 uA, 셧다운 150 nA, 원샷 변환 15.5 ms(전형)
t_conv_s, i_conv_A, i_sd_A = 15.5e-3, 135e-6, 150e-9
period_s = 10.0
duty = t_conv_s / period_s
i_tmp = i_conv_A * duty + i_sd_A * (1 - duty)
p_tmp = i_tmp * V_LOGIC
PARTS.append(dict(name="온도 센서 TMP117M × 3", qty=3, uW=p_tmp * 1e6 * 3,
                  price1=2.23, price100=1.64020, price1000=1.50214,
                  src="TI SNOSD82D · 변환 135 uA / 15.5 ms · 셧다운 150 nA · Digi-Key TMP117MAIDRVR",
                  calc=f"({i_conv_A*1e6:.0f} uA x {duty*100:.3f} % + {i_sd_A*1e9:.0f} nA) x {V_LOGIC} V x 3"))

# ② PPG — ADI MAX86140 (단채널로 충분, 심박만) + 녹색 LED 1개 + 포토다이오드
#    데이터시트: 광학 판독 채널 < 10 uA (전형) @ 25 sps, 셧다운 0.6 uA
sps, t_pulse_s, i_led_A = 25, 58.7e-6, 20e-3
burst_s, ppg_period_s = 10.0, 60.0
burst_duty = burst_s / ppg_period_s
i_afe_A, i_ppg_sd_A = 10e-6, 0.6e-6
led_duty_in_burst = sps * t_pulse_s                      # 초당 LED 점등 시간 비율
p_led = i_led_A * led_duty_in_burst * V_LED * burst_duty
p_afe = i_afe_A * V_LOGIC * burst_duty + i_ppg_sd_A * V_LOGIC * (1 - burst_duty)
PARTS.append(dict(name="PPG MAX86140 + 녹색 LED", qty=1, uW=(p_led + p_afe) * 1e6,
                  price1=None, price100=None, price1000=3.99,
                  src="ADI MAX86140/41 데이터시트 · AFE < 10 uA @ 25 sps · 셧다운 0.6 uA · 1ku 리스트 $3.99 · LED 전류는 가정",
                  calc=f"LED {i_led_A*1e3:.0f} mA x {led_duty_in_burst*100:.4f} % x {V_LED} V x {burst_duty*100:.0f} % "
                       f"= {p_led*1e6:.1f} uW + AFE {p_afe*1e6:.1f} uW"))

# ③ MCU + BLE — Nordic nRF52832 (플래시 512 kB · RAM 64 kB)
#    데이터시트 v1.1: TX 0 dBm 7.1 mA · RX 6.5 mA · System ON + RTC 깨우기 1.9 uA
i_sleep_A, i_radio_A = 1.9e-6, 7.1e-3
ble_interval_s, t_radio_s = 1.0, 2e-3
i_ble = i_radio_A * (t_radio_s / ble_interval_s)
# 추론 + I2C: 로지스틱 회귀 5항 = 수십 사이클. 64 MHz 에서 20 us, I2C 읽기 2 ms 로 잡는다
i_cpu_A, t_cpu_s = 3.7e-3, 2.02e-3
i_cpu = i_cpu_A * (t_cpu_s / period_s)
p_mcu = (i_sleep_A + i_ble + i_cpu) * V_MCU
PARTS.append(dict(name="MCU + BLE nRF52832", qty=1, uW=p_mcu * 1e6,
                  price1=4.49, price100=3.37990, price1000=2.96676,
                  src="Nordic nRF52832 PS v1.1 · TX 7.1 mA · System ON+RTC 1.9 uA · Digi-Key NRF52832-QFAA-R",
                  calc=f"잠김 {i_sleep_A*1e6:.1f} uA + BLE {i_ble*1e6:.1f} uA + 연산 {i_cpu*1e6:.2f} uA, x {V_MCU} V"))

tot_uW = sum(p['uW'] for p in PARTS)

print("=" * 78)
print("가정 — 전부 우리가 정한 값, 데이터시트가 아님")
print("=" * 78)
for k, (v, why) in ASSUME.items():
    print(f"  {k:<22}{v:<10}{why}")

print("\n" + "=" * 78)
print("평균 전력 — 데이터시트 전류 × 위 조건")
print("=" * 78)
for p in PARTS:
    print(f"\n  {p['name']}")
    print(f"     평균 {p['uW']:8.2f} uW   ({p['uW']/1000:.4f} mW)")
    print(f"     계산 {p['calc']}")
    print(f"     출처 {p['src']}")
print(f"\n  {'합계':<28}{tot_uW:8.2f} uW   ({tot_uW/1000:.4f} mW)")

print("\n" + "=" * 78)
print("단가 (Digi-Key USD, 2026-12 조회)")
print("=" * 78)
print(f"  {'부품':<30}{'1개':>9}{'100개':>9}{'1000개':>9}")
s1 = s100 = s1000 = 0.0
unknown = []
for p in PARTS:
    q = p['qty']
    f = lambda x: f"${x*q:.2f}" if x is not None else "미확인"
    print(f"  {p['name']:<30}{f(p['price1']):>9}{f(p['price100']):>9}{f(p['price1000']):>9}")
    for key, acc in (('price1', 1), ('price100', 100), ('price1000', 1000)):
        if p[key] is None: unknown.append((p['name'], acc))
    s1 += (p['price1'] or 0) * q; s100 += (p['price100'] or 0) * q; s1000 += (p['price1000'] or 0) * q
print(f"  {'합계 (확인된 것만)':<30}{'$%.2f' % s1:>9}{'$%.2f' % s100:>9}{'$%.2f' % s1000:>9}")
print("  미확인: " + ", ".join(f"{n} @{a}" for n, a in unknown))
print("  빠진 것: 포토다이오드 · 수동소자 · PCB · 조립 — 미산출")

print("\n" + "=" * 78)
print("플래시 — nRF52832 는 512 kB")
print("=" * 78)
MODELS = [("로지스틱 회귀 (계수 5 + 절편)", 6 * 4, "float32 6개"),
          ("LightGBM 20 · 잎4 (노드 약 140)", 140 * 8, "노드 8 B"),
          ("랜덤 포레스트 200 · 잎5", 417434 * 8, "노드 8 B · model_compare.py 실측 노드 수")]
for nm, b, why in MODELS:
    print(f"  {nm:<36}{b/1024:>10.2f} kB   {'들어감' if b < 512*1024 else '안 들어감':>8}   {why}")
print("  (노드 8 B = 특징번호 1 B + 임계값 float32 4 B + 자식 오프셋 2 B + 패딩 — 우리 가정)")

root = os.path.join(os.path.dirname(__file__), '..')
json.dump(dict(assumptions={k: {"value": v, "why": w} for k, (v, w) in ASSUME.items()},
               parts=PARTS, total_uW=round(tot_uW, 2),
               bom_usd={"q1": round(s1, 2), "q100": round(s100, 2), "q1000": round(s1000, 2)},
               flash_bytes={nm: b for nm, b, _ in MODELS},
               mcu_flash_kb=512,
               note="품번 확정 · 데이터시트 전류 인용 · 샘플링 조건은 가정 · PD/수동소자/PCB/조립 미산출"),
          open(os.path.join(root, 'results', 'bom_power.json'), 'w'), ensure_ascii=False, indent=1)
print("\n저장: results/bom_power.json")
