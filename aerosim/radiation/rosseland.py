"""Rosseland radiation: radiation diffuses through an optically thick medium like heat."""

from aerosim.core.constants import SIGMA
from aerosim.radiation import KAPPA_W, L_SAMPLE

NAME = "Rosseland"
LEVEL = "fast"
ORDER = 2
HELP = (
    "If the walls absorb infrared, radiation crosses the layer in many short steps and behaves "
    "like heat conduction. The extinction uses the same wall absorption κ_w as Ray tracing: a "
    "ray loses κ_w per metre of wall it crosses, and walls fill (1 − φ) of its path, so "
    "β = κ_w (1 − φ). Only valid if the sample is optically thick (τ = β L well above 1); a "
    "warning is shown when τ < 3."
    " ⚠ Accuracy: κ_w is hypothetical (no infrared data for BN/CNF/MTMS walls). Assumes each "
    "wall lets some infrared through (κ_w t ≲ 1); for opaque walls use Opaque."
)
EQUATION = (
    "k_rad = 16 n² σ T³ / (3 β),   β = κ_w (1 − φ)  (= e ρ_bulk with e = κ_w/ρ_wall),   τ = β L"
)
SOURCE = (
    "Hrubesh & Pekala 1994 (J. Mater. Res. 9:731); Lou et al. 2023 (Gels 9:220); extinction of "
    "thin semi-transparent walls, the same κ_w as Ray tracing (their β agree within 1 % at the "
    "defaults)"
)
COST = "instant"
INPUTS = {
    "kappa": KAPPA_W,
    "n": {
        "value": 1.0,
        "unit": "",
        "status": "literature",
        "source": "refractive index of air ≈ 1 (the medium is ≈ 98 % air)",
        "help": "Effective refractive index of the medium.",
    },
    "L": L_SAMPLE,
}


def run(structure, inputs, conditions):
    if inputs["kappa"] <= 0 or inputs["L"] <= 0:
        raise ValueError("kappa and L must be > 0")
    T, solid = conditions["T"], 1 - structure["phi"]
    beta = inputs["kappa"] * solid  # extinction coefficient, 1/m (absorption in the walls only)
    k_rad = 16 * inputs["n"] ** 2 * SIGMA * T**3 / (3 * beta)
    tau = beta * inputs["L"] * 1e-3  # optical thickness of the sample (mm → m)
    notes = [
        f"β = κ_w (1 − φ) = {beta:.3g} 1/m,  optical thickness τ = {tau:.3g}",
        f"k_rad = {k_rad * 1e3:.3f} mW/m·K, used along and across the channels",
    ]
    if tau < 3:
        notes.append(f"warning: τ = {tau:.2f} < 3, the sample is not optically thick; "
                     "Rosseland is not valid here")  # fmt: skip
    if inputs["kappa"] * structure["t"] > 1:
        notes.append("warning: κ_w t > 1, the walls are nearly opaque; use Opaque instead")
    return {"k_par": k_rad, "k_trans": k_rad, "covers": ["rad"], "tau": tau, "notes": notes}
