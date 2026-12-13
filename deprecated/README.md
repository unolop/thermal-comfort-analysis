# deprecated

초기 버전. **Q&A 어느 답에도 쓰지 않음** — `run_all.sh` 도 실행하지 않음.

| 파일 | 대체한 것 | 왜 버렸나 |
|---|---|---|
| `sim_energy.py` · `simdata.json` · `energydata.json` | `scripts/sim_ladder.py` · `scripts/sim_real.py` | 반응형 임계값을 거칠게 잡아 반응형을 과대평가했음. 이분탐색으로 평균 머리 피부온을 맞춰 다시 비교하자 결론이 뒤집힘 — 에너지를 아끼는 것은 자동화이고 예측은 에너지를 더 씀 (CHANGES.md 2026-12-11 참조) |

여기 수치는 인용하지 말 것.
