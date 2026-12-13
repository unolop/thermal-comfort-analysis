"""조끼(등·가슴) 제어 정책 애니메이션 → figures/sim_vest_commute.gif + fig_vest_commute.png

results/ladder_vest.json 을 그린다. 배경은 슬라이드와 같은 순백 · 테두리 없음.
"""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np, json, io, os, glob
from matplotlib import font_manager as fm
from PIL import Image

for f in [f for d in ['/usr/share/fonts', os.path.expanduser('~/.local/share/fonts'),
                      '/Library/Fonts', 'C:/Windows/Fonts']
          for f in glob.glob(d + '/**/*.tt[cf]', recursive=True) + glob.glob(d + '/**/*.otf', recursive=True)
          if any(k in os.path.basename(f) for k in ('NotoSansCJK', 'NotoSansKR', 'NanumGothic', 'malgun'))]:
    fm.fontManager.addfont(f)
names = {x.name for x in fm.fontManager.ttflist}
plt.rcParams['font.family'] = next((n for n in ('Noto Sans CJK KR', 'Noto Sans CJK JP', 'Noto Sans KR',
                                                'NanumGothic', 'Malgun Gothic') if n in names), 'sans-serif')
plt.rcParams['axes.unicode_minus'] = False

R = os.path.join(os.path.dirname(__file__), '..', 'results')
d = json.load(open(os.path.join(R, 'ladder_vest.json')))
S = d['setup']
IN_PRE, OUT, IN_POST = S['phases']
T = IN_PRE + OUT + IN_POST
PMAX = S['p_max_w']; DISC = S['disc_c']
PRE = 3  # 선행 가동 분

BG = 'white'                      # 슬라이드 배경과 동일 — 테두리 없음
INK, GY, GRID = '#1A1A1A', '#5A6068', '#E3E0DA'
POL = [("수동 정출력", "manual", "#9A9284"),
       ("자동 반응형", "reactive", "#3B6FB6"),
       ("예측형 (제안)", "predictive", "#C05A02")]

ys = np.concatenate([d[k]['tsk'] for _, k, _ in POL])
LO, HI = ys.min() - 0.22, max(ys.max(), DISC) + 0.42

frames = []
for f in range(T):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.6, 5.4), sharex=True, facecolor=BG,
                                 gridspec_kw={'height_ratios': [2.1, 1], 'hspace': 0.14})
    for ax in (a1, a2):
        ax.set_facecolor(BG)
        ax.axvspan(IN_PRE, IN_PRE + OUT, color="#FBEBD8", zorder=0)
        ax.axvspan(IN_PRE - PRE, IN_PRE, color="#EFE3D3", zorder=0)
        ax.set_xlim(0, T - 1)
        ax.grid(alpha=.55, lw=.7, color=GRID)
        for s in ('top', 'right'): ax.spines[s].set_visible(False)
        for s in ('left', 'bottom'): ax.spines[s].set_color(GRID)
        ax.tick_params(colors=GY, labelsize=9)

    a1.text(IN_PRE + OUT / 2, HI - 0.09, "실외 보행 33 ℃", ha="center", va="top", fontsize=9.5,
            color="#C05A02", weight="bold")
    a1.text(IN_PRE - PRE / 2, HI - 0.09, "선행 가동", ha="center", va="top", rotation=90,
            fontsize=7.5, color="#9A7347")
    a1.text(0.4, HI - 0.09, "실내 26 ℃", ha="left", va="top", fontsize=9.5, color=GY)
    a1.text(T - 1.4, HI - 0.09, "실내 26 ℃", ha="right", va="top", fontsize=9.5, color=GY)
    a1.axhline(DISC, color="#A8352F", ls="--", lw=1.1)
    a1.text(IN_PRE + OUT + 0.4, DISC - 0.05, f"불쾌 임계 {DISC} ℃ (가정)", va="top",
            fontsize=8.5, color="#A8352F")

    for lab, k, c in POL:
        y = d[k]['tsk']
        a1.plot(range(T), y, color=c, lw=1.1, alpha=.25)
        a1.plot(range(f + 1), y[:f + 1], color=c, lw=2.4, label=lab)
        a1.plot([f], [y[f]], 'o', color=c, ms=6)
    a1.set_ylim(LO, HI)
    a1.set_ylabel("등 피부 온도 (℃)", fontsize=10, color=INK)
    a1.legend(loc="lower right", fontsize=9, framealpha=.95, edgecolor=GRID)
    a1.set_title(f"통근 1회 시뮬레이션 — {f} 분 경과   (조끼: 등 + 가슴 · JOS-3 17분절)",
                 fontsize=12, weight="bold", pad=10, color=INK)

    w = 0.26
    for i, (lab, k, c) in enumerate(POL):
        u = np.array(d[k]['u']) * PMAX
        a2.bar(np.arange(T) + (i - 1) * w, u, width=w, color=c, alpha=.22)
        a2.bar(np.arange(f + 1) + (i - 1) * w, u[:f + 1], width=w, color=c)
    a2.set_ylim(0, 6.6)
    a2.set_ylabel("냉각 출력 (W)", fontsize=10, color=INK)
    a2.set_xlabel("경과 시간 (분)", fontsize=10, color=INK)
    for i, (lab, k, c) in enumerate(POL):
        e = sum(d[k]['u'][:f + 1]) * PMAX / 60
        a2.text(T - 0.4, 6.1 - i * 0.95, f"{lab}  누적 {e*1000:4.0f} mWh",
                ha="right", va="top", fontsize=9, color=c, weight="bold")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=96, facecolor=BG, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig); buf.seek(0)
    frames.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE))

# 완성 프레임을 맨 앞에도 둔다 — PowerPoint·PDF 는 1번 프레임을 정지 화면으로 쓴다
frames = [frames[-1]] * 6 + frames + [frames[-1]] * 8
out = os.path.join(os.path.dirname(__file__), '..', 'figures')
frames[0].save(os.path.join(out, "sim_vest_commute.gif"), save_all=True,
               append_images=frames[1:], duration=380, loop=0, optimize=True)
frames[-1].convert("RGB").save(os.path.join(out, "fig_vest_commute.png"))
print("저장: figures/sim_vest_commute.gif + figures/fig_vest_commute.png")
