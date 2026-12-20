#!/usr/bin/env python3
"""Build the SHORT and FULL simulation part from the one source, simulation_part.md.

Run:  python3 interim_report/simulation_part/build_html.py   (from any directory)

Writes, next to this script:
  simulation_part_SHORT.html  FULL-only blocks removed: the version for the group report
  simulation_part_FULL.html   everything; FULL-only blocks marked in teal: the content pool
  tables/<key>.csv            every table, for Word (Insert > Table > Convert Text to Table)
  tables/index.csv            key, caption, its number in SHORT and in FULL
  figures/<name>.svg|png      every generated figure (the sweep plots stay in results/)

Source markup (see the comment at the top of simulation_part.md):
  FULL-only blocks between the comment lines "<!-- FULL -->" and "<!-- /FULL -->";
  labels {T:key} {F:key} {E:key} {A:key}, numbered [S1], [S2] ... and [S-A] ... per version;
  figure placeholders "[Figure {F:key}: caption — make: NAME]" or "— file(s): results/....png";
  k_wall and k_{x,all} become subscripts (never inside `code`).
"""
import base64
import csv
import html
import io
import math
import re
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent                   # repo root (contains results/, aerosim/)
MD_PATH = HERE / "simulation_part.md"
RESULTS = REPO / "results"
AEROSIM = REPO / "aerosim"
TABLES = HERE / "tables"
FIGURES = HERE / "figures"

VARIANTS = {
    "SHORT": "the version for the group report (FULL-only blocks removed)",
    "FULL": "SHORT plus the FULL-only blocks, marked in teal: the content pool to copy from",
}

PATHS = ["solid", "gas", "radiation", "convection"]          # stacking order, bottom first
PATH_NAME = {"solid": "Solid", "gas": "Gas", "radiation": "Radiation", "convection": "Convection"}

FULL_BLOCK = re.compile(r"<!-- FULL -->.*?<!-- /FULL -->\n*", re.S)
PLACEHOLDER = re.compile(r"^\[Figure \{F:(\w+)\}: (.+?) — (make|files?): (.+)\]$", re.M)
DEFINITIONS = re.compile(
    r"^Table \{T:(\w+)\}\."                     # table caption
    r"|^\[Figure \{F:(\w+)\}:"                  # figure placeholder
    r"|\(Equation \{E:(\w+)\}\)\s*$"            # end of a display equation
    r"|^## Appendix \{A:(\w+)\}", re.M)         # appendix heading
LABEL = re.compile(r"\{([TFEA]):(\w+)\}")

CSS = """
body { font-family: "Times New Roman", Times, Georgia, serif; font-size: 11pt;
       line-height: 1.45; color: #111; background: #fff; margin: 0; }
main { max-width: 860px; margin: 0 auto; padding: 24px 20px 60px; }
h1, h2, h3, h4 { font-family: "Times New Roman", Times, Georgia, serif; line-height: 1.25; }
h2 { font-size: 1.35em; margin-top: 1.7em; }
h3 { font-size: 1.15em; margin-top: 1.4em; }
h4 { font-size: 1.02em; margin-top: 1.2em; }
p { margin: 0.6em 0; text-align: left; }
p.eq { white-space: nowrap; overflow-x: auto; margin: 0.8em 0; padding-left: 2em; font-style: normal; }
p.cap { font-weight: bold; margin: 1.2em 0 0.2em; }
table { border-collapse: collapse; width: 100%; margin: 0.2em 0 0.9em; font-size: 0.92em; }
th, td { border: 1px solid #999; padding: 4px 6px; vertical-align: top; text-align: left; }
th { background: #e9edf2; }
sub { font-size: 0.75em; }
code { font-family: Consolas, Menlo, monospace; font-size: 0.88em; }
figure { margin: 1.4em auto; text-align: center; max-width: 100%; break-inside: avoid; }
figure img, figure svg { max-width: 100%; height: auto; }
figcaption { text-align: left; font-size: 0.92em; margin-top: 0.4em; }
pre.block { text-align: left; font-family: Consolas, Menlo, monospace; font-size: 11.5px; line-height: 1.35;
            background: #0f172a; color: #e2e8f0; padding: 12px 14px; border-radius: 6px; overflow-x: auto; }
.pair { display: flex; gap: 14px; justify-content: center; align-items: flex-start; }
.pair > div { flex: 1 1 0; min-width: 0; }
.lbl { font-size: 0.9em; font-weight: bold; margin-bottom: 4px; }
.note { font-size: 0.88em; color: #444; border-bottom: 1px solid #ccc; padding-bottom: 8px; margin-bottom: 16px; }
.doc-title { font-size: 1.3em; font-weight: bold; margin-bottom: 4px; }
.full-only { border-left: 4px solid #0f766e; background: #f0fdfa; padding: 2px 12px; margin: 0.8em 0; }
.fo-tag { font: bold 10px Helvetica, Arial, sans-serif; color: #0f766e; letter-spacing: 0.06em; margin-top: 6px; }
.delete { border: 2px dashed #b45309; background: #fffbeb; padding: 0 14px 8px; margin-top: 2em; }
svg text { font-family: Helvetica, Arial, sans-serif; }
@media (max-width: 640px) { .pair { flex-direction: column; } }
@media print {
  @page { size: A4; margin: 20mm 22mm; }
  body { font-size: 10.5pt; }
  main { max-width: none; padding: 0; }
  figure, table, p.eq { break-inside: avoid; }
  .note, .delete { display: none; }
}
"""


