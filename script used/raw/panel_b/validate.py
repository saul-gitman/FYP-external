from Panel_B_sweep import *
import pandas as pd
a=np.loadtxt('Panel_B_Sweep.csv',delimiter=',',skiprows=1)
for t30 in TS:
 q=a[a[:,0]==t30]
 cli=pd.read_csv(f'results/sweep_structure_d_t{t30}.csv')
 np.testing.assert_array_equal(cli.d_um, q[:,1])
 np.testing.assert_allclose(q[:,[10,11,12]],cli[['total_par_mW_mK','total_trans_mW_mK','anisotropy']],atol=5.0001e-5,rtol=0)
 print('t30', t30, 'porosity', q[0,3],'range',q[[0,-1],10:13].round(5),'gap', q[0,13])
ref=a[a[:,0]==.27]
html=np.loadtxt('html_checkpoints.txt',usecols=range(2,13))
z=ref[html[:,1].astype(int)-5,:][:,[2,1,3,4,6,5,7,8,11,10,12]]
z[:,2]/=100
for j,n in enumerate([4,0,5,2,4,4,4,4,4,4,4]):np.testing.assert_allclose(z[:,j],html[:,j],atol=0.5001*10**(-n),rtol=0)
print('8 HTML checkpoints agree including all components')
print('reference t, gas, rad, par, perp, ratio')
for d in (5,10,20,30,50,100,200,460,500,653,1200):
 print(d,ref[d-5,[2,7,8,10,11,12]])
for d1,d2 in [(5,500),(5,1200),(30,5),(30,460),(30,1200),(500,1200)]:
 l=ref[d1-5,[7,8,10,11,12]];r=ref[d2-5,[7,8,10,11,12]]
 print(d1,d2,'deltas',r-l, 'pct', (r/l-1)*100, 'rad share',(r[1]-l[1])/(r[2]-l[2]))
print('Ra max', a[:,14].max())
print('Strict improvements over reference:', ((a[:,10]>ref[25,10])&(a[:,11]<ref[25,11])).sum())
