from common import *
import csv, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from collections import defaultdict
# source: data/output/analysis/extension_grid.csv; mean over the four departments, as in notebook D5 (cell 91/95)
acc=defaultdict(list)
for r in csv.DictReader(open(D+'output/analysis/extension_grid.csv')):
    acc[(float(r['absence']),float(r['buffer']),int(r['max calls']))].append(float(r['below minimum (%)']))
M={k:sum(v)/len(v) for k,v in acc.items()}
bufs=[0,0.10,0.15,0.20,0.25,0.30,0.40]; calls=[0,1,2,3]; clab=['0','1','2','3']
def fmt(v):
    if v<0.005: return '0'
    if v<1:
        from decimal import Decimal,ROUND_HALF_UP
        return str(Decimal(repr(round(v,6))).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
    if v<20:
        from decimal import Decimal,ROUND_HALF_UP
        return str(Decimal(repr(round(v,6))).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP))
    return f'{v:.0f}'
def col(v): return (OFF,NAVY) if v<0.5 else ((LIGHT,NAVY) if v<5 else (NAVY,'white'))
fig,ax=plt.subplots(figsize=(10,4.9)); ax.axis('off')
cw,ch=1.25,0.62; gx=1.6
ax.set_xlim(-1.6,2*4*cw+gx+0.2); ax.set_ylim(len(bufs)*ch+1.25,-1.8)
for p,(ab,title) in enumerate([(0.0857,'Normal absence (8.57%)'),(0.12,'Flu wave (12%)')]):
    x0=p*(4*cw+gx)
    ax.text(x0+2*cw,-1.45,title,ha='center',va='center',fontsize=11,color=NAVY,fontweight='bold')
    ax.text(x0+2*cw,-0.92,'Call-ins allowed per nurse per month',ha='center',va='center',fontsize=9.5,color=NAVY)
    for j,l in enumerate(clab): ax.text(x0+j*cw+cw/2,-0.4,l,ha='center',va='center',fontsize=9.5,color=TXT,fontweight='bold' if j==2 else 'normal')
    for i,b in enumerate(bufs):
        if p==0: pass
        ax.text(x0-0.12,i*ch+ch/2,f'{int(round(b*100))}%',ha='right',va='center',fontsize=9.5,color=TXT,fontweight='bold' if b==0.25 else 'normal')
        for j,c in enumerate(calls):
            v=M[(ab,b,c)]; fc,tc=col(v)
            ax.add_patch(Rectangle((x0+j*cw+0.04,i*ch+0.04),cw-0.08,ch-0.08,color=fc,lw=0))
            ax.text(x0+j*cw+cw/2,i*ch+ch/2,fmt(v),ha='center',va='center',fontsize=9.5,color=tc,fontweight='bold' if (b==0.25 and c==2) else 'normal')
            if b==0.25 and c==2:
                ax.add_patch(Rectangle((x0+j*cw+0.04,i*ch+0.04),cw-0.08,ch-0.08,fill=False,ec=BLUE,lw=2.2,zorder=5))
for p in (0,1): ax.text(p*(4*cw+gx)-0.12,-0.4,'Reserve',ha='right',va='center',fontsize=9.5,color=NAVY,fontweight='bold')
ax.text(4*cw+gx/2,-1.55+0.0,'',ha='center')
# legend
ly=len(bufs)*ch+0.75; lx=0.3
items=[('under 0.5%',OFF,None),('0.5% to 5%',LIGHT,None),('above 5%',NAVY,None),('our advice',None,BLUE)]
xs=[1.2,3.3,5.4,7.3]
for (lab,fc,ec),x in zip(items,xs):
    if fc: ax.add_patch(Rectangle((x,ly-0.17),0.45,0.34,color=fc,lw=0))
    else: ax.add_patch(Rectangle((x,ly-0.17),0.45,0.34,fill=False,ec=ec,lw=2.2))
    ax.text(x+0.6,ly,lab,va='center',fontsize=9,color=TXT)
ax.text(4*cw+gx/2+ (4*cw)/2 -cw*2 ,-1.25,'',)
save(fig,'FigE3_buffer_callin')
for k in [(0.0857,0.25,1),(0.12,0.25,1),(0.0857,0.25,2),(0.12,0.25,2),(0.0857,0.15,2),(0.12,0.15,2),(0.0857,0.40,0),(0.0857,0.0,0)]: print(k,round(M[k],2))
