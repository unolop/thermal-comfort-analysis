"""발표 슬라이드용 수식 이미지 → figures/eq_*.png

pptx 에는 LaTeX 이 없으므로 matplotlib mathtext 로 조판해 PNG 로 넣는다.
배경은 슬라이드와 같은 순백.
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#1A1A1A"
OUT = os.path.join(os.path.dirname(__file__), "..", "figures")

BLOCKS = {
 # ① 지배 방정식 — 85개 노드의 열수지, 음해법으로 한 번에 푼다
 "eq_balance": [
   r"$C_i\,\dfrac{dT_i}{dt} \;=\; Q_i \;-\; B_i \;-\; D_i \;-\; RES_i$",
   r"$\mathbf{A}\,\mathbf{T}^{\,n+1}=\mathbf{T}^{\,n}+\mathbf{B}\,T_o+\mathbf{Q}\;,\quad \mathbf{A}=\mathbf{I}+\dfrac{\Delta t}{C}(\mathbf{K}+\mathbf{BF})$",
 ],
 # ② 피부 방열 = 현열 + 잠열
 "eq_skin": [
   r"$THL_{sk}=SHL_{sk}+E_{sk}\;,\qquad SHL_{sk}=\dfrac{T_{sk}-T_o}{R_t}\,A$",
   r"$T_o=\dfrac{h_c T_a + h_r T_r}{h_c + h_r}\;,\qquad R_t=\dfrac{1}{(h_c+h_r)\,f_{cl}}+0.155\,clo$",
   r"$E_{sk}=w\,\dfrac{P_{sk,s}-P_a}{R_{et}}\,A\;,\qquad w=0.06+0.94\,\dfrac{E_{sw}}{E_{max}}$",
 ],
 # ③ 체온 조절 — JOS-3 의 실제 계수
 "eq_sweat": [
   r"$Sig_{sw}=371.2\,Err_{cr,\,head}\;+\;33.64\,(WRMS-CLDS)$",
   r"$E_{sw,\,i}=\chi_i\cdot Sig_{sw}\cdot 2^{\,Err_{sk}/10}\;,\qquad Err=T-T_{set}$",
 ],
 # ④ JOS-3 위에 우리가 얹은 식
 "eq_ours": [
   r"$f=\dfrac{A_{contact}}{BSA_{seg}}\qquad q_{cond}=h_c\,A\,(T_{sk}-T_{plate})$",
   r"$Q_c=\alpha I T_c-\frac{1}{2}I^2R-K\Delta T\;,\;\; P=\alpha I\Delta T+I^2R\;,\;\; COP=Q_c/P$",
 ],
}

for name, lines in BLOCKS.items():
    h = 0.46 * len(lines) + 0.10
    fig = plt.figure(figsize=(6.6, h), facecolor="white")
    for k, ln in enumerate(lines):
        fig.text(0.012, 1 - (k + 0.72) / len(lines), ln, fontsize=15.5, color=INK,
                 ha="left", va="center")
    p = os.path.join(OUT, name + ".png")
    fig.savefig(p, dpi=240, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("저장:", p)
