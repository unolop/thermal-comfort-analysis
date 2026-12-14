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
         ("+ 심박 (Fitbit · 광학 PPG)", "#B23A3A", "+ 심박 (Fitbit 광학 PPG)", 2.0, '-'),
         ("+ 손목 피부온 (iButton · 밴드 안쪽)", "#E0A0A0", "+ 손목 피부온 (iButton · 밴드 안쪽)", 2.0, '-'),
         ("+ 몸 근처 공기 (iButton · 화면 위쪽)", "#C05A02", "+ 몸 근처 공기 (iButton · 화면 위쪽)", 2.8, '-'),
         ("+ 세 iButton 모두", "#3B6FB6", "+ 세 iButton 모두", 2.0, '--'),
         ("+ iButton + 자가보고 (활동 · 착의 · 기류)", "#4F9D69", "+ 자가보고 (활동 · 착의 · 기류)", 2.4, ':')]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.4, 5.4), facecolor='white',
                             gridspec_kw={'width_ratios': [1.0, 1.15]})

a1.plot([0, 1], [0, 1], color=GRID, lw=1.2, ls='--', zorder=1)
a1.text(0.62, 0.56, "무작위 0.500", fontsize=8.5, color=GY, rotation=36)
for key, c, lab, lw, ls in ORDER:
    s = S[key]
    a1.plot(s['fpr'], s['tpr'], ls, color=c, lw=lw, zorder=3,
            label=f"{lab}   {s['auc']:.3f}")
a1.set_xlim(0, 1); a1.set_ylim(0, 1)
a1.set_xlabel("거짓 양성률 False positive rate", fontsize=10, color=INK)
a1.set_ylabel("참 양성률 True positive rate", fontsize=10, color=INK)
a1.set_title("기준선에 하나씩 더했을 때 — 같은 행 · LOSO 19명",
             fontsize=12, weight='bold', color=INK, loc='left', pad=10)
a1.legend(loc='lower right', fontsize=8.2, framealpha=.96, edgecolor=GRID)
a1.grid(alpha=.5, lw=.7, color=GRID)
for sp in ('top', 'right'): a1.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): a1.spines[sp].set_color(GRID)
a1.tick_params(colors=GY, labelsize=9)

BARS = [("심박\n광학 PPG", "+ 심박 (Fitbit · 광학 PPG)", "#B23A3A"),
        ("손목 피부온\n밴드 안쪽", "+ 손목 피부온 (iButton · 밴드 안쪽)", "#E0A0A0"),
        ("가방 속\n가방 부착", "+ 가방 속 (iButton · 가방 부착)", "#8A8A8A"),
        ("몸 근처 공기\n화면 위쪽", "+ 몸 근처 공기 (iButton · 화면 위쪽)", "#C05A02"),
        ("세 iButton\n모두", "+ 세 iButton 모두", "#3B6FB6"),
        ("+ 실내 설비\n고정 설치", "+ iButton + 실내 고정 설비 (온 · 습도)", "#B8C4D4"),
        ("+ 자가보고\n설문 응답", "+ iButton + 자가보고 (활동 · 착의 · 기류)", "#4F9D69")]
xs = np.arange(len(BARS))
vals = [S[k]['d_vs_base'] for _, k, _ in BARS]
cols = [c for _, _, c in BARS]
a2.axhline(0, color=GY, lw=1.0, zorder=2)
a2.bar(xs, vals, color=cols, width=.64, zorder=3)
for x, v in zip(xs, vals):
    a2.text(x, v + (.006 if v >= 0 else -.014), f"{v:+.3f}", ha='center',
            fontsize=9.5, weight='bold', color=INK)
a2.axvspan(4.5, 6.5, color="#FBF2F2", zorder=0)
a2.text(5.5, max(vals) * 1.10, "착용 기기로는 얻을 수 없음", ha='center', fontsize=8.6,
        weight='bold', color="#B23A3A")
a2.set_xticks(xs); a2.set_xticklabels([b[0] for b in BARS], fontsize=8.2)
a2.set_ylabel("기준선 대비 AUC 상승", fontsize=10, color=INK)
a2.set_ylim(min(vals) - .025, max(vals) * 1.22)
a2.set_title("착용부 바깥 공기가 피부 접촉의 3배 · 심박은 음수",
             fontsize=12, weight='bold', color="#C05A02", loc='left', pad=10)
a2.grid(axis='y', alpha=.5, lw=.7, color=GRID, zorder=0)
for sp in ('top', 'right'): a2.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): a2.spines[sp].set_color(GRID)
a2.tick_params(colors=GY, labelsize=9)

fig.text(0.008, 0.012,
         f"Dorn (Tartarini et al. 2022) · 모든 신호가 있는 {D['rows']:,}행 · 사용자 {D['users']}명 · "
         f"요구율 {D['cooler_rate']*100:.1f} % · 랜덤 포레스트 200트리 · LOSO 폴드별 ROC 수직 평균 · "
         "세트마다 같은 행을 써서 차이가 신호 차이만 되게 함\n"
         "자가보고 활동·착의는 4단계 설문을 숫자로 환산한 값이라 매핑 자체가 가정임 · HRV(심박 변이도)는 이 데이터셋에 없음 · 재현 scripts/roc_sensor.py",
         fontsize=7.6, color="#9AA3AB")
fig.tight_layout(rect=[0, 0.075, 1, 1])
out = os.path.join(os.path.dirname(__file__), '..', 'figures', 'fig_roc_sensor.png')
fig.savefig(out, dpi=170, facecolor='white')
print("저장:", out)
