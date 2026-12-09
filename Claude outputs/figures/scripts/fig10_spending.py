import matplotlib.pyplot as plt, numpy as np
plt.rcParams['font.family']='Liberation Sans'
BLUE='#2f6fdb'; GREY='#808080'
yrs=list(range(2005,2026))
A=[-5.3,-7.1,7.8,6.7,-7.7,13.3,11.6,-3.0,17.2,10.6,9.6,8.2,27.4,9.2,18.0,7.0,14.6,9.8,0.2,5.9,3.8]
B=[-7.2,-14.5,-14.5,-13.9,-8.3,-11.2,-18.5,-19.0,-18.3,-22.0,-22.2,-16.7,-22.1,16.7,14.8,9.9,4.5,-0.3,4.7,-1.6,-1.3]
C=[15.1,12.1,11.4,6.7,18.3,22.4,15.0,19.7,19.4,17.2,15.6,20.6,5.9,-4.4,-16.5,-10.7,-0.4,-5.1,4.7,4.4,8.6]
D=[4.5,11.2,-4.2,-2.5,5.1,-14.0,-6.2,3.9,-12.5,-3.8,-1.9,-5.9,-13.4,-15.7,-16.9,-7.6,-14.8,-6.6,-5.1,-4.9,-6.3]
data={'A':A,'B':B,'C':C,'D':D}
fig,axs=plt.subplots(2,2,figsize=(8,4.6),dpi=300,sharex=True,sharey=True)
for ax,(k,v) in zip(axs.flat,data.items()):
    v=np.array(v); n=(v>0).sum()
    ax.axhline(0,color='#bbbbbb',lw=1)
    ax.axvline(2018,color='#aaaaaa',ls='--',lw=0.9)
    ax.fill_between(yrs,v,0,where=v>0,color=BLUE,alpha=0.12,interpolate=True,lw=0)
    ax.plot(yrs,v,'-o',color=BLUE,lw=1.8,ms=3)
    ax.set_title(f'Department {k}: over budget in {n} of 21 years',loc='left',fontsize=10.5,fontweight='bold',color='#1c2a4a')
    ax.set_ylim(-27,32); ax.set_yticks([-20,0,20]); ax.set_yticklabels(['−20%','0%','+20%'])
    ax.set_xticks([2005,2010,2015,2020,2025])
    for s in ['top','right']: ax.spines[s].set_visible(False)
    for s in ['left','bottom']: ax.spines[s].set_color(GREY)
    ax.tick_params(colors='#333333',labelsize=9.5)
fig.supylabel('Spending versus budget',fontsize=10.5,x=0.01)
plt.tight_layout()
plt.savefig('/home/claude/figfix/Figure10_spending_vs_budget.png',bbox_inches='tight')
