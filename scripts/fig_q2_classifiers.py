"""Plot the matched-sample Q2 classifier comparison from saved results."""
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from _fonts import use_korean_font
use_korean_font()
d=json.load(open('results/q2_classifier_comparison.json'))
stages=list(d['stages']); models=list(d['stages'][stages[0]])
colors=['#2a78d6','#eb6834','#1baf7a','#7e57c2']
fig,(ax,bx)=plt.subplots(1,2,figsize=(13,5.2),constrained_layout=True)
ax.plot([0,1],[0,1],color='#c3c2b7',lw=1,ls='--')
for model,color in zip(models,colors):
    v=d['stages'][stages[-1]][model]
    ax.plot(v['fpr'],v['tpr'],color=color,lw=2,label=f"{model}: {v['auc']:.3f}")
    bx.plot(range(len(stages)),[d['stages'][s][model]['auc'] for s in stages],color=color,lw=2,marker='o',label=model)
ax.set(xlim=(0,1),ylim=(0,1),xlabel='False-positive rate',ylabel='True-positive rate',title='All features: mean held-out-user ROC')
ax.legend(loc='lower right',fontsize=10,frameon=False)
bx.set_xticks(range(len(stages)),['Time /\nlocation','+ HR /\nresting HR','+ Skin\ntemperature','+ Near-body /\nbag temperature','+ Environment /\nactivity'])
bx.set(ylim=(.45,.80),ylabel='Mean held-out-user AUC',xlabel='Cumulative feature set',title='Same samples for every model and feature set')
for a in (ax,bx):
    a.grid(color='#e1e0d9',lw=.6); a.set_axisbelow(True)
    for spine in ('top','right'): a.spines[spine].set_visible(False)
meta=d['metadata']
fig.suptitle(f"Q2 classifier comparison · {meta['rows_complete_cases']:,} complete-case rows · {len(meta['test_users'])} held-out users",fontsize=14,weight='bold')
fig.savefig('figures/q2_classifier_comparison.png',dpi=160)
plt.close(fig)
print('Saved figures/q2_classifier_comparison.png')
