# LG iPBL — 쾌적지속감 분석 · 시뮬레이션 패키지

---

## Quick start

```bash
pip install -r requirements.txt
./fetch_data.sh             # Dorn CSV (4.5 MB) — run_all.sh 에 필요
./run_all.sh                # 전체 재현 (약 3분)
./fetch_data.sh --full      # Dorn 전체 data/ (425 MB) — Dorn 노트북에 필요
./fetch_data.sh --quintana  # Quintana CSV 2개 (300 KB) — Quintana 노트북에 필요
```

Q&A 답과 그림은 [`notebooks/qa_answers.ipynb`](notebooks/qa_answers.ipynb) — 커밋된 `results/` 만 읽어서 데이터 없이 바로 열림.

---

## Presentation Q&A

> **근거 종류** — 실측 데이터는 Dorn (Tartarini 2022) 과 Quintana (2021) 둘뿐이고, **두 데이터셋 모두 머리 착용 센서가 없음** (센서는 손목 · 가방 · 실내 고정 설비). 머리에 관한 답(Q4 · Q5 · Q9)은 JOS-3 시뮬레이션 결과이며, 불쾌 지표(머리 피부온 34.5 ℃)와 냉각 크기(−6 ℃, +1.2 m/s)는 가정임.

**Q1 왜 고정 임계 제어가 실패하나** — *근거: 실측 (Dorn) · Quintana 로 재현*
- 사람마다 쾌적한 온도(중립 온도)가 28.2 ~ 31.6 ℃, "더 시원하게" 를 누르기 시작하는 온도(냉방 임계)가 26.2 ~ 33.3 ℃ 로 다름 (관측 범위 안 13명) ([`comfort_band.py`](scripts/comfort_band.py)).
- 냉방 요구율은 사람마다 1.1 ~ 96.7 %, 같은 몸 근처 온도(30 ~ 31 ℃)에서도 3 ~ 99 % ([`eda.py`](scripts/eda.py), [`dorn_tartarini2022_eda.ipynb`](notebooks/dorn_tartarini2022_eda.ipynb)).
- Quintana (17명) 에서도 6.5 ~ 99.1 %.

**Q2 무엇으로 감지하나** — *근거: 실측 (Dorn) · Quintana 로 재현*
- 착용부 바깥 공기 온도(몸 근처 온도)가 최강 신호 — 단독 추가 시 LOSO AUC +0.141, 손목 피부온은 +0.068 ([`grid_tartarini.py`](scripts/grid_tartarini.py)).
- 웨어러블 온도 3개(손목 피부온 · 몸 근처 · 가방): 0.558 → 0.697. 실내 환경 · 착의 · 활동 · 기류까지: 0.716 ([`roc2.py`](scripts/roc2.py)).
- 몸 근처 온도 센서는 Fitbit 손목 밴드 화면 위쪽에 있었음 (Dorn 원고).
- Quintana 예측 모델에서도 웨어러블 온도 단계의 상승이 가장 큼 (새 사용자 +0.05, 개인 모델 +0.17).

**Q3 체온을 추정할 수 있나** — *근거: 실측 (Dorn)*
- 못 함 — 심박으로 손목 피부온을 회귀하면 R² −0.54 로 평균값 예측(−0.54)과 같음 ([`r2_hr.py`](scripts/r2_hr.py)). 데이터에 심부 체온은 없음.
- "불쾌해질지" 분류에도 심박은 기여하지 않음 — 심박을 빼도 AUC 0.558 → 0.566 ([`roc2.py`](scripts/roc2.py)).

**Q4 어디를 식히나** — *근거: 시뮬레이션 (JOS-3)*
- 머리 냉각 시 전신 방열 −10.8 W (머리 자체 +9.77 · 나머지 16분절 −20.62). 원인은 발한 감소 — 나머지 분절의 증발 방열 −22.6 W ([`thl.py`](scripts/thl.py)).
- 냉각 1 W당으로 환산하면 머리 −1.11 로 압도적 (가슴 −0.06 · 등 −0.08 은 거의 0, 목 +0.06) ([`sim_norm.py`](scripts/sim_norm.py)).
- 머리 피부온을 낮추는 것은 머리 냉각뿐 — 다른 부위를 식히면 머리 피부온 변화 0.00 ~ +0.05 ℃ ([`sim_methods.py`](scripts/sim_methods.py)).
- 계산: 실외 33 ℃ 보행 20분 동안 한 부위만 공기 · 복사 −6 ℃, 풍속 +1.2 m/s, 맨살. 전신 방열 변화 = 17분절 피부 방열(현열 + 증발) **합계**의 차이.

