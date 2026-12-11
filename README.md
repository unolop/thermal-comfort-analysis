# LG iPBL — 쾌적지속감 분석 · 시뮬레이션 패키지

2차 중간발표에 쓰인 모든 수치를 재현하는 코드와 결과입니다.
변경 이력과 발표 수치 정정 사항은 [CHANGES.md](CHANGES.md) 를 보세요.
고려대 인공지능학과 Cognitive Systems Lab · 박유나 · 2026-12

---

## 빠른 시작

```bash
pip install -r requirements.txt
./fetch_data.sh          # 데이터 4.5 MB 내려받기
./run_all.sh             # 전체 재현 (약 3분)
```

---

## 필요한 데이터셋

| 항목 | 크기 | 비고 |
|---|---|---|
| **df_cozie_env.csv** | **4.5 MB** | **이것 하나만 쓰면 됩니다** |
| 저장소 data/ 전체 | 425 MB | 나머지 pkl.zip 13개는 미사용 |
| 저장소 .git | 402 MB | sparse clone 으로 회피 |
| 전체 clone | 832 MB | 받지 마세요 |

`fetch_data.sh` 는 raw URL 로 파일 하나만 받고(약 4.5 MB),
실패하면 `--filter=blob:none --sparse --depth 1` sparse clone 으로 재시도합니다(약 5 MB).

> 저장소: `FedericoTartarini/dorn-longitudinal-tc-study` · 브랜치 `main` · 커밋 `57b68c9` (2022-12-01)
> 이 패키지의 결과는 이 커밋 기준입니다.
> **Dorn 데이터 저장소에는 LICENSE 파일이 없습니다** — 데이터는 이 저장소에 넣지 않고 각자 내려받는 방식으로 두었습니다.

> Tartarini F., Miller C., Quintana M. et al. (2022).
> "Personal comfort models based on a six-month experiment using environmental parameters and data from wearables."
> *Indoor Air* 32(11). github.com/FedericoTartarini/dorn-longitudinal-tc-study
> (제목은 저장소 `manuscript/src/main.tex` 기준. 권·호는 출판사 페이지에서 확인 필요)
> 데이터 21,681행 → thermal 결측 제거 후 **21,671 응답 / 20명 / 218일**

두 번째 데이터셋 (실외 비중 보완용) — `./fetch_data.sh --quintana` · EDA: `notebooks/quintana2021_eda.ipynb`
Quintana et al. 2021, "Longitudinal personal thermal comfort preference data in the wild", Zenodo 5502441 · CC-BY-4.0
→ `data/quintana2021/` (CSV 2개, 300 KB, MD5 일치). 1,403 응답 · 17명 · 실외 응답 40 %

---

## 스크립트

### 데이터 분석 (Tartarini 필요)

| 파일 | 하는 일 | 주요 출력 |
|---|---|---|
| `eda.py` | 기술통계 전체 | 21,671응답 · 요구율 1.1~96.7% · 결측률 |
| `analyze_tartarini.py` | 신호별 AUC 기여도 | 몸근처 +0.141 · 손목 +0.068 |
| `grid_tartarini.py` | 부위 × 신호 그리드 | 부위별 기여 순위 |
| `roc2.py` | ROC 곡선 (LOSO 20폴드) | AUC 0.558 / 0.622 / 0.697 / **0.716** (2026-12-11 met 매핑 수정 전 0.702) |
| `notebooks/dorn_tartarini2022_eda.ipynb` | **Dorn 전체 데이터 EDA** — 측정 요인 44개 표 · 개인차 그림 A~F · 스트림 · 피험자/외기 vs 시뮬 가정 · 저자 벤치마크 · SHAP (`./fetch_data.sh --full`, 약 2.5분) | 같은 온도에서 요구율 3~99 % · 쾌적 임계 23~44 ℃ |
| `notebooks/quintana2021_eda.ipynb` | **Quintana 2021 EDA** — 요인 28개 표 · 실내/실외 · 온도별 개인차 · Dorn 비교 · 피험자 (`./fetch_data.sh --quintana`, 약 20초) | 실외 응답 40 % · 같은 온도면 실외 효과 작음 |
| `notebooks/quintana2021_model.ipynb` | **Quintana 예측 모델** — Dorn 과 같은 방법 · 요인 8단계 (건물·층, 신체·생활, 성격·민감성 설문 포함) (약 3분) | 새 사용자 0.660 · 개인 0.625 ± 0.29 — 보조 근거 |
| `notebooks/dorn_tartarini2022_model.ipynb` | **냉방 요구 예측 모델** — 요인 8단계 사다리 × 모델 3종 × 평가 2종 (새 사용자 / 개인) · 순열 중요도 (약 10분) | 결과는 노트북 참고 |

