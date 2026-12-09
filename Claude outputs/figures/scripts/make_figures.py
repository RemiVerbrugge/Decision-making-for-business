"""Case C figures (Figure 13, Figure 17, Figure 18) - exact data, approved visual design.
Geometry is defined in the pixel grid of the approved reference images; every data value is
mapped onto its axis with an exact linear transform (no estimated coordinates)."""
import numpy as np, matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
mpl.rcParams.update({'font.family':'Liberation Sans','svg.fonttype':'none','axes.unicode_minus':True})
W_IN=6.3   # 16 cm: full text width on A4

# ---------------- source data (Excel: C_Scenarios, C_Evaluation, C_Input, C_Output) ----------------
SYSTEMS=['3 × 9 h\n(our advice)','4 × 9 h','2 × 12 h\n(today)','9 h + 12 h,\nshifts free','6 h shifts']
GATES=[[1,1,1],[1,1,1],[1,0,1],[1,0,0],[1,1,0]]          # demand covered / max 9 h / no start 00-03
NIGHT=[25,26,45,39,42]; HANDOVERS=[3,4,2,6,5]; HOURS=[720,702,612,558,558]
COST=[982.80,1216.23,1023.38,2043.67,1003.67]            # € thousand per year (policy cost)
SENS=[('Desired service level 66/55',738,'blue'),('Productivity +10%',675,'blue'),('Productivity +25%',585,'light'),
      ('30-minute break',684,'grey'),('Own staffing per day',651,'grey')]
DEMAND={'A':[538,538.6,737,831.8,721.3,858.7,735.5,654.1],'B':[321.4,345.3,525.9,533.5,456.2,542.2,429,376.4],
        'C':[228.8,256.4,420.9,407.4,341.3,410.8,307,261.7],'D':[468.5,501.3,703.1,679.5,627.9,694.6,574.5,551]}
TODAY={'A':(38,72),'B':(39,51),'C':(34,78),'D':(43,117)}   # nurses per week on night / day 12 h shift (means 5.43/10.29 ...)
UNIT_12H=100.0; UNIT_9H=800/9                               # workload units per nurse per 3 h block
SHIFTS={'A':[(6,10),(15,10),(21,7)],'B':[(6,7),(15,7),(21,4)],'C':[(6,5),(12,5),(21,3)],'D':[(6,8),(15,8),(21,6)]}

def today_cap(d):
    n,dy=TODAY[d]; night,day=n/7*UNIT_12H,dy/7*UNIT_12H
    return [night,night,day,day,day,day,night,night]
