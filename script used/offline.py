"""Use the repository's unchanged Colab solver with the recorded run options."""

import csv
import hashlib
import json
import math
import types
from pathlib import Path

import numpy as np
from archive import HANDOFF, RECORD

ENGINE = Path(__file__).resolve().parents[1] / "K_cond_GPU_solver" / "colab_k_cond.py"


def solver(mode):
    # This notebook-style script starts a complete simulation on import. As in
    # interim_report/1215/wall_check.py, load definitions up to the main driver.
    source = ENGINE.read_text(encoding="utf-8")
    if hashlib.sha256(source.encode()).hexdigest() != RECORD["solver_sha256"]:
        raise ValueError("Solver changed since the report. Use revision 1071857 to replay it.")
    definitions, marker, _ = source.partition("T_START = time.time()")
    if not marker:
        raise ValueError("Missing solver driver")
    m = types.ModuleType("k_cond")
    exec(compile(definitions, str(ENGINE), "exec"), vars(m))
    if mode == "full" and not m.GPU:
        raise RuntimeError("Full run needs CuPy and a CUDA device. Use quick for the CPU run.")
    if mode in ("quick", "reference"):
        m.xp = np
        m.GPU = False
    m.RUN_MODE = m.MODE = mode
    m.FULL = mode == "full"
    m.RUN_SENSITIVITY = m.RUN_CHECKS = True
    m.N_SEEDS_SENS = 2
    return m


def clean(obj):
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if isinstance(obj, (np.ndarray, np.generic)):
        return clean(obj.tolist())
    # A skipped sheet-thickness endpoint has an undefined percentage swing.
    if isinstance(obj, float) and math.isnan(obj):
        return None
    return obj


