import matplotlib as mpl
mpl.rcParams.update({'font.family':'Liberation Sans','svg.fonttype':'none'})
NAVY='#1c2a4a'; BLUE='#2f6fdb'; LIGHT='#a9c3f0'; OFF='#e6e9ee'; BAND='#eef3fb'; TXT='#333333'; GREY='#6b7280'; RED='#bd2436'
from pathlib import Path
D=str(Path(__file__).resolve().parents[3]/'data')+'/'   # repo/data/
def rd(f,skip=0):
    L=[l.rstrip('\n').split('\t') for l in open(D+f) if l.strip()]
    return L[skip:]
def load_C():
    cyc=rd('output/step4_template_input/Cyclic_roster_dpt_C.txt',1)
    mon=rd('output/step6_improved_roster/Monthly_Roster_dpt_C.txt')
    per=rd('output/step4_template_input/Personnel_dpt_C.txt')
    ch={r[0]:r[3] for r in rd('input/Nurse_char_dpt_C.txt')}
    asg={r[0]:r for r in rd('output/step3_hiring/Assignment_final_dpt_C.txt',1)}
    out=[]
    for i,m in enumerate(mon):
        n=m[0]; p=[float(v) for v in per[i][1:141]]
        assert per[i][0]==n
        leave=[all(p[d*5+k]>=100 for k in range(4)) for d in range(28)]
        out.append(dict(n=n,type=int(asg[n][1]),emp=float(asg[n][2]),line=asg[n][3],status=asg[n][4],
             clause=ch.get(n,'hired'),cyc=[int(v) for v in cyc[i][:28]],mon=[int(v) for v in m[1:29]],leave=leave))
    return out
def save(fig,name):
    fig.savefig(name+'.png',dpi=600,bbox_inches='tight',facecolor='white')
    fig.savefig(name+'.svg',bbox_inches='tight',facecolor='white')
    s=open(name+'.svg').read().replace("'Liberation Sans'",'Arial'); open(name+'.svg','w').write(s)