def die(msg):
    raise SystemExit(f"build_html.py: {msg}")


# ---------- labels ----------

def number_labels(text):
    """{kind: {key: label}} in order of definition: [S1], [S2] ... and [S-A] ... for appendices."""
    labels = {k: {} for k in "TFEA"}
    for m in DEFINITIONS.finditer(text):
        kind, key = next((k, v) for k, v in zip("TFEA", m.groups(), strict=True) if v)
        if key in labels[kind]:
            die(f"{{{kind}:{key}}} is defined twice")
        n = len(labels[kind])
        labels[kind][key] = f"[S-{chr(65 + n)}]" if kind == "A" else f"[S{n + 1}]"
    return labels


def resolve(text, labels, variant):
    def sub(m):
        kind, key = m.groups()
        if key not in labels[kind]:
            die(f"{variant}: {{{kind}:{key}}} is referred to but not defined in this version")
        return labels[kind][key]
    return LABEL.sub(sub, text)


# ---------- figures ----------

def svg_doc(inner, w, h, aria):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
            f'role="img" aria-label="{html.escape(aria)}">' + inner + "</svg>")


def save_svg(name, svg):
    (FIGURES / f"{name}.svg").write_text(svg, encoding="utf-8")
    return svg


def png_img(path, alt):
    if not path.exists():
        die(f"missing figure file: {path}")
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<img src="data:image/png;base64,{data}" alt="{html.escape(alt)}">'


def png_pair(files_text, caption):
    names = re.findall(r"results/[\w.]+\.png", files_text)
    if not names:
        die(f"no PNG named in: {files_text}")
    ref = REPO / names[0]
    if "_k_wall61.4 version" not in files_text:
        return f"<div>{png_img(ref, caption)}</div>"
    b10 = ref.with_name(ref.stem + "_k_wall61.4.png")
    return ('<div class="pair">'
            f'<div><div class="lbl">Reference wall, k<sub>wall</sub> = 4.0 W/m·K</div>{png_img(ref, caption)}</div>'
            f'<div><div class="lbl">B10 wall, k<sub>wall</sub> = 61.4 W/m·K</div>{png_img(b10, caption)}</div>'
            "</div>")


def svg_text(s):
    """Escape for SVG and lower the subscript of k_wall, R_c and the like."""
    return PLAIN.sub(r'\1<tspan baseline-shift="sub" font-size="75%">\2</tspan>', html.escape(s, quote=False))


def text_el(x, y, s, size=13, anchor="middle", extra=""):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" {extra}>{svg_text(s)}</text>'


