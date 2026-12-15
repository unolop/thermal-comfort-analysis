# -*- coding: utf-8 -*-
"""제어 단계별 통근 시뮬레이션 — 넥밴드 전도+대류. 정지 PNG (GIF 대체).

위: 목 피부온 궤적 세 정책 · 아래: 듀티 · 오른쪽: 요약 막대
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
plt.rcParams['font.family'] = next((n for n in ('Noto Sans CJK KR', 'Noto Sans CJK JP',
                                                'Noto Sans KR', 'NanumGothic') if n in names), 'sans-serif')
plt.rcParams['axes.unicode_minus'] = False

R = os.path.join(os.path.dirname(__file__), '..', 'results')
D = json.load(open(os.path.join(R, 'ladder_neck.json')))
C = D['conditions']; POL = D['policies']
keys = list(POL.keys())

INK, GY, GRID, SURF = '#1A1A1A', '#5A6068', '#E3E0DA', '#FFFFFF'
WARM, COOL, NEUT = '#C05A02', '#3B6FB6', '#9A9284'
COLS = [NEUT, COOL, WARM]
SHORT = ["① 수동 정출력", "② 자동 반응형 (피부온)", "③ 환경 반응형 (경쟁사 추정)"]
LS = ["-", "-", (0, (5, 3))]
LW = [3.2, 2.4, 1.9]

a, b = C['in_pre'], C['in_pre'] + C['out']
n = a + C['out'] + C['in_post']
t = np.arange(n)

fig = plt.figure(figsize=(13.2, 4.3), facecolor=SURF)
gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1], height_ratios=[2.2, 1],
                      hspace=.18, wspace=.20)
ax = fig.add_subplot(gs[0, 0]); dx = fig.add_subplot(gs[1, 0], sharex=ax)
bx = fig.add_subplot(gs[:, 1])

for p in (ax, dx):
    p.axvspan(a, b, color='#F2F2F0', zorder=0)
ax.text((a + b) / 2, C['disc'] + .12, f"실외 {C['out']}분 · {C['ta_out']:.0f} ℃ · 습도 {C['rh_out']:.0f} %",
        ha='center', fontsize=9, color=GY)
ax.text(a / 2, C['disc'] + .12, f"실내 {C['ta_in']:.0f} ℃", ha='center', fontsize=8.6, color=GY)
ax.text((b + n) / 2, C['disc'] + .12, "실내 복귀", ha='center', fontsize=8.6, color=GY)

ax.axhline(C['disc'], color='#B23A3A', lw=1.1, ls='--', zorder=2)
ax.text(n - .2, C['disc'] - .26, f"더움 {C['disc']:.1f} ℃", ha='right', fontsize=8.4, color='#B23A3A')
ax.axhline(C['t_floor'], color=COOL, lw=1.1, ls=':', zorder=2)
ax.text(n - .2, C['t_floor'] + .11, f"과냉 바닥 {C['t_floor']:.1f} ℃", ha='right', fontsize=8.4, color=COOL)

for i, (k, c, lab) in enumerate(zip(keys, COLS, SHORT)):
    ax.plot(t, POL[k]['tsk'], ls=LS[i], color=c, lw=LW[i], zorder=4 + i, label=lab)
_lo = min(min(POL[k]['tsk']) for k in keys); _hi = max(max(POL[k]['tsk']) for k in keys)
ax.set_ylim(_lo - 0.62, _hi + 0.42)
ax.set_ylabel("목 피부온 (℃)", fontsize=10, color=INK)
ax.legend(loc='lower left', fontsize=8.4, framealpha=.96, edgecolor=GRID, ncol=3)
ax.grid(alpha=.5, lw=.7, color=GRID, zorder=1); ax.set_axisbelow(True)
for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): ax.spines[sp].set_color(GRID)
ax.tick_params(colors=GY, labelsize=8.6); plt.setp(ax.get_xticklabels(), visible=False)

for i, (k, c) in enumerate(zip(keys, COLS)):
    dx.step(t, POL[k]['u'], where='mid', ls=LS[i], color=c, lw=LW[i] - .8, zorder=4 + i)
dx.set_yticks([0,0.5,1.0]); dx.set_ylim(-.06, 1.12); dx.set_xlim(-.4, n - .6)
dx.set_ylabel("듀티비", fontsize=10, color=INK)
dx.set_xlabel("경과 시간 (분)", fontsize=10, color=INK)
dx.grid(alpha=.5, lw=.7, color=GRID, zorder=1); dx.set_axisbelow(True)
for sp in ('top', 'right'): dx.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): dx.spines[sp].set_color(GRID)
dx.tick_params(colors=GY, labelsize=8.6)

METRIC = [("에너지\nmWh", [POL[k]['energy_wh'] * 1000 for k in keys], "{:.0f}"),
          ("피크 전력\nW",  [POL[k]['peak_w'] for k in keys],          "{:.2f}"),
          ("피부온 진폭\n℃", [POL[k]['amp_c'] for k in keys],          "{:.2f}"),
          ("과냉 시간\n분", [POL[k]['cold_min'] for k in keys],        "{:.0f}")]
xs = np.arange(len(METRIC)); w = .26
for i, (nm, vals, fmtv) in enumerate(METRIC):
    mx = max(vals) or 1
    for j, (v, c) in enumerate(zip(vals, COLS)):
        bx.bar(i + (j - 1) * w, v / mx, width=w * .86, color=c, zorder=3)
        bx.text(i + (j - 1) * w, v / mx + .03, fmtv.format(v), ha='center',
                fontsize=8.4, weight='bold', color=INK)
bx.set_xticks(xs); bx.set_xticklabels([m[0] for m in METRIC], fontsize=8.8)
bx.set_yticks([]); bx.set_ylim(0, 1.16)
for sp in ('top', 'right', 'left'): bx.spines[sp].set_visible(False)
bx.spines['bottom'].set_color(GRID); bx.tick_params(colors=GY, length=0, labelsize=8.6)

fig.tight_layout()
out = os.path.join(os.path.dirname(__file__), '..', 'figures', 'fig_ladder_neck.png')
fig.savefig(out, dpi=200, facecolor=SURF, bbox_inches='tight')
print("저장:", out)
