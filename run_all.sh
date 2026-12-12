#!/usr/bin/env bash
# 전체 재현. 저장소 루트에서 실행. 총 소요 약 3분.
set -eo pipefail
mkdir -p results figures
echo "[1/15] 기술통계";            python scripts/eda.py
echo "[2/15] 쾌적대 · 냉방 임계";     python scripts/comfort_band.py | tee results/comfort_band.log
echo "[3/15] 신호별 AUC 기여도";    python scripts/analyze_tartarini.py | tee results/analyze.log
echo "[4/15] 부위 x 신호 그리드";   python scripts/grid_tartarini.py | tee results/grid.log
echo "[5/15] ROC 곡선 (LOSO)";     python scripts/roc2.py | tee results/roc2.log
echo "[6/15] 심박→온도 R²";      python scripts/r2_hr.py | tee results/r2_hr.log
echo "[7/15] 조도 추가 AUC";      python scripts/light_auc.py | tee results/light_auc.log
echo "[8/15] 17분절 순위";          python scripts/sim_parts.py
echo "[9/15] 부위별 정규화";        python scripts/sim_norm.py
echo "[10/15] 머리·골반 방열 분해";   python scripts/thl.py | tee results/thl.log
echo "[11/15] 냉각 방식 × 부위";      python scripts/sim_methods.py | tee results/methods.log
echo "[12/15] 손목 센서 → 머리";     python scripts/sim_sensor.py | tee results/sensor.log
echo "[13/15] 제어 3단 비교";        python scripts/sim_ladder.py | tee results/ladder.log
echo "[14/15] 예측 정확도 반영";      python scripts/sim_real.py | tee results/real.log
echo "[15/15] 전력 수지";            python scripts/sim_power.py | tee results/power.log
echo "그림:"; python scripts/fig_body.py; python scripts/fig_anim.py; python scripts/fig_methods_anim.py
