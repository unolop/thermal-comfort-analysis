"""AUC 기여도 그림 — 신호 하나를 더했을 때의 기여(단독)와 쌓아갈 때의 기여(누적).

두 가지를 나란히 보여주는 이유: 순위가 서로 다르기 때문.
  왼쪽  단독 기여 — 기준선에 신호 하나만 더했을 때 (grid.log)
  오른쪽 누적 기여 — 신호를 순서대로 쌓았을 때 (roc2.json)
전체 모델 안에서의 기여(SHAP)는 또 달라서 왼쪽 패널에 점으로 겹쳐 그림.
"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

R = os.path.join(os.path.dirname(__file__), "..", "results")
F = os.path.join(os.path.dirname(__file__), "..", "figures")

for fp in font_manager.findSystemFonts(fontext="ttf"):
    if any(k in os.path.basename(fp) for k in ("NanumGothic", "malgun", "AppleGothic", "NotoSansCJK", "NotoSansKR")):
        font_manager.fontManager.addfont(fp)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=fp).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False

OR, BL, GY, INK, LINE = "#C05A02", "#3B6FB6", "#8A8A8A", "#1A1A1A", "#D8DCE0"

# ── 왼쪽: 단독 기여 (grid.log 를 그대로 옮김) ──────────────────────────
BASE = 0.547
SINGLE = [("몸 근처 온도\n(손목 밴드 바깥 공기)", 0.688, "t-nb"),
          ("가방 속 온도", 0.659, "t-bag"),
          ("실내 환경 온도\n(고정 설비)", 0.651, "t-env"),
          ("손목 피부온\n(접촉)", 0.615, "t-skin"),
          ("실내 습도", 0.570, "hr-env"),
          ("활동 강도 (MET)", 0.554, "met")]
SHAP = json.load(open(os.path.join(R, "dorn_tartarini2022_eda.json")))["shap_mean_abs"]

# ── 오른쪽: 누적 (roc2.json) ─────────────────────────────────────────
roc = json.load(open(os.path.join(R, "roc2.json")))
LAD = [(k, v["auc"], v["sd"], v["folds"]) for k, v in roc.items()]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.2, 5.0),
                             gridspec_kw=dict(width_ratios=[1.05, 1], wspace=0.42))

# 왼쪽 패널 ───────────────────────────────────────────────────────────
ys = range(len(SINGLE))[::-1]
for y, (lab, auc, key) in zip(ys, SINGLE):
    gain = auc - BASE
    a1.barh(y, gain, left=BASE, height=0.56, color=OR if key == "t-nb" else "#E8B27A",
            edgecolor="white", linewidth=0.8, zorder=2)
    a1.text(auc + 0.004, y, f"{auc:.3f}  (+{gain:.3f})", va="center", fontsize=9.5,
            color=INK, fontweight="bold" if key == "t-nb" else "normal", zorder=3)
a1.axvline(BASE, color=GY, lw=1.2, ls="--", zorder=1)
a1.text(BASE + 0.003, -1.35, f"점선 = 기준선 {BASE:.3f} (심박 + 시간 + 실내외)",
        ha="left", va="center", fontsize=9, color=GY)
a1.set_yticks(list(ys)); a1.set_yticklabels([s[0] for s in SINGLE], fontsize=9.5)
a1.set_xlim(0.50, 0.76); a1.set_xlabel("AUC — 기준선에 이 신호 하나만 더했을 때", fontsize=10)


# SHAP 점 겹치기 (두 번째 x축)
a1b = a1.twiny()
mx = max(SHAP.values())
for y, (_, _, key) in zip(ys, SINGLE):
    if key in SHAP:
        a1b.plot(SHAP[key], y, "D", ms=6.5, color=BL, zorder=4,
                 markeredgecolor="white", markeredgewidth=1.0)
a1b.plot(SHAP["HR"], -0.85, "D", ms=6.5, color=BL, markeredgecolor="white", markeredgewidth=1.0)
a1b.text(SHAP["HR"] + 0.003, -0.85, "심박 (기준선 안에 있음)", va="center", fontsize=8.5, color=BL)
a1b.set_xlim(0, mx * 1.45); a1b.set_xlabel("◆ 전체 모델 안에서의 기여 (SHAP 평균 절댓값)",
                                           fontsize=9.5, color=BL)
a1b.tick_params(axis="x", colors=BL, labelsize=8.5)
a1.set_ylim(-1.5, len(SINGLE) - 0.3)

# 오른쪽 패널 ──────────────────────────────────────────────────────────
xs = range(len(LAD))
aucs = [r[1] for r in LAD]
a2.plot(xs, aucs, "-o", color=OR, lw=2.2, ms=7, zorder=3,
        markeredgecolor="white", markeredgewidth=1.4)
a2.fill_between(xs, [r[1] - r[2] for r in LAD], [r[1] + r[2] for r in LAD],
                color=OR, alpha=0.13, zorder=1, label="± 폴드 간 표준편차")
a2.axhline(0.5, color=GY, lw=1.1, ls="--", zorder=1)
a2.text(len(LAD) - 1, 0.505, "무작위 0.500", ha="right", fontsize=9, color=GY)
for i, (lab, auc, sd, folds) in enumerate(LAD):
    a2.annotate(f"{auc:.3f}", (i, auc), textcoords="offset points", xytext=(0, 11),
                ha="center", fontsize=9.5, fontweight="bold", color=INK, zorder=4)
    if i:
        d = auc - LAD[i - 1][1]
        a2.annotate(f"{d:+.3f}", (i - 0.5, (auc + LAD[i - 1][1]) / 2),
                    textcoords="offset points", xytext=(0, -15), ha="center",
                    fontsize=8.5, color=GY, zorder=4)
a2.set_xticks(list(xs))
a2.set_xticklabels(["심박 제외\n(시간·장소)", "기준선\n(+심박)", "+ 손목\n피부온",
                    "+ 몸 근처\n온도", "+ 환경·활동\n·의복·기류"], fontsize=9)
a2.set_ylabel("AUC (LOSO 폴드별 평균)", fontsize=10)
a2.set_ylim(0.44, 0.82)

a2.legend(loc="lower right", fontsize=9, frameon=False)
a2.text(0.02, 0.965, "폴드 수 20 · 20 · 20 · 19 · 19", transform=a2.transAxes,
        fontsize=8.5, color=GY, va="top")

for ax in (a1, a2, a1b):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(LINE); ax.spines["bottom"].set_color(LINE)
a1.grid(axis="x", color=LINE, lw=0.6, alpha=0.7, zorder=0)
a2.grid(axis="y", color=LINE, lw=0.6, alpha=0.7, zorder=0)

fig.text(0.008, 0.015,
         "순위가 방법에 따라 다름 — 단독 기여 1위는 몸 근처 온도(손목 밴드 바깥 공기)이지만, "
         "전체 모델 SHAP 1위는 실내 환경 온도(고정 설비)임. 심박은 단독으로 빼면 AUC 가 오르는데(0.558 → 0.566) "
         "SHAP 에서는 손목 피부온보다 높음.\n출처 — results/grid.log · results/roc2.json · "
         "results/dorn_tartarini2022_eda.json (SHAP). 데이터: Tartarini et al. 2022, Indoor Air, DOI 10.1111/ina.13160.",
         fontsize=8.3, color=GY, va="bottom", linespacing=1.5)

fig.text(0.135, 0.955, "단독 기여 — 센서를 하나 고른다면", fontsize=12.5, fontweight="bold", color=OR)
fig.text(0.585, 0.955, "누적 기여 — 센서를 쌓아갈 때", fontsize=12.5, fontweight="bold", color=OR)
fig.subplots_adjust(left=0.135, right=0.975, top=0.80, bottom=0.21)
out = os.path.join(F, "fig_auc_contrib.png")
fig.savefig(out, dpi=190)
print("저장:", out)
