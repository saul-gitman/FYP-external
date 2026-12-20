import numpy as np
d=np.arange(5.,1201.)
ts=[.05,.12,.27,.50,.80]
def k(d,t):
    phi=(d/(d+t))**2
    lam=1.380649e-23*300/(np.sqrt(2)*np.pi*(3.72e-10)**2*101325)*1e6
    beta=2*1.4/2.4/.71
    return 4000*(1-phi)+phi*26.3/(1+2*beta*lam/d)+4*5.670374419e-8*300**3*d*.001*.9/1.1
mins=[(d[k(d,t).argmin()],k(d,t).min()) for t in ts]
print(mins,k(np.array([5,30,460,500]),.27))
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter,NullFormatter
from matplotlib.lines import Line2D
plt.rcParams.update({'font.size':12,'text.color':'#182735','axes.labelcolor':'#182735','axes.edgecolor':'#73818a','svg.fonttype':'none'})
phis=[.975,.98,(30/30.27)**2,.985,.99]
def b(d,p):return k(d,d*(p**-.5-1))
for p in phis:print(p,b(np.array([5,30,500,1200]),p))
print(np.polyfit(*zip(*mins),1))
assert np.allclose([k(30,.27),b(30,phis[2])],96.836,atol=.0001)
assert all(np.all(np.diff(b(d,p))>0) for p in phis)
assert all(np.sum(np.diff(np.sign(np.diff(k(d,t))))!=0)==1 for t in ts)
np.savetxt('Axial_Sweeps.csv',np.column_stack([d]+[k(d,t) for t in ts]+[b(d,p) for p in phis]),fmt=['%d']+['%.7f']*10,delimiter=',',header=','.join(['pore_width_um']+[f'A_k_parallel_mW_per_mK_t_{t:.2f}_um' for t in ts]+[f'B_k_parallel_mW_per_mK_porosity_{p*100:.8f}_percent' for p in phis]),comments='')
cs=['#79569d','#18806e','#b03819','#215f9a','#99670a']
fig=plt.figure(figsize=(14,6.9))
a=fig.add_axes([.07,.185,.442,.61])
bb=fig.add_axes([.573,.185,.407,.61])
z=a.inset_axes([.425,.425,.56,.55])
for ax in [a,bb,z]:
    ax.set_axisbelow(True)
    ax.grid(color='#dfe4e8',lw=.6)
    ax.tick_params(colors='#344352',labelsize=11 if ax!=z else 9)
    if ax!=z:
        ax.set_xscale('log')
        ax.set_xlim(5,1200)
        ax.set_xticks([5,10,30,100,300,600,1200])
        ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.set_xlabel(r'Pore width, $d$ (µm)',labelpad=6)
        ax.set_ylabel(r'$k_{\parallel}$ (mW/(m·K))',labelpad=6)
a.set_yscale('log');a.set_ylim(25,1300)
a.set_yticks([30,50,100,200,500,1000]);a.yaxis.set_major_formatter(ScalarFormatter());a.yaxis.set_minor_formatter(NullFormatter())
bb.set_ylim(60,137)
z.set(xlim=(150,1200),ylim=(28,40.8),xticks=[300,600,900,1100],yticks=[30,34,38])
for ax in [a,z]:
    for t,c,(x,y) in zip(ts,cs,mins):
        ax.plot(d,k(d,t),lw=2.7 if t==.27 else 1.85,color=c,label=f'{t:.2f}')
        ax.plot(x,y,'o',mec='white',mew=1,ms=7,color=c,zorder=5)
    ax.plot(*zip(*mins),'--',lw=1.5,color='#132437',zorder=4)
for (x,y),c in zip(mins,cs):
    z.annotate(str(int(x)),(x,y),xytext=(3,-10) if x<1100 else (7,6),ha='left' if x<1100 else 'right',textcoords='offset points',color=c,fontsize=9,weight='bold')
z.text(.04,.94,'Minima (µm)',transform=z.transAxes,va='top',fontsize=10,weight='bold',bbox=dict(fc='white',ec='none',pad=1))
a.legend(loc='lower left',bbox_to_anchor=(0,1.009),frameon=False,ncol=5,columnspacing=1.3,handlelength=1.6,handletextpad=.4,borderaxespad=0,fontsize=11)
for p,c,s in zip(phis,cs[::-1],['97.5%','98.0%','98.224%  (reference)','98.5%','99.0%']):
    bb.plot(d,b(d,p),lw=2.7 if p==phis[2] else 1.9,color=c)
    bb.text(5.6,b(5.6,p)+1.7,s,color=c,weight='bold',fontsize=11)
for ax in [a,bb]:
    ax.plot(30,k(30,.27),'o',ms=7,mec='white',color=cs[2],zorder=7)
a.annotate('96.84 at 30 µm',(30,k(30,.27)),xytext=(6.2,34),fontsize=11,color=cs[2],arrowprops=dict(arrowstyle='-',color=cs[2],shrinkB=5))
plt.rcParams['svg.fonttype']='path'
for ax,letter,heading in [(a,'a',r'Fixed wall thickness, $t$ (µm)'),(bb,'b',r'Fixed porosity, $\phi$')]:
 a.set_visible(ax is a);bb.set_visible(ax is bb)
 ax.set_position([.07,.185,.442,.61])
 if ax is bb: ax.text(0,1.046,r'Wall thickness varies as $t=d(1/\sqrt{\phi}-1)$.',transform=ax.transAxes,fontsize=11)
 ax.text(0,1.225,'Along-channel thermal conductivity',transform=ax.transAxes,fontsize=18,weight='bold')
 ax.text(0,1.125,f'({letter})  '+heading,transform=ax.transAxes,fontsize=14,weight='bold')
 ax.text(0,-.21,r'Air at 300 K and 101.325 kPa     •     $k_{\mathrm{wall}}$ = 4.0 W/(m·K)     •     Reference in red',transform=ax.transAxes,fontsize=10.5)
 if ax is a:ax.text(0,-.27,'The dashed line connects the minima.',transform=ax.transAxes,fontsize=10.5)
 fig.savefig('Axial_Sweep_'+letter+'.svg',bbox_inches='tight',pad_inches=.17)
