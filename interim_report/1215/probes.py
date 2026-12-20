"""Regression probes for ce897ea. Observations are printed even if a future fix changes them."""
from pathlib import Path
import sys, math, warnings
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from aerosim.core.state import State
from aerosim.__main__ import run
def probe(label,func):
    try:print(label,func())
    except Exception as e:print(label,type(e).__name__,str(e))
for row,method,values in [('solid','formula',{'k_wall':-4}),('gas','knudsen',{'alpha':0}),('gas','knudsen',{'alpha':3}),('structure','honeycomb_defects',{'cracked':150}),('radiation','rosseland',{'n':0})]:
    probe((row,method,values),lambda:State().run(row,method,values)['summary'])
s=State()
s.run('structure','honeycomb',{'t':0})
probe('zero thickness Rosseland',lambda:s.run('radiation','rosseland')['summary'])
s=State()
s.run('structure','honeycomb',{'pressure':.1})
print('old gas after pressure change',s.results['gas']['k_gas'],s.stale())
print('refreshed gas',s.run('gas','knudsen')['k_gas'])
run(['structure=honeycomb_defects','solid=pixel_fv'])
for kw in (4,61.4):
    s=State()
    p=s.results['structure']['phi']
    g=s.results['gas']['k_gas']
    s.run('solid','formula',{'k_wall':kw})
    print('wall',kw,'phi',p,'air',g,'density',s.results['structure']['rho_bulk'],'B10 density',(1-p)*1928)
    for fill in (g,.2):
        print('conduction only',fill,1000*(p*fill+.5*(1-p)*kw),1000*(p*fill+(1-p)*kw))
    print('totals',s.totals())
print('wall inverse',(5.8*.0169-.982*.0263)/.018)
print('matched forward',(.09802-p*g-s.results['radiation']['k_par'])/(1-p))
