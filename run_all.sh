#!/usr/bin/env bash
# 전체 재현. 저장소 루트에서 실행. 총 소요 약 3분.
set -eo pipefail
mkdir -p results figures
echo "[1/16] 기술통계";            python scripts/eda.py
echo "[2/16] 쾌적대 · 냉방 임계";     python scripts/comfort_band.py | tee results/comfort_band.log
echo "[3/16] 신호별 AUC 기여도";    python scripts/analyze_tartarini.py | tee results/analyze.log
echo "[4/16] 부위 x 신호 그리드";   python scripts/grid_tartarini.py | tee results/grid.log
echo "[5/16] ROC 곡선 (LOSO)";     python scripts/roc2.py | tee results/roc2.log
echo "Q2 classifier comparison:"; python scripts/compare_q2_classifiers.py | tee results/q2_classifier_comparison.log
echo "[6/16] 심박→온도 R²";      python scripts/r2_hr.py | tee results/r2_hr.log
echo "[7/16] 조도 추가 AUC";      python scripts/light_auc.py | tee results/light_auc.log
echo "[8/16] 17분절 순위";          python scripts/sim_parts.py
echo "[9/16] 부위별 정규화";        python scripts/sim_norm.py
echo "[10/16] 머리·골반 방열 분해";   python scripts/thl.py | tee results/thl.log
echo "[11/16] 냉각 방식 × 부위";      python scripts/sim_methods.py | tee results/methods.log
echo "[12/16] 손목 센서 → 머리";     python scripts/sim_sensor.py | tee results/sensor.log
echo "[13/16] 시뮬레이션 타당성";     python scripts/sim_validity.py | tee results/validity.log
echo "[14/16] 제어 3단 비교";        python scripts/sim_ladder.py | tee results/ladder.log
echo "[15/16] 예측 정확도 반영";      python scripts/sim_real.py | tee results/real.log
echo "[16/16] 전력 수지";            python scripts/sim_power.py | tee results/power.log
echo "그림:"; python scripts/fig_body.py; python scripts/fig_anim.py; python scripts/fig_methods_anim.py

python scripts/fig_q2_classifiers.py
