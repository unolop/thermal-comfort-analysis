"""열전소자 데이터시트 → 우리 −6 ℃ 가정이 물리적으로 가능한가.

'등가 외기 −6 ℃'는 지금까지 근거 없는 선택값이었다 (README 다시 확인할 것 #1).
데이터시트 4개 값(Qmax, ΔTmax, Imax, Vmax)에서 소자 물성을 역산하면
그 가정이 실제 소자로 달성 가능한지, 전기를 얼마나 쓰는지 계산할 수 있다.

표준 변환 (Th 기준):
    α = Vmax / Th
    R = (Th − ΔTmax)·Vmax / (Imax·Th)
    K = (Th − ΔTmax)·Imax·Vmax / (2·Th·ΔTmax)
    Qc = α·I·Tc − ½I²R − K·ΔT          흡열량
    P  = α·I·ΔT + I²R                   전기 입력
"""
import json, os
import numpy as np

def params(Qmax,dTmax,Imax,Vmax,Th_C=25.0):
    Th=Th_C+273.15
    return Vmax/Th, (Th-dTmax)*Vmax/(Imax*Th), (Th-dTmax)*Imax*Vmax/(2*Th*dTmax)

def Qc(a,R,K,I,Tc_C,Th_C): return a*I*(Tc_C+273.15) - 0.5*I*I*R - K*(Th_C-Tc_C)
def Pin(a,R,I,Tc_C,Th_C):  return a*I*(Th_C-Tc_C) + I*I*R

TH=40.0   # 방열측 — 외기 33 ℃ + 소형 히트싱크 (가정)
MODS=[("TEC1-12706 (40×40 mm · LG Plate 급)",50.0,66.0,6.4,14.4),
      ("CP60240 (20×20 mm · 조끼용)",13.0,66.0,6.0,3.8)]
rows=[]
print(f"방열측 Th {TH} ℃ (외기 33 ℃ + 소형 히트싱크 가정) · 전기 입력 6 W 이내에서 COP 최대점\n")
for name,Qm,dTm,Im,Vm in MODS:
    a,R,K=params(Qm,dTm,Im,Vm)
    print(f"=== {name} ===  α {a:.4f} V/K · R {R:.3f} Ω · K {K:.3f} W/K")
    print(f"{'냉각판':>7}{'ΔT':>6}{'전류':>8}{'흡열':>9}{'전기입력':>9}{'COP':>7}")
    for Tc in (34,30,28,26):
        best=None
        for I in np.arange(0.05,Im,0.01):
            q=Qc(a,R,K,I,Tc,TH); p=Pin(a,R,I,Tc,TH)
            if q>0 and p<6.0 and (best is None or q/p>best[3]): best=(I,q,p,q/p)
        if best:
            print(f"{Tc:>6}℃{TH-Tc:>5.0f}℃{best[0]:>7.2f}A{best[1]:>8.2f}W{best[2]:>8.2f}W{best[3]:>7.2f}")
            rows.append(dict(module=name,plate_c=Tc,dT=TH-Tc,current_a=round(best[0],2),
                             qc_w=round(best[1],2),p_w=round(best[2],2),cop=round(best[3],2)))
    print()
print("읽는 법 — 28 ℃ 냉각판을 2.4 W 로 유지하면서 7.4 W 를 뽑는다. 우리 가정 4 W 보다 여유가 있다.")
print("          즉 '−6 ℃ 가정'은 소자로 달성 가능하고, 병목은 소자가 아니라 피부 접촉 면적이다.")
print("          COP 는 운전점에 따라 2.5~6.8 — 기존 문서의 COP 0.7 은 과도하게 비관적이었다.")
json.dump(dict(th_c=TH,note="데이터시트 역산 · 실측 아님",rows=rows),
          open(os.path.join(os.path.dirname(__file__),'..','results','tec.json'),'w'),
          ensure_ascii=False,indent=1)
print("\n저장: results/tec.json")