**Q5 어떤 방식으로 식히나** — *근거: 시뮬레이션 (JOS-3)* · [`sim_methods.py`](scripts/sim_methods.py)

| 방식 (머리 냉각) | 머리 피부온 | 다른 부위 중 최대 피부온 하강 |
|---|---|---|
| 송풍 (풍속 +1.2 m/s) | −0.59 ℃ | 허벅지 −0.65 ℃ |
| 냉풍 (공기 −6 ℃) | −0.50 ℃ | 등 −1.02 ℃ |
| 차양 (복사 −6 ℃) | −0.46 ℃ | 가슴 −0.62 ℃ |
| 냉풍 + 송풍 | −2.00 ℃ | 등 −2.67 ℃ |
| 냉풍 + 송풍 + 차양 | −2.55 ℃ | 등 −3.29 ℃ |

- 단일 방식 중 머리에는 송풍이 가장 효과적. 냉풍 + 송풍은 단독 합(−1.09 ℃)의 약 2배.
- 머리가 다른 부위보다 더 잘 식지는 않음 — 등 · 허벅지 · 팔이 비슷하거나 큼.
- 접촉 전도(냉각판) · 상변화 소재 · 증발은 JOS-3 로 모델링할 수 없어 분석하지 않음.

**Q6 예측이 전력을 아끼나** — *근거: 시뮬레이션 (JOS-3) + 예측 정확도는 실측 (Dorn)*
- 아님 — 에너지를 아끼는 것은 자동화 (수동 0.730 → 반응형 0.550 Wh, −24.7 %) ([`sim_ladder.py`](scripts/sim_ladder.py)).
- 예측은 피크를 낮춤 — 5.5 → 4.11 W (실측 정확도, −25 %), 완전 예측이면 3.4 W ([`sim_real.py`](scripts/sim_real.py)).
- 대신 에너지는 반응형보다 +8.6 % (완전 예측) · +11.3 % (실측 정확도) 더 씀.

**Q7 전력** — *근거: 시뮬레이션 (JOS-3) + 부품 전력 추정값*
- 센싱 + AI 모듈 6.2 mW = 평균 냉각 전력의 0.43 % ([`sim_power.py`](scripts/sim_power.py)).
- 1회 충전(3.7 Wh)당 통근: 반응형 6.7회 → 예측형 + AI 6.0회.

**Q8 6요소를 다 보나** — *근거: 조도는 실측 (Dorn) · 복사 효과는 시뮬레이션 (JOS-3)*
- 복사온도는 두 데이터셋 모두 측정되지 않음. 대리변수인 조도는 직장 고정 센서값이라 실외 1,436건 중 13건에만 있음 ([`light_auc.py`](scripts/light_auc.py)).
- 조도를 넣어도 AUC 개선 없음 (0.697 → 0.691, SD ±0.085 안).
- 복사온도 33 → 50 ℃ 는 머리 피부온을 +0.60 ℃ (전신) ~ +0.82 ℃ (머리만) 올림 ([`sim_methods.py`](scripts/sim_methods.py)).
- 착의 · 활동은 4단계 자가보고, 기류는 감지 여부만 있음.

**Q9 손목 센서로 머리 냉각을 제어할 수 있나** — *근거: 시뮬레이션 (JOS-3), 머리 센서 실측 없음* · [`sim_sensor.py`](scripts/sim_sensor.py)
- 냉각이 꺼져 있을 때는 손목으로 머리 피부온을 추정할 수 있음 (손목 피부온 + 공기온도 R² 0.90).
- 손목이 머리보다 먼저 알려주지는 않음 (1분 변화 상관이 같은 분에서 최대).
- 머리를 식히면 손목은 모름 (머리 −2.58 ℃, 손목 +0.00 ~ +0.05 ℃) → 냉각 효과 확인에는 머리 쪽 신호가 필요.

