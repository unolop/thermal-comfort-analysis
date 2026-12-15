#!/usr/bin/env bash
# 전체 재현. 저장소 루트에서 실행. 총 소요 약 3분.
set -eo pipefail
mkdir -p results figures
echo "[1/22] 기술통계";            python scripts/eda.py
echo "[2/22] 쾌적대 · 냉방 임계";     python scripts/comfort_band.py | tee results/comfort_band.log
echo "[3/22] 신호별 AUC 기여도";    python scripts/analyze_tartarini.py | tee results/analyze.log
echo "[4/22] 부위 x 신호 그리드";   python scripts/grid_tartarini.py | tee results/grid.log
echo "[5/22] ROC 곡선 (LOSO)";     python scripts/roc2.py | tee results/roc2.log
echo "[6/22] 심박→온도 R²";      python scripts/r2_hr.py | tee results/r2_hr.log
echo "[7/22] 조도 추가 AUC";      python scripts/light_auc.py | tee results/light_auc.log
echo "[8/22] 17분절 순위";          python scripts/sim_parts.py
echo "[9/22] 부위별 정규화";        python scripts/sim_norm.py
echo "[10/22] 머리·골반 방열 분해 (구판)"; python scripts/thl.py | tee results/thl.log
echo "[11/22] 냉각 방식 × 부위";      python scripts/sim_methods.py | tee results/methods.log
echo "[12/22] 손목 센서 → 머리";     python scripts/sim_sensor.py | tee results/sensor.log
echo "[13/22] 제어 3단 비교";        python scripts/sim_ladder.py | tee results/ladder.log
echo "[14/22] 예측 정확도 반영";      python scripts/sim_real.py | tee results/real.log
echo "[15/22] 전력 수지";            python scripts/sim_power.py | tee results/power.log
echo "[16/22] LG Plate 기준선";  python scripts/sim_baseline_lg.py | tee results/baseline_lg.log
echo "[17/22] 부위별 상승 순서";  python scripts/sim_onset.py | tee results/onset.log
echo "[18/22] 조끼 구성 비교";      python scripts/sim_vest.py
echo "[19/22] 부위별 전신 방열 (현행)"; python scripts/sim_bodymap.py | tee results/bodymap.log
echo "[20/22] 접촉 전도 · TEC";     python scripts/sim_contact.py | tee results/contact.log; python scripts/sim_tec.py | tee results/tec.log
echo "[21/22] 제어 3단 비교 (조끼)";  python scripts/sim_ladder_vest.py | tee results/ladder_vest.log
echo "[22/22] 전력 수지 (조끼)";     python scripts/sim_power_vest.py | tee results/power_vest.log
echo "센서별 ROC 분리";             python scripts/roc_sensor.py | tee results/roc_sensor.log
echo "같은 와트 비교";               python scripts/sim_equalwatt.py | tee results/equalwatt.log
echo "효율 지표";                   python scripts/sim_efficiency.py | tee results/efficiency.log
echo "발한 경로 분해";               python scripts/sim_sweat_path.py | tee results/sweat_path.log
echo "최소 변경안 비교 (넥밴드 개조 vs 조끼)"; python scripts/sim_minimal.py | tee results/minimal.log
echo "지표 의존성 점검";             python scripts/sim_metric.py | tee results/metric.log
echo "그림:"; python scripts/fig_body.py; python scripts/fig_vest.py; python scripts/fig_anim_vest.py
python scripts/fig_auc_contrib.py; python scripts/fig_roc_sensor.py; python scripts/fig_equations.py
echo "구판 그림 (머리 기준, 결론 근거 아님):"; python scripts/fig_anim.py; python scripts/fig_methods_anim.py
python3 scripts/fig_head_ear.py
python3 scripts/sim_ladder_neck.py
python3 scripts/fig_ladder_neck.py
