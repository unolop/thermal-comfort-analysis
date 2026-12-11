#!/usr/bin/env bash
# 전체 재현. 저장소 루트에서 실행. 총 소요 약 3분.
set -eo pipefail
mkdir -p results figures
echo "[1/9] 기술통계";            python scripts/eda.py
echo "[2/9] 신호별 AUC 기여도";    python scripts/analyze_tartarini.py
echo "[3/9] 부위 x 신호 그리드";   python scripts/grid_tartarini.py
echo "[4/9] ROC 곡선 (LOSO)";     python scripts/roc2.py | tee results/roc2.log
echo "[5/9] 17분절 순위";          python scripts/sim_parts.py
echo "[6/9] 부위별 정규화";        python scripts/sim_norm.py
echo "[7/9] 제어 3단 비교";        python scripts/sim_ladder.py | tee results/ladder.log
echo "[8/9] 예측 정확도 반영";      python scripts/sim_real.py | tee results/real.log
echo "[9/9] 전력 수지";            python scripts/sim_power.py | tee results/power.log
echo "그림:"; python scripts/fig_body.py; python scripts/fig_anim.py
