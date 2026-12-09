import numpy as np
from PIL import Image, ImageDraw
t=Image.open('fig27_top.png').convert('RGB'); _a=np.array(t.convert('L')); t=t.crop((0,0,t.width,np.where((_a<200).any(axis=1))[0][-1]+1)); r=Image.open('FigE1_v4_roster.png').convert('RGB')
a=np.array(r); nz=np.where((a<245).any(axis=2)); r=r.crop((nz[1].min(),nz[0].min(),nz[1].max()+1,nz[0].max()+1))
W=6258; s=W/860; t=t.resize((W,round(t.height*W/t.width)),Image.LANCZOS)
pad=int(14*s); fx0=int(6*s); fx1=W-int(6*s)
rw=fx1-fx0-2*pad; r=r.resize((rw,int(r.height*rw/r.width)),Image.LANCZOS)
fy0=t.height; fy1=fy0+r.height+2*pad
out=Image.new('RGB',(W,fy1+int(3*s)),'white'); out.paste(t,(0,0))
d=ImageDraw.Draw(out); d.rounded_rectangle((fx0,fy0,fx1,fy1),radius=int(8*s),outline='#cfd6e0',width=int(1.0*s))
out.paste(r,(fx0+pad,fy0+pad))
out.save('FigE1_line_to_roster.png',dpi=(600,600))
p=out.copy(); p.thumbnail((1500,1500)); p.save('prev_fig27.png'); print(out.size)