def make_chain():
    solid = 'fill="#fff" stroke="#222" stroke-width="1.5"'
    dashed = 'fill="#fff" stroke="#222" stroke-width="1.5" stroke-dasharray="7 5"'

    def box(x, y, w, h, lines, style=solid):
        cx, cy = x + w / 2, y + h / 2 - (len(lines) - 1) * 8
        tspans = "".join(f'<tspan x="{cx}" dy="{0 if i == 0 else 16}">{svg_text(t)}</tspan>'
                         for i, t in enumerate(lines))
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" {style}/>'
                f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="13">{tspans}</text>')

    arrow = 'stroke="#222" stroke-width="1.5" marker-end="url(#arr)"'
    dash_arrow = 'stroke="#222" stroke-width="1.5" stroke-dasharray="6 4" marker-end="url(#arr)"'
    label = 'font-size="12" font-style="italic"'
    parts = [
        box(10, 20, 170, 56, ["Slurry recipe", "(Section 3.3.2)"]),
        f'<line x1="180" y1="48" x2="225" y2="48" {arrow}/>',
        box(225, 20, 170, 56, ["GPU solver, step 1:", "3-D voxel wall"]),
        f'<line x1="395" y1="48" x2="440" y2="48" {arrow}/>',
        box(440, 20, 340, 56, ["k_wall (low / likely / high) and ρ_wall"]),
        f'<line x1="610" y1="76" x2="610" y2="150" {arrow}/>',
        text_el(620, 118, "typed by hand", 12, "start", label),
        box(440, 150, 340, 56, ["Web simulator (aerosim): Structure →", "Solid, Gas, Radiation, Convection rows"]),
        f'<line x1="610" y1="206" x2="610" y2="250" {arrow}/>',
        box(440, 250, 340, 56, ["k_total = k_solid + k_gas + k_rad + k_conv", "→ k∥, k⊥ and anisotropy"]),
        f'<line x1="610" y1="306" x2="610" y2="350" {arrow}/>',
        box(440, 350, 340, 44, ["Specimen model (Semester 2, planned)"], style=dashed),
        box(10, 250, 250, 70, ["GPU solver, step 2: honeycomb", "at true wall thickness", "(k_wall + k_hexagon)"],
            style=dashed),
        f'<line x1="260" y1="285" x2="440" y2="285" {dash_arrow}/>',
        text_el(350, 276, "coupling check only", 12, "middle", label),
        text_el(10, 392, "Solid border: used in the results. Dashed border: planned, or a check only.", 12, "start"),
    ]
    defs = ('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#222"/></marker></defs>')
    return save_svg("chain", svg_doc(defs + "".join(parts), 800, 410, "Modelling chain from recipe to k"))


def path_colour(path):
    src = (AEROSIM / path / "__init__.py").read_text(encoding="utf-8")
    m = re.search(r'COLOR\s*=\s*"(#[0-9a-fA-F]{6})"', src)
    if not m:
        die(f"no COLOR in aerosim/{path}/__init__.py")
    return m.group(1)


def row_at(csv_path, t_k=300):
    with csv_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if abs(float(row["T_K"]) - t_k) < 1e-9:
                return row
    die(f"no {t_k} K row in {csv_path}")


def axis_max(v):
    raw = v * 1.1
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 1.2, 1.6, 2, 4, 6, 8, 10):
        if m * mag >= raw:
            return m * mag
    return 10 * mag


