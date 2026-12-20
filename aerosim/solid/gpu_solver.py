"""GPU solver hand-off: the wall conductivity computed from the recipe by the K_cond GPU solver."""

NAME = "GPU solver"
LEVEL = "gpu"
ORDER = 3
HELP = (
    "Takes the wall conductivity that the separate K_cond GPU solver computed from the slurry "
    "recipe (K_cond_GPU_solver/colab_k_cond.py, step 1: a 3-D voxel model of one wall with BN "
    "sheets, CNF/PMSQ glue and contact resistances). That solver runs offline on a GPU; type "
    "its likely, low and high wall values and its wall density here. The k values are spread "
    "over the current honeycomb "
    "with the thin-wall formula, so the result follows the Structure row."
    " ⚠ Accuracy: the defaults are the solver's quick CPU run for B10 (20 nm voxels do not "
    "resolve 30 nm sheets, so not converged; sheet size, tilt and contact resistance are "
    "hypothetical). The low–high band is the scatter over random walls only. The solver's own "
    "true-thickness honeycomb (its step 2, air in the cells) agrees with "
    "φ k_gas + ½(1 − φ) k_wall within about 1 % for ideal cells."
)
EQUATION = (
    "k_solid,∥ = (1 − φ) k_wall,   k_solid,⊥ = ½ (1 − φ) k_wall,   "
    "k_wall = likely value from the GPU solver (low, high = band)"
)
SOURCE = (
    "K_cond GPU solver in this repo (K_cond_GPU_solver/colab_k_cond.py); thin-wall model: "
    "Collishaw & Evans 1994, J. Mater. Sci. 29:2261"
)
COST = "instant here; the GPU run itself is done offline (Colab)"

_RUN = (
    "K_cond GPU solver, quick CPU mode, NOT converged: B10 recipe, 20 nm voxels, 2 random walls, "
    "value along the wall (interim_report/simulation_part §4.1.7). "
    "Replace with the full GPU run."
)
INPUTS = {
    "k_wall": {
        "value": 61.4,
        "unit": "W/m·K",
        "status": "simulated",
        "source": _RUN,
        "help": "Wall conductivity along the wall: the GPU solver's likely value "
        "(mean over its random walls).",
    },
    "k_wall_low": {
        "value": 57.1,
        "unit": "W/m·K",
        "status": "simulated",
        "source": _RUN,
        "help": "Lowest wall value over the GPU solver's random walls.",
    },
    "k_wall_high": {
        "value": 65.7,
        "unit": "W/m·K",
        "status": "simulated",
        "source": _RUN,
        "help": "Highest wall value over the GPU solver's random walls.",
    },
    "rho_wall": {
        "value": 1928.0,
        "unit": "kg/m³",
        "status": "derived",
        "source": "K_cond GPU solver, same quick run (colab_k_cond.py defaults, B10, wall porosity "
        "0): dense wall from the recipe, BN 5.00 g / 2.1, CNF 0.50 g / 1.5, PMSQ 1.00 g × 0.493 / "
        "1.25 g/cm³ = 1.928 g/cm³. PMSQ density, MTMS→PMSQ yield and wall porosity are "
        "hypothetical.",
        "help": "Density of the wall this k_wall belongs to (same GPU run). Not used for k_solid. "
        "The bulk density uses the Structure row's rho_wall: type the same value there.",
    },
}


def run(structure, inputs, conditions):
    lo, kw, hi = inputs["k_wall_low"], inputs["k_wall"], inputs["k_wall_high"]
    if not 0 < lo <= kw <= hi:
        raise ValueError("need 0 < k_wall_low ≤ k_wall ≤ k_wall_high (low, likely, high)")
    rho = inputs["rho_wall"]
    if rho <= 0:
        raise ValueError("rho_wall must be > 0")
    solid = 1 - structure["phi"]  # area fraction of wall in the cross-section
    m = 1e3 * solid  # mW/m·K of layer per W/m·K of wall
    notes = [
        f"k_wall from the GPU solver: {kw:g} W/m·K (low {lo:g}, high {hi:g})",
        f"k_solid,⊥ = {0.5 * m * kw:.1f} mW/m·K (band {0.5 * m * lo:.1f}–{0.5 * m * hi:.1f})",
        f"k_solid,∥ = {m * kw:.1f} mW/m·K (band {m * lo:.1f}–{m * hi:.1f})",
        "band = scatter over random walls only, not the input uncertainty",
    ]
    if solid > 0:  # φ = 1 has no walls, so no wall density to compare
        rho_app = structure["rho_bulk"] / solid  # the Structure row's rho_wall
        if abs(rho_app / rho - 1) > 0.01:
            notes.append(
                f"⚠ wall density mismatch: this GPU run's wall is {rho:.0f} kg/m³, the Structure "
                f"row uses {rho_app:.0f} kg/m³ (the app uses the Structure value for the bulk "
                f"density). Type {rho:.0f} into Structure → rho_wall and re-run."
            )
    return {
        "k_par": solid * kw,  # walls in parallel along the channels: exact
        "k_trans": 0.5 * solid * kw,  # cos² average over walls at 0°, 60°, 120°
        "covers": ["solid"],
        "notes": notes,
    }
