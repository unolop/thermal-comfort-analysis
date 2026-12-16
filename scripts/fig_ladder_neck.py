# -*- coding: utf-8 -*-
"""제어 비교 — 기온이 거짓말하는 날 + 7일 합계. figures/fig_ladder_neck.png"""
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
FLOOR, CEIL = C['comfort_band']
a, b = C['in_pre'], C['in_pre'] + C['out']
n = a + C['out'] + C['in_post']
t = np.arange(n)

INK, GY, GRID, SURF, RD = '#1A1A1A', '#5A6068', '#E3E0DA', '#FFFFFF', '#B23A3A'
NEUT, COOL, WARM = '#9A9284', '#3B6FB6', '#C05A02'
COLS = [NEUT, COOL, WARM]
SHORT = ["① 수동 — 아무것도 안 봄", "② 환경 반응형 — 기온만 (경쟁사 추정)", "③ 복합 — 기온 + 피부온 (제안)"]
LS = ["-", (0, (5, 2.5)), "-"]
LW = [2.0, 2.4, 2.6]

BREAK = 1          # 선선 · 땡볕 — ②가 깨지는 날
dayname = POL[keys[0]]['days'][BREAK]['name']
dta = POL[keys[0]]['days'][BREAK]['ta']

fig = plt.figure(figsize=(13.2, 4.4), facecolor=SURF)
gs = fig.add_gridspec(2, 2, width_ratios=[1.62, 1], height_ratios=[2.3, 1],
                      hspace=.18, wspace=.21)
ax = fig.add_subplot(gs[0, 0]); dx = fig.add_subplot(gs[1, 0], sharex=ax)
bx = fig.add_subplot(gs[:, 1])

for p in (ax, dx):
    p.axvspan(a, b, color='#F2F2F0', zorder=0)
ax.axhline(CEIL, color=RD, lw=1.2, ls='--', zorder=2)
ax.text(n - .2, CEIL - .24, f"상한 {CEIL:.0f} ℃", ha='right', fontsize=8.6, color=RD)

for i, (k, c, lab) in enumerate(zip(keys, COLS, SHORT)):
    y = POL[k]['days'][BREAK]['tsk']
    ax.plot(t, y, ls=LS[i], color=c, lw=LW[i], zorder=4 + i, label=lab)
    dx.step(t, POL[k]['days'][BREAK]['u'], where='mid', ls=LS[i], color=c, lw=LW[i] - .7, zorder=4 + i)

ybr = np.array(POL[keys[1]]['days'][BREAK]['tsk'])
over = ybr > CEIL
ax.fill_between(t, CEIL, ybr, where=over, color=RD, alpha=.16, zorder=3)
ax.annotate(f"기온은 {dta:.0f} ℃ — 장치가 꺼져 있는 동안\n햇빛이 피부를 {ybr.max():.2f} ℃ 까지 올림",
            xy=(float(t[over][len(t[over])//2]), ybr.max()), xytext=(1.0, CEIL + 0.52),
            fontsize=8.6, color=RD, ha='left', va='center', linespacing=1.4,
            arrowprops=dict(arrowstyle='->', color=RD, lw=1.1, connectionstyle='arc3,rad=0.2'))

_lo = min(min(POL[k]['days'][BREAK]['tsk']) for k in keys)
ax.set_ylim(_lo - 0.72, max(ybr.max(), CEIL) + 0.95)
ax.set_xlim(-.4, n - .6)
ax.set_ylabel("목 피부온 (℃)", fontsize=10, color=INK)
ax.legend(loc='lower left', fontsize=8.4, framealpha=.96, edgecolor=GRID, ncol=1)
ax.grid(alpha=.5, lw=.7, color=GRID, zorder=1); ax.set_axisbelow(True)
for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): ax.spines[sp].set_color(GRID)
ax.tick_params(colors=GY, labelsize=8.6); plt.setp(ax.get_xticklabels(), visible=False)
ax.text(a + .25, ax.get_ylim()[1] - .12, f"실외 {C['out']}분 · {dayname} · 기온 {dta:.0f} ℃",
        fontsize=8.6, color=GY, va='top')

dx.set_yticks([0, .5, 1.0]); dx.set_ylim(-.06, 1.12)
dx.set_ylabel("듀티비", fontsize=10, color=INK)
dx.set_xlabel("경과 시간 (분)", fontsize=10, color=INK)
dx.grid(alpha=.5, lw=.7, color=GRID, zorder=1); dx.set_axisbelow(True)
for sp in ('top', 'right'): dx.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): dx.spines[sp].set_color(GRID)
dx.tick_params(colors=GY, labelsize=8.6)

ND = len(POL[keys[0]]['days'])
tot = [POL[k]['total_wh'] * 1000 for k in keys]
hot = [POL[k]['hot_min'] for k in keys]
xs = np.arange(len(keys))
bx.bar(xs, tot, color=COLS, width=.56, zorder=3)
for x, v, h in zip(xs, tot, hot):
    bx.text(x, v + 14, f"{v:.0f}", ha='center', fontsize=10.5, weight='bold', color=INK)
    bx.text(x, v / 2, ("상한 초과\n%d분" % h) if h else "상한 초과\n0분", ha='center', va='center',
            fontsize=9, weight='bold', color=('#FFFFFF' if h == 0 else '#FFE3E3'))
bx.set_xticks(xs); bx.set_xticklabels(["① 수동", "② 환경\n(경쟁사)", "③ 복합\n(제안)"], fontsize=9)
bx.set_ylabel(f"{ND}일 통근 합계 전력 (mWh)", fontsize=10, color=INK)
bx.set_ylim(0, max(tot) * 1.2)
bx.grid(axis='y', alpha=.5, lw=.7, color=GRID, zorder=0); bx.set_axisbelow(True)
for sp in ('top', 'right'): bx.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): bx.spines[sp].set_color(GRID)
bx.tick_params(colors=GY, labelsize=8.6)

fig.tight_layout()
out = os.path.join(os.path.dirname(__file__), '..', 'figures', 'fig_ladder_neck.png')
fig.savefig(out, dpi=200, facecolor=SURF, bbox_inches='tight')
print("저장:", out)
