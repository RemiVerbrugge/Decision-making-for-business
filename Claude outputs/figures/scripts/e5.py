from common import *
import matplotlib.pyplot as plt
P=[(0,1279,6462),(1,719,6504),(5,508,7107),(20,304,7527)]
xs=[p[1] for p in P]; ys=[p[2] for p in P]
fig,ax=plt.subplots(figsize=(10,4.8))
ax.plot(xs,ys,color=BLUE,lw=2,zorder=2)
for w,x,y in P:
    ax.plot(x,y,'o',ms=9 if w==1 else 7,color=NAVY if w==1 else BLUE,zorder=3)
OFF_={0:(0,12,'center','bottom'),1:(0,-14,'center','top'),5:(-10,0,'right','center'),20:(-10,0,'right','center')}
for w,x,y in P:
    dx,dy,ha,va=OFF_[w]
    lab=f'Weight {w}' + (' (ours): 719 days, 6,504 points' if w==1 else '')
    ax.annotate(lab,(x,y),xytext=(dx,dy),textcoords='offset points',ha=ha,va=va,fontsize=10,color=NAVY if w==1 else BLUE,fontweight='bold' if w==1 else 'normal')
ax.set_xlim(1400,200); ax.set_ylim(6200,7800)
T=[1400,1200,1000,800,600,400,200]
ax.set_xticks(T); ax.set_xticklabels([f'{v:,}' for v in T],fontsize=10,color=TXT)
YT=[6200,6600,7000,7400,7800]
ax.set_yticks(YT); ax.set_yticklabels([f'{v:,}' for v in YT],fontsize=10,color=TXT)
ax.set_xlabel('Nurse-days that differ from the cyclic roster',fontsize=11,color=TXT,labelpad=6)
ax.set_ylabel('Wish points',fontsize=11,color=TXT,labelpad=6)
for s in ('top','right'): ax.spines[s].set_visible(False)
for s in ('left','bottom'): ax.spines[s].set_color('#A6A6A6')
ax.tick_params(length=3,color='#A6A6A6')
save(fig,'FigE5_weight')
