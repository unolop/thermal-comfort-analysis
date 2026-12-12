# LG iPBL — 쾌적지속감 분석 · 시뮬레이션 패키지

---

## Quick start

```bash
pip install -r requirements.txt
./fetch_data.sh          # download data (4.5 MB)
./run_all.sh             # reproduce everything (~3 min)
```

---

## Presentation Q&A

> **근거 종류** — 실측 데이터는 Dorn (Tartarini 2022) 과 Quintana (2021) 둘뿐이고, **두 데이터셋 모두 머리 착용 센서가 없음** (센서는 손목 · 가방 · 실내 고정 설비). 머리에 관한 결론(Q4 · Q5 · Q9)은 JOS-3 시뮬레이션 결과일 뿐이며, 불쾌 지표(머리 피부온 34.5 ℃)와 냉각 크기(−6 ℃, +1.2 m/s)는 가정임. 검증하려면 머리 착용 시제품의 실측이 필요함.

**Q1 왜 고정 임계 제어가 실패하나** — *근거: 실측 데이터 (Dorn) · Quintana 로 재현*
- 사람마다 쾌적한 온도(중립 온도)가 28.2 ~ 31.6 ℃ 로 3.4 ℃ 차이남 — '그대로' 응답 시점의 몸 근처 온도 중앙값 ([`comfort_band.py`](scripts/comfort_band.py)).
- "더 시원하게" 를 누르기 시작하는 온도(냉방 임계)는 26.2 ~ 33.3 ℃ (관측 범위 안 13명, 나머지 7명은 외삽).
- "더 시원하게" 비율이 사람마다 1.1~96.7% ([`eda.py`](scripts/eda.py)).
- 같은 몸 근처 온도(30~31 ℃)에서도 20명의 요구율이 3~99% ([`dorn_tartarini2022_eda.ipynb`](notebooks/dorn_tartarini2022_eda.ipynb)).
- 개인차가 극단적이라 고정 임계값은 누군가에겐 항상 틀림.
- Quintana (17명) 에서도 사용자별 냉방 요구율 6.5 ~ 99.1 % 로 같은 양상 ([`quintana2021_eda.ipynb`](notebooks/quintana2021_eda.ipynb)).

**Q2 무엇으로 감지하나** — *근거: 실측 데이터 (Dorn) · Quintana 로 재현*
- 착용부 바깥 공기 온도(몸 근처 온도)가 최강 신호임. 단독 추가 시 LOSO AUC 0.547 → 0.688 (+0.141), 손목 피부온은 +0.068 ([`grid_tartarini.py`](scripts/grid_tartarini.py)).
- 웨어러블 온도 3개(손목 피부온 · 몸 근처 · 가방): 0.558 → 0.697. 실내 환경 · 착의 · 활동 · 기류까지: 0.716 ([`roc2.py`](scripts/roc2.py)).
- 심박 단독은 AUC 0.537 로 거의 무작위 수준 ([`analyze_tartarini.py`](scripts/analyze_tartarini.py)).
- 몸 근처 온도 센서는 Fitbit 손목 밴드의 화면 위쪽에 부착되어 있었음 (Dorn 원고 methodology).
- Quintana 예측 모델에서도 웨어러블 온도 단계의 상승이 가장 큼 — 새 사용자 +0.05, 개인 모델 +0.17 ([`quintana2021_model.ipynb`](notebooks/quintana2021_model.ipynb)).

**Q3 체온을 추정할 수 있나** — *근거: 실측 데이터 (Dorn)*
- 못 함. 심박으로 손목 피부온을 회귀하면 R² −0.54 로 평균값 예측(−0.54)과 같음. 몸 근처 온도도 −0.27 (평균값 −0.26) ([`r2_hr.py`](scripts/r2_hr.py)).
- 데이터에 심부 체온은 없음 — 대상은 손목 피부온.
- 온도를 맞히기보다 "불쾌해질지"를 분류해야 함.
- 그 분류에도 심박은 기여하지 않음 — 같은 응답에서 심박을 빼면 AUC 0.558 → 0.566 (시간 · 장소만) ([`roc2.py`](scripts/roc2.py), [roc2.log](results/roc2.log)).

