"""Run the report scripts from a checkout without writing to the old results/ folder."""

import argparse
import io
import os
import shutil
import subprocess
import sys
from contextlib import chdir, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = HERE / "raw"
OUT = HERE / "output"


def python(*args, cwd=ROOT):
    subprocess.run([sys.executable, "-u", *map(str, args)], check=True, cwd=cwd)


def panels(out):
    import analysis_report as report
    import numpy as np

    from aerosim.__main__ import sweep_input

    report.benchmark(out)
    # The original axial drawing script also wrote an older Panel B. Keep
    # its side products outside the final results, preserve the original code.
    with TemporaryDirectory() as tmp, chdir(tmp):
        with redirect_stdout(io.StringIO()):
            report.panel_a(out)
        for p in ["Figure_4.1.5a.svg", "Figure_4.1.5a.png", "Axial_a.svg"]:
            shutil.copyfile(p, out / p)
    r = out / "results"
    b = RAW / "panel_b"
    shutil.copyfile(b / "html_checkpoints.txt", out / "html_checkpoints.txt")
    # Check the direct equations independently against AeroSim's sweep driver.
    data = np.loadtxt(out / "Panel_A_Sweep.csv", delimiter=",", skiprows=1)
    for t in [0.05, 0.12, 0.27, 0.5, 0.8]:
        args = ["structure.d=5:1200:1196", f"structure.t={t}"]
        a = sweep_input([*args, "hold=t"], out / "fixed_t")
        ab = np.genfromtxt(a, names=True, delimiter=",")
        np.testing.assert_allclose(
            data[data[:, 0] == t, 3:5],
            np.column_stack([ab["total_par_mW_mK"], ab["total_trans_mW_mK"]]),
            rtol=0,
            atol=0.000050001,
        )
        sweep_input([*args, "hold=phi"], r)
    sweep_input(["structure.d=5:1200:1196", "hold=t"], r)
    for file in ["Panel_B_sweep.py", "validate.py", "figures.py", "report.py"]:
        python(b / file, cwd=out)
    if shutil.which("inkscape"):
        for direction in ("Transverse", "Axial"):
            stem = "Panel_B_" + direction
            subprocess.run(
                ["inkscape", stem + ".svg", "-w", "3300", "-o", stem + ".png"], cwd=out, check=True
            )
    report.comparison(out)
    report.panels_cd(out)


def main():
    cpu_tasks = [
        "panels",
        "sweeps",
        "gaps",
        "reference",
        "quick",
        "checks",
        "recorded",
    ]
    tasks = cpu_tasks + [
        "legacy",
        "full",
        "refinement",
        "epoxy",
    ]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=tasks + ["cpu"], default="panels", nargs="?")
    choice = parser.parse_args().task
    if not __debug__:
        parser.error("Run without -O so that the original validation checks are active.")
    for var in ["OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"]:
        os.environ[var] = "1"
    os.environ["MPLBACKEND"] = "Agg"
    os.environ["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT), *filter(None, [os.getenv("PYTHONPATH")])]
    )
    sys.path.insert(0, str(ROOT))
    import archive
    import offline

    for task in cpu_tasks if choice == "cpu" else [choice]:
        print(f"Running {task}", flush=True)
        out = OUT / task
        if task == "panels":
            panels(out)
        elif task == "recorded":
            from analysis_report import recorded

            recorded(out)
        elif task in ("sweeps", "gaps"):
            getattr(archive, task)(out)
        elif task in ("quick", "full"):
            offline.run_solver(out, task)
        elif task in ("reference", "refinement", "epoxy"):
            getattr(offline, task)(out)
        elif task == "checks":
            python("-m", "pytest", "-q", "-o", "addopts=", ".agent/tests")
            python(".agent/checks/slice_model_check.py")
        elif task == "legacy":
            for script in ("replay", "probes", "wall_check"):
                python(f"interim_report/1215/{script}.py")
        print(f"Finished {task}", flush=True)


if __name__ == "__main__":
    main()
