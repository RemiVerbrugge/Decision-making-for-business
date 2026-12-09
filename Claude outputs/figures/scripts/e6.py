src=open(__import__('os').path.join(__import__('os').path.dirname(__file__),'make_figures.py')).read().split('# ======================================= Figure 13')[0]
ns={}; exec(src,ns); Canvas=ns['Canvas']; save=ns['save']
from matplotlib.patches import Rectangle
HEAD='#0a1a6b'; BODY='#0b1240'; RULE='#0d3fae'; BLUE='#0168e2'; GREY='#c1c9d3'
# groups follow the objective ranking of the report (Figure 2): nurses, cost, patients
G=[('Nurses',[('Hours per shift','',12,9,'12 h, no planned break','9 h, with a paid one-hour break'),
              ('Night shifts','(share of all shifts)',45,25,'45%','25%'),
              ('Nurses worse off than their own wish',"(hospital's method vs. our roster)",43,0,'43','0')]),
   ('Cost',[('Cost per year','',7.70,6.94,'€7.70 M (2025)','€6.94 M  (−€0.76 M)'),
            ('Labour hours per day','',809,720,'809','720  (−11%)')]),
   ('Patients',[('Understaffed shifts','(per month, all departments)',28,0,'28','0')])]
XG,XL,XB,LEN=47,250,840,560
RH=104; BH=28; GAP=14; top=118
H=top+sum(len(r) for _,r in G)*RH+(len(G)-1)*GAP+30
c=Canvas(1754,0,H); ax=c.ax
lx=XB
for col,lab in ((GREY,'Today'),(BLUE,'Our plan')):
    ax.add_patch(Rectangle((lx,52),44,24,color=col,lw=0)); c.text(lx+58,64,lab,23,ha='left',va='center',color=BODY); lx+=240
c.line([25,1728],[100,100],2,RULE)
y0=top
for gi,(gname,rows) in enumerate(G):
    gh=len(rows)*RH
    c.text(XG,y0+gh/2,gname,27,ha='left',va='center',fontweight='bold',color=HEAD)
    for i,(m,u,t,p,lt,lp) in enumerate(rows):
        y=y0+i*RH+RH/2
        if u:
            c.text(XL,y-13,m,24,ha='left',va='center',color=BODY,fontweight='bold')
            c.text(XL,y+19,u,20,ha='left',va='center',color=BODY)
        else:
            c.text(XL,y,m,24,ha='left',va='center',color=BODY,fontweight='bold')
        mx=max(t,p)
        for dy,v,col,lab,fw in ((-BH/2-3,t,GREY,lt,'normal'),(BH/2+3,p,BLUE,lp,'bold')):
            w=LEN*v/mx
            if w>0: ax.add_patch(Rectangle((XB,y+dy-BH/2),w,BH,color=col,lw=0))
            c.text(XB+w+12,y+dy+1,lab,22,ha='left',va='center',color=BODY if fw=='normal' else HEAD,fontweight=fw)
        c.line([XB,XB],[y-BH-6,y+BH+6],1.6,'#333538')
        if i<len(rows)-1: c.line([XL,1728],[y+RH/2,y+RH/2],1,'#dfe4ec')
    y0+=gh
    if gi<len(G)-1:
        c.line([25,1728],[y0+GAP/2,y0+GAP/2],1.4,'#a9b8d6'); y0+=GAP
c.line([25,1728],[y0+8,y0+8],2,RULE)
save(c.fig,'Figure31_what_changes')