**Q4 어디를 식히나** — *근거: 시뮬레이션 (JOS-3)*
- 머리 냉각 시 전신 방열 −10.8 W (머리 자체 +9.77 · 나머지 −20.62) ([`thl.py`](scripts/thl.py)).
- 원인은 발한 억제임 — 머리를 식히면 나머지 16분절의 증발 방열이 −22.6 W 줄고 현열은 +2.0 W 늘어남. 심부 온도는 그대로 (+0.002 ℃) ([`thl.py`](scripts/thl.py), [thl.log](results/thl.log)).
- 1 W당으로 환산하면 머리 −1.11 로 압도적임 (가슴 −0.06 · 등 −0.08 은 거의 0). 목은 +0.06 으로 전신 방열 기여가 거의 없음 ([`sim_norm.py`](scripts/sim_norm.py)).
- 머리 피부온(불쾌 지표, 34.5 ℃)을 낮추는 것은 머리 냉각뿐임. 목 · 가슴 · 등 · 팔 · 허벅지를 식히면 머리 피부온 변화는 0.00 ~ +0.05 ℃ ([`sim_methods.py`](scripts/sim_methods.py)).

**Q5 어떤 방식·폼팩터인가** — *근거: 시뮬레이션 (JOS-3)*
냉각 방식 × 부위 비교 — 실외 33 ℃ · 보행 20분 후, 같은 부위를 맨살로 둔 기준선 대비 ([`sim_methods.py`](scripts/sim_methods.py), [methods.log](results/methods.log)).
방식 크기는 README 가정값과 같음: 송풍 = 국소 풍속 +1.2 m/s, 냉풍 = 국소 공기 −6 ℃, 차양 = 국소 복사 −6 ℃.

| 방식 | 머리 피부온 | 머리 ㎡당 방열 | 다른 부위 중 최대 피부온 하강 | 머리 냉각 시 전신 방열 |
|---|---|---|---|---|
| 송풍 (강제 대류) | −0.59 ℃ | +26 W/㎡ | 허벅지 −0.65 ℃ | −1.4 W |
| 냉풍 (냉각 공기) | −0.50 ℃ | +19 W/㎡ | 등 −1.02 ℃ | −4.9 W |
| 차양 (복사 차단) | −0.46 ℃ | +20 W/㎡ | 가슴 −0.62 ℃ | −1.2 W |
| 냉풍 + 송풍 | −2.00 ℃ | +70 W/㎡ | 등 −2.67 ℃ | −8.9 W |
| 냉풍 + 송풍 + 차양 | −2.55 ℃ | +84 W/㎡ | 등 −3.29 ℃ | −10.5 W |

- 단일 방식 중 머리에는 **송풍이 가장 효과적**임 (−0.59 ℃, +26 W/㎡).
- **냉풍 + 송풍 조합은 각각의 합보다 큼** — −2.00 ℃ vs 단독 합 −1.09 ℃.
- 머리가 다른 부위보다 **더 잘 식지는 않음** — 같은 방식에서 피부온 하강 · ㎡당 방열이 부위 간 비슷하거나 등 · 허벅지 · 팔이 더 큼.
- 그래도 제어 목표가 머리 피부온이면 **머리를 직접 식혀야 함** (Q4).
- 접촉 전도(냉각판) · 상변화 소재(PCM) · 증발(젖은 천)은 JOS-3 로 모델링할 수 없어 분석하지 않음.
- 전력 예산 시뮬레이션은 최대 냉각 출력 5.5 W (TEC 4.0 + 블로워 1.0 + 제어 0.5) 를 가정함 ([`sim_energy.py`](scripts/sim_energy.py)).

**Q6 예측이 전력을 아끼나** — *근거: 시뮬레이션 (JOS-3) + 예측 정확도는 실측 (Dorn)*
- 아님. 에너지를 아끼는 것은 자동화임 — 수동 0.730 → 반응형 0.550 Wh (−24.7%) ([`sim_ladder.py`](scripts/sim_ladder.py)).
- 예측은 피크를 낮춤 — 5.5 → 4.11 W (실측 정확도, −25%), 완전 예측이면 3.4 W (−38%) ([`sim_real.py`](scripts/sim_real.py)).
- 대신 에너지는 더 씀 — 냉각 + AI 가 반응형 대비 +8.6% (완전 예측), +11.3% (실측 정확도) ([`sim_power.py`](scripts/sim_power.py)).
- 둘은 대안이 아니라 적층임.

