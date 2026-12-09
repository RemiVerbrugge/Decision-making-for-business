import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
plt.rcParams['font.family']='Liberation Sans'
BLUE='#2f6fdb'; NAVY='#1c2a4a'; LIGHT='#a9c3f0'; GREYB='#c9cfd8'; GREY='#808080'; RED='#1c2a4a'; TXT='#333333'
def style(ax):
    for s in ['top','right']: ax.spines[s].set_visible(False)
    for s in ['left','bottom']: ax.spines[s].set_color(GREY)
    ax.tick_params(colors=TXT,labelsize=9.5)
x=np.arange(4)

dep=['Department A','Department B','Department C','Department D']
wage=np.array([2047494,1382610,1093811,1683609])/1e6; bud=np.array([2445413,1548530,1281042,2574350])/1e6
fig,ax=plt.subplots(figsize=(8,3.6),dpi=300)
ax.bar(x,wage,width=0.55,color=BLUE,zorder=3); ax.bar(x,[0.18]*4,bottom=wage,width=0.55,color=LIGHT,zorder=3)
for i in x:
    ax.hlines(bud[i],i-0.38,i+0.38,color=RED,lw=2.2,zorder=4)
    m=(bud[i]-wage[i]-0.18)*1000
    t=f'margin €{m:.0f}k' if m>=0 else f'€{-m:.0f}k over budget'
    ax.text(i,max(bud[i],wage[i]+0.18)+0.05,t,ha='center',va='bottom',fontsize=10,fontweight='bold',color=NAVY)
ax.set_xticks(x); ax.set_xticklabels(dep,fontsize=10); ax.set_ylim(0,2.95)
ax.set_ylabel('€ million per year',fontsize=10.5); style(ax); ax.tick_params(axis='x',length=0)
ax.legend(handles=[Line2D([],[],color=RED,lw=2.2,label='Budget 2026 (Case B)'),Patch(color=BLUE,label='Wages (S3)'),Patch(color=LIGHT,label='Shift overhead (€180k)')],
          frameon=False,loc='upper center',bbox_to_anchor=(0.5,1.12),ncol=3,fontsize=9.5)
plt.tight_layout(); plt.savefig('/home/claude/figfix/Figure22_cost_budget_D.png',bbox_inches='tight')
