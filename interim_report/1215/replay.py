"""Run from FYP root. Recreate all sweep CSVs in a temporary directory and compare."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,csv,math
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import aerosim.__main__ as cli

cli.plot=lambda *a:None
jobs=[[],['solid.k_wall=1:100:20:log']]
for arg in ['T=250:400:7','pressure=0.1:101.325:12:log','d=5:500:15:log']:
    for suffix in [[],['solid.k_wall=61.4']]:
        jobs.append(['structure.'+arg]+suffix)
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
    assert count==110
    print(count,'rows')
