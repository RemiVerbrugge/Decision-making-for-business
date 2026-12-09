from common import *
import matplotlib.pyplot as plt
fig,(a,b)=plt.subplots(1,2,figsize=(10,3.9),gridspec_kw={'width_ratios':[1.25,1],'wspace':0.28})
# left: demand peak alone (department A, 84 shift-days, no extra hires)
lv=['10/10/7','12/12/8','13/13/9','14/14/10','16/16/11']; up=['our plan','+19%','+30%','+41%','+59%']
sh=[0,0,11,53,67]; pc=[100*s/84 for s in sh]
a.bar(range(5),pc,0.6,color=NAVY,zorder=2)
for i,(p,s) in enumerate(zip(pc,sh)): a.text(i,p+2,'0' if s==0 else f'{p:.0f}%',ha='center',va='bottom',fontsize=10,color=NAVY)
a.set_xticks(range(5)); a.set_xticklabels([f'{l}\n{u}' for l,u in zip(lv,up)],fontsize=9.5,color=TXT)
a.set_ylim(0,100); a.set_yticks([0,25,50,75,100]); a.set_yticklabels(['0','25','50','75','100'],fontsize=10,color=TXT)
a.set_ylabel('Shift-days below the minimum (%)',fontsize=10.5,color=TXT,labelpad=6)
a.set_xlabel('Minimum staffing early/late/night, department A',fontsize=10.5,color=TXT,labelpad=6)
a.set_title('Demand peak alone',fontsize=11,color=NAVY,fontweight='bold',loc='left',pad=10)
# right: peak of +19% combined with sickness, at most two call-ins
import numpy as np
x=np.arange(2); w=0.34
v1=[0.0,0.22]; v2=[0.0,3.78]
b.bar(x-w/2,v1,w,color=LIGHT,zorder=2,label='Normal absence (8.57%)')
b.bar(x+w/2,v2,w,color=NAVY,zorder=2,label='Flu wave (12%)')
for xi,v in zip(x-w/2,v1): b.text(xi,v+(0.08 if v==0 else 0.03),'0' if v==0 else f'{v:.2f}%',ha='center',va='bottom',fontsize=10,color=NAVY)
for xi,v in zip(x+w/2,v2): b.text(xi,v+0.08,'0' if v==0 else f'{v:.2f}%',ha='center',va='bottom',fontsize=10,color=NAVY)
b.set_xticks(x); b.set_xticklabels(['Normal demand\n10/10/7','Demand peak\n12/12/8'],fontsize=9.5,color=TXT)
b.axhline(0.5,color=GREY,lw=1,ls=(0,(4,3)),zorder=1); b.text(-0.52,0.56,'our limit: 0.5%',ha='left',va='bottom',fontsize=9.5,color=GREY)
b.set_ylim(0,5); b.set_xlim(-0.55,1.55); b.set_yticks([0,1,2,3,4,5]); b.set_yticklabels(['0','1','2','3','4','5'],fontsize=10,color=TXT)
b.set_title('Demand peak and sickness together',fontsize=11,color=NAVY,fontweight='bold',loc='left',pad=10)
b.legend(fontsize=9.5,frameon=False,loc='upper left',bbox_to_anchor=(0,1.0)); b.set_xlabel('At most two call-ins per nurse per month',fontsize=10.5,color=TXT,labelpad=6)
for ax in (a,b):
    for s in ('top','right'): ax.spines[s].set_visible(False)
    for s in ('left','bottom'): ax.spines[s].set_color('#A6A6A6')
    ax.tick_params(length=3,color='#A6A6A6')
save(fig,'FigE_stress')
