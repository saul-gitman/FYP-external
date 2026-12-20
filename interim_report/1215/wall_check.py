"""Run from repository root with OPENBLAS_NUM_THREADS=1. Does not edit the solver."""
from pathlib import Path
import numpy as np
source = Path("K_cond_GPU_solver/colab_k_cond.py").read_text().split("T_START = time.time()")[0]
scope = {}
exec(compile(source, "colab_k_cond.py", "exec"),scope)
scope.update(xp=np,GPU=False,FULL=False)
for nm,thick in [(20,.27),(10,.27),(10,.28)]:
    p=scope["wall_inputs"]()
    p.update(WALL_THICKNESS_UM=thick,PATCH_UM=1.6, VOXEL_NM=nm)
    for seed in [0,1]:
        r=scope['run_wall'](p,seed,axes=(0,1))
        print(nm,seed,scope['wall_grid'](p),r['fractions'],r['objects'],r['cut'],scope['along'](r['K']),flush=True)
        assert all(i['converged'] and i['bounds_ok'] and i['energy']<1e-6 for i in r['infos'])
