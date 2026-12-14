"""센서별 ROC 곡선 → figures/fig_roc_sensor.png

iButton 3개를 하나씩 떼어 그린다. 왼쪽 ROC 곡선, 오른쪽 기준선 대비 기여 막대.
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
ORDER = [("기준선 (시각 · 요일 · 실내외 · 장소)", "#9A9284", "기준선 — 센서 없음", 1.6, '-'),
         ("+ 손목 피부온 — 피부 접촉", "#B23A3A", "+ 손목 피부온 (피부 접촉)", 2.2, '-'),
         ("+ 가방 속 — 몸에서 떨어짐", "#8A8A8A", "+ 가방 속 (몸에서 떨어짐)", 2.0, '--'),
         ("+ 몸 근처 공기 — 착용부 바깥", "#C05A02", "+ 몸 근처 공기 (착용부 바깥)", 2.8, '-'),
         ("+ 세 센서 모두", "#3B6FB6", "+ 세 센서 모두", 2.0, ':')]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.4, 5.0), facecolor='white',
                             gridspec_kw={'width_ratios': [1.15, 1]})

a1.plot([0, 1], [0, 1], color=GRID, lw=1.2, ls='--', zorder=1)
a1.text(0.62, 0.56, "무작위 0.500", fontsize=8.5, color=GY, rotation=36)
for key, c, lab, lw, ls in ORDER:
    s = S[key]
    a1.plot(s['fpr'], s['tpr'], ls, color=c, lw=lw, zorder=3,
            label=f"{lab}   AUC {s['auc']:.3f}")
a1.set_xlim(0, 1); a1.set_ylim(0, 1)
a1.set_xlabel("거짓 양성률 False positive rate", fontsize=10, color=INK)
a1.set_ylabel("참 양성률 True positive rate", fontsize=10, color=INK)
a1.set_title("센서를 하나씩 더했을 때 — 같은 행 · LOSO 19명",
             fontsize=12, weight='bold', color=INK, loc='left', pad=10)
a1.legend(loc='lower right', fontsize=9, framealpha=.96, edgecolor=GRID)
a1.grid(alpha=.5, lw=.7, color=GRID)
for sp in ('top', 'right'): a1.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): a1.spines[sp].set_color(GRID)
a1.tick_params(colors=GY, labelsize=9)

BARS = [("손목 피부온\n피부에 닿음", "+ 손목 피부온 — 피부 접촉", "#B23A3A"),
        ("가방 속\n몸에서 떨어짐", "+ 가방 속 — 몸에서 떨어짐", "#8A8A8A"),
        ("몸 근처 공기\n착용부 바깥", "+ 몸 근처 공기 — 착용부 바깥", "#C05A02"),
        ("손목 피부온\n+ 몸 근처 공기", "+ 손목 피부온 & 몸 근처 공기", "#E8B27A"),
        ("세 센서 모두", "+ 세 센서 모두", "#3B6FB6")]
xs = np.arange(len(BARS))
vals = [S[k]['d_vs_base'] for _, k, _ in BARS]
sds = [S[k]['sd'] for _, k, _ in BARS]
cols = [c for _, _, c in BARS]
a2.bar(xs, vals, color=cols, width=.62, zorder=3)
for x, v, sd in zip(xs, vals, sds):
    a2.text(x, v + .006, f"+{v:.3f}", ha='center', fontsize=10, weight='bold', color=INK)
    a2.text(x, v / 2, f"±{sd:.2f}", ha='center', va='center', fontsize=7.5, color='white')
a2.set_xticks(xs); a2.set_xticklabels([b[0] for b in BARS], fontsize=8.5)
a2.set_ylabel("기준선 대비 AUC 상승", fontsize=10, color=INK)
a2.set_ylim(0, max(vals) * 1.22)
a2.set_title("착용부 바깥 공기가 피부 접촉보다 3배 기여",
             fontsize=12, weight='bold', color="#C05A02", loc='left', pad=10)
a2.grid(axis='y', alpha=.5, lw=.7, color=GRID, zorder=0)
for sp in ('top', 'right'): a2.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): a2.spines[sp].set_color(GRID)
a2.tick_params(colors=GY, labelsize=9)
a2.text(0, max(vals) * 1.14, "막대 안 숫자는 사용자 간 표준편차", fontsize=7.6, color=GY)

fig.text(0.008, 0.015,
         f"Dorn (Tartarini et al. 2022) · 세 센서가 모두 있는 {D['rows']:,}행 · 사용자 {D['users']}명 · "
         f"요구율 {D['cooler_rate']*100:.1f} % · 랜덤 포레스트 200트리 · LOSO 폴드별 ROC 수직 평균 · "
         "심박은 기여가 없어 기준선에서 제외 · 재현 scripts/roc_sensor.py",
         fontsize=7.6, color="#9AA3AB")
fig.tight_layout(rect=[0, 0.035, 1, 1])
out = os.path.join(os.path.dirname(__file__), '..', 'figures', 'fig_roc_sensor.png')
fig.savefig(out, dpi=170, facecolor='white')
print("저장:", out)
