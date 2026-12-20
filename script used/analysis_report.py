"""Regenerate the comparisons, tables and diagnostic figures from simulation outputs."""

import csv
import json
import math

import matplotlib.pyplot as plt
import numpy as np
from archive import EXPECTED, RECORD
from offline import contacts

from aerosim.core.state import State


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def benchmark(out):
    out.mkdir(parents=True, exist_ok=True)
    state = State()
    s = state.results
    total = state.totals()
    gas = s["gas"]["k_gas"]
    phi = s["structure"]["phi"]
    # Chan et al. (2022): measured k_perp, reported anisotropy, nominal porosity and density.
    measured = 16.9
    ratio = 5.8
    axial = measured * ratio
    porosity = 0.982
    calibration = dict(
        inferred_t_um=30 * (porosity**-0.5 - 1),
        rho_wall_kg_m3=20.2 / (1 - porosity),
        inferred_kw_W_mK=(axial - porosity * 26.3) / (1000 * (1 - porosity)),
        model_t_um=1e6 * s["structure"]["t"],
        model_phi=phi,
        model_kw_W_mK=4.0,
    )
    (out / "calibration.json").write_text(
        json.dumps(calibration, indent=2) + "\n", encoding="utf-8"
    )
    predictions = [1000 * total["k_par"], 1000 * total["k_trans"], total["anisotropy"]]
    obs = [axial, measured, ratio]
    labels = ["parallel", "perp", "ratio"]
    write_csv(
        out / "benchmark.csv",
        ["direction", "published_or_inferred", "model", "delta", "delta_pct"],
        [
            (lab, x, y, y - x, 100 * (y / x - 1))
            for lab, x, y in zip(labels, obs, predictions, strict=True)
        ],
    )
    np.testing.assert_allclose(predictions, [96.836, 61.3162, 1.5793], atol=0.00005, rtol=0)
    rows = [
        [i, 1000 * s[i]["k_par"], 1000 * s[i]["k_trans"]]
        for i in ["solid", "gas", "radiation", "convection"]
    ]
    write_csv(out / "heat_paths.csv", ["term", "parallel_mW_mK", "perp_mW_mK"], rows)
    # Step 2 is an independent conduction-only check. This comparison uses the
    # saved 8-pixel result. The separate "reference" command reruns both drives.
    fv = 1000 * RECORD["wall_refinement_and_fills"]["results"]["layer"]["refAir"]["sim"]
    thin = rows[0][2] + rows[1][2]
    write_csv(
        out / "resistance.csv",
        ["method", "conduction_mW_mK"],
        [
            ["series", 1000 / ((1 - phi) / 4 + phi / gas)],
            ["parallel", 1000 * ((1 - phi) * 4 + phi * gas)],
            ["thin", thin],
            ["Step 2 (recorded)", fv],
        ],
    )
    print(f"Benchmark: k_parallel={predictions[0]:.4f}, k_perp={predictions[1]:.4f} mW/(m K)")
    print(f"Step 2 vs thin conduction only: {fv:.4f} vs {thin:.4f} ({100 * (fv / thin - 1):+.2f}%)")