---

## 데이터셋

| 데이터 | 내용 | 받기 | 라이선스 |
|---|---|---|---|
| **Dorn** — Tartarini F. et al. (2022), "Personal comfort models based on a six-month experiment using environmental parameters and data from wearables", *Indoor Air* · [repo](https://github.com/FedericoTartarini/dorn-longitudinal-tc-study) | 21,671 응답 · 20명 · 218일 · 싱가포르 | `./fetch_data.sh` (CSV) · `--full` (전체, 커밋 `57b68c9`) | LICENSE 없음 — 재배포 안 함 |
| **Quintana** et al. (2021), "Longitudinal personal thermal comfort preference data in the wild" · [Zenodo 5502441](https://doi.org/10.5281/zenodo.5502441) | 1,402 응답 · 17명 · 실외 40 % | `./fetch_data.sh --quintana` (MD5 검증) | CC-BY-4.0 |
| **JOS-3** v0.5.0 — Takahashi et al. (2021), *Energy and Buildings* 231:110575 | 체온조절 시뮬레이터 (17분절) | `pip install jos3==0.5.0` | MIT |

`./fetch_data.sh` 기본 모드는 Dorn 저장소 `main` 에서 받음 (결과는 커밋 `57b68c9` 기준).

---

## 파일 → 질문

| 파일 | 질문 |
|---|---|
| `eda.py` · `comfort_band.py` | Q1 |
| `roc2.py` · `grid_tartarini.py` · `analyze_tartarini.py` | Q2 · Q3 |
| `r2_hr.py` | Q3 |
| `sim_parts.py` · `sim_norm.py` · `thl.py` · `fig_body.py` | Q4 |
| `sim_methods.py` · `fig_methods_anim.py` | Q5 · Q8 |
| `sim_ladder.py` · `sim_real.py` · `fig_anim.py` | Q6 |
| `sim_power.py` | Q7 |
| `light_auc.py` | Q8 |
| `sim_sensor.py` | Q9 |
| `notebooks/qa_answers.ipynb` | Q1 ~ Q9 그림 |
| `notebooks/dorn_tartarini2022_eda.ipynb` · `dorn_tartarini2022_model.ipynb` | Dorn 전체 데이터 탐색 · 예측 모델 (Q1 · Q2 보조) |
| `notebooks/quintana2021_eda.ipynb` · `quintana2021_model.ipynb` | Quintana 탐색 · 예측 모델 (Q1 · Q2 재현) |

출력은 `results/*.json` · `*.log`, 그림은 `figures/`. `sim_energy.py` · `simdata.json` · `energydata.json` 은 초기 버전으로 Q&A 에 쓰지 않음.
LOSO AUC 는 **폴드별 평균**임 — 사용자끼리 예측확률을 풀링하면 기저율 차이(1.1 ~ 96.7 %)로 AUC 가 0.42 까지 떨어짐.
변경 이력은 [CHANGES.md](CHANGES.md).

---

## 시뮬레이션 가정

| 항목 | 값 |
|---|---|
| 피험체 | 25세 남성 172 cm 68 kg (JOS-3 기본) |
| 실외 조건 | 33 ℃ · RH 60 % · 풍속 0.3 m/s · 착의 0.3 clo · 보행 (PAR 2.3) |
| 냉각 크기 | 국소 공기 · 복사 −6 ℃, 풍속 +1.2 m/s — 실측 근거 없음 |
| 불쾌 임계 | 머리 피부온 34.5 ℃ |
| 통근 | 실내 5분 → 실외 11분 → 실내 9분 |
| 최대 냉각 출력 · 배터리 | 5.5 W (TEC 4.0 + 블로워 1.0 + 제어 0.5) · 3.7 Wh |

---

## 라이선스

이 저장소의 코드·노트북·문서는 [MIT License](LICENSE) 임.
**데이터셋은 포함되어 있지 않고 MIT 대상이 아님** — 각 원본의 조건을 따를 것 (위 데이터셋 표).
