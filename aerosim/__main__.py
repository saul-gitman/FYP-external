"""Command line:  python -m aerosim serve | run [row=method ...] | sweep [...]

serve   start the web UI on http://localhost:8000
run     print the k_total breakdown at the defaults (fast methods), e.g.
        python -m aerosim run structure=honeycomb_defects solid=pixel_fv
sweep   write results/sweep.csv: every k term against pore size d (fast methods)
sweep ROW.INPUT=LO:HI[:N][:log] [hold=t|pitch|phi] [ROW=METHOD ...] [ROW.INPUT=VALUE ...]
        sweep one input, all others at their defaults (or held at VALUE), e.g.
        python -m aerosim sweep solid.k_wall=1:100:20:log
        python -m aerosim sweep structure.d=5:500:15:log hold=t
        python -m aerosim sweep structure.cracks=0:15:7 structure=honeycomb_defects solid=pixel_fv
        python -m aerosim sweep structure.pressure=0.1:101.325:12:log solid.k_wall=61.4
"""

import argparse
import csv
from graphlib import TopologicalSorter
from pathlib import Path

import numpy as np

from aerosim.core.state import State

RESULTS = Path(__file__).resolve().parents[1] / "results"


def run(pairs):
    state = State()
    for pair in pairs:  # each "row=method" runs with its default inputs, in the order given
        row, method = pair.split("=")
        state.run(row, method)
    for row in state.order:
        r = state.results[row]
        title = state.rows[row]["module"].ROW
        print(f"{title:18} {r['method']:18} {r['summary']}  ({r['seconds']} s)")
        for note in r["notes"]:
            print(f"{'':20}{note}")
    t = state.totals()
    lines = ["", t["formula"], t["k_trans_text"], t["k_par_text"], t["anisotropy_text"]]
    print("\n".join(lines + t["notes"] + [t["stale_text"]]).rstrip())


def wall_t(d, hold, d0=30.0, t0=0.27):
    """Wall thickness t (µm) at pore size d (µm), holding t, the pitch p = d + t, or the porosity
    φ = (d/p)² at its value for the defaults d0, t0 (µm)."""
    if hold == "t":
        return t0
    if hold == "pitch":
        return d0 + t0 - d
    phi0 = (d0 / (d0 + t0)) ** 2
    return d * (phi0**-0.5 - 1)  # φ = (d/(d + t))² is fixed when t/d is


def sweep(out_dir=RESULTS):
    """Pore-size sweep with the fast methods. Porosity and density follow from the geometry.
    A: wall thickness t fixed (headline).  B: pitch p = d + t fixed (headline).
    C: porosity φ fixed (diagnostic only: it prescribes porosity, see PLAN.md §0a)."""
    cases = [("A", d, wall_t(d, "t")) for d in (5, 10, 20, 30, 50, 100, 200, 500)]
    cases += [("B", d, wall_t(d, "pitch")) for d in (20, 25, 28, 29, 30, 30.2)]
    cases += [("C", d, wall_t(d, "phi")) for d in (5, 10, 20, 30, 50, 100, 200, 500)]
    state = State()
    Path(out_dir).mkdir(exist_ok=True)
    path = Path(out_dir) / "sweep.csv"
    with open(path, "w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(["mode", "d_um", "t_um", "phi", "rho_bulk_kg_m3"]
                     + [f"{k}_{x}_mW_mK" for k in ("solid", "gas", "rad", "conv", "total")
                        for x in ("trans", "par")] + ["anisotropy"])  # fmt: skip
        for mode, d, t in cases:
            s = state.run("structure", "honeycomb", {"d": d, "t": t})
            terms = [state.run(row, state.rows[row]["methods"][0]["key"])
                     for row in ("solid", "gas", "radiation", "convection")]  # fmt: skip
            tot = state.totals()
            ks = [r[x] * 1e3 for r in terms for x in ("k_trans", "k_par")]
            ks += [tot["k_trans"] * 1e3, tot["k_par"] * 1e3]
            out.writerow([mode, d, round(t, 4), round(s["phi"], 5), round(s["rho_bulk"], 2)]
                         + [round(k, 4) for k in ks] + [round(tot["anisotropy"], 4)])  # fmt: skip
    print(f"wrote {path} ({len(cases)} rows)")


