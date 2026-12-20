import numpy as np
d=np.arange(5.,1201.)
ts=[.05,.12,.27,.50,.80]
def k(d,t):
    phi=(d/(d+t))**2
    lam=1.380649e-23*300/(np.sqrt(2)*np.pi*(3.72e-10)**2*101325)*1e6
    beta=2*1.4/2.4/.71
    return 2000*(1-phi)+phi*26.3/(1+2*beta*lam/d)+4*5.670374419e-8*300**3*d*.001*.9/1.1
mins=[(d[k(d,t).argmin()],k(d,t).min()) for t in ts]
print(mins,k(np.array([5,30,460,500]),.27))
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter,NullFormatter
from matplotlib.lines import Line2D
plt.rcParams.update({'font.size':12,'text.color':'#182735','axes.labelcolor':'#182735','axes.edgecolor':'#73818a','svg.fonttype':'none'})
fig=plt.figure(figsize=(11,7.2))
ax=fig.add_axes([.105,.135,.865,.69])
ins=ax.inset_axes([.485,.42,.50,.55])
cs=['#7260a3','#168578','#bc4224','#245b9d','#99711b']
ax.set(xscale='log',yscale='log',xlim=(5,1200),ylim=(25,610),xlabel='Pore width, $d$ (µm)',ylabel='Transverse conductivity, $k_{\\perp}$ (mW/(m·K))')
ax.set_xticks([5,10,20,50,100,200,500,1200]);ax.set_yticks([30,50,100,200,300,500])
for axis in [ax.xaxis,ax.yaxis]:
    axis.set_major_formatter(ScalarFormatter());axis.set_minor_formatter(NullFormatter())
ins.set(xlim=(120,1140),ylim=(27,37.2),xticks=[200,400,600,800,1000],yticks=[28,30,32,34,36])
ins.tick_params(labelsize=10)
for a in [ax,ins]:
    a.set_axisbelow(True)
    a.grid(color='#dae1e5',lw=.7)
    a.tick_params(colors='#344352')
    for t,c,(x,y) in zip(ts,cs,mins):
        a.plot(d,k(d,t),color=c,lw=2.6 if t==.27 else 1.8,label=f'{t:.2f} µm')
        a.plot(x,y,'o',ms=8,mec='white',mew=1.1,mfc=c,zorder=6)
    a.plot(*zip(*mins),ls=(0,(3,2)),color='#182735',lw=1.6,zorder=5)
for (x,y),c in zip(mins,cs):
    ins.annotate(f'{x:.0f}',(x,y),xytext=(5,-10),textcoords='offset points',color=c,weight='bold',fontsize=10)
ins.text(.035,.92,'Minima by pore width (µm)',transform=ins.transAxes,fontsize=11,va='top',weight='bold',bbox=dict(fc='white',ec='none',pad=2))
ax.annotate('460 µm, 30.907 mW/(m·K)',mins[2],xytext=(177,58),fontsize=11,color=cs[2],weight='bold',arrowprops=dict(arrowstyle='-',color=cs[2],shrinkB=6))
fig.text(.105,.94,'(a)  Transverse conductivity at fixed wall thicknesses',fontsize=18,weight='bold')
handles=ax.lines[::2][:5]+[Line2D([],[],color='#182735',ls='--',marker='o',ms=5,label='Minima')]
fig.legend(handles=handles,loc='upper left',bbox_to_anchor=(.1,.907),frameon=False,ncol=6,columnspacing=1.4,handlelength=2,handletextpad=.5,fontsize=11.5)
fig.text(.105,.025,'Air at 300 K and 101.325 kPa     •     $k_{\\mathrm{wall}}$ = 4.0 W/(m·K)     •     Reference thickness = 0.27 µm',fontsize=11,color='#455566')
for ext in ['png','svg']: fig.savefig('Figure_4.1.5a.'+ext,dpi=300)
fig.savefig('check.png',dpi=95)
