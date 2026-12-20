"""Run from the FYP root with AeroSim revision 1071857, Python >= 3.11 and numpy.
The report uses panel (b) for fixed POROSITY. This is hold=phi in the CLI.
The matching command per t_30 value is
python -m aerosim sweep structure.d=5:1200:1196 hold=phi structure.t=0.27
This driver also retains extra decimal places and checks the results.
"""
import csv
from pathlib import Path
import numpy as np
from aerosim.core.state import State
from aerosim.__main__ import wall_t

METHODS = dict(solid='formula', gas='knudsen', radiation='opaque_walls', convection='rayleigh')
TS = [0.05,0.12,0.27,0.50,0.80]
D = np.arange(5,1201)
header = ['t30_um','d_um','t_um','porosity_pct','rho_bulk_kg_m3',
          'solid_parallel_mW_mK','solid_perp_mW_mK','gas_both_mW_mK',
          'radiation_both_mW_mK','convection_both_mW_mK','k_parallel_mW_mK',
          'k_perp_mW_mK','anisotropy','difference_mW_mK','Ra']
def run():
    state=State()
    outputs=[]
    for t30 in TS:
        for d in D:
            t=wall_t(float(d),'phi',30.,t30)
            s=state.run('structure','honeycomb',dict(d=d,t=t,T=300.,pressure=101.325,rho_wall=1122.))
            inputs={'solid':{'k_wall':4.},'gas':{'alpha':1.},'radiation':{'eps':.9},'convection':{'dTdx':1000.}}
            r={row:state.run(row, method, inputs[row]) for row,method in METHODS.items()}
            tot=state.totals()
            assert not tot['stale'] and not tot['notes'] and set(tot['used'])==set(METHODS)
            assert all(r[i]['k_par']==r[i]['k_trans'] for i in ['gas','radiation','convection'])
            a,b=tot['k_par']*1000,tot['k_trans']*1000
            outputs.append([t30,d,t,100*s['phi'],s['rho_bulk'],r['solid']['k_par']*1000,
                r['solid']['k_trans']*1000,r['gas']['k_par']*1000,r['radiation']['k_par']*1000,
                r['convection']['k_par']*1000,a,b,tot['anisotropy'],a-b,r['convection']['Ra']])
    return np.array(outputs)
def check(data):
    assert data.shape==(len(TS)*len(D),len(header)) and np.isfinite(data).all()
    for t30 in TS:
        q=data[data[:,0]==t30]
        assert np.array_equal(q[:,1],D)
        np.testing.assert_allclose(q[:,2],D*t30/30,rtol=1e-12)
        phi=(30/(30+t30))**2
        np.testing.assert_allclose(q[:,3],100*phi,atol=1e-12)
        assert (np.diff(q[:,10:12],axis=0)>0).all() and (np.diff(q[:,12])<0).all()
        np.testing.assert_allclose(q[:,13],2000*(1-phi),atol=1e-10,rtol=0)
        assert q[:,14].max()<1708 and np.all(q[:,9]==0.)
        lam=1.380649e-23*300/(np.sqrt(2)*np.pi*(3.72e-10)**2*101325)*1e6
        beta=2*1.4/2.4/.71
        gas=phi*26.3/(1+2*beta*lam/D)
        rad=4*5.670374419e-8*300**3*D*.001*.9/1.1
        for i,c in enumerate([4000.,2000.]):
            np.testing.assert_allclose(q[:,10+i],c*(1-phi)+gas+rad,atol=1e-10,rtol=0)
    ref=data[data[:,0]==.27]
    for d,k in [(5,60.30),(30,61.32),(500,63.85),(1200,67.36)]:
        assert round(ref[d-5,11],2)==k
    print(f'{len(data)} cases, two directions each. All checks passed.')
if __name__=='__main__':
    data=run()
    check(data)
    with Path('Panel_B_Sweep.csv').open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(header)
        for row in data:
            out.writerow([f'{v:.12g}' for v in row])
