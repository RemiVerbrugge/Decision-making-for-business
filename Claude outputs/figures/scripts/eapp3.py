from common import *
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
S=load_C()
COL={1:LIGHT,2:BLUE,3:NAVY}
def nums(cl,lst): return ', '.join(str(int(s['n'][-3:])) for s in lst if s['clause']==cl)
t1=[s for s in S if s['type']==1 and s['status']!='hired']; t2=[s for s in S if s['type']==2]; nh=[s for s in S if s['status']=='hired']
G=[('Type 1',['Current staff','No early: nurses '+nums('No early shifts',t1)],t1),
   ('Type 2',['Current staff','No early: nurse '+nums('No early shifts',t2),'No weekend: nurses '+nums('No weekend shifts',t2),'Middle only: nurse '+nums('Only late shifts',t2)],t2),
   ('New hires',['Type 1, full-time','No leave requests'],nh)]
cw=1.0; wg=0.35; rh=0.62; gg=0.45
xs=[d*cw+(d//7)*wg for d in range(28)]; W=xs[-1]+cw
L0,L1,N1,C0,C1=-12.6,-4.2,-2.5,-2.1,-0.7
fig,ax=plt.subplots(figsize=(10.4,9.8)); ax.axis('off')
def rb(x,y,w,h,fc,r=0.15,z=1,**k): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',facecolor=fc,lw=0,zorder=z,**k))
# headers
rb(L0,-2.3,N1-L0,1.2,NAVY,r=0.2)
ax.plot([L1,L1],[-2.2,-1.2],color='white',lw=1.2,zorder=3)
ax.text(L0+0.45,-1.7,'Nurse group',color='white',fontsize=11,fontweight='bold',va='center',zorder=3)
ax.text((L1+N1)/2,-1.7,'N',color='white',fontsize=11,fontweight='bold',va='center',ha='center',zorder=3)
for w in range(4):
    rb(xs[w*7]-0.08,-2.4,7*cw+0.16,0.85,BAND,r=0.15)
    ax.text(xs[w*7]+3.5*cw,-1.97,f'Week {w+1}',ha='center',va='center',fontsize=11,color=NAVY,fontweight='bold')
for d in range(28):
    ax.text(xs[d]+0.5,-1.0,'MTWTFSS'[d%7],ha='center',va='center',fontsize=8,color=NAVY,fontweight='bold' if d%7>=5 else 'normal')
y=-0.4; top=y
for gname,desc,lst in G:
    h=len(lst)*rh
    rb(L0,y-0.1,L1-L0-0.05,h+0.2,BAND); rb(L1+0.05,y-0.1,N1-L1-0.05,h+0.2,BAND)
    blk=0.75+0.48*len(desc); yt=y+h/2-blk/2
    ax.text(L0+0.45,yt+0.3,gname,fontsize=11,color=NAVY,fontweight='bold',va='center')
    for k,dl in enumerate(desc):
        ax.text(L0+0.45,yt+0.95+k*0.48,dl,fontsize=8.5,color=NAVY,va='center')
    ax.text((L1+N1)/2,y+h/2,str(len(lst)),fontsize=12,color=NAVY,fontweight='bold',ha='center',va='center')
    for i,s in enumerate(lst):
        yy=y+i*rh
        rb(C0,yy+0.05,C1-C0,rh-0.1,BAND,r=0.1)
        ax.text((C0+C1)/2,yy+rh/2,str(int(s['n'][-3:])),fontsize=8,color=NAVY,ha='center',va='center')
        for d in range(28):
            v=s['mon'][d]
            rb(xs[d]+0.06,yy+0.06,cw-0.12,rh-0.12,COL.get(v,OFF),r=0.08,z=2)
            if s['leave'][d]:
                ax.add_patch(FancyBboxPatch((xs[d]+0.06,yy+0.06),cw-0.12,rh-0.12,boxstyle='round,pad=0,rounding_size=0.08',facecolor='none',edgecolor='#c3cad5',hatch='////',lw=0,zorder=3))
    y+=h+gg
    if gname!='New hires': ax.plot([xs[0],W],[y-gg/2,y-gg/2],color='#cfd6e0',lw=0.8)
H=y-gg
for w in range(4):
    a=xs[w*7+5]; ax.add_patch(Rectangle((a-0.04,-1.35),2*cw+0.08,H+1.35,color=BAND,lw=0,zorder=0))
# staffing block
y0=H+0.6; bh=3*rh+0.9
rb(L0,y0-0.15,L1-L0-0.1,bh,BAND)
ax.text(L0+0.45,y0+0.4,'Staffed per shift',fontsize=11,color=NAVY,fontweight='bold',va='center')
for k,t in enumerate(['minimum 5 / 5 / 3','bold = above the minimum','at least one type 1 per shift']):
    ax.text(L0+0.45,y0+1.0+k*0.45,t,fontsize=8,color=NAVY,va='center')
for k,(code,mn,nm) in enumerate(zip((1,2,3),(5,5,3),('Early','Middle','Night'))):
    yy=y0+k*rh
    ax.text(C1,yy+rh/2,nm,ha='right',fontsize=8.5,color=NAVY,va='center')
    for d in range(28):
        n=sum(1 for t in S if t['mon'][d]==code)
        ax.text(xs[d]+0.5,yy+rh/2,str(n),ha='center',va='center',fontsize=8.5,color=NAVY,fontweight='bold' if n>mn else 'normal')
    if k<2: ax.plot([L1+0.3,W],[yy+rh,yy+rh],color='#dfe4ec',lw=0.6)
ax.plot([L1+0.3,W],[y0-0.2,y0-0.2],color='#cfd6e0',lw=0.8)
ly=y0+bh+0.8; x=-9.0
items=[('Early 06:00–15:00',LIGHT,'box'),('Middle 12:00–21:00',BLUE,'box'),('Night 21:00–06:00',NAVY,'box'),('Day off',OFF,'box'),('Leave',None,'hatch'),('Weekend',BAND,'box')]
for lab,c,kd in items:
    if kd=='hatch':
        rb(x,ly-0.22,0.8,0.44,OFF,r=0.08)
        ax.add_patch(FancyBboxPatch((x,ly-0.22),0.8,0.44,boxstyle='round,pad=0,rounding_size=0.08',facecolor='none',edgecolor='#c3cad5',hatch='////',lw=0,zorder=3))
    else: rb(x,ly-0.22,0.8,0.44,c,r=0.08)
    ax.text(x+1.05,ly,lab,va='center',fontsize=9,color=TXT); x+=1.05+len(lab)*0.31+1.5
ax.set_xlim(L0-0.1,W+0.2); ax.set_ylim(ly+0.6,-2.5)
save(fig,'FigE_appendix_roster_C')
print([ (g,len(l)) for g,_,l in G], [d for _,d,_ in G])
# ---- checks
for d in range(28):
    for code,mn in zip((1,2,3),(5,5,3)):
        n=sum(1 for s in S if s['mon'][d]==code); t1=sum(1 for s in S if s['mon'][d]==code and s['type']==1)
        assert n>=mn and t1>=1,(d,code,n,t1)
for s in S:
    assert all(s['mon'][d]==0 for d in range(28) if s['leave'][d])
    if s['clause']=='No weekend shifts': assert all(s['mon'][d]==0 for d in range(28) if d%7>=5)
    if s['clause']=='No early shifts': assert 1 not in s['mon']
    if s['clause']=='Only late shifts': assert set(s['mon'])<={0,2}
assert all(s['emp']==1.0 and not any(s['leave']) and s['type']==1 for s in nh)
print('checks OK; above-min shift-days',sum(1 for d in range(28) for code,mn in zip((1,2,3),(5,5,3)) if sum(1 for s in S if s['mon'][d]==code)>mn))
print('clauses',sorted(set(s['clause'] for s in S)))
print('min type1 per shift',min(sum(1 for s in S if s['mon'][d]==c and s['type']==1) for d in range(28) for c in (1,2,3)))