def sweep_input(args, out_dir=RESULTS):
    """Sweep one input (ROW.INPUT=LO:HI[:N][:log], N = 10 by default), every other input at its
    default; ROW=METHOD picks a row's method (default: its first, fast one); hold=t|pitch|phi
    (structure.d only) keeps t, the pitch or φ at the default, as modes A, B, C of sweep();
    ROW.INPUT=VALUE holds that input at VALUE instead of its default (e.g. solid.k_wall=61.4).
    Writes sweep_<row>_<input>[_<held input><value>…].csv, and .png if matplotlib is installed.
    Returns the CSV path."""
    spec, hold, chosen, fixed = None, None, {}, {}
    for arg in args:
        key, _, val = arg.partition("=")
        if not val:
            raise ValueError(f"'{arg}': expected ROW.INPUT=LO:HI[:N][:log], hold=… or ROW=METHOD")
        if "." in key and ":" not in val:  # ROW.INPUT=VALUE: held, not swept
            fixed[tuple(key.split(".", 1))] = float(val)
        elif "." in key:
            if spec:
                raise ValueError("sweep one input at a time")
            spec = (*key.split(".", 1), val)
        elif key == "hold":
            hold = val
        else:
            chosen[key] = val
    if spec is None:
        raise ValueError("say what to sweep: ROW.INPUT=LO:HI[:N][:log], e.g. solid.k_wall=1:100")
    row, name, span = spec
    state = State()
    for r in [row, *chosen, *(r for r, _ in fixed)]:
        if r not in state.rows:
            raise ValueError(f"unknown row '{r}'; the rows are {', '.join(state.order)}")
    chosen = {r: chosen.get(r, state.rows[r]["methods"][0]["key"]) for r in state.order}
    mods = {r: state.module(r, m) for r, m in chosen.items()}  # KeyError for an unknown method
    for r, n in [(row, name), *fixed]:
        if n not in mods[r].INPUTS:
            raise ValueError(f"{r}/{chosen[r]} has no input '{n}'; its inputs are "
                             f"{', '.join(mods[r].INPUTS)}")  # fmt: skip
    if (row, name) in fixed:
        raise ValueError(f"{row}.{name} is swept, so it cannot also be held")
    fix = {r: {n: v for (rr, n), v in fixed.items() if rr == r} for r in state.order}

    parts = span.split(":")
    log = parts[-1] == "log"
    parts = parts[:-1] if log else parts
    if len(parts) not in (2, 3):
        raise ValueError(f"'{span}': expected LO:HI[:N][:log]")
    lo, hi = float(parts[0]), float(parts[1])
    n = int(parts[2]) if len(parts) == 3 else 10
    if n < 2 or (log and min(lo, hi) <= 0):
        raise ValueError("need N ≥ 2 points, and LO, HI > 0 for a log sweep")
    values = np.geomspace(lo, hi, n) if log else np.linspace(lo, hi, n)

    pore = (row, name) == ("structure", "d")
    if hold is not None and not pore:
        raise ValueError("hold= applies only to a structure.d sweep")
    hold = hold or "t"
    if hold not in ("t", "pitch", "phi"):
        raise ValueError("hold must be t, pitch or phi")
    if pore:
        d0, t0 = (fix["structure"].get(k, mods["structure"].INPUTS[k]["value"]) for k in ("d", "t"))
        if hold == "pitch" and values.max() > d0 + t0:
            raise ValueError(f"hold=pitch needs d ≤ the default pitch {d0 + t0:g} µm")

    heat = [r for r in state.order if r != "structure"]
    # run a row after the rows its method USES (Pixel FV reads the Gas row's result)
    uses = {r: [u for u in getattr(mods[r], "USES", []) if u in heat] for r in heat}
    order = list(TopologicalSorter(uses).static_order())
    points = []
    for v in values:
        s_in = fix["structure"] | ({name: v} if row == "structure" else {})
        if pore:
            s_in["t"] = wall_t(v, hold, d0, t0)
        s = state.run("structure", chosen["structure"], s_in)
        res = {r: state.run(r, chosen[r], fix[r] | ({name: v} if r == row else {})) for r in order}
        points.append((v, s, res, state.totals()))

    unit = mods[row].INPUTS[name]["unit"]
    slug = unit.translate(str.maketrans({"µ": "u", "/": "_", "·": "", "³": "3", "%": "pct"}))
    x_col = f"{name}_{slug}" if slug else name
    Path(out_dir).mkdir(exist_ok=True)
    held = "".join(f"_{n}{v:g}" for (_, n), v in fixed.items())  # keeps the default-run file
    path = Path(out_dir) / f"sweep_{row}_{name}{held}.csv"
    with open(path, "w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow([x_col] + (["t_um"] if pore else []) + ["phi", "rho_bulk_kg_m3"]
                     + [f"{r}_{x}" for r in heat for x in ("method", "trans_mW_mK", "par_mW_mK")]
                     + ["total_trans_mW_mK", "total_par_mW_mK", "anisotropy", "note"])  # fmt: skip
        for v, s, res, tot in points:
            out.writerow([f"{v:.6g}"] + ([round(s["t"] * 1e6, 4)] if pore else [])
                         + [round(s["phi"], 5), round(s["rho_bulk"], 2)]
                         + [x for r in heat for x in (chosen[r], round(res[r]["k_trans"] * 1e3, 4),
                                                      round(res[r]["k_par"] * 1e3, 4))]
                         + [round(tot["k_trans"] * 1e3, 4), round(tot["k_par"] * 1e3, 4),
                            round(tot["anisotropy"], 4), "; ".join(tot["notes"])])  # fmt: skip
    print(f"wrote {path} ({len(points)} rows)")
    x_label = f"{row}.{name} ({unit})" if unit else f"{row}.{name}"
    held_text = ", ".join(f"{r}.{n}={v:g}" for (r, n), v in fixed.items())
    plot(path.with_suffix(".png"), state, points, x_label, log, held_text)
    return path


