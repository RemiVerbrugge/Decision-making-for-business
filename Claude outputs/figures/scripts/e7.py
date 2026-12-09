from common import *
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(10,4.3))
B=7.849335; P=6.94; R=0.330639; F=0.04
rows=[('Spent in 2025',7.70,'#c9cfd8',None,'our plan saves €0.76 M'),
      ('Budget 2026 (Case B)',B,'#c9cfd8',None,''),
      None,
      ('Our plan',P,NAVY,None,'€0.91 M below budget'),
      ('with a 30% reserve',P,NAVY,R,f'€{B-P-R:.2f} M below budget'),
      ('with full-time hires only',P,NAVY,F,'€0.87 M below budget'),
      ('with both options',P,NAVY,R+F,f'€{B-P-R-F:.2f} M below budget')]
ys=[]; y=len(rows)-1; labs=[]
for r in rows:
    if r is None: y-=0.5; continue
    ys.append(y); labs.append(r[0]); y-=1
for y,r in zip(ys,[r for r in rows if r]):
    lab,v,c,add,note=r
    ax.barh(y,v,0.62,color=c,zorder=2); tot=v
    if add: ax.barh(y,add,0.62,left=v,color=BLUE,zorder=2); tot=v+add
    bold='bold' if lab=='Our plan' else 'normal'
    ax.text(tot-0.06,y,f'€{tot:.2f} M',va='center',ha='right',fontsize=10,color='white' if c==NAVY else NAVY,fontweight=bold,zorder=4)
    if note: ax.text(B+0.12,y,note,va='center',ha='left',fontsize=10.5 if bold=='bold' else 10,color=NAVY if lab!='Spent in 2025' else GREY,fontweight=bold)
ax.axvline(B,color=GREY,lw=1,ls=(0,(4,3)),zorder=3)
ax.text(B+0.06,ys[0]+0.55,'Budget 2026',ha='left',va='bottom',fontsize=9.5,color=GREY)
ax.set_yticks(ys); ax.set_yticklabels(labs,fontsize=10.5,color=TXT)
for t,l in zip(ax.get_yticklabels(),labs):
    if l.startswith('with'): t.set_color(GREY)
ax.set_xlim(0,9.9); ax.set_ylim(ys[-1]-0.6,ys[0]+0.9)
ax.set_xticks([0,2,4,6,8]); ax.set_xticklabels(['0','2','4','6','8'],fontsize=10,color=TXT)
ax.set_xlabel('€ million per year',fontsize=11,color=TXT,labelpad=6)
for s in ('top','right'): ax.spines[s].set_visible(False)
for s in ('left','bottom'): ax.spines[s].set_color('#A6A6A6')
ax.tick_params(length=3,color='#A6A6A6'); ax.tick_params(axis='y',length=0)
# legend
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=NAVY,label='Our plan'),Patch(color=BLUE,label='Extra cost of the option')],loc='lower left',bbox_to_anchor=(0,1.0),fontsize=9.5,frameon=False,ncol=2)
save(fig,'Fig7_cost_options')