def panel_a(out):
    from raw.panel_a import render as axial
    from raw.panel_a import sweep as trans

    if not np.array_equal(axial.d, trans.d) or axial.ts != trans.ts:
        raise ValueError("Mismatched axial and transverse geometry grids")
    d = trans.d
    results = []
    minima = []
    for t in trans.ts:
        a, b = axial.k(d, t), trans.k(d, t)
        results.extend(
            zip(np.full_like(d, t), d, 100 * (d / (d + t)) ** 2, a, b, a / b, strict=True)
        )
        m, n = a.argmin(), b.argmin()
        minima.append([t, d[m], a[m], d[n], b[n], d[m] / d[n]])
    write_csv(
        out / "Panel_A_Sweep.csv",
        ["t_um", "d_um", "porosity_pct", "parallel_mW_mK", "perp_mW_mK", "ratio"],
        results,
    )
    write_csv(
        out / "Panel_A_minima.csv",
        [
            "t_um",
            "d_parallel_um",
            "k_parallel_min_mW_mK",
            "d_perp_um",
            "k_perp_min_mW_mK",
            "d_ratio",
        ],
        minima,
    )
    mm = np.array(minima)
    np.testing.assert_array_equal(
        mm[:, [1, 3]], [[279, 195], [435, 305], [653, 460], [889, 626], [1125, 792]]
    )
    fits = {
        name: np.polyfit(mm[:, i], mm[:, i + 1], 1).tolist()
        for name, i in [("parallel", 1), ("perp", 3)]
    }
    r = mm[:, 5].mean()
    fits.update(mean_width_ratio=r, difference_from_sqrt2_pct=100 * (r / math.sqrt(2) - 1))
    (out / "minima_fits.json").write_text(json.dumps(fits, indent=2) + "\n", encoding="utf-8")

    plt.close("all")


def comparison(out):
    a = np.loadtxt(out / "Panel_A_Sweep.csv", delimiter=",", skiprows=1)
    b = np.loadtxt(out / "Panel_B_Sweep.csv", delimiter=",", skiprows=1)
    rows = []
    fixed = a[a[:, 0] == 0.27]
    ref = b[b[:, 0] == 0.27]
    base = ref[30 - 5, 10:12]
    np.testing.assert_allclose(fixed[30 - 5, 3:5], base, rtol=1e-10)
    for d in [5, 30, 460, 500, 653, 1200]:
        aa = fixed[d - 5]
        bb = ref[d - 5]
        for name, t, p, k in [("A", aa[0], aa[2], aa[3:5]), ("B", bb[2], bb[3], bb[10:12])]:
            rows.append([name, d, t, p, *k, k[0] / k[1], *list(100 * (k / base - 1))])
    write_csv(
        out / "comparison.csv",
        [
            "panel",
            "d_um",
            "t_um",
            "porosity_pct",
            "parallel_mW_mK",
            "perp_mW_mK",
            "ratio",
            "parallel_change_pct",
            "perp_change_pct",
        ],
        rows,
    )
    strict = (b[:, 10] > base[0]) & (b[:, 11] < base[1])
    if len(b) != 5980 or strict.any():
        raise ValueError("Panel B simultaneous improvement count changed")
    delta = ref[-1] - ref[0]
    print(f"Panel B: {strict.sum()}/{len(b)} strictly improve both objectives vs d=30, t=0.27.")
    print(
        f"Rise at reference porosity: {delta[10]:.5f} mW/(m K), "
        f"radiation share {100 * delta[8] / delta[10]:.2f}%"
    )


def panels_cd(out):
    # Plot the 20 independent k_wall cases and the two-seed sensitivity in the HTML.
    # Use two seeds at the middle point as well, not the eight-seed mean.
    out.mkdir(parents=True, exist_ok=True)
    from archive import check_sweep

    from aerosim.__main__ import sweep_input

    path = sweep_input(RECORD["jobs"]["conductivity"], out)
    check_sweep(path, EXPECTED / "conductivity.csv")
    wall = RECORD["gpu_full"]["results"]["wall"]
    contacts(out, wall)
    with path.open(encoding="utf-8") as f:
        a = list(csv.DictReader(f))
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    for col, sym, c in [("par", "∥", "#265c99"), ("trans", "⊥", "#b43c20")]:
        left.plot(
            [float(r["k_wall_W_mK"]) for r in a],
            [float(r[f"total_{col}_mW_mK"]) for r in a],
            color=c,
            label="k" + sym,
        )
    left.set(
        xlabel="Wall conductivity (W/(m·K))",
        ylabel="Layer conductivity (mW/(m·K))",
        title="(c)  Fixed channel geometry",
    )
    left.legend(frameon=False)
    pts = np.loadtxt(out / "contacts.csv", delimiter=",", skiprows=1)
    bars = right.bar(["10⁻⁹", "10⁻⁸", "10⁻⁷"], pts[:, 1], color="#265c99", width=0.58)
    right.bar_label(bars, fmt="%.2f", padding=3)
    right.set(
        xlabel="BN contact resistance (m²·K/W)",
        ylabel="Mean wall conductivity (W/(m·K))",
        title="(d)  BN sheet contacts, two seeds",
        ylim=(0, 160),
    )
    fig.savefig(out / "Panels_CD.svg")
    plt.close(fig)
    print("Panel D from recorded two-seed sensitivity", pts[:, 1])


