"""Check the built simulation part after editing: cross-references, numbering, citations, markup and
the key numbers against results/. Run from the repo root after build_html.py:

    python .agent/checks/report_check.py [path/to/simulation_part_SHORT.html ...]

With no argument it checks both interim_report/simulation_part/simulation_part_SHORT.html and _FULL.html.
Exit code 0 = all pass. A number that fails was reworded or rounded differently: put back the
value from the CSV named in the message.
"""

import csv
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PART = ROOT / "interim_report/simulation_part"
REPORTS = [PART / "simulation_part_SHORT.html", PART / "simulation_part_FULL.html"]
# sections owned by the group draft, referred to from the simulation part
GROUP_SECTIONS = {"1.5", "2.2", "2.4", "3.3.1", "3.3.2", "3.3.4", "3.3.5", "3.4", "3.4.2", "3.4.4",
                  "3.4.5", "3.4.6", "5.1"}

# (text in the report, CSV in results/, data row, column, decimals); row -1 = last
NUMBERS = [
    ("61.3", "sweep_structure_T.csv", 2, "total_trans_mW_mK", 1),
    ("96.8", "sweep_structure_T.csv", 2, "total_par_mW_mK", 1),
    ("571.0", "sweep_structure_T_k_wall61.4.csv", 2, "total_trans_mW_mK", 1),
    ("1116.3", "sweep_structure_T_k_wall61.4.csv", 2, "total_par_mW_mK", 1),
    ("545.2", "sweep_structure_T_k_wall61.4.csv", 2, "solid_trans_mW_mK", 1),
    ("1090.5", "sweep_structure_T_k_wall61.4.csv", 2, "solid_par_mW_mK", 1),
    ("57.4", "sweep_structure_T.csv", 0, "total_trans_mW_mK", 1),
    ("68.8", "sweep_structure_T.csv", -1, "total_trans_mW_mK", 1),
    ("567.1", "sweep_structure_T_k_wall61.4.csv", 0, "total_trans_mW_mK", 1),
    ("578.5", "sweep_structure_T_k_wall61.4.csv", -1, "total_trans_mW_mK", 1),
    ("1112.3", "sweep_structure_T_k_wall61.4.csv", 0, "total_par_mW_mK", 1),
    ("1123.7", "sweep_structure_T_k_wall61.4.csv", -1, "total_par_mW_mK", 1),
    ("34.7", "sweep_solid_k_wall.csv", 0, "total_trans_mW_mK", 1),
    ("43.6", "sweep_solid_k_wall.csv", 0, "total_par_mW_mK", 1),
    ("222.4", "sweep_structure_d.csv", 0, "total_trans_mW_mK", 1),
    ("30.9", "sweep_structure_d.csv", -1, "total_trans_mW_mK", 1),
    ("422.1", "sweep_structure_d.csv", 0, "total_par_mW_mK", 1),
    ("33.1", "sweep_structure_d.csv", -1, "total_par_mW_mK", 1),
    ("3088", "sweep_structure_d_k_wall61.4.csv", 0, "total_trans_mW_mK", 0),
    ("61.9", "sweep_structure_d_k_wall61.4.csv", -1, "total_trans_mW_mK", 1),
    ("6153", "sweep_structure_d_k_wall61.4.csv", 0, "total_par_mW_mK", 0),
    ("95.0", "sweep_structure_d_k_wall61.4.csv", -1, "total_par_mW_mK", 1),
    ("38.8", "sweep_structure_pressure.csv", 0, "total_trans_mW_mK", 1),
    ("74.3", "sweep_structure_pressure.csv", 0, "total_par_mW_mK", 1),
    ("548.5", "sweep_structure_pressure_k_wall61.4.csv", 0, "total_trans_mW_mK", 1),
    ("1093.7", "sweep_structure_pressure_k_wall61.4.csv", 0, "total_par_mW_mK", 1),
    ("57.9", "sweep_structure_cracks.csv", 0, "total_trans_mW_mK", 1),
    ("95.4", "sweep_structure_cracks.csv", 0, "total_par_mW_mK", 1),
    ("45.4", "sweep_structure_cracks.csv", 2, "total_trans_mW_mK", 1),
    ("92.0", "sweep_structure_cracks.csv", 2, "total_par_mW_mK", 1),
    ("39.2", "sweep_structure_cracks.csv", -1, "total_trans_mW_mK", 1),
    ("85.2", "sweep_structure_cracks.csv", -1, "total_par_mW_mK", 1),
    ("488.9", "sweep_structure_cracks_k_wall61.4.csv", 0, "total_trans_mW_mK", 1),
    ("1093.5", "sweep_structure_cracks_k_wall61.4.csv", 0, "total_par_mW_mK", 1),
    ("74.3", "sweep_structure_cracks_k_wall61.4.csv", 2, "total_trans_mW_mK", 1),
    ("1042.1", "sweep_structure_cracks_k_wall61.4.csv", 2, "total_par_mW_mK", 1),
    ("49.7", "sweep_structure_cracks_k_wall61.4.csv", -1, "total_trans_mW_mK", 1),
    ("935.8", "sweep_structure_cracks_k_wall61.4.csv", -1, "total_par_mW_mK", 1),
    ("174.3", "sweep_structure_cracked_k_wall61.4.csv", 5, "total_trans_mW_mK", 1),
    ("1069.4", "sweep_structure_cracked_k_wall61.4.csv", 5, "total_par_mW_mK", 1),
    ("51.3", "sweep_structure_cracked.csv", 5, "total_trans_mW_mK", 1),
    ("93.8", "sweep_structure_cracked.csv", 5, "total_par_mW_mK", 1),
]


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in ("meta", "br", "hr", "img", "link", "path", "rect", "line", "circle"):
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.errors.append(tag)


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def main(path):
    s = Path(path).read_text(encoding="utf-8")
    s = re.sub(r"<svg.*?</svg>", "", s, flags=re.S)  # drawings carry no references
    main_part = s.split('<div class="delete">')[0]
    text = plain(re.sub(r"<[^>]+>", " ", main_part))
    body, _, refs_html = main_part.partition("<h2>References</h2>")
    body_text = plain(re.sub(r"<[^>]+>", " ", body))
    fails = []

    # sections that exist, from the headings (tags inside headings stripped)
    secs, cur = set(), None
    for h in re.findall(r"<h[234][^>]*>(.*?)</h[234]>", body, flags=re.S):
        h = plain(h)
        if m := re.match(r"(\d+(?:\.\d+)*)\s", h):
            cur = m.group(1)
            secs.add(cur)
        if (m := re.match(r"\(([a-z])\)", h)) and cur:
            secs.add(f"{cur}({m.group(1)})")
    refs = set(re.findall(r"Sections? (\d+\.\d+(?:\.\d+)?(?:\([a-z]\))?)", body_text))
    refs |= set(re.findall(r"(?:–|and )(\d\.\d\.\d(?:\([a-z]\))?)", body_text))
    fails += [f"section {r} is referred to but has no heading"
              for r in sorted(refs - secs - GROUP_SECTIONS)]  # fmt: skip

    defined = {
        "Table": re.findall(r'<p class="cap">Table (\[S\d+\])\.', s),
        "Figure": re.findall(r"<b>Figure (\[S\d+\])\.</b>", s),
        "Equation": re.findall(r"\(Equation (\[S\d+\])\)</p>", s),
        "Appendix": re.findall(r"<h2>Appendix (\[S-[A-Z]\])", s),
    }
    # references in the running text and tables, not the captions and labels that define the items
    refs_text = re.sub(r'<p class="cap">.*?</p>|<b>Figure \[S\d+\]\.</b>|\(Equation \[S\d+\]\)</p>'
                       r'|<h2>Appendix \[S-[A-Z]\]', " ", main_part)
    refs_text = plain(re.sub(r"<(?!/?p class)[^>]+>", " ", refs_text))
    for kind, labels in defined.items():
        used = set(re.findall(rf"{kind}s? (\[S-?[A-Z0-9]+\])", refs_text))
        used |= set(re.findall(rf"{kind}s (?:\[S-?[A-Z0-9]+\], )*(?:\[S-?[A-Z0-9]+\]) and (\[S-?[A-Z0-9]+\])",
                               refs_text))
        fails += [f"{kind} {u} is referred to but not defined" for u in sorted(used - set(labels))]
        fails += [f"{kind} {d} is defined twice" for d in sorted({d for d in labels if labels.count(d) > 1})]
        order = [d.strip("[]S-") for d in labels]
        expect = [chr(65 + i) if kind == "Appendix" else str(i + 1) for i in range(len(labels))]
        if order != expect:
            fails.append(f"{kind} numbering out of order: {order}")
        unused = [d for d in labels if d not in used and kind in ("Table", "Figure")]
        fails += [f"{kind} {d} is never referred to in the text" for d in unused]

    # every author–year citation has a reference entry, and every entry is cited
    author, year = r"([A-Z][A-Za-zü\-]+)", r"(\d{4})"
    cites = set(re.findall(author + r"(?: et al\.| & [A-Z][A-Za-zü\-]+)?(?:,| \() ?" + year, body_text))
    for a, y1, y2 in re.findall(author + r", (\d{4}), (\d{4})", body_text):  # "(NVIDIA, 2020, 2022)"
        cites |= {(a, y1), (a, y2)}
    entries = set(re.findall(r"<p>([A-Za-zü\-]+)[.,][^<]*?\((\d{4})\)", refs_html))
    second = set(re.findall(r"[A-Z][A-Za-zü\-]+ (?:&|and) " + author + r",? \(?" + year, body_text))
    skip = {"Table", "Figure", "Section", "Sections", "Equation", "December", "April", "January",
            "February", "March"}
    fails += [f"citation {a} {y} has no reference entry"
              for a, y in sorted(cites - entries - second) if a not in skip]  # fmt: skip
    fails += [f"reference entry {a} {y} is never cited" for a, y in sorted(entries - cites)]

    for marker in ("{T:", "{F:", "{E:", "{A:", "FIGTOKEN", "TODO", "TO CONFIRM", "corrected:"):
        if marker in s:
            fails.append(f"leftover marker {marker!r}")
    p = Tags()
    p.feed(s)
    if p.errors or p.stack:
        fails.append(f"unbalanced HTML tags: {p.errors[:3]} open: {p.stack[-3:]}")

    for shown, name, row, col, nd in NUMBERS:
        value = float(list(csv.DictReader(open(ROOT / "results" / name)))[row][col])
        if f"{value:.{nd}f}" != shown:
            fails.append(f"{shown}: {name} now gives {value:.{nd}f} (re-run changed it?)")
        elif not re.search(rf"(?<![\d.]){re.escape(shown)}(?![\d])", text):
            fails.append(f"{shown} ({name}, {col}) is no longer in the report")

    for f in fails:
        print("FAIL", f)
    verdict = "OK" if not fails else "FAILED"
    n = {k: len(v) for k, v in defined.items()}
    print(f"{verdict}: {Path(path).name} ({len(NUMBERS)} numbers, {len(secs)} sections, {n}, "
          f"{len(entries)} references)")
    return 1 if fails else 0


if __name__ == "__main__":
    paths = sys.argv[1:] or REPORTS
    sys.exit(max(main(p) for p in paths))
