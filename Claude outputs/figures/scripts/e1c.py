from common import *
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon
S=load_C(); by={s['n']:s for s in S}
def adh(s):
    nl=[d for d in range(28) if not s['leave'][d]]; same=sum(1 for d in nl if s['mon'][d]==s['cyc'][d]); return same,len(nl)
pick=sorted(['301C037','302C017','302C015','302C013','302C033','301C007'],key=lambda n:-adh(by[n])[0]/adh(by[n])[1])
SIT={'301C037':'New hire,\nno leave requests','302C017':'No contractual\nrestrictions','302C015':'No weekend\nshifts',
     '302C013':'No early\nshifts','301C007':'16 days\nof leave','302C033':'Reassigned to cover\nstaffing gaps'}
def name(n):
    s=by[n]; return f"Nurse {int(n[-3:])} (Type {s['type']}"+(f", {int(round(s['emp']*100))}%" if s['emp']<1 else '')+')'
COL={1:LIGHT,2:BLUE,3:NAVY}
cw=1.0; wg=0.35; X0=0.0
xs=[X0+d*cw+(d//7)*wg for d in range(28)]; W=xs[-1]+cw
rowh=0.9; pairgap=0.75
ys=[k*(2*rowh+pairgap) for k in range(len(pick))]; H=ys[-1]+2*rowh
XL=-11.0; SX=W+1.5; BW=7.6; XR=SX+BW+0.3
fig,ax=plt.subplots(figsize=(13.2,8.4)); ax.axis('off')
TOP=-9.3
ax.set_xlim(XL,XR); ax.set_ylim(H+1.7,TOP)
def rbox(x,y,w,h,fc,ec='none',r=0.12,z=2,**k):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',facecolor=fc,edgecolor=ec,lw=0,zorder=z,**k))
# --- banner
by0=TOP+0.1; bh=2.3
ax.add_patch(Rectangle((XL,by0),XR-XL,bh,color=BAND,lw=0,zorder=0))
ax.add_patch(Polygon([(XL,by0),(XL+8.2,by0),(XL+9.0,by0+bh),(XL,by0+bh)],closed=True,color=NAVY,lw=0,zorder=1))
ax.text(XL+0.7,by0+bh/2,'Selected\nnurse profiles',color='white',fontsize=13,fontweight='bold',va='center',linespacing=1.1)
ax.plot([XL+10.0,XL+10.0],[by0+0.35,by0+bh-0.35],color=NAVY,lw=1.0)
ax.text(XL+10.6,by0+0.78,'Six nurses from department C illustrate key situations the roster must handle:',fontsize=12,color=NAVY,fontweight='bold',va='center')
ax.text(XL+10.6,by0+1.55,'new hire, no restrictions, no weekend shifts, no early shifts (part-time), frequent reallocation and substantial leave.',fontsize=10.5,color=NAVY,va='center')
# --- cards
cy=by0+bh+0.3; ch=2.9; gap=0.3; cwid=(XR-XL-gap*5)/6
for i,n in enumerate(pick):
    x=XL+i*(cwid+gap)
    ax.add_patch(Rectangle((x,cy),cwid,ch,color=BAND,lw=0,zorder=0))
    ax.text(x+cwid/2,cy+0.75,name(n),ha='center',va='center',fontsize=11,color=NAVY,fontweight='bold')
    ax.text(x+cwid/2,cy+1.85,SIT[n],ha='center',va='center',fontsize=10,color=NAVY,linespacing=1.15)
ax.plot([XL,XR],[cy+ch+0.45,cy+ch+0.45],color='#a9b8d6',lw=1.0)
# --- grid
for w in range(4):
    a=xs[w*7+5]; ax.add_patch(Rectangle((a-0.04,-1.0),2*cw+0.08,H+1.0,color=BAND,lw=0,zorder=0))
    ax.text(xs[w*7]+3.5*cw,-1.75,f'Week {w+1}',ha='center',va='center',fontsize=12,color=NAVY,fontweight='bold')
for d in range(28):
    ax.text(xs[d]+0.5,-0.55,'MTWTFSS'[d%7],ha='center',va='center',fontsize=8.5,color=NAVY,fontweight='bold' if d%7>=5 else 'normal')
ax.plot([SX-0.7,SX-0.7],[-2.3,H],color=NAVY,lw=1.0)
ax.text(SX,-1.75,'Roster adherence',ha='left',va='center',fontsize=12,color=NAVY,fontweight='bold')
ax.text(SX,-1.05,'Excluding leave days',ha='left',va='center',fontsize=9.5,color=NAVY)
dep=397/684; xd=SX+BW*dep
for k,n in enumerate(pick):
    s=by[n]; y=ys[k]
    ax.text(XL+0.1,y+rowh,name(n),ha='left',va='center',fontsize=11,color=NAVY,fontweight='bold')
    ax.text(-0.3,y+rowh/2,'line',ha='right',va='center',fontsize=8.5,color=NAVY)
    ax.text(-0.3,y+rowh*1.5,'month',ha='right',va='center',fontsize=8.5,color=NAVY)
    for d in range(28):
        for r,v in ((0,s['cyc'][d]),(1,s['mon'][d])):
            yy=y+r*rowh
            rbox(xs[d]+0.07,yy+0.08,cw-0.14,rowh-0.16,COL.get(v,OFF))
            if r==1 and s['leave'][d]:
                ax.add_patch(FancyBboxPatch((xs[d]+0.07,yy+0.08),cw-0.14,rowh-0.16,boxstyle='round,pad=0,rounding_size=0.12',facecolor='none',edgecolor='#b8c0cc',hatch='//////',lw=0,zorder=3))
        if s['mon'][d]!=s['cyc'][d] and not (s['leave'][d] and s['mon'][d]==0):
            ax.plot(xs[d]+0.5,y+2*rowh+0.12,'o',ms=3.2,color=RED,zorder=4)
    same,nl=adh(s); p=same/nl
    ax.text(SX,y+rowh*0.6,f'{same} / {nl}',ha='left',va='center',fontsize=11,color=NAVY)
    ax.text(SX+BW,y+rowh*0.6,f'{int(p*100+0.5)}%',ha='right',va='center',fontsize=11.5,color=NAVY,fontweight='bold')
    ax.add_patch(Rectangle((SX,y+rowh*1.25),BW,0.42,color=OFF,lw=0,zorder=2))
    ax.add_patch(Rectangle((SX,y+rowh*1.25),BW*p,0.42,color=BLUE,lw=0,zorder=3))
ax.plot([xd,xd],[0.1,H],color=NAVY,lw=1.0,ls=(0,(3,2)),zorder=5)
ax.add_patch(FancyBboxPatch((xd-3.2,-0.75),6.4,0.75,boxstyle='round,pad=0,rounding_size=0.15',color=NAVY,lw=0,zorder=5))
ax.text(xd,-0.37,'Department C: 58%',ha='center',va='center',fontsize=9,color='white',fontweight='bold',zorder=6)
# legend
ly=H+1.0; lx=XL+0.4
items=[('Early 06:00–15:00',LIGHT,'box'),('Middle 12:00–21:00',BLUE,'box'),('Night 21:00–06:00',NAVY,'box'),('Day off',OFF,'box'),('Leave',None,'hatch'),('Changed by the model',RED,'dot'),('Weekend',BAND,'box')]
x=lx
for lab,c,kd in items:
    if kd=='dot': ax.plot(x+0.35,ly,'o',ms=3.6,color=c)
    elif kd=='hatch':
        rbox(x,ly-0.3,0.8,0.6,OFF,r=0.1)
        ax.add_patch(FancyBboxPatch((x,ly-0.3),0.8,0.6,boxstyle='round,pad=0,rounding_size=0.1',facecolor='none',edgecolor='#9aa5b4',hatch='//////',lw=0,zorder=3))
    else: rbox(x,ly-0.3,0.8,0.6,c,r=0.1)
    ax.text(x+1.1,ly,lab,va='center',fontsize=10,color=TXT); x+=1.1+len(lab)*0.27+1.6
save(fig,'FigE1_v3')
for n in pick:
    s=by[n]
    if 'weekend' in s['clause']: assert all(s['mon'][d]==0 for d in range(28) if d%7>=5)
    if 'No early' in s['clause']: assert 1 not in s['mon']
    assert all(s['mon'][d]==0 for d in range(28) if s['leave'][d])
    print(n,adh(s),sum(s['leave']),s['clause'])
