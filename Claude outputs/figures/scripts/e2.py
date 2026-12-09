import importlib.util
src=open(__import__('os').path.join(__import__('os').path.dirname(__file__),'make_figures.py')).read().split('# ======================================= Figure 13')[0]
ns={}; exec(src,ns); Canvas=ns['Canvas']; save=ns['save']
from matplotlib.patches import Rectangle
HEAD='#0a1a6b'; BODY='#0b1240'; RULE='#0d3fae'; AXC='#333538'; TICK='#1d2748'
BLUE='#0168e2'; GREY='#c1c9d3'; BAND='#e7f2fc'; RED='#bd2436'; CHECK='#0a1660'
# source: notebooks/CaseE.ipynb, D1 go/no-go (cell 57) and D3 fairness (cell 66); data/output step5/step6
LAB=['Our roster\n(improvement step)','Exact optimum','Vertical approach\n(hospital)','Cyclic roster\nunchanged']
G=[[1,1],[1,1],[1,0],[0,1]]   # staffing met + leave granted / contracts + type 1 on every shift
PEN=[23194,22124,25670,126927]; ABOVE=['+4.8%','optimum','+16.0%','+474%']
WORSE=[0,0,43,None]; DEV=[2425,2722,1387,0]
c=Canvas(1754,62,690); ax=c.ax
rows=[333,425,515,602]
ax.add_patch(Rectangle((25,290),1703,90,color=BAND,lw=0,zorder=0))
c.text(480,95,'Must hold',27.5,ha='center',va='center',fontweight='bold',color=HEAD)
c.line([330,632],[128,128],2,RULE)
for x,t in zip([420,560],['Staffing met,\nall leave','Contracts,\ntype 1 on\nevery shift']):
    c.text(x,175,t,20,ha='center',va='center',color=BODY,linespacing=1.3)
c.line([652,652],[82,650],1.6,RULE); c.line([25,652],[274,274],2,RULE); c.line([25,1728],[675,675],2,RULE)
for i,(lab,y) in enumerate(zip(LAB,rows)):
    c.text(47,y,lab,30 if i else 29,ha='left',va='center',color=HEAD if i==0 else BODY,fontweight='bold' if i==0 else 'normal',linespacing=1.13)
    for x,g in zip([420,560],G[i]):
        if g: ax.plot([x-11,x-4,x+14],[y,y+10,y-12],color=CHECK,lw=c.pt(4.0),solid_capstyle='round',solid_joinstyle='miter')
        else:
            for s in (1,-1): ax.plot([x-12,x+12],[y-12*s,y+12*s],color=RED,lw=c.pt(3.6),solid_capstyle='butt')
P=[('Penalty points','(hospital system, thousands)',[v/1000 for v in PEN],30,[0,15,30]),
   ('Nurses worse off','(current staff, vs. own wish)',WORSE,50,[0,25,50]),
   ('Days off the line','(days, all nurses, one month)',[v/1000 for v in DEV],3,[0,1.5,3])]
X0=[690,1120,1440]; LEN=170
for k,(t,u,vals,mx,ticks) in enumerate(P):
    x0=X0[k]; x1=x0+LEN; X=lambda v:x0+min(v,mx)/mx*(x1-x0)
    c.text(x0+14,119,t,26,ha='left',va='center',fontweight='bold',color=HEAD)
    c.text(x0+14,155,u,21.5,ha='left',va='center',color=HEAD)
    c.line([x0,x1],[267,267],2,AXC); c.line([x0,x0],[258,650],2,AXC)
    for v in ticks:
        c.line([X(v),X(v)],[258,267],1.6,AXC); c.text(X(v),236,(f'{v*1000:,.0f}' if k==2 else f'{v:g}'),16.5,ha='center',va='center',color=TICK)
    for i,(v,y) in enumerate(zip(vals,rows)):
        col=BLUE if i==0 else GREY; fw='bold' if i==0 else 'normal'; tc=HEAD if i==0 else BODY
        if v is None:
            c.text(x0+12,y+1,'not measured',22,ha='left',va='center',color=BODY); continue
        if v>mx:   # beyond the axis: solid to the axis end, then fades out
            xe=X(mx); ax.add_patch(Rectangle((x0,y-19),xe-x0,38,color=col,lw=0,zorder=2))
            import numpy as np, matplotlib.colors as mc
            L=70; rgb=mc.to_rgb(col); g=np.zeros((1,256,4)); g[...,:3]=rgb; g[0,:,3]=np.linspace(1,0,256)
            ax.imshow(g,extent=(xe,xe+L,y+19,y-19),aspect='auto',interpolation='bicubic',zorder=2)
        elif v>0: ax.add_patch(Rectangle((x0,y-19),X(v)-x0,38,color=col,lw=0,zorder=2))
        if k==0:
            lab=f'{v:.1f}  ({ABOVE[i]})'
            c.text(X(v)+(78 if v>mx else 12),y+1,lab,24,ha='left',va='center',color=tc,fontweight=fw)
        elif k==1: c.text(X(v)+12,y+1,f'{v:.0f}',24,ha='left',va='center',color=tc,fontweight=fw)
        else: c.text(X(v)+12,y+1,f'{DEV[i]:,}',24,ha='left',va='center',color=tc,fontweight=fw)
save(c.fig,'FigE2_four_rosters')
print('ok')