def plan_cap(d):
    cap=np.zeros(8)
    for start,nur in SHIFTS[d]:
        for h in range(start,start+9,3): cap[(h//3)%8]+=nur*UNIT_9H
    return list(cap)

class Canvas:
    """Full-figure axes in reference-pixel coordinates (y down)."""
    def __init__(s,wpx,y0,y1):
        s.wpx=wpx; s.k=W_IN*72/wpx               # points per reference pixel
        s.fig=plt.figure(figsize=(W_IN,W_IN*(y1-y0)/wpx))
        s.ax=s.fig.add_axes([0,0,1,1]); s.ax.set_xlim(0,wpx); s.ax.set_ylim(y1,y0); s.ax.axis('off')
    def pt(s,px): return px*s.k
    def text(s,x,y,t,size,**kw): return s.ax.text(x,y,t,fontsize=s.pt(size),**kw)
    def line(s,xs,ys,w,c,**kw): return s.ax.plot(xs,ys,lw=s.pt(w),color=c,solid_capstyle='butt',**kw)[0]

def save(fig,name):
    fig.savefig(name+'.png',dpi=600,facecolor='white'); fig.savefig(name+'.svg',facecolor='white')
    svg=open(name+'.svg').read().replace("'Liberation Sans'","Arial").replace('"Liberation Sans"','Arial')
    open(name+'.svg','w').write(svg); plt.close(fig)

# ======================================= Figure 13 =======================================
def fig13():
    HEAD='#0a1a6b'; BODY='#0b1240'; RULE='#0d3fae'; AXC='#333538'; TICK='#1d2748'
    BLUE='#0168e2'; GREY='#c1c9d3'; BAND='#e7f2fc'; RED='#bd2436'; CHECK='#0a1660'
    c=Canvas(1754,62,782); ax=c.ax; log={}
    ax.add_patch(Rectangle((25,290),1703,90,color=BAND,lw=0,zorder=0))
    c.text(345,95,'Must hold',27.5,ha='center',va='center',fontweight='bold',color=HEAD)
    c.line([209,503],[128,128],2,RULE)
    for x,t in zip([258,358,455],['Demand\ncovered','Max.\n9 hours','No start\n00/03']):
        c.text(x,170.5,t,22,ha='center',va='center',color=BODY,linespacing=1.3)
    c.line([512,512],[82,740],1.6,RULE); c.line([25,512],[274,274],2,RULE); c.line([25,1728],[767,767],2,RULE)
    rows=[333,425,515,602,690]
    for i,(lab,y) in enumerate(zip(SYSTEMS,rows)):
        c.text(47,y,lab,30 if i else 29,ha='left',va='center',color=HEAD if i==0 else BODY,
               fontweight='bold' if i==0 else 'normal',linespacing=1.13)
        for x,g in zip([270,362,455],GATES[i]):
            if g: ax.plot([x-11,x-4,x+14],[y,y+10,y-12],color=CHECK,lw=c.pt(4.0),solid_capstyle='round',solid_joinstyle='miter')
            else:
                for s in (1,-1): ax.plot([x-12,x+12],[y-12*s,y+12*s],color=RED,lw=c.pt(3.6),solid_capstyle='butt')
    panels=[('Night shifts','(% of all shifts)',NIGHT,537,791,50,10,lambda v:f'{v:.0f}%',lambda v:f'{v:.0f}%',556),
            ('Handovers','(per day)',HANDOVERS,857,1068,8,2,str,lambda v:f'{v:.0f}',882),
            ('Labour hours','(per day)',HOURS,1125,1357,800,200,str,lambda v:f'{v:.0f}',1147),
            ('Policy cost','(€ thousand per year)',COST,1416,1697,2500,500,lambda v:f'{v:,.0f}',lambda v:f'{v:,.0f}',1443)]
    for t,u,vals,x0,x1,mx,step,fv,ft,tx in panels:
        X=lambda v:x0+v/mx*(x1-x0)
        c.text(tx,119,t,26,ha='left',va='center',fontweight='bold',color=HEAD)
        c.text(tx,155,u,21.5,ha='left',va='center',color=HEAD)
        c.line([x0,x1],[267,267],2,AXC); c.line([x0,x0],[258,740],2,AXC)
        for v in np.arange(0,mx+1e-9,step):
            c.line([X(v),X(v)],[258,267],1.6,AXC); c.text(X(v),236,ft(v),16.5,ha='center',va='center',color=TICK)
        for i,(v,y) in enumerate(zip(vals,rows)):
            ax.add_patch(Rectangle((x0,y-19),X(v)-x0,38,color=BLUE if i==0 else GREY,lw=0,zorder=2))
            c.text(X(v)+12,y+1,fv(v),24,ha='left',va='center',color=HEAD if i==0 else BODY,fontweight='bold' if i==0 else 'normal')
            log[(t,i)]=(v,X(v),x0+v/mx*(x1-x0))
    save(c.fig,'Figure13_shift_systems'); return log

# ======================================= Figure 18 =======================================
def fig18():
    TITLE='#0b2a80'; TXT='#14193a'; COL={'blue':'#2571e3','light':'#d5e3f7','grey':'#d1d7df'}; REF='#06186a'; AXC='#7f8590'
    c=Canvas(1755,48,738); ax=c.ax; log={}
    X=lambda v:670+(v-600)*3.9          # 600 -> 670 px, 750 -> 1255 px (reference axis)
    c.text(925,95,'Our design: 720 h per day',43.5,ha='center',va='center',fontweight='bold',color=TITLE)
    rows=[217,307,395,483,571]
    for (lab,v,col),y in zip(SENS,rows):
        ax.add_patch(Rectangle((X(720),y-26),X(v)-X(720),52,color=COL[col],lw=0,zorder=2))
        d=v-720; s=f'{v} h ({"+" if d>0 else "−"}{abs(d)})'
        if d>0: c.text(X(v)+20,y+1,s,32,ha='left',va='center',color=TXT)
        elif d<-100: c.text(X(v)+22,y+1,s,32,ha='left',va='center',color=TXT,zorder=3)
        else: c.text(X(v)-20,y+1,s,32,ha='right',va='center',color=TXT)
        c.text(533,y,lab,32,ha='right',va='center',color=TXT); log[lab]=(v,X(v),d)
    c.line([530,1408],[632,632],2.6,AXC)
    for v in [600,650,700,750]:
        c.line([X(v),X(v)],[632,645],2.2,AXC); c.text(X(v),666,str(v),32,ha='center',va='center',color=TXT)
    c.text(962,710,'Labour hours per day',32,ha='center',va='center',color=TXT)
    c.line([X(720),X(720)],[163,632],3.2,REF); log['ref']=X(720)
    save(c.fig,'Figure18_sensitivity_C'); return log

# ======================================= Figure 17 =======================================
def fig17():
    BLUE='#2c6acb'; NAVY='#202e49'; HEAD='#243653'; GRID='#e5e5e5'; SP='#999999'; DASH='#808080'
    FILL='#f1d5d5'; EDGE='#e3aeb0'; ANN='#a63e3e'
    wpx,hpx=2519,1483; k=W_IN*72/wpx; P=lambda px:px*k
    fig=plt.figure(figsize=(W_IN,W_IN*hpx/wpx)); log={}
    boxes={'A':(185,77,1254,620),'B':(1381,77,2450,620),'C':(185,744,1254,1286),'D':(1381,744,2450,1286)}
    x=np.arange(0,25,3)
    for d,(x0,y0,x1,y1) in boxes.items():
        ax=fig.add_axes([x0/wpx,1-y1/hpx,(x1-x0)/wpx,(y1-y0)/hpx])
        ax.set_xlim(0,24); ax.set_ylim(0,1750); ax.set_xticks(range(0,25,6)); ax.set_yticks(range(0,1751,250))
        ax.grid(axis='y',color=GRID,lw=P(2)); ax.set_axisbelow(True)
        for s in ['top','right']: ax.spines[s].set_visible(False)
        for s in ['left','bottom']: ax.spines[s].set_color(SP); ax.spines[s].set_linewidth(P(2.5))
        ax.tick_params(colors=SP,width=P(2.5),length=P(10),labelsize=P(35),labelcolor='black',pad=P(8))
        ax.set_yticklabels([f'{v:,}' for v in range(0,1751,250)] if d in 'AC' else [])
        ax.set_xticklabels([f'{h:02d}:00' for h in range(0,25,6)] if d in 'CD' else [])
        if d in 'AC': ax.set_ylabel('Workload units per 3 h',fontsize=P(34),labelpad=P(14))
        tc,pc,dm=today_cap(d),plan_cap(d),DEMAND[d]
        if d=='A':
            for b in range(8):
                if dm[b]>tc[b]+1e-9:
                    ax.fill_between([3*b,3*b+3],tc[b],dm[b],color=FILL,lw=0,zorder=1)
                    ax.plot([3*b,3*b+3],[dm[b]]*2,color=EDGE,lw=P(2),zorder=1)
                    log[('short',b)]=dm[b]-tc[b]
            ax.plot([21,21],[dm[6],dm[7]],color=EDGE,lw=P(2),zorder=1); ax.plot([24,24],[tc[7],dm[7]],color=EDGE,lw=P(2),zorder=1)
            ax.text(18.1,330,'Evening shortage:\n193 units (18:00–21:00)',fontsize=P(31),color=ANN,va='center',ha='left',linespacing=1.15,clip_on=False)
        ax.step(x,tc+[tc[-1]],where='post',color=DASH,lw=P(4.6),dashes=(5,2.2),zorder=2)
        ax.step(x,pc+[pc[-1]],where='post',color=BLUE,lw=P(5.2),zorder=3)
        ax.scatter(np.arange(1.5,24,3),dm,s=P(19)**2,color=NAVY,zorder=4,lw=0)
        ax.text(0,1.035,f'Department {d}',transform=ax.transAxes,fontsize=P(41),fontweight='bold',color=HEAD,va='bottom',ha='left')
        log[d]=(tc,pc,dm)
    fx=lambda px:px/wpx; fy=lambda py:1-py/hpx
    lax=fig.add_axes([0,0,1,1]); lax.set_xlim(0,wpx); lax.set_ylim(hpx,0); lax.axis('off')
    lax.plot([187,250],[1428,1428],color=DASH,lw=P(4.6),dashes=(5,2.2)); lax.text(277,1428,'Current capacity: two 12-hour shifts',fontsize=P(32),va='center')
    lax.plot([841,912],[1428,1428],color=BLUE,lw=P(5.2)); lax.text(934,1428,'Proposed capacity: three 9-hour shifts',fontsize=P(32),va='center')
    lax.scatter([1569],[1431],s=P(19)**2,color=NAVY,lw=0); lax.text(1627,1428,'Patient demand (60/53, maximum per block)',fontsize=P(32),va='center')
    save(fig,'Figure17_demand_supply_all'); return log

if __name__=='__main__':
    L13=fig13(); L18=fig18(); L17=fig17()
    import json
    print('F13 check (value, drawn end px, expected px):'); [print(' ',k,v) for k,v in L13.items()]
    print('F18:',L18)
    for d in 'ABCD': print('F17',d,'today',[round(v,1) for v in L17[d][0]],'plan',[round(v,1) for v in L17[d][1]])
    print('F17 shortages A:',{k:round(v,1) for k,v in L17.items() if k[0]=='short'})

# ======================================= Case D: S1-S4 (same template as Figure 17) =======================================
def figD_scenarios():
    HEAD='#0a1a6b'; BODY='#0b1240'; RULE='#0d3fae'; AXC='#333538'; TICK='#1d2748'
    BLUE='#0168e2'; GREY='#c1c9d3'; BAND='#e7f2fc'; RED='#bd2436'; CHECK='#0a1660'
    LAB=['4 on / 3 off\n(S3, our advice)','5 on / 2 off\n(S1)','5 on / 2 off, ident.\nweekends (S2)','4 on / 3 off, ident.\nweekends (S4)']
    G=[[1,1,1],[1,1,0],[1,1,0],[1,1,1]]     # within budget / same shift all week / week of max. 38 h
    # source: Excel CD Comparison (b) and D Evaluation
    P=[('Extra cost vs S3','(€ thousand / year)',[0,23.360,367.503,620.709],700,[0,350,700],lambda v:'0' if v==0 else f'+{v:,.0f}'),
       ('Nurses','(lines of work)',[186,150,160,208],250,[0,125,250],lambda v:f'{v:.0f}'),
       ('Week','(hours per nurse)',[36,45,45,36],50,[0,25,50],lambda v:f'{v:.0f} h'),
       ('Weekend days','(per nurse, weekly)',[1.12,1.39,1.30,1.00],2,[0,1,2],lambda v:f'{v:.2f}'),
       ('Split weekends','(lines of work)',[44,24,0,0],50,[0,25,50],lambda v:f'{v:.0f}')]
    c=Canvas(1754,62,690); ax=c.ax; log={}
    rows=[333,425,515,602]
    ax.add_patch(Rectangle((25,290),1703,90,color=BAND,lw=0,zorder=0))
    c.text(480,95,'Must hold',27.5,ha='center',va='center',fontweight='bold',color=HEAD)
    c.line([330,632],[128,128],2,RULE)
    for x,t in zip([378,480,582],['Within\nbudget','Same shift\nall week','Max. 38 h\nper week']):
        c.text(x,170.5,t,20,ha='center',va='center',color=BODY,linespacing=1.3)
    c.line([652,652],[82,650],1.6,RULE); c.line([25,652],[274,274],2,RULE); c.line([25,1728],[675,675],2,RULE)
    for i,(lab,y) in enumerate(zip(LAB,rows)):
        c.text(47,y,lab,30 if i else 29,ha='left',va='center',color=HEAD if i==0 else BODY,fontweight='bold' if i==0 else 'normal',linespacing=1.13)
        for x,g in zip([378,480,582],G[i]):
            if g: ax.plot([x-11,x-4,x+14],[y,y+10,y-12],color=CHECK,lw=c.pt(4.0),solid_capstyle='round',solid_joinstyle='miter')
            else:
                for s in (1,-1): ax.plot([x-12,x+12],[y-12*s,y+12*s],color=RED,lw=c.pt(3.6),solid_capstyle='butt')
    for k,(t,u,vals,mx,ticks,fv) in enumerate(P):
        x0=[668,912,1117,1322,1527][k]; x1=x0+122; X=lambda v:x0+v/mx*(x1-x0)
        c.text(x0+14,119,t,26,ha='left',va='center',fontweight='bold',color=HEAD)
        c.text(x0+14,155,u,21.5,ha='left',va='center',color=HEAD)
        c.line([x0,x1],[267,267],2,AXC); c.line([x0,x0],[258,650],2,AXC)
        for v in ticks:
            c.line([X(v),X(v)],[258,267],1.6,AXC); c.text(X(v),236,f'{v:g}',16.5,ha='center',va='center',color=TICK)
        for i,(v,y) in enumerate(zip(vals,rows)):
            if v>0: ax.add_patch(Rectangle((x0,y-19),X(v)-x0,38,color=BLUE if i==0 else GREY,lw=0,zorder=2))
            c.text(X(v)+12,y+1,fv(v),24,ha='left',va='center',color=HEAD if i==0 else BODY,fontweight='bold' if i==0 else 'normal')
            log[(t,i)]=(v,round(X(v),1))
    save(c.fig,'FigD_scenarios'); return log

# ======================================= Case D sensitivity (same template as Figure 19) =======================================
def figD_sensitivity():
    TITLE='#0b2a80'; TXT='#14193a'; COL={'blue':'#2571e3','light':'#d5e3f7','grey':'#d1d7df'}; REF='#06186a'; AXC='#7f8590'
    BUD='#c0504d'; LB='#7f8590'
    base=6927.524; budget=7849.335; lower=6523.344           # € thousand; Excel CD Comparison / D Evaluation
    S=[('Desired service level 66/55',7142.832,'blue'),('Productivity +10%',6530.164,'blue'),
       ('Identical weekends (S4)',7548.232,'light'),('5 on / 2 off (S1)',6950.884,'grey'),
       ('30-minute break',6590.045,'grey'),('One type-1 nurse per shift',6678.587,'grey'),
       ('Mixing 4- and 5-day lines',6763.378,'grey')]
    c=Canvas(1755,48,800); ax=c.ax; log={}
    X=lambda v:600+(v-6400)*0.6933                            # € thousand -> px
    c.text(1000,95,'Our design: €6.93 million per year',43.5,ha='center',va='center',fontweight='bold',color=TITLE)
    rows=[200+i*68 for i in range(len(S))]
    for (lab,v,col),y in zip(S,rows):
        ax.add_patch(Rectangle((X(base),y-22),X(v)-X(base),44,color=COL[col],lw=0,zorder=2))
        d=v-base; s=f'{"+" if d>0 else "−"}{abs(d):,.0f}k'
        if d>0: c.text(X(v)+20,y+1,s,30,ha='left',va='center',color=TXT)
        else: c.text(X(v)-20,y+1,s,30,ha='right',va='center',color=TXT)
        c.text(560,y,lab,30,ha='right',va='center',color=TXT); log[lab]=(round(v),round(d))
    yb=rows[-1]+48
    c.line([590,1700],[yb,yb],2.6,AXC)
    for v in [6500,7000,7500]:
        c.line([X(v),X(v)],[yb,yb+13],2.2,AXC); c.text(X(v),yb+34,f'{v/1000:.1f}',30,ha='center',va='center',color=TXT)
    c.text(1120,yb+78,'Total cost per year (€ million, incl. shift overhead)',30,ha='center',va='center',color=TXT)
    c.line([X(base),X(base)],[150,yb],3.2,REF)
    c.ax.plot([X(budget)]*2,[150,yb],color=BUD,lw=c.pt(2.6),dashes=(4,2.5))
    c.text(X(budget),145,'Budget 2026 (Case B)\n€7.85M',26,ha='center',va='bottom',color=BUD,linespacing=1.1)
    log['x']=(X(base),X(budget),X(lower))
    save(c.fig,'FigD_sensitivity'); return log
