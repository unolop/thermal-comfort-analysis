#!/usr/bin/env bash
# 전체 재현. 저장소 루트에서 실행. 총 소요 약 3분.
set -eo pipefail
mkdir -p results figures
echo "[1/12] 기술통계";            python scripts/eda.py
echo "[2/12] 신호별 AUC 기여도";    python scripts/analyze_tartarini.py
echo "[3/12] 부위 x 신호 그리드";   python scripts/grid_tartarini.py
echo "[4/12] ROC 곡선 (LOSO)";     python scripts/roc2.py | tee results/roc2.log
echo "[5/12] 심박→온도 R²";      python scripts/r2_hr.py | tee results/r2_hr.log
echo "[6/12] 조도 추가 AUC";      python scripts/light_auc.py | tee results/light_auc.log
echo "[7/12] 17분절 순위";          python scripts/sim_parts.py
echo "[8/12] 부위별 정규화";        python scripts/sim_norm.py
echo "[9/12] 냉각 방식 × 부위";      python scripts/sim_methods.py | tee results/methods.log
echo "[10/12] 제어 3단 비교";        python scripts/sim_ladder.py | tee results/ladder.log
echo "[11/12] 예측 정확도 반영";      python scripts/sim_real.py | tee results/real.log
echo "[12/12] 전력 수지";            python scripts/sim_power.py | tee results/power.log
echo "그림:"; python scripts/fig_body.py; python scripts/fig_anim.py