> **주의** — LOSO 집계는 반드시 **폴드별 평균**입니다.
> 예측확률을 사용자끼리 풀링하면 기저율 차이(1.1~96.7%)로 AUC가 0.42까지 떨어집니다.
> `roc.py`(구버전, 풀링 방식)는 패키지에서 제외했습니다.

### 열생리 시뮬레이션 (데이터 불필요 · JOS-3만)

| 파일 | 하는 일 | 주요 출력 |
|---|---|---|
| `sim_parts.py` | 17분절 냉각 순위 | 골반 +8.6W … 머리 −10.8W |
| `sim_norm.py` | 부위별 면적·투입량 정규화 | 1W당 머리 −1.11 · 골반 +0.42 |
| `thl.py` | 머리/골반 방열 분해 | 머리 자체 +9.77 / 나머지 −20.62 W |
| `sim_energy.py` | 제어 정책 3종 | 정책별 에너지·피크 |
| `sim_ladder.py` | **동일 쾌적 3단 비교** | 수동 0.730 / 반응 0.550 / 예측 0.594 Wh |
| `sim_real.py` | **실측 AUC 0.697 반영** | 예측형 기대 0.610 Wh · 피크 4.11 W |
| `sim_power.py` | 센싱·AI·냉각 전력 수지 (ladder·real 결과 사용) | 예측부 6.2 mW = 냉각의 0.43% · 반응형 대비 에너지 +11.3% · 피크 −25% |

### 그림

| 파일 | 출력 |
|---|---|
| `fig_body.py` | `figures/fig_bodymap.png` — 17분절 방열 지도 |
| `fig_anim.py` | `figures/sim_commute.gif` — 통근 25분 애니메이션 |

---

## 결과 파일 (results/)

이미 돌려둔 출력입니다. 재실행 없이 수치만 확인할 때 쓰세요.

| 파일 | 내용 |
|---|---|
| `eda.json` | 기술통계 전체 |
| `roc2.json` | ROC 곡선 좌표 + AUC ± SD |
| `norm.json` | 부위별 면적 · 투입 냉각량 · 1W당 효과 |
| `ladder.json` | 제어 3단 비교 (시계열 포함) |
| `real.json` | 적중 / 미탐 / 오경보 시나리오 |
| `simdata.json`, `energydata.json` | 초기 시뮬레이션 출력 |
| `dorn_tartarini2022_eda.json` · `dorn_tartarini2022_model.json` · `quintana2021_eda.json` · `quintana2021_model.json` | 노트북 요약 출력 |
| `*.log` | 실행 로그 (콘솔 출력 원문) — roc2 · ladder · real · power |

---

## 핵심 결과 요약

**데이터 (Tartarini)**
- 사용자별 "더 시원하게" 요구율 **1.1% ~ 96.7%** — 고정 임계값 제어가 실패하는 이유
- 단변량 상관 최대 0.41 (가방 온도) — 조합이 필요
- **주변 온도 > 접촉 피부온** (몸근처 +0.141 vs 손목 피부온 +0.068) — 단, Dorn 의 "몸 근처" 센서도 **Fitbit 손목 밴드(화면 위쪽)** 에 붙어 있음.
  → "손목 기기 불필요" 가 아니라 "손목에서도 바깥 공기를 재는 센서가 피부 접촉 센서보다 낫다" (CHANGES.md)

