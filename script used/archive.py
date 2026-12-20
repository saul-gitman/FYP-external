"""Replay the 17 December AeroSim runs using the report's full B10 hand-off."""

import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

from aerosim import __main__ as cli
from aerosim.core.state import State

EXPECTED = Path(__file__).resolve().parent / "expected"
RECORD = json.loads((EXPECTED / "report.json").read_text(encoding="utf-8"))
HANDOFF = RECORD["handoff"]


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_sweep(got, reference):
    """Check row counts, headers, methods, notes and values at exported precision."""
    for i, (row, expected) in enumerate(zip(read(got), read(reference), strict=True), 1):
        if row.keys() != expected.keys():
            raise ValueError(f"{got}: column mismatch")
        for key, value in row.items():
            if value == expected[key]:
                continue
            try:
                if math.isclose(float(value), float(expected[key]), rel_tol=1e-9, abs_tol=1e-8):
                    continue
            except ValueError:
                pass
            raise ValueError(f"{got} row {i} {key}: {value} != {expected[key]}")
    return len(read(reference))


def handoff(out):
    """Pass only wall properties to the web formula. Do not add the Step 2 layer again."""
    s = State()
    h = HANDOFF
    rho = h["rho_wall_kg_m3"]
    s.run("structure", "honeycomb", {"rho_wall": rho, "t": h["t_um"]})
    s.run(
        "solid",
        "gpu_solver",
        {
            "k_wall": h["k_wall_likely"],
            "k_wall_low": h["k_wall_low"],
            "k_wall_high": h["k_wall_high"],
            "rho_wall": rho,
        },
    )
    for row, method in [
        ("gas", "knudsen"),
        ("radiation", "opaque_walls"),
        ("convection", "rayleigh"),
    ]:
        s.run(row, method)
    totals = s.totals()
    if totals["stale"] or not all(
        math.isclose(totals[k], v) for k, v in RECORD["web_totals"].items()
    ):
        raise ValueError(totals)
    (out / "handoff.json").write_text(json.dumps(totals, indent=2) + "\n", encoding="utf-8")


def sweeps(out):
    out.mkdir(parents=True, exist_ok=True)
    handoff(out)
    count = 0
    for group, params in RECORD["jobs"].items():
        if params:
            path = cli.sweep_input(params, out)
        else:
            cli.sweep(out)
            path = out / "sweep.csv"
        count += check_sweep(path, EXPECTED / (group + ".csv"))
    if count != 146:
        raise ValueError(f"Expected 146 sweep rows, got {count}")
    print(f"{count} sweep rows agree with the HTML record.")


def gaps(out):
    out.mkdir(parents=True, exist_ok=True)
    s = State()
    reference = {
        (int(x["px"]), int(x["seed"]), int(x["gap"])): x for x in read(EXPECTED / "paired_gaps.csv")
    }
    if len(reference) != 20:
        raise ValueError("Expected 20 unique layouts.")
    rows = []
    stats = []
    for px in (100, 200):
        for seed in range(1, 6):
            for gap in (0, 5):
                shape = s.run(
                    "structure",
                    "honeycomb_defects",
                    dict(
                        cells=4,
                        px_per_cell=px,
                        seed=seed,
                        spread=10,
                        wall_var=20,
                        cracks=gap,
                        cracked=100,
                        rho_wall=HANDOFF["rho_wall_kg_m3"],
                    ),
                )
                s.run("gas", "knudsen")
                s.run("radiation", "opaque_walls")
                s.run("convection", "rayleigh")
                fv = s.run("solid", "pixel_fv", {"k_wall": HANDOFF["k_wall_likely"]})
                total = s.totals()
                if total["stale"] or set(total["used"]) != {"solid", "radiation", "convection"}:
                    raise ValueError(total)
                row = dict(
                    px=px,
                    seed=seed,
                    gap=gap,
                    phi=shape["phi"],
                    ktrans=1000 * total["k_trans"],
                    kpar=1000 * total["k_par"],
                    ratio=total["anisotropy"],
                    energy=fv["energy_error"],
                )
                if not 0 <= row["energy"] < 1e-6:
                    raise ValueError(row)
                baseline = reference[px, seed, gap]
                for key in ("phi", "ktrans", "kpar", "ratio"):
                    if not math.isclose(row[key], float(baseline[key]), rel_tol=1e-7):
                        raise ValueError(
                            f"{px=} {seed=} {gap=} {key}: {row[key]} != {baseline[key]}"
                        )
                rows.append(row)
                print(f"px={px} seed={seed} gap={gap}% transverse={row['ktrans']:.5f}", flush=True)
        a, b = ([r["ktrans"] for r in rows if r["px"] == px and r["gap"] == g] for g in (0, 5))
        pct = 100 * (1 - mean(b) / mean(a))
        stats.append(
            dict(
                px=px,
                intact_mean=mean(a),
                intact_sd=stdev(a),
                gap_mean=mean(b),
                gap_sd=stdev(b),
                reduction_pct=pct,
            )
        )
        print(f"{px} pixels/pitch: reduction of mean k_perp = {pct:.2f}%")
    for name, values in [("paired_gaps", rows), ("gap_summary", stats)]:
        with (out / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)