def make_bars():
    panels = [("Reference wall, k_wall = 4.0 W/m·K", RESULTS / "sweep_structure_T.csv"),
              ("B10 wall, k_wall = 61.4 W/m·K", RESULTS / "sweep_structure_T_k_wall61.4.csv")]
    colours = {p: path_colour(p) for p in PATHS}
    PANEL, TOP, BOTTOM, LEFT, RIGHT = 400, 62, 320, 72, 380
    out = []
    for i, (title, csv_path) in enumerate(panels):
        row, ox, bars = row_at(csv_path), i * PANEL, []
        for name, axis in (("k⊥", "trans"), ("k∥", "par")):
            vals = {p: float(row[f"{p}_{axis}_mW_mK"]) for p in PATHS}
            total, csv_total = sum(vals.values()), float(row[f"total_{axis}_mW_mK"])
            if abs(total - csv_total) >= 0.1:
                die(f"{csv_path.name} 300 K {name}: sum {total:.3f} != CSV total {csv_total:.3f}")
            bars.append((name, vals, total))
        ymax = axis_max(max(t for _, _, t in bars))
        scale = (BOTTOM - TOP) / ymax
        out.append(text_el(ox + PANEL / 2, 26, title, 14, "middle", 'font-weight="bold"'))
        for k in range(5):
            y = BOTTOM - ymax * k / 4 * scale
            out.append(f'<line x1="{ox + LEFT}" y1="{y:.1f}" x2="{ox + RIGHT}" y2="{y:.1f}" stroke="#ddd"/>')
            out.append(text_el(ox + LEFT - 8, f"{y + 4:.1f}", f"{ymax * k / 4:.0f}", 12, "end"))
        out.append(f'<line x1="{ox + LEFT}" y1="{TOP}" x2="{ox + LEFT}" y2="{BOTTOM}" stroke="#222"/>')
        out.append(f'<line x1="{ox + LEFT}" y1="{BOTTOM}" x2="{ox + RIGHT}" y2="{BOTTOM}" stroke="#222"/>')
        out.append(f'<text transform="translate({ox + 22},{(TOP + BOTTOM) / 2}) rotate(-90)" '
                   'text-anchor="middle" font-size="12">mW/m·K</text>')
        for j, (name, vals, total) in enumerate(bars):
            cx, bw, cum = ox + LEFT + (RIGHT - LEFT) * (0.25 + 0.5 * j), 90, 0.0
            for p in PATHS:
                if vals[p] > 0:
                    out.append(f'<rect x="{cx - bw / 2:.1f}" y="{BOTTOM - (cum + vals[p]) * scale:.2f}" width="{bw}" '
                               f'height="{vals[p] * scale:.2f}" fill="{colours[p]}" stroke="#fff" stroke-width="0.5"/>')
                    cum += vals[p]
            out.append(text_el(f"{cx:.1f}", f"{BOTTOM - total * scale - 6:.1f}", f"{total:.1f}", 13, "middle",
                               'font-weight="bold"'))
            out.append(text_el(f"{cx:.1f}", BOTTOM + 20, f"{name} ({'across' if j == 0 else 'along'})"))
    lx = 120
    for p in PATHS:
        out.append(f'<rect x="{lx}" y="382" width="13" height="13" fill="{colours[p]}"/>')
        out.append(text_el(lx + 19, 394, PATH_NAME[p], 13, "start"))
        lx += 150
    return save_svg("bars", svg_doc("".join(out), 800, 410, "k across and along the channels by heat path"))


# Values of Figure "bounds": Table verif_sim, Table coupling and Appendix slice (mW/m·K, reference wall).
BOUNDS = [("Slice model, x (upper bound)", 78.0, "#b91c1c"), ("Slice model, y (upper bound)", 74.6, "#b91c1c"),
          ("Hashin–Shtrikman upper", 61.9, "#1d4ed8"), ("GPU step 2, true thickness", 61.84, "#0f766e"),
          ("Thin-wall formula + gas", 61.2, "#111"), ("Pixel FV", 59.2, "#111"),
          ("Hashin–Shtrikman lower", 27.0, "#1d4ed8"), ("Lanes model (lower bound)", 26.6, "#b91c1c")]


def make_bounds():
    W, LEFT, RIGHT, TOP, ROW = 800, 250, 700, 40, 30
    lo, hi = 20.0, 85.0
    x = lambda v: LEFT + (v - lo) / (hi - lo) * (RIGHT - LEFT)  # noqa: E731
    H = TOP + ROW * len(BOUNDS) + 50
    out = [f'<rect x="{x(27.0):.1f}" y="{TOP - 14}" width="{x(61.9) - x(27.0):.1f}" '
           f'height="{ROW * len(BOUNDS) + 4}" fill="#dbeafe" opacity="0.6"/>',
           text_el(f"{(x(27.0) + x(61.9)) / 2:.1f}", TOP - 20, "Hashin–Shtrikman bracket", 12, "middle",
                   'fill="#1d4ed8"')]
    for i, (name, v, col) in enumerate(BOUNDS):
        y = TOP + i * ROW
        out.append(text_el(LEFT - 12, y + 5, name, 13, "end"))
        out.append(f'<line x1="{LEFT}" y1="{y}" x2="{RIGHT}" y2="{y}" stroke="#e5e7eb"/>')
        out.append(f'<circle cx="{x(v):.1f}" cy="{y}" r="6" fill="{col}"/>')
        out.append(text_el(f"{x(v) + 10:.1f}", y + 5, f"{v:.2f}" if round(v * 100) % 10 else f"{v:.1f}", 12,
                           "start"))
    yb = TOP + ROW * len(BOUNDS) + 4
    out.append(f'<line x1="{LEFT}" y1="{yb}" x2="{RIGHT}" y2="{yb}" stroke="#222"/>')
    for t in range(20, 90, 10):
        out.append(f'<line x1="{x(t):.1f}" y1="{yb}" x2="{x(t):.1f}" y2="{yb + 5}" stroke="#222"/>')
        out.append(text_el(f"{x(t):.1f}", yb + 19, str(t), 12))
    out.append(text_el((LEFT + RIGHT) / 2, yb + 38, "k⊥, solid + gas (mW/m·K)", 12))
    return save_svg("bounds", svg_doc("".join(out), W, H, "Methods and bounds for k across the channels"))