**시뮬레이션 (JOS-3)**
- 머리 냉각 시 전신 방열 **−10.8 W** (머리 +9.77 / 나머지 −20.62)
- 1 W당 환산해도 머리 −1.11로 유일한 음수 — 체감 1위 = 방열 억제 1위
- 목은 1 W당 +0.06 — 현행 넥밴드가 전신 방열에 거의 기여 못 함

**제어 (동일 쾌적 조건)**
- 에너지를 버는 것은 **자동화** (−24.7%), 예측이 아님
- 예측이 버는 것은 **피크** (5.5 → 4.11 W, −25%; 정확도 0.9면 −34%)
- 에너지는 완전 예측(TPR=1.0)이어도 반응형을 못 이김 — 구조적

---

## 가정 (중요)

| 항목 | 값 | 상태 |
|---|---|---|
| 머리 등가 외기 | −6 ℃ | **역산 필요** — 모든 시뮬 수치가 여기 의존 |
| 머리 풍속 증가 | +1.2 m/s | 동일 |
| 냉각 효과 | u에 선형 비례 | 가정 |
| 최대 냉각 출력 | 5.5 W (TEC 4.0 + 블로워 1.0 + 제어 0.5) | 데이터시트 추정 |
| 배터리 | 3.7 Wh (1000 mAh @ 3.7 V) | 설계값 |
| 불쾌 임계 | 머리 피부온 34.5 ℃ | 가정 |
| 체감 민감도 | 0.5 ℃ / 1단계 | 보수적 가정 |
| 피험체 | 25세 남성 172 cm 68 kg | JOS-3 기본 |
| 통근 시나리오 | 실내 5분 → 실외 11분 → 실내 9분 | 가정 |

**부위별 투입 냉각량은 동일하지 않습니다.** 같은 환경 조건(−6 ℃ · +1.2 m/s)을 걸었고,
면적에 비례해 3.2 W(목) ~ 20.6 W(골반)로 달라집니다. `sim_norm.py` 가 1 W당으로 정규화합니다.

---

## 계산식

```
BSA_all = 0.2025 x H^0.725 x W^0.425            (DuBois & DuBois 1916)
BSA_i   = BSAst_i x (BSA_all / 1.868)

SHLsk   = (Tsk - To) / Rt x BSA                  (현열)
To      = (hc x Ta + hr x Tr) / (hc + hr)
Rt      = Ra / fcl + Rcl,  Ra = 1/(hcc + hr),  Rcl = 0.155 x clo

Emax    = (Psk_s - Pa) / Ret x BSA               (잠열)
wet     = 0.06 + 0.94 x (Esweat / Emax)
Esk     = wet x Emax

THLsk_i = SHLsk_i + Esk_i
D(전신방열) = SUM_i THLsk_i(냉각) - SUM_i THLsk_i(기준)     ← 합계, 평균 아님
```

JOS-3 v0.5.0 · Takahashi et al., *Energy and Buildings* 231:110575, 2021 · MIT License
체감 환산: Zhang et al., *Building and Environment* 45(2), 2010, Part I·III

---

## 라이선스

이 저장소의 코드·노트북·문서는 [MIT License](LICENSE) 입니다.
**데이터셋은 포함되어 있지 않으며 MIT 대상이 아닙니다** — 각 원본의 조건을 따르세요.

| 데이터셋 | 라이선스 |
|---|---|
| Dorn (Tartarini et al. 2022) | 원본 저장소에 LICENSE 없음 — 재배포 금지, `./fetch_data.sh` 로 각자 받기 |
| Quintana et al. 2021 (Zenodo 5502441) | CC-BY-4.0 — 사용 시 출처 표기 |
| JOS-3 (Takahashi et al. 2021) | MIT |
