# 4.1.2 Parameter Sweeps and Design Findings

```bash
git clone https://github.com/saul-gitman/FYP-external.git
cd FYP-external
python -m pip install -e ".[dev,plot]" pandas
```

```bash
python "script used/run.py" panels
```

[`run.py`](run.py) · [`analysis_report.py`](analysis_report.py) · `script used/output/panels/`

| Figure | Python | `script used/output/panels/` |
| --- | --- | --- |
| 19. Panel A. Transverse conductivity | [`sweep.py`](raw/panel_a/sweep.py) | `Figure_4.1.5a.svg` |
| 20. Panel A. Axial conductivity | [`render.py`](raw/panel_a/render.py) | `Axial_a.svg` |
| 21. Panel B. Transverse conductivity | [`figures.py`](raw/panel_b/figures.py) | `Panel_B_Transverse.svg` |
| 22. Panel B. Axial conductivity | [`figures.py`](raw/panel_b/figures.py) | `Panel_B_Axial.svg` |

`Panel_A_Sweep.csv` · `Panel_A_minima.csv` · `Panel_B_Sweep.csv` · `comparison.csv`
