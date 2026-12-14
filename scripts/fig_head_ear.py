# -*- coding: utf-8 -*-
"""머리 대 귀 — 전도+대류 결과 막대그래프 → figures/fig_head_ear.png

왼쪽: 국소 피부온 하강 (크기 — 체감이 얼마나 좋아지나)
오른쪽: 총방열을 건열 + 증발로 쪼갠 발산 막대 (극성 — 몸이 열을 더 버리나 덜 버리나)

Q5b (냉풍 −6 ℃ 모델) 를 대체한다. 냉풍 모델은 접촉 면적을 다루지 못해
'25 ㎠ 넥밴드 대 50 ㎠ 헤드셋' 비교가 불가능했다.
"""
import json, os, glob
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager as fm
from matplotlib.patches import Patch

for f in [f for d in ['/usr/share/fonts', os.path.expanduser('~/.local/share/fonts')]
          for f in glob.glob(d + '/**/*.tt[cf]', recursive=True) + glob.glob(d + '/**/*.otf', recursive=True)
          if any(k in os.path.basename(f) for k in ('NotoSansCJK', 'NotoSansKR', 'NanumGothic'))]:
    fm.fontManager.addfont(f)
names = {x.name for x in fm.fontManager.ttflist}
plt.rcParams['font.family'] = next((n for n in ('Noto Sans CJK KR', 'Noto Sans CJK JP',
                                                'Noto Sans KR', 'NanumGothic') if n in names), 'sans-serif')
plt.rcParams['axes.unicode_minus'] = False

R = os.path.join(os.path.dirname(__file__), '..', 'results')
D = json.load(open(os.path.join(R, 'head_ear.json')))
C = D['conditions']; B = D['baseline']
rows = D['rows']

INK, GY, GRID, SURF = '#1A1A1A', '#5A6068', '#E3E0DA', '#FFFFFF'
WARM, COOL, NEUT = '#C05A02', '#3B6FB6', '#9A9284'   # 검증 통과 (ΔE 22.4 protan)

SHORT = ["① 넥밴드\n목 25 ㎠", "② 이어폰\n4 ㎠", "③ 이어폰\n4 ㎠ + 송풍",
         "④ 헤드셋\n50 ㎠", "⑤ 헤드셋\n50 ㎠ + 송풍", "⑥ 헤드셋\n100 ㎠ + 송풍"]
y = np.arange(len(rows))[::-1]

fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.2, 5.2), facecolor=SURF,
                             gridspec_kw={'width_ratios': [1, 1.15]})

# ── 왼쪽: 국소 피부온 하강 (크기) ──────────────────────────────
loc = np.array([r['d_local'] for r in rows])
cols = [NEUT if i == 0 else WARM for i in range(len(rows))]
ax.barh(y, loc, color=cols, height=.52, zorder=3)
for yy, v in zip(y, loc):
    ax.text(v - .06, yy, f"{v:+.2f}", va='center', ha='right', fontsize=10,
            weight='bold', color=INK)
ax.axvline(0, color=GY, lw=1.0, zorder=4)
ax.set_yticks(y); ax.set_yticklabels(SHORT, fontsize=8.8)
ax.set_xlim(-2.75, .28); ax.set_xlabel("국소 피부온 변화 (℃) — 낮을수록 체감 좋음", fontsize=9.6, color=INK)
ax.set_title("체감 — 그 부위 피부가 얼마나 식나", fontsize=12, weight='bold', color=INK, loc='left', pad=10)
ax.grid(axis='x', alpha=.5, lw=.7, color=GRID, zorder=0); ax.set_axisbelow(True)
for sp in ('top', 'right', 'left'): ax.spines[sp].set_visible(False)
ax.spines['bottom'].set_color(GRID); ax.tick_params(colors=GY, labelsize=9, length=0)

# ── 오른쪽: 건열 + 증발 발산 막대 (극성) ───────────────────────
dry = np.array([r['d_dry'] for r in rows])
evp = np.array([r['d_evap'] for r in rows])
net = np.array([r['d_thl'] for r in rows])
bx.barh(y, dry, color=COOL, height=.52, zorder=3, label="건열 — 판·바람이 뽑아낸 열")
bx.barh(y, evp, color=WARM, height=.52, zorder=3, label="증발 — 땀이 꺼져 못 버린 열")
bx.scatter(net, y, s=74, color=SURF, edgecolor=INK, linewidth=1.9, zorder=6)
for yy, n in zip(y, net):
    bx.annotate(f"{n:+.1f}", (n, yy), xytext=(0, 11), textcoords='offset points',
                ha='center', fontsize=9.6, weight='bold',
                color=('#2C5F2D' if n > 0 else INK))
bx.axvline(0, color=GY, lw=1.0, zorder=4)
bx.set_yticks(y); bx.set_yticklabels([])
bx.set_xlim(-21, 13)
bx.set_xlabel("전신 방열 변화 (W) — 높을수록 몸이 열을 더 버림", fontsize=9.6, color=INK)
bx.set_title("열수지 — 몸 전체로는 열을 더 버리나", fontsize=12, weight='bold', color=WARM, loc='left', pad=10)
bx.grid(axis='x', alpha=.5, lw=.7, color=GRID, zorder=0); bx.set_axisbelow(True)
for sp in ('top', 'right', 'left'): bx.spines[sp].set_visible(False)
bx.spines['bottom'].set_color(GRID); bx.tick_params(colors=GY, labelsize=9, length=0)
bx.legend(handles=[Patch(facecolor=COOL, label="건열Δ — 판·바람이 뽑아낸 열"),
                   Patch(facecolor=WARM, label="증발Δ — 땀이 꺼져 못 버린 열"),
                   plt.Line2D([], [], marker='o', ls='', mfc=SURF, mec=INK, mew=1.9,
                              ms=8, label="총방열Δ = 두 항의 합")],
          loc='lower left', fontsize=8.6, framealpha=.96, edgecolor=GRID)
bx.annotate("①만 양수\n목은 머리 심부온을 거의 안 건드려\n땀을 끄지 않는다",
            xy=(net[0] + 1.6, y[0]), xytext=(4.6, y[0] - 0.62), fontsize=8.6, color='#2C5F2D',
            ha='left', va='center', linespacing=1.45,
            arrowprops=dict(arrowstyle='->', color='#2C5F2D', lw=1.2,
                            connectionstyle='arc3,rad=-0.25'))

fig.text(0.008, 0.012,
         f"JOS-3 v0.5.0 · 외기 {C['ta']:.0f} ℃ · 습도 {C['rh']:.0f} % · 보행 {C['minutes']}분 · 현실적 착의 · "
         f"냉각판 {C['t_plate']:.0f} ℃ · 접촉열전달계수 {C['h_c']:.0f} W/㎡·K (가정, 20~150 스윕에도 순서 불변)\n"
         f"기준선 총방열 {B['thl']:.1f} W = 건열 {B['dry']:.1f} + 증발 {B['evap']:.1f} W · "
         "JOS-3 에 귀 분절이 없어 ②③은 접촉 면적이 좁은 머리로 계산됨 · 재현 scripts/sim_head_ear.py",
         fontsize=7.4, color=GY, va='bottom')
fig.tight_layout(rect=[0, 0.075, 1, 1])
out = os.path.join(os.path.dirname(__file__), '..', 'figures', 'fig_head_ear.png')
fig.savefig(out, dpi=200, facecolor=SURF, bbox_inches='tight')
print("저장:", out)
