"""Run from FYP root. Recreate all sweep CSVs in a temporary directory and compare."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,csv,math
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import aerosim.__main__ as cli
from aerosim.core.state import State
cli.plot=lambda *a:None
jobs=[[],['solid.k_wall=1:100:20:log']]
for arg in ['T=250:400:7','pressure=0.1:101.325:12:log','d=5:500:15:log','cracks=0:15:7','cracked=0:100:11']:
    for suffix in [[],['solid.k_wall=61.4']]:
        jobs.append(['structure.'+arg]+(['structure=honeycomb_defects','solid=pixel_fv'] if arg.startswith('crack') else [])+suffix)
def same(x,y):
    if x==y:return True
    try:return math.isclose(float(x),float(y),abs_tol=1e-8,rel_tol=1e-9)
    except ValueError:return False
with TemporaryDirectory() as root:
    count=0
    for job in jobs:
        if not job:cli.sweep(root);f=Path(root)/'sweep.csv'
        else:f=cli.sweep_input(job,root)
        a=list(csv.reader(f.open()));b=list(csv.reader((Path('results')/f.name).open()))
        errors=[(i,x,y) for i,(u,v) in enumerate(zip(a,b,strict=True)) for x,y in zip(u,v,strict=True) if not same(x,y)]
        print(f.name,len(a)-1,'rows',len(errors),'mismatched cells',errors[:2],flush=True)
        assert not errors, (f.name, errors[:3])
        count+=len(a)-1
    assert count==146
    print(count,'rows')
s=State()
for seed in range(1,6):
    for cracks in (0,5):
        s.run('structure','honeycomb_defects',{'cracks':cracks,'seed':seed,'rho_wall':1928})
        s.run('gas','knudsen');s.run('radiation','opaque_walls');s.run('convection','rayleigh')
        r=s.run('solid','pixel_fv',{'k_wall':61.4})
        t=s.totals()
        assert t['stale']==[] and 'gas' not in t['used']
        print('seed',seed,'cracks',cracks,'k_perp mW/mK',1000*t['k_trans'],'energy',r['energy_error'],flush=True)
