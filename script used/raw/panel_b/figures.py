from pathlib import Path
import numpy as np
import math
from html import escape
from xml.etree import ElementTree as ET
data=np.loadtxt("Panel_B_Sweep.csv", delimiter=',',skiprows=1)
ts=[.05,.12,.27,.5,.8]
cs=['#7260a3','#128171','#b43c20','#265c99','#916910']
ink='#182735'
red=cs[2]
muted='#394956'
axis='#66737C'
source={t:data[data[:,0]==t] for t in ts}
def make(direction):
    tr=direction=='Transverse'
    idx=11 if tr else 10
    symbol="⊥" if tr else "∥"
    vmin,vmax,step=(25,145,20) if tr else (17,260,40)
    lower,upper=(59,69) if tr else (94.5197670912,104.5197670912)
    xticks=[5,10,30,100,300,1200]
    dy=438
    ytop=168; y0=ytop+dy
    x0=106; w0=546; x1=766; w1=288
    X=lambda d: math.log(d/5)/math.log(1200/5)
    X0=lambda d: x0+w0*X(d)
    X1=lambda d: x1+w1*X(d)
    Y0=lambda k: y0-dy*(k-vmin)/(vmax-vmin)
    Y1=lambda k: y0-dy*(k-lower)/(upper-lower)
    s=[]
    a=s.append
    key='transverse' if tr else 'axial'
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="720" viewBox="0 0 1100 720" role="img" aria-labelledby="{key}-title {key}-desc">')
    a(f'<title id="{key}-title">{direction} conductivity at fixed porosities</title>')
    a(f'<desc id="{key}-desc">Dry honeycomb model. At each of five fixed porosities, {key} conductivity increases with pore width. On the 98.224% curve it rises from {source[.27][0,idx]:.2f} to {source[.27][-1,idx]:.2f} mW/(m·K) between 5 and 1,200 micrometres. Both horizontal axes are logarithmic.</desc>')
    a('<rect width="1100" height="720" fill="#fff"/>')
    a('<g font-family="Arial, Liberation Sans, sans-serif" fill="#182735">')
    def txt(x,y,ss,fs=17,col=ink,anc='start',bold=False,extra=''):
        a(f'<text x="{x:.3f}" y="{y:.3f}" text-anchor="{anc}" font-size="{fs}" fill="{col}" font-weight="{700 if bold else 400}" {extra}>{ss}</text>')
    def line(xa,ya,xb,yb,col=axis,sw=1):
        a(f'<path d="M{xa:.2f} {ya:.2f}L{xb:.2f} {yb:.2f}" stroke="{col}" stroke-width="{sw}" fill="none"/>')
    def sub(x,y,size=13):
        return f'<tspan font-style="italic">{x}</tspan><tspan dy="4" font-size="{size}">{y}</tspan><tspan dy="-4">&#8202;</tspan>'
    t30=sub('t','30')
    dtag='<tspan font-style="italic">d</tspan>'
    txt(62,43,f'(b)  {direction} conductivity at fixed porosities',27.5,ink,bold=True)
    txt(63,76,f'Air at 300 K and 101.325 kPa     •     {sub("k","wall")} = 4.0 W/(m·K)     •     Reference thickness {t30} at {dtag} = 30 µm',17,muted,extra='xml:space="preserve"')
    for j,(t,c) in enumerate(zip(ts,cs)):
        x=206+144*j
        line(x,109,x+36,109,c,3.7 if j==2 else 2.8)
        txt(x+46,115,f'{t:.2f} µm',17.5,ink)
    txt(x0+w0/2,151,'Five fixed porosities',19,ink,'middle',True)
    txt(x1+w1/2,151,f'Reference curve  (φ = {source[.27][0,3]:.3f}%)',18.2,ink,'middle',True)
    for x,w,fx,fy,yticks,xt in [(x0,w0,X0,Y0,range(40, vmax+1, step),xticks),(x1,w1,X1,Y1,range(60,70,2) if tr else range(96,105,2),[5,30,100,500,1200])]:
        for val in yticks:
            yp=fy(val)
            line(x,yp,x+w,yp,'#dce1e5',1.04)
            line(x-5,yp,x,yp)
            txt(x-11,yp+5.7,str(val),16.8,muted,'end')
        line(x,ytop,x,y0,axis,1.18)
        line(x,y0,x+w,y0,axis,1.18)
        for val in xt:
            xp=fx(val)
            line(xp,y0,xp,y0+6)
            txt(xp,y0+23,str(val),16.7,muted,'middle')
        txt(x+w/2,660,f'Pore width, {dtag} (µm)',18,ink,'middle')
    txt(29,ytop+dy/2,f'{direction} conductivity, {sub("k",symbol,15)} (mW/(m·K))',18.8,ink,'middle',extra=f'transform="rotate(-90 29 {ytop+dy/2})"')
    def curve(t,c,fx,fy):
        q=source[t]
        points=' '.join(f'{fx(d):.3f},{fy(k):.3f}' for d,k in q[:,[1,idx]])
        a(f'<polyline points="{points}" stroke="{c}" stroke-width="{3.6 if t==0.27 else 2.55}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    for t,c in zip(ts,cs):
        q=source[t]
        curve(t,c,X0,Y0)
        txt(X0(7),Y0(q[2,idx])-8.5,f'φ = {q[0,3]:.3f}%',15.7,c,bold=True)
    q=source[.27]
    curve(.27,red,X1,Y1)
    for d in [5,30,500,1200]:
        k=q[d-5,idx]
        px,py=X1(d),Y1(k)
        a(f'<circle cx="{px:.3f}" cy="{py:.3f}" r="4.8" fill="{red}" stroke="white" stroke-width="1.9"/>')
        if d==5:off=(6,-36,'start')
        elif d==30:off=(6,-18,'start')
        else:off=(-9,-9,'end')
        txt(px+off[0],py+off[1],f'{k:.2f}',16.8,red,off[2],True)
    txt(550,701,f'Wall thickness scales with pore width as {sub("t","",13)} = {t30} ({dtag} / 30 µm).',17,muted,'middle')
    a('</g></svg>')
    doc='\n'.join(s).replace(sub('t','',13),'<tspan font-style="italic">t</tspan>')
    ET.fromstring(doc)
    Path(f'Panel_B_{direction}.svg').write_text(doc)
for dir in ['Transverse','Axial']:make(dir)
