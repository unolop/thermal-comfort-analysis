"""센서별 ROC 곡선 → figures/fig_roc_sensor.png

센서를 하나씩 단독으로 돌린 ROC. 자가보고(활동·착의·기류)는 라벨과 같은 설문 제출이라 제외.
왼쪽 단독 ROC 곡선, 오른쪽 전체 세트 AUC 막대.
"""
import json, os, glob
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager as fm

for f in [f for d in ['/usr/share/fonts', os.path.expanduser('~/.local/share/fonts')]
          for f in glob.glob(d + '/**/*.tt[cf]', recursive=True) + glob.glob(d + '/**/*.otf', recursive=True)
          if any(k in os.path.basename(f) for k in ('NotoSansCJK', 'NotoSansKR', 'NanumGothic'))]:
    fm.fontManager.addfont(f)
names = {x.name for x in fm.fontManager.ttflist}
plt.rcParams['font.family'] = next((n for n in ('Noto Sans CJK KR', 'Noto Sans CJK JP', 'Noto Sans KR',
                                                'NanumGothic') if n in names), 'sans-serif')
plt.rcParams['axes.unicode_minus'] = False

R = os.path.join(os.path.dirname(__file__), '..', 'results')
D = json.load(open(os.path.join(R, 'roc_sensor.json')))
S = D['sets']

INK, GY, GRID = '#1A1A1A', '#5A6068', '#E3E0DA'

ORDER = [("몸 근처 공기 단독 (iButton · 화면 위쪽)", "#C05A02", "몸 근처 공기 — iButton 화면 위쪽", 2.8, '-'),
         ("가방 속 단독 (iButton · 가방 부착)",      "#8A8A8A", "가방 속 — iButton 가방 부착",     2.2, '-'),
         ("손목 피부온 단독 (iButton · 밴드 안쪽)",   "#E0A0A0", "손목 피부온 — iButton 밴드 안쪽",   2.2, '-'),
         ("심박 단독 (Fitbit · 광학 PPG)",         "#B23A3A", "심박 — Fitbit 광학 PPG",         2.0, '-'),
         ("시각 · 요일 단독 (센서 없음)",            "#B9B3A8", "시각 · 요일 — 센서 없음",          1.6, '-'),
         ("세 iButton + 심박",                    "#3B6FB6", "세 iButton + 심박",               2.6, '--')]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14.2, 5.9), facecolor='white',
                             gridspec_kw={'width_ratios': [1.0, 1.1]})

a1.plot([0, 1], [0, 1], color=GRID, lw=1.2, ls='--', zorder=1)
a1.text(0.63, 0.57, "무작위 0.500", fontsize=8.5, color=GY, rotation=36)
for key, c, lab, lw, ls in ORDER:
    r = S[key]
    a1.plot(r['fpr'], r['tpr'], ls, color=c, lw=lw, zorder=3, label=f"{lab}   {r['auc']:.3f}")
a1.set_xlim(0, 1); a1.set_ylim(0, 1)
a1.set_xlabel("거짓 양성률 False positive rate", fontsize=10, color=INK)
a1.set_ylabel("참 양성률 True positive rate", fontsize=10, color=INK)
a1.set_title("센서 하나만으로 — 기준선을 얹지 않은 독립 비교",
             fontsize=12, weight='bold', color=INK, loc='left', pad=10)
a1.legend(loc='lower right', fontsize=8.4, framealpha=.96, edgecolor=GRID)
a1.grid(alpha=.5, lw=.7, color=GRID)
for sp in ('top', 'right'): a1.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): a1.spines[sp].set_color(GRID)
a1.tick_params(colors=GY, labelsize=9)

KIND_C = {"단독": "#C05A02", "맥락": "#B9B3A8", "조합": "#3B6FB6", "제품": "#2C5F2D"}
SHORT = {"손목 피부온 단독 (iButton · 밴드 안쪽)": "손목 피부온\n밴드 안쪽",
         "몸 근처 공기 단독 (iButton · 화면 위쪽)": "몸 근처 공기\n화면 위쪽",
         "가방 속 단독 (iButton · 가방 부착)": "가방 속\n가방 부착",
         "심박 단독 (Fitbit · 광학 PPG)": "심박\n광학 PPG",
         "시각 · 요일 단독 (센서 없음)": "시각·요일\n센서 없음",
         "실내외 · 장소 단독 (센서 없음)": "실내외·장소\n센서 없음",
         "세 iButton": "세 iButton",
         "세 iButton + 심박": "세 iButton\n+ 심박",
         "세 iButton + 시각 · 요일": "+ 시각·요일",
         "세 iButton + 시각 · 요일 + 실내외 · 장소": "+ 시각·요일\n+ 실내외·장소"}
keys = list(S.keys())
xs = np.arange(len(keys))
vals = [S[k]['auc'] for k in keys]
errs = [S[k]['sd'] for k in keys]
cols = [KIND_C[S[k]['kind']] for k in keys]
a2.axhline(0.5, color="#B23A3A", lw=1.2, ls='--', zorder=2)
a2.text(len(keys) - .4, 0.505, "무작위 0.500", fontsize=8.4, color="#B23A3A", ha='right')
a2.bar(xs, vals, color=cols, width=.66, zorder=3)
a2.errorbar(xs, vals, yerr=errs, fmt='none', ecolor=GY, elinewidth=1.1, capsize=3, zorder=4)
for x, v in zip(xs, vals):
    a2.text(x, v + max(errs) + .008, f"{v:.3f}", ha='center', fontsize=9, weight='bold', color=INK)
a2.set_xticks(xs); a2.set_xticklabels([SHORT[k] for k in keys], fontsize=7.6, rotation=28, ha='right', rotation_mode='anchor')
a2.set_ylabel("LOSO 평균 AUC", fontsize=10, color=INK)
a2.set_ylim(0.45, max(vals) + max(errs) + .045)
a2.set_title("가장 센 단일 신호는 몸 근처 공기 · 피부 접촉은 약함",
             fontsize=12, weight='bold', color="#C05A02", loc='left', pad=10)
a2.grid(axis='y', alpha=.5, lw=.7, color=GRID, zorder=0)
for sp in ('top', 'right'): a2.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): a2.spines[sp].set_color(GRID)
a2.tick_params(colors=GY, labelsize=9)
from matplotlib.patches import Patch
a2.legend(handles=[Patch(facecolor=c, label=k) for k, c in KIND_C.items()],
          loc='upper left', fontsize=8.2, ncol=4, framealpha=.96, edgecolor=GRID)

fig.text(0.008, 0.012,
         f"Dorn (Tartarini et al. 2022) · 세 iButton 과 심박이 모두 있는 {D['rows']:,}행 · 사용자 {D['users']}명 · "
         f"요구율 {D['cooler_rate']*100:.1f} % · 랜덤 포레스트 200트리 · LOSO 폴드별 ROC 수직 평균 · 오차막대는 폴드 간 표준편차\n"
         "자가보고(활동·착의·기류)는 라벨 thermal 과 같은 설문 제출이라 전부 제외 — 예측이 아니라 동시 응답 · "
         "HRV(심박 변이도)는 이 데이터셋에 없음 · 재현 scripts/roc_sensor.py",
         fontsize=7.4, color=GY, va='bottom')
fig.tight_layout(rect=[0, 0.075, 1, 1])
out = os.path.join(os.path.dirname(__file__), '..', 'figures', 'fig_roc_sensor.png')
fig.savefig(out, dpi=200, facecolor='white', bbox_inches='tight')
print("저장:", out)
