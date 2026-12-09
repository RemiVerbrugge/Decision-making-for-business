from common import *
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(10,3.8))
steps=[(5,4,'C'),(8,19,'D'),(9,40,'B'),(10,78,'A')]
xs=[1]; ys=[0]
for m,c,_ in steps: xs+=[m,m]; ys+=[ys[-1],c]
xs.append(12); ys.append(78)
ax.axvspan(2,7,color='#eef0f4',zorder=0)
ax.text(2.1,80,'Recruitment, months 2 to 7',ha='left',va='top',fontsize=9.5,color=GREY)
ax.step(xs,ys,where='post',color=NAVY,lw=2.2,zorder=3)
prev=0
for m,c,d in steps:
    ax.plot(m,c,'o',color=NAVY,ms=7,zorder=4)
    ax.text(m-0.12,c+2.5,f'{c} in place before {d} switches',ha='right',va='bottom',fontsize=10,color=NAVY)
    ax.text(m+0.1,(prev+c)/2,f'+{c-prev}',ha='left',va='center',fontsize=9.5,color=BLUE); prev=c
ax.set_xlim(1,12); ax.set_ylim(0,86)
ax.set_xticks(range(1,13)); ax.set_xticklabels([f'M{i}' for i in range(1,13)],fontsize=10,color=TXT)
ax.set_yticks([0,20,40,60,78]); ax.set_yticklabels(['0','20','40','60','78'],fontsize=10,color=TXT)
ax.set_ylabel('New nurses that must be in place',fontsize=11,color=TXT,labelpad=6)
for s in ('top','right'): ax.spines[s].set_visible(False)
for s in ('left','bottom'): ax.spines[s].set_color('#A6A6A6')
ax.tick_params(length=3,color='#A6A6A6')
save(fig,'Fig8_hiring_ramp')
