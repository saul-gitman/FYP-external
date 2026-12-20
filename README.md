# 3.2 Simulation

The code simulates a dry hexagonal network with air as the filling medium, which is our reference domain.

**Python ≥ 3.11**

```bash
git clone https://github.com/saul-gitman/FYP-external.git
cd FYP-external
python -m pip install -e ".[dev,plot]" pandas
```

## [3.2.3 Kcond GPU Solver](K_cond_GPU_solver/colab_k_cond.py)

**CuPy / CUDA 13.x**

```bash
python -m pip install cupy-cuda13x
python "script used/run.py" full
python "script used/run.py" refinement
python "script used/run.py" epoxy
```

## [3.2.4 Web Simulator (Aerosim)](aerosim)

```bash
python -m aerosim serve
```

## 4.1 Simulation Results

**CPU**

```bash
python "script used/run.py" cpu
```

## [4.1.2 Parameter Sweeps and Design Findings](script%20used/)

```bash
python "script used/run.py" panels
```

[Figures 19–22](script%20used/README.md) · `script used/output/panels/`
