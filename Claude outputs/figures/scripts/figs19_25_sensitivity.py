import sys; sys.path.insert(0,'/home/claude/figE')
from common import *
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
GREYB='#c9cfd8'
def dev(rows,xlabel,name,budget=None,fmt=None,xlim=None):
    fig,ax=plt.subplots(figsize=(10,0.55*len(rows)+1.6))
    ys=list(range(len(rows)))[::-1]
    for y,(lab,d,c) in zip(ys,rows):
        ax.barh(y,d,0.6,color=c,zorder=3)
        off=0.012*xlim
        if d<-0.7*xlim: ax.text(d+off,y,fmt(d),va='center',ha='left',fontsize=10,color='white')
        else: ax.text(d+(off if d>0 else -off),y,fmt(d),va='center',ha='left' if d>0 else 'right',fontsize=10,color=NAVY)
    ax.axvline(0,color=NAVY,lw=1.6,zorder=4)
    if budget:
        ax.axvline(budget[0],color=GREY,lw=1.1,ls=(0,(4,3)),zorder=2)
        ax.text(budget[0]-0.012*xlim,len(rows)-0.3,budget[1],ha='right',va='center',fontsize=9.5,color=GREY)
    ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows],fontsize=10.5,color=TXT)
    ax.set_xlim(-xlim,xlim); ax.set_ylim(-0.6,len(rows)-0.1+(0.5 if budget else 0))
    ax.set_xlabel(xlabel,fontsize=10.5,color=TXT,labelpad=6)
    for s in ('top','right','left'): ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color('#A6A6A6'); ax.tick_params(length=3,color='#A6A6A6',labelsize=10,labelcolor=TXT); ax.tick_params(axis='y',length=0)
    ax.legend(handles=[Patch(color=BLUE,label='Option for the hospital'),Patch(color=GREYB,label='Rejected: we keep the rule')],frameon=False,loc='lower left',bbox_to_anchor=(0,1.0),ncol=2,fontsize=9.5)
    save(fig,name)
# Figure 19: labour hours per day vs 720
R19=[('Desired service level 66/55',18,BLUE),('Productivity +10%',-45,BLUE),('Productivity +25%',-135,BLUE),('30-minute break',-36,GREYB),('Own staffing per day',-69,GREYB)]
dev(R19,'Labour hours per day compared with our design (720 h)','Figure19_sensitivity_C',fmt=lambda d:f'{720+d} h ({d:+d})'.replace('-','\u2212'),xlim=150)
# Figure 25: cost per year vs €6,927,524 (€ thousand)
R25=[('Desired service level 66/55',176,BLUE),('Productivity +10%',-302,BLUE),('Identical weekends (S4)',621,BLUE),('5 on / 2 off (S1)',23,GREYB),('30-minute break',-337,GREYB),('One type-1 nurse per shift',-249,GREYB),('Mixing 4- and 5-day lines',-166,GREYB)]
dev(R25,'Cost per year compared with our design (€6.93 million), in € thousand','Figure25_sensitivity_D',budget=(922,'Budget 2026: +€922k'),fmt=lambda d:f'{d:+d}k'.replace('-','\u2212'),xlim=1000)