def plot(path, state, points, x_label, log, held=""):
    """k∥ (solid lines) and k⊥ (dashed) of each heat path counted in k_total, the total, and the
    anisotropy, against the swept value. The y axis is logarithmic: paths of 0.1 and 1000 mW/m·K."""
    try:
        import matplotlib

        matplotlib.use("Agg")  # files only, no window
        import matplotlib.pyplot as plt
    except ImportError:
        print('no plot: matplotlib is not installed (pip install -e ".[plot]")')
        return
    x = [p[0] for p in points]
    notes = list(points[-1][3]["notes"])  # e.g. "Gas conduction not added: already counted in …"
    series = [(state.rows[r]["module"], [p[2][r] for p in points]) for r in points[-1][3]["used"]]
    fig, (ax, an) = plt.subplots(2, 1, figsize=(7.5, 7), sharex=True, height_ratios=(3, 1.2))
    for mod, res in series + [(None, [p[3] for p in points])]:
        covers = res[-1].get("covers", [])
        label = "k_total" if mod is None else mod.ROW
        label += f" ({'+'.join(covers)})" if len(covers) > 1 else ""
        style = {"color": "#222222", "lw": 2.5} if mod is None else {"color": mod.COLOR, "lw": 1.5}
        if mod is not None:  # a fixed marker per row: identity is not colour alone
            style |= {"marker": "osD^v"[mod.ORDER % 5], "ms": 5}
        k_par = np.array([r["k_par"] for r in res]) * 1e3
        k_trans = np.array([r["k_trans"] for r in res]) * 1e3
        if max(k_par.max(), k_trans.max()) <= 0:  # nothing to draw on a log axis
            notes.append(f"{label}: 0 at every point (not drawn)")
            continue
        ax.plot(x, np.where(k_par > 0, k_par, np.nan), "-", label=label, **style)
        ax.plot(x, np.where(k_trans > 0, k_trans, np.nan), "--", **style)
    ax.plot([], [], "-", color="#777777", label="k∥ (along the channels)")
    ax.plot([], [], "--", color="#777777", label="k⊥ (across the channels)")
    ax.set(yscale="log", ylabel="k (mW/m·K)", title=f"Heat paths against {x_label}")
    ax.legend(fontsize=8, frameon=False)
    an.plot(x, [p[3]["anisotropy"] for p in points], "-o", color="#222222", ms=5, lw=1.5)
    an.set(ylabel="anisotropy k∥/k⊥", xlabel=x_label, xscale="log" if log else "linear")
    for a in (ax, an):
        a.grid(alpha=0.3, lw=0.5)
    methods = ", ".join(f"{r}={state.results[r]['method']}" for r in state.order)
    methods += f"; held: {held}" if held else ""
    fig.text(0.01, 0.01, "\n".join([methods] + notes), fontsize=7, va="bottom", color="#444444")
    fig.tight_layout(rect=(0, 0.02 + 0.02 * len(notes), 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"wrote {path}")


def main():
    parser = argparse.ArgumentParser(prog="python -m aerosim", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_serve = sub.add_parser("serve", help="start the web UI")
    p_serve.add_argument("--port", type=int, default=8000)
    p_run = sub.add_parser("run", help="print the k_total breakdown")
    p_run.add_argument("pairs", nargs="*", help="row=method to run after the fast defaults")
    p_sweep = sub.add_parser("sweep", help="pore-size sweep, or one input: ROW.INPUT=LO:HI")
    p_sweep.add_argument("args", nargs="*", help="ROW.INPUT=LO:HI[:N][:log] [hold=…] [ROW=METHOD]")
    args = parser.parse_args()
    if args.cmd == "serve":
        from aerosim.core.server import serve

        serve(args.port)
    elif args.cmd == "run":
        run(args.pairs)
    elif not args.args:
        sweep()
    else:
        try:
            sweep_input(args.args)
        except (KeyError, ValueError) as e:
            parser.error(e.args[0])


if __name__ == "__main__":
    main()