def sensitivity_rows(md_text):
    """Rows of Table {T:sensitivity}, read from the source so the figure can never disagree with it."""
    m = re.search(r"^Table \{T:sensitivity\}.*?\(Baseline ([\d.]+) W/m·K\)\n\n((?:\|.*\n)+)", md_text, re.M)
    if not m:
        die("Table {T:sensitivity} not found for the tornado figure")
    rows = []
    for line in m.group(2).splitlines()[2:]:
        name, vals, swing = [c.strip() for c in line.strip("|").split("|")]
        lo, hi = (float(v) for v in vals.split("/"))
        rows.append((name, lo, hi, float(swing)))
    return float(m.group(1)), rows


def make_tornado(md_text):
    base, rows = sensitivity_rows(md_text)
    W, LEFT, RIGHT, TOP, ROW = 800, 330, 760, 40, 34
    hi_v = 130.0
    x = lambda v: LEFT + v / hi_v * (RIGHT - LEFT)  # noqa: E731
    out = []
    for i, (name, lo, hi, swing) in enumerate(rows):
        y = TOP + i * ROW
        a, b = sorted((lo, hi))
        out.append(text_el(LEFT - 10, y + 5, name, 12, "end"))
        out.append(f'<rect x="{x(a):.1f}" y="{y - 10}" width="{max(x(b) - x(a), 2):.1f}" height="20" '
                   f'fill="#0f766e" opacity="0.85"/>')
        out.append(text_el(f"{x(lo) + (-4 if lo < hi else 4):.1f}", y + 4, f"{lo:g}", 10,
                           "end" if lo < hi else "start", 'fill="#334155"'))
        out.append(text_el(f"{x(hi) + (4 if hi >= lo else -4):.1f}", y + 4, f"{hi:g}", 10,
                           "start" if hi >= lo else "end", 'fill="#334155"'))
    yb = TOP + ROW * len(rows) - 10
    out.append(f'<line x1="{x(base):.1f}" y1="{TOP - 22}" x2="{x(base):.1f}" y2="{yb}" stroke="#b91c1c" '
               'stroke-width="1.5" stroke-dasharray="5 3"/>')
    out.append(text_el(f"{x(base):.1f}", TOP - 26, f"baseline {base:g}", 11, "middle", 'fill="#b91c1c"'))
    out.append(f'<line x1="{LEFT}" y1="{yb}" x2="{RIGHT}" y2="{yb}" stroke="#222"/>')
    for t in range(0, 140, 20):
        out.append(f'<line x1="{x(t):.1f}" y1="{yb}" x2="{x(t):.1f}" y2="{yb + 5}" stroke="#222"/>')
        out.append(text_el(f"{x(t):.1f}", yb + 19, str(t), 12))
    out.append(text_el((LEFT + RIGHT) / 2, yb + 38, "k_wall along the wall (W/m·K); labels: value at the low and "
                       "high input", 12))
    return save_svg("tornado", svg_doc("".join(out), W, yb + 50, "Sensitivity of the B10 wall conductivity"))