**Q7 전력** — *근거: 시뮬레이션 (JOS-3) + 부품 전력 추정값*
- 센싱 + AI 모듈 6.2 mW = 평균 냉각 전력의 0.43%, 그중 MCU + AI 추론 3.0 mW ([`sim_power.py`](scripts/sim_power.py)).
- 1회 충전당 통근: 반응형 6.7회 → 예측형 + AI 6.0회 (실측 정확도).

**Q8 6요소를 다 보나** — *근거: 조도는 실측 (Dorn) · 복사 효과는 시뮬레이션 (JOS-3)*
- 복사온도는 두 데이터셋 모두 측정되지 않음.
- 유일한 대리변수인 조도는 직장 고정 센서(Ubibot)값이라 전체 21,671건 중 7,751건, 실외 1,436건 중 13건에만 있음 ([`light_auc.py`](scripts/light_auc.py)).
- 조도를 넣어도 AUC 개선 없음 — 0.697 → 0.691 (차이는 SD ±0.085 안), 조도 있는 응답만 보면 0.686 → 0.686.
- 착의 · 활동은 4단계 자가보고, 기류는 감지 여부(자가보고)만 있음.

**Q9 손목 센서로 머리 냉각을 제어할 수 있나** — *근거: 시뮬레이션 (JOS-3) — 머리 센서 실측 없음* · [`sim_sensor.py`](scripts/sim_sensor.py)
- 냉각이 꺼져 있을 때는 손목으로 머리 피부온을 잘 추정함 — 무작위 실외 조건 300개에서 손목 피부온 R² 0.88, 손목 공기온도 0.71, 둘 다 0.90.
- 손목이 머리보다 먼저 알려주지는 않음 — 통근 중 1분 변화의 상관이 같은 분에서 가장 큼 (손목 피부온 0.91, 1분 앞서면 0.59).
- 머리를 식히면 손목은 모름 — 냉풍 + 송풍을 켜면 머리 피부온 −2.58 ℃, 손목 공기 +0.00 ℃ · 손목 피부 +0.05 ℃.
- 손목 = 언제 냉각이 필요한지 예측, 머리 = 냉각 효과 확인. 폐루프에는 머리 쪽 신호가 하나 필요함.
- JOS-3 는 몸 주변 미기후가 없어 '손목 공기온도' = 손목 주변 기온임.
---

## Datasets

| Item | Size | Notes |
|---|---|---|
| **df_cozie_env.csv** | **4.5 MB** | **The only file `run_all.sh` uses** |
| Full `data/` folder of the source repo | 425 MB | The other 13 pkl.zip files are unused by `run_all.sh` |
| Source repo `.git` | 402 MB | Avoided with a sparse clone |
| Full clone | 832 MB | Don't download |

`fetch_data.sh` downloads the single CSV from its raw URL (~4.5 MB).
If that fails, it retries with a sparse clone (`--filter=blob:none --sparse --depth 1`, ~5 MB).
`./fetch_data.sh --full` downloads the full `data/` folder (needed by the Dorn notebooks).

> Source: `FedericoTartarini/dorn-longitudinal-tc-study` · branch `main` · commit `57b68c9` (2022-12-01).
> All results in this package are based on that commit.
> **The Dorn data repo has no LICENSE file**, so the data is not included here; each user downloads it.

> Tartarini F., Miller C., Quintana M. et al. (2022).
> "Personal comfort models based on a six-month experiment using environmental parameters and data from wearables."
> *Indoor Air* 32(11). github.com/FedericoTartarini/dorn-longitudinal-tc-study
> (Title from the repo's `manuscript/src/main.tex`; check volume/issue on the publisher's page.)
> 21,681 rows → **21,671 responses / 20 participants / 218 days** after dropping rows with no thermal vote.

