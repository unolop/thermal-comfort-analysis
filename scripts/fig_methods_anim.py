"""냉각 방식별 머리 피부온 — 실외 33 ℃ 보행 20분 애니메이션 (JOS-3) → figures/sim_methods.gif

sim_methods.py 와 같은 조건 · 같은 방식 크기. 머리는 기준선 · 냉각 모두 맨살.
"""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np, jos3, io, os, glob
from matplotlib import font_manager as fm
from PIL import Image

# 한글 글꼴 (환경마다 글꼴 캐시가 달라 파일을 직접 등록)
for f in [f for d in ['/usr/share/fonts', os.path.expanduser('~/.local/share/fonts'), '/Library/Fonts', 'C:/Windows/Fonts']
          for f in glob.glob(d + '/**/*.tt[cf]', recursive=True) + glob.glob(d + '/**/*.otf', recursive=True)
          if any(k in os.path.basename(f) for k in ('NotoSansCJK', 'NotoSansKR', 'NanumGothic', 'malgun'))]:
    fm.fontManager.addfont(f)
names = {x.name for x in fm.fontManager.ttflist}
plt.rcParams['font.family'] = next((n for n in ('Noto Sans CJK KR', 'Noto Sans CJK JP', 'Noto Sans KR', 'NanumGothic', 'Malgun Gothic') if n in names), 'sans-serif')
plt.rcParams['axes.unicode_minus'] = False

INK, INK2, MUTED, GRID, SURF = '#0b0b0b', '#52514e', '#898781', '#e1e0d9', '#fcfcfb'
# (이름, 공기 Δ, 복사 Δ, 풍속 Δ, 색) — 범주 슬롯 1~5 고정 순서, 기준선은 회색
METHODS = [('기준 (맨살, 냉각 없음)', 0, 0, 0, '#a8a7a0'),
           ('송풍 +1.2 m/s', 0, 0, 1.2, '#2a78d6'),
           ('냉풍 −6 ℃', -6, 0, 0, '#eb6834'),
           ('차양 복사 −6 ℃', 0, -6, 0, '#1baf7a'),
           ('냉풍 + 송풍', -6, 0, 1.2, '#eda100'),
           ('냉풍 + 송풍 + 차양', -6, -6, 1.2, '#e87ba4')]
T = 20

def series(dta, dtr, dva):
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = 26, 26, 50, 0.1, 0.4, 1.2
    m.simulate(15, 60, output=False)
    out = [float(m.Tsk[0])]
    ta = np.full(17, 33.0); tr = np.full(17, 33.0); va = np.full(17, 0.3); icl = np.full(17, 0.3)
    icl[0] = 0.0; ta[0] += dta; tr[0] += dtr; va[0] += dva
    for _ in range(T):
        m.Ta, m.Tr, m.RH, m.Va, m.Icl, m.PAR = ta, tr, 60.0, va, icl, 2.3
        m.simulate(1, 60, output=False)
        out.append(float(m.Tsk[0]))
    return np.array(out)

S = [series(dta, dtr, dva) for _, dta, dtr, dva, _ in METHODS]
lo, hi = min(s.min() for s in S) - 0.2, max(s.max() for s in S) + 0.75
frames = []
for f in range(1, T + 1):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.4), gridspec_kw=dict(width_ratios=[1.7, 1]), facecolor=SURF)
    for ax in (a1, a2):
        ax.set_facecolor(SURF)
        for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    x = np.arange(f + 1)
    for (lab, *_, c), s in zip(METHODS, S):
        a1.plot(x, s[:f + 1], color=c, lw=1.8 if lab.startswith('기준') else 2.2, label=lab)
        a1.scatter(x[-1], s[f], color=c, s=26, zorder=3)
    a1.axhline(34.5, color=MUTED, lw=1)
    a1.text(T - 0.2, 34.53, '불쾌 임계 34.5 ℃', fontsize=8.5, color=INK2, ha='right')
    a1.legend(loc='upper center', ncol=3, fontsize=7.5, frameon=False, handlelength=1.6, columnspacing=1.0)
    a1.set_xlim(0, T); a1.set_ylim(lo, hi); a1.grid(color=GRID, lw=0.6)
    a1.set_xlabel('실외 보행 경과 (분)'); a1.set_ylabel('머리 피부온 (℃)')
    a1.set_title(f'머리 피부온 — 냉각 방식별 · {f}분', loc='left', fontsize=12, fontweight='bold')
    d = [s[f] - S[0][f] for s in S[1:]]
    labs = [m[0] for m in METHODS[1:]]; cols = [m[4] for m in METHODS[1:]]
    a2.barh(labs[::-1], d[::-1], color=cols[::-1], height=0.62)
    for i, v in enumerate(d[::-1]): a2.text(v - 0.04, i, f'{v:+.2f}', va='center', ha='right', fontsize=8.5, color=INK2)
    a2.set_xlim(-2.9, 0.05); a2.axvline(0, color=MUTED, lw=0.8); a2.grid(axis='x', color=GRID, lw=0.6)
    a2.set_xlabel('기준선 대비 머리 피부온 차이 (℃)'); a2.tick_params(axis='y', labelsize=8.5)
    a2.set_title('기준 대비', loc='left', fontsize=11, fontweight='bold')
    fig.text(0.01, 0.01, 'JOS-3 · 실외 33 ℃ · RH 60 % · 보행 · 머리만 냉각 (기준 · 냉각 모두 맨살)', fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    buf = io.BytesIO(); fig.savefig(buf, format='png', dpi=90, facecolor=SURF); plt.close(fig); buf.seek(0)
    frames.append(Image.open(buf).convert('P', palette=Image.ADAPTIVE))
os.makedirs('figures', exist_ok=True)
frames[0].save('figures/sim_methods.gif', save_all=True, append_images=frames[1:] + [frames[-1]] * 6, duration=350, loop=0)
print('saved figures/sim_methods.gif ·', ' · '.join(f"{m[0]} {s[-1] - S[0][-1]:+.2f}" for m, s in zip(METHODS[1:], S[1:])))
