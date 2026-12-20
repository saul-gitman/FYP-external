"""Replay the 17 December AeroSim runs using the report's full B10 hand-off."""

import csv
import json
import math
from pathlib import Path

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
    if count != 110:
        raise ValueError(f"Expected 110 sweep rows, got {count}")
    print(f"{count} sweep rows agree with the HTML record.")