def recorded(out):
    """Recalculate appendix tables from the recorded tensors and per-drive diagnostics."""
    out.mkdir(parents=True, exist_ok=True)
    with (EXPECTED / "solves.csv").open(encoding="utf-8") as f:
        solves = list(csv.DictReader(f))
    summary = []
    for job in ("gpu_full", "wall_refinement_and_fills", "epoxy_grid_check"):
        rows = [r for r in solves if r["job"] == job]
        flags = [r for r in rows if r["bounds_ok"]]
        failed = [r["label"] for r in flags if r["bounds_ok"] == "False"]
        ref = RECORD[job]
        audit = dict(
            n=len(rows),
            converged=sum(r["converged"] == "True" for r in rows),
            bounds=len(flags),
            passed=len(flags) - len(failed),
            maxres=max(float(r["res"]) for r in rows),
            maxenergy=max(float(r["energy"]) for r in rows),
        )
        if audit != ref["audit"] or failed != ref["failed_bounds"]:
            raise ValueError(f"Recorded verification mismatch: {job}")
        summary.append([job, *audit.values()])
        print(f"Recorded {job}: {len(rows)} drives, {len(failed)} out of bounds")
    write_csv(out / "solver_checks.csv", ["study", *audit.keys()], summary)
    wall = RECORD["gpu_full"]["results"]["wall"]
    k = np.asarray(wall["tensors"])
    xy = (k[:, 0, 0] + k[:, 1, 1]) / 2
    np.testing.assert_allclose(
        [xy.mean(), xy.min(), xy.max(), xy[:2].mean()],
        [wall["likely"], wall["low"], wall["high"], wall["sensitivity"]["baseline"]],
    )
    write_csv(
        out / "wall.csv",
        ["seed", "Kxx", "Kyy", "Kzz", "along_W_mK"],
        zip(range(len(xy)), k[:, 0, 0], k[:, 1, 1], k[:, 2, 2], xy, strict=True),
    )
    contacts(out, wall)
    write_csv(
        out / "sensitivity.csv",
        ["parameter", "low", "high", "k_low", "k_high", "swing_pct", "note"],
        wall["sensitivity"]["rows"],
    )
    gridrows = []
    for g in RECORD["wall_refinement_and_fills"]["results"]["grids"]:
        k = np.mean([(row["Kxx"] + row["Kyy"]) / 2 for row in g["runs"]])
        gridrows.append([g["nm"], g["t"], g["grid"]["shape"][2] * g["nm"], k])
    write_csv(
        out / "wall_grid.csv",
        ["voxel_nm", "input_t_um", "realised_t_nm", "mean_wall_W_mK"],
        gridrows,
    )
    rows = []
    for key, cases in RECORD["gpu_full"]["results"]["honeycomb"]["cases"].items():
        for c in cases:
            across = np.trace(c["K"]) / 2
            np.testing.assert_allclose(across, c["k_across"])
            rows.append(
                [
                    "air" if key == "A" else "wall-only limit",
                    c["k_wall"],
                    c["k_fill"],
                    1000 * c["formulas"]["thin"],
                    1000 * across,
                    1000 * c["formulas"]["along"],
                ]
            )
    write_csv(
        out / "fill.csv",
        [
            "case",
            "wall_W_mK",
            "fill_W_mK",
            "thin_perp_mW_mK",
            "coupled_perp_mW_mK",
            "parallel_mW_mK",
        ],
        rows,
    )