def make_pictures():
    """Ideal and default-defects pixel pictures, drawn by the simulator's own structure code."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(REPO))
    from aerosim.structure import honeycomb_defects as hd
    v = {k: i["value"] for k, i in hd.INPUTS.items()}
    d, t = v["d"] * 1e-6, v["t"] * 1e-6
    common = dict(cells=int(v["cells"]), px_per_cell=int(v["px_per_cell"]), seed=int(v.get("seed", 1)))
    pics = [("Ideal honeycomb", hd.picture(d, t, **common)),
            ("Default defects", hd.picture(d, t, spread=v["spread"] / 100, wall_var=v["wall_var"] / 100,
                                           cracks=v["cracks"] / 100, cracked=v.get("cracked", 100) / 100, **common))]
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.9), dpi=150)
    for ax, (title, pic) in zip(axes, pics, strict=True):
        ax.imshow(pic["s"] > 0, cmap="Greys", interpolation="nearest")
        ax.set_title(title, fontsize=11)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    (FIGURES / "pictures.png").write_bytes(buf.getvalue())
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}" alt="pixel pictures">'


def make_handoff():
    path = FIGURES / "handoff_block_quick.txt"
    if not path.exists():
        die(f"missing {path} (copy the hand-off block from a solver run)")
    return f'<pre class="block">{html.escape(path.read_text(encoding="utf-8").rstrip())}</pre>'


def build_figures(md_text):
    """Each generated figure once; both versions embed the same body."""
    return {"chain": make_chain(), "bars": make_bars(), "bounds": make_bounds(),
            "tornado": make_tornado(md_text), "pictures": make_pictures(), "handoff": make_handoff()}


# ---------- text ----------

SKIP_TAGS = {"code", "pre", "svg", "style", "script"}
NBSP = re.compile(r"(\d) (%|µm|nm|mm|kPa|K\b|W/m·K|mW/m·K|kg/m³|m²K/W|g/cm³)")
BRACED = re.compile(r"(?<![A-Za-z_.\-])([A-Za-zα-ωΑ-ΩΛ]̃?)_\{([^}]+)\}")
PLAIN = re.compile(r"(?<![A-Za-z_.\-])([A-Za-zα-ωΑ-ΩΛ]̃?)_([A-Za-z0-9α-ω]+(?:,[∥⊥])?)(?![\w])")


def subscripts(body):
    """k_wall -> k<sub>wall</sub> in text, never inside code, pre or svg, never in attributes."""
    out, skip = [], 0
    for part in re.split(r"(<[^>]+>)", body):
        if part.startswith("<"):
            m = re.match(r"<(/?)(\w+)", part)
            if m and m.group(2).lower() in SKIP_TAGS and not part.endswith("/>"):
                skip += -1 if m.group(1) else 1
            out.append(part)
        elif skip:
            out.append(part)
        else:
            part = NBSP.sub("\\1\u00a0\\2", part)  # keep a number with its unit on one line
            out.append(PLAIN.sub(r"\1<sub>\2</sub>", BRACED.sub(r"\1<sub>\2</sub>", part)))
    return "".join(out)


def word_count(text):
    """Words as Word counts them: text, tables and captions, before References; no comments or markup."""
    body = text.split("\n## References", 1)[0]
    body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
    body = re.sub(r"^\|[-| ]+\|$", " ", body, flags=re.M)
    body = re.sub(r"[|*#`]", " ", body)
    return len(body.split())


def tables_of(text):
    """(key, caption, rows) for every table: caption line, blank line, pipe rows."""
    found = []
    for m in re.finditer(r"^Table \{T:(\w+)\}\. (.+)\n\n((?:\|.*\n?)+)", text, re.M):
        rows = [[c.strip().replace("**", "") for c in line.strip().strip("|").split("|")]
                for line in m.group(3).strip().splitlines()]
        found.append((m.group(1), m.group(2), [r for r in rows if not all(set(c) <= set("-: ") for c in r)]))
    return found


def render(variant, text, labels, figures, words, words_short):
    figs = {}

    def take(m):
        key, caption, kind, spec = m.groups()
        if kind == "make":
            if spec not in figures:
                die(f"unknown figure maker: {spec}")
            body = figures[spec]
        else:
            body = png_pair(spec, caption)
        num = labels["F"][key]
        figs[key] = (f'<figure id="fig-{key}">{body}<figcaption><b>Figure {num}.</b> '
                     f"{html.escape(resolve(caption, labels, variant), quote=False)}</figcaption></figure>")
        return f"\n\nFIGTOKEN{key}X\n\n"

    text = PLACEHOLDER.sub(take, text)
    if "[Figure {F:" in text:
        die("a figure placeholder was not matched")
    text = resolve(text, labels, variant)
    text = re.sub(r"^(Table \[S\d+\]\. .+)$",  # caption: a raw HTML block, so `code` is converted here
                  lambda m: '<p class="cap">' + re.sub(r"`([^`]+)`", r"<code>\1</code>", m.group(1)) + "</p>",
                  text, flags=re.M)
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    body = re.sub(r"<p>((?:(?!</p>).)*\(Equation \[S\d+\]\))</p>", r'<p class="eq">\1</p>', body)
    body = body.replace("<!-- FULL -->", '<div class="full-only"><div class="fo-tag">FULL ONLY</div>')
    body = body.replace("<!-- /FULL -->", "</div>")
    body = re.sub(r"<hr />\s*(<h2>Delete before submission)", r'<div class="delete">\1', body, count=1)
    if '<div class="delete">' in body:
        body += "</div>"
    for key, block in figs.items():
        body, n = re.subn(rf"<p>FIGTOKEN{key}X</p>", lambda _m, b=block: b, body)
        if n != 1:
            die(f"figure {key}: token replaced {n} times")
    body = subscripts(body)
    title = f"AAE12 Interim Report — Simulation Part ({variant})"
    count = f"{words:,} counted words" + ("" if variant == "SHORT" else f" (SHORT: {words_short:,})")
    note = (f"{variant}: {VARIANTS[variant]}. {count}: text, tables and captions, without references and the "
            "delete-before notes. Generated from simulation_part.md by build_html.py; do not edit by hand. "
            "Tables as CSV in tables/, figures in figures/. Labels [S…] are renumbered when merged.")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<div class="note">{html.escape(note)}</div>
<div class="doc-title">{html.escape(title)}</div>
{body}
</main>
</body>
</html>
"""