def save(out, m, results):
    out.mkdir(parents=True, exist_ok=True)
    solves = m.SOLVES
    bounds = [x for x in solves if "bounds_ok" in x]
    failures = [x["label"] for x in bounds if not x["bounds_ok"]]
    audit = dict(
        n=len(solves),
        converged=sum(bool(x["converged"]) for x in solves),
        bounds=len(bounds),
        passed=len(bounds) - len(failures),
        maxres=max(x["res"] for x in solves),
        maxenergy=max(x["energy"] for x in solves),
    )
    data = dict(
        backend="CuPy" if m.GPU else "NumPy",
        results=results,
        solves=solves,
        audit=audit,
        failed_bounds=failures,
    )
    (out / "results.json").write_text(
        json.dumps(clean(data), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(out.name, audit, "Outside bounds:", failures)
    if not all(x["converged"] and 0 <= x["energy"] < 1e-6 and 0 <= x["res"] < 1e-8 for x in solves):
        raise ValueError("Solver convergence or flux check failed. Inspect results.json.")
    return failures


def contacts(out, wall):
    sens = wall["sensitivity"]
    _, lo, hi, klo, khi, *_ = next(row for row in sens["rows"] if row[0] == "R_FILLER_FILLER")
    with (out / "contacts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["R_filler_filler_m2K_W", "two_seed_k_wall_W_mK"])
        w.writerows([(lo, klo), (1e-8, sens["baseline"]), (hi, khi)])


def run_solver(out, mode):
    m = solver(mode)
    m.header()
    wall, _ = m.step_wall()
    m.RESULTS["wall"] = wall
    m.RESULTS["honeycomb"] = m.step_honeycomb(wall)
    m.run_checks()
    m.RESULTS["checks"] = m.CHECKS
    failures = save(out, m, m.RESULTS)
    contacts(out, wall)
    if failures or any(x[3] != "PASS" for x in m.CHECKS):
        raise ValueError("One or more solver checks failed")
    if mode == "full":
        ref = RECORD["gpu_full"]["results"]
        np.testing.assert_allclose(wall["tensors"], ref["wall"]["tensors"], rtol=1e-5, atol=1e-6)
        np.testing.assert_allclose(wall["likely"], ref["wall"]["likely"], rtol=1e-6)
        saved_sensitivity = ref["wall"]["sensitivity"]
        expected_rows = {r[0]: r[1:5] for r in saved_sensitivity["rows"]}
        new_rows = {r[0]: r[1:5] for r in wall["sensitivity"]["rows"]}
        if new_rows.keys() != expected_rows.keys():
            raise ValueError("Sensitivity parameter list changed")
        for key, values in new_rows.items():
            np.testing.assert_allclose(values, expected_rows[key], rtol=1e-6, atol=0)
        np.testing.assert_allclose(
            wall["sensitivity"]["baseline"], saved_sensitivity["baseline"], rtol=1e-6
        )
        for case in ("A", "B"):
            for sim, saved in zip(
                m.RESULTS["honeycomb"]["cases"][case], ref["honeycomb"]["cases"][case], strict=True
            ):
                np.testing.assert_allclose(sim["k_across"], saved["k_across"], rtol=1e-6)
    else:
        np.testing.assert_allclose(wall["likely"], 61.36546, atol=1e-5)
    expected = 123 if mode == "full" else 99
    if len(m.SOLVES) != expected:
        raise ValueError(f"Expected {expected} solves")


def layer(m, pic, kw, kh, name):
    d, t = m.PORE_SIZE_UM * 1e-6, m.WALL_THICKNESS_UM * 1e-6
    F = m.honeycomb_formulas(d, t, kw, kh)
    K, infos = m.honeycomb_solve(pic, kw, kh, name)
    for info in infos:
        i = info["axis"]
        info["bounds_ok"] = F["hs_lo"] * (1 - 1e-9) <= K[i, i] <= F["hs_up"] * (1 + 1e-9)
    return dict(kw=kw, kh=kh, K=K, F=F, sim=m.along(K), split=abs(K[0, 0] - K[1, 1]) / m.along(K))


def reference(out):
    m = solver("reference")
    d, t = m.PORE_SIZE_UM * 1e-6, m.WALL_THICKNESS_UM * 1e-6
    kh = m.k_gas(d, m.T_K, m.PRESSURE_PA)
    r = layer(m, m.honeycomb_picture(d, t, 8), 4.0, kh, "refAir")
    phi = r["F"]["phi"]
    r["series"] = 1 / ((1 - phi) / 4.0 + phi / kh)
    r["relative_difference_pct"] = 100 * (r["sim"] / r["F"]["thin"] - 1)
    if save(out, m, r):
        raise ValueError("Reference layer failed a bounds check")
    ref = RECORD["wall_refinement_and_fills"]["results"]["layer"]["refAir"]
    np.testing.assert_allclose(r["sim"], ref["sim"], rtol=1e-6)
    print("Transverse conduction only, mW/(m K):", 1000 * r["sim"])


def refinement(out):
    """Independent wall checks use a smaller patch than the eight full runs."""
    m = solver("full")
    grids = []
    for nm, thickness in [(20, 0.27), (10, 0.27), (10, 0.28), (5, 0.27), (5, 0.28)]:
        p = m.wall_inputs()
        p.update(WALL_THICKNESS_UM=thickness, PATCH_UM=1.6, VOXEL_NM=nm)
        runs = []
        for seed in (0, 1):
            r = m.run_wall(p, seed, axes=(0, 1), label=f"{nm} nm, t={thickness}")
            k = r["K"]
            runs.append(
                dict(
                    seed=seed,
                    k=m.along(k),
                    Kxx=k[0, 0],
                    Kyy=k[1, 1],
                    objects=r["objects"],
                    fractions=r["fractions"],
                )
            )
        grids.append(dict(t=thickness, nm=nm, grid=m.wall_grid(p), runs=runs))
    pic = m.honeycomb_picture(m.PORE_SIZE_UM * 1e-6, m.WALL_THICKNESS_UM * 1e-6, 8)
    air = m.k_gas(m.PORE_SIZE_UM * 1e-6, m.T_K, m.PRESSURE_PA)
    layers = {
        name: layer(m, pic, kw, kh, name)
        for name, kw, kh in [
            ("refAir", 4.0, air),
            ("refEpoxy", 4.0, m.K_EPOXY),
            ("b10Epoxy", HANDOFF["k_wall_likely"], m.K_EPOXY),
        ]
    }
    failed = save(out, m, dict(grids=grids, layer=layers))
    expected = RECORD["wall_refinement_and_fills"]
    for row, ref in zip(grids, expected["results"]["grids"], strict=True):
        np.testing.assert_allclose(
            [r["k"] for r in row["runs"]], [r["k"] for r in ref["runs"]], rtol=1e-6
        )
    for name, r in layers.items():
        np.testing.assert_allclose(r["sim"], expected["results"]["layer"][name]["sim"], rtol=1e-6)
    if failed != expected["failed_bounds"]:
        raise ValueError(f"Bounds flags differ from the recorded study: {failed}")


def epoxy(out):
    """Separate grid study. Retain, and report, each out-of-bounds component."""
    m = solver("full")
    rows = []
    for px in (4, 8, 16, 32):
        pic = m.honeycomb_picture(m.PORE_SIZE_UM * 1e-6, m.WALL_THICKNESS_UM * 1e-6, px)
        row = layer(m, pic, 4.0, m.K_EPOXY, f"epoxy reference {px}px")
        rows.append(
            dict(
                target_px=px,
                actual_px=pic["wall_px"],
                phi_counted=pic["phi_counted"],
                nx=pic["nx"],
                ny=pic["ny"],
                **row,
            )
        )
        del pic
        m.free_gpu()
    failed = save(out, m, dict(ref_epoxy=rows))
    expected = RECORD["epoxy_grid_check"]
    for row, ref in zip(rows, expected["results"]["ref_epoxy"], strict=True):
        np.testing.assert_allclose(row["sim"], ref["sim"], rtol=1e-6)
    if failed != expected["failed_bounds"]:
        raise ValueError(f"Bounds flags differ from the recorded study: {failed}")