**Second dataset** (adds outdoor responses) — `./fetch_data.sh --quintana` · EDA: `notebooks/quintana2021_eda.ipynb`
Quintana et al. 2021, "Longitudinal personal thermal comfort preference data in the wild", Zenodo 5502441 · CC-BY-4.0
→ `data/quintana2021/` (2 CSVs, 300 KB, MD5 verified). 1,403 responses · 17 participants · 40 % outdoor.

---

## 스크립트

### 데이터 분석 (Tartarini 필요)

| 파일 | 하는 일 | 주요 출력 |
|---|---|---|
| `eda.py` | 기술통계 전체 | 21,671응답 · 요구율 1.1~96.7% · 결측률 |
| `comfort_band.py` | 사용자별 쾌적 온도대 · 중립 온도 · 냉방 임계 | 중립 28.2~31.6 ℃ · 임계 26.2~33.3 ℃ |
| `analyze_tartarini.py` | 신호별 AUC 기여도 | 몸근처 +0.141 · 손목 +0.068 |
| `grid_tartarini.py` | 부위 × 신호 그리드 | 부위별 기여 순위 |
| `r2_hr.py` | 심박 → 손목 피부온·몸 근처 온도 회귀 (LOSO R², 평균값 예측 대비) | 심박만 R² −0.54 = 평균값 예측 −0.54 |
| `light_auc.py` | 조도 추가 전후 AUC (roc2 '+ 몸 근처 온도' 기준) | 실외 1,436건 중 조도 13건 · 추가 시 0.697 → 0.691 |
| `roc2.py` | ROC 곡선 (LOSO 20폴드) | AUC 0.558 / 0.622 / 0.697 / **0.716** (2026-12-11 met 매핑 수정 전 0.702) |
| `notebooks/dorn_tartarini2022_eda.ipynb` | **Dorn 전체 데이터 EDA** — 측정 요인 44개 표 · 개인차 그림 A~F · 스트림 · 피험자/외기 vs 시뮬 가정 · 저자 벤치마크 · SHAP (`./fetch_data.sh --full`, 약 2.5분) | 같은 온도에서 요구율 3~99 % · 쾌적 임계 23~44 ℃ |
| `notebooks/quintana2021_eda.ipynb` | **Quintana 2021 EDA** — 요인 28개 표 · 실내/실외 · 온도별 개인차 · Dorn 비교 · 피험자 (`./fetch_data.sh --quintana`, 약 20초) | 실외 응답 40 % · 같은 온도면 실외 효과 작음 |
| `notebooks/qa_answers.ipynb` | **발표 Q&A 답 + 그림** — Q1 ~ Q9 를 `results/` 파일만으로 그림과 함께 정리 (데이터 불필요, 몇 초) · 시뮬레이션 GIF 2종 포함 | Q&A 와 같은 수치 |
| `notebooks/quintana2021_model.ipynb` | **Quintana 예측 모델** — Dorn 과 같은 방법 · 요인 8단계 (건물·층, 신체·생활, 성격·민감성 설문 포함) (약 3분) | 새 사용자 0.660 · 개인 0.625 ± 0.29 — 보조 근거 |
| `notebooks/dorn_tartarini2022_model.ipynb` | **냉방 요구 예측 모델** — 요인 8단계 사다리 × 모델 3종 × 평가 2종 (새 사용자 / 개인) · 순열 중요도 (약 10분) | 결과는 노트북 참고 |

> **주의** — LOSO 집계는 반드시 **폴드별 평균**임.
> 예측확률을 사용자끼리 풀링하면 기저율 차이(1.1~96.7%)로 AUC가 0.42까지 떨어짐.
> `roc.py`(구버전, 풀링 방식)는 패키지에서 제외함.

### 열생리 시뮬레이션 (데이터 불필요 · JOS-3만)