def build():
    source = MD_PATH.read_text(encoding="utf-8")
    source = re.sub(r"\A<!--.*?-->\s*", "", source, flags=re.S)  # the explanatory header
    if source.count("<!-- FULL -->") != source.count("<!-- /FULL -->"):
        die("unbalanced FULL / /FULL markers")
    TABLES.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    texts = {"SHORT": FULL_BLOCK.sub("", source), "FULL": source}
    labels = {v: number_labels(t) for v, t in texts.items()}
    words = {v: word_count(FULL_BLOCK.sub("", t) if v == "SHORT" else re.sub(r"<!-- /?FULL -->", "", t))
             for v, t in texts.items()}
    figures = build_figures(source)

    for variant, text in texts.items():
        out = HERE / f"simulation_part_{variant}.html"
        out.write_text(render(variant, text, labels[variant], figures, words[variant], words["SHORT"]),
                       encoding="utf-8")
        print(f"wrote {out.name} ({out.stat().st_size / 1e6:.2f} MB, {words[variant]:,} words, "
              f"{len(labels[variant]['T'])} tables, {len(labels[variant]['F'])} figures, "
              f"{len(labels[variant]['E'])} equations)")

    # tables as CSV: labels inside cells use SHORT numbers where the item exists there
    merged = {k: {**labels["FULL"][k], **labels["SHORT"][k]} for k in "TFEA"}
    for f in TABLES.glob("*.csv"):
        f.unlink()
    index = [["key", "caption", "SHORT", "FULL", "file"]]
    for key, caption, rows in tables_of(source):
        name = f"{key}.csv"
        with (TABLES / name).open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows([[resolve(c, merged, "CSV") for c in r] for r in rows])
        index.append([key, resolve(caption, merged, "CSV"), labels["SHORT"]["T"].get(key, "FULL only"),
                      labels["FULL"]["T"][key], name])
    with (TABLES / "index.csv").open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(index)
    print(f"wrote tables/ ({len(index) - 1} CSV files + index.csv) and figures/ "
          f"({', '.join(sorted(p.name for p in FIGURES.iterdir()))})")


if __name__ == "__main__":
    build()