| 파일 | 하는 일 | 주요 출력 |
|---|---|---|
| `sim_parts.py` | 17분절 냉각 순위 | 골반 +8.6W … 머리 −10.8W |
| `sim_norm.py` | 부위별 면적·투입량 정규화 | 1W당 머리 −1.11 · 골반 +0.42 |
| `sim_methods.py` | **냉각 방식 × 부위** (송풍 · 냉풍 · 차양 · 조합) | 머리 송풍 −0.59 ℃ · 냉풍+송풍 −2.00 ℃ |
| `sim_sensor.py` | 손목 신호로 머리 피부온 추정 · 선행 여부 · 머리 냉각 감지 | 냉각 없음 R² 0.90 · 냉각 시 손목 변화 ≈ 0 |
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
| `fig_methods_anim.py` | `figures/sim_methods.gif` — 냉각 방식별 머리 피부온, 실외 보행 20분 |

---

## 결과 파일 (results/)

이미 돌려둔 출력임. 재실행 없이 수치만 확인할 때 씀.

| 파일 | 내용 |
|---|---|
| `eda.json` | 기술통계 전체 |
| `roc2.json` | ROC 곡선 좌표 + AUC ± SD |
| `r2_hr.json` · `light_auc.json` | 심박→온도 R² · 조도 추가 AUC |
| `norm.json` | 부위별 면적 · 투입 냉각량 · 1W당 효과 |
| `ladder.json` | 제어 3단 비교 (시계열 포함) |
| `real.json` | 적중 / 미탐 / 오경보 시나리오 |
| `simdata.json`, `energydata.json` | 초기 시뮬레이션 출력 |
| `dorn_tartarini2022_eda.json` · `dorn_tartarini2022_model.json` · `quintana2021_eda.json` · `quintana2021_model.json` | 노트북 요약 출력 |
| `*.log` | 실행 로그 (콘솔 출력 원문) — roc2 · r2_hr · light_auc · ladder · real · power |

---

## 핵심 결과 요약

**데이터 (Tartarini)**
- 사용자별 "더 시원하게" 요구율 **1.1% ~ 96.7%** — 고정 임계값 제어가 실패하는 이유
- 단변량 상관 최대 0.41 (가방 온도) — 조합이 필요
- **주변 온도 > 접촉 피부온** (몸근처 +0.141 vs 손목 피부온 +0.068) — 단, Dorn 의 "몸 근처" 센서도 **Fitbit 손목 밴드(화면 위쪽)** 에 붙어 있음.
  → "손목 기기 불필요" 가 아니라 "손목에서도 바깥 공기를 재는 센서가 피부 접촉 센서보다 낫다" (CHANGES.md)

**시뮬레이션 (JOS-3)**
- 머리 냉각 시 전신 방열 **−10.8 W** (머리 +9.77 / 나머지 −20.62)
- 1 W당 환산해도 머리 −1.11 로 압도적 (가슴 −0.06 · 등 −0.08 은 거의 0) — 체감 1위 = 방열 억제 1위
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
| 체감 민감도 | 0.5 ℃ / 1단계 | **인용만 — 코드 미사용** (어떤 스크립트도 읽지 않음) |
| 피험체 | 25세 남성 172 cm 68 kg | JOS-3 기본 |
| 통근 시나리오 | 실내 5분 → 실외 11분 → 실내 9분 | 가정 |

**부위별 투입 냉각량은 동일하지 않음.** 같은 환경 조건(−6 ℃ · +1.2 m/s)을 걸었고,
면적에 비례해 3.2 W(목) ~ 20.6 W(골반)로 달라짐. `sim_norm.py` 가 1 W당으로 정규화함.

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
체감 환산: Zhang et al., *Building and Environment* 45(2), 2010, Part I·III — **인용만, 코드 미사용** (국소→전신 체감 계수는 구현되어 있지 않음)

---

## 라이선스

이 저장소의 코드·노트북·문서는 [MIT License](LICENSE) 임.
**데이터셋은 포함되어 있지 않고 MIT 대상이 아님** — 각 원본의 조건을 따를 것.

| 데이터셋 | 라이선스 |
|---|---|
| Dorn (Tartarini et al. 2022) | 원본 저장소에 LICENSE 없음 — 재배포 금지, `./fetch_data.sh` 로 각자 받기 |
| Quintana et al. 2021 (Zenodo 5502441) | CC-BY-4.0 — 사용 시 출처 표기 |
| JOS-3 (Takahashi et al. 2021) | MIT |
