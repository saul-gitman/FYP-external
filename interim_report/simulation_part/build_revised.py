"""Render the revised simulation chapter without rewriting SHORT, FULL or their figures.

Requires Python 3.11+ and Markdown. Run from the repository with
python interim_report/simulation_part/build_revised.py
"""
import re
from pathlib import Path

import build_html as base

SOURCE = Path(__file__).with_name("simulation_part_SHORT_revised.md")
TITLE = "Directional heat transfer in freeze-cast aerogel layers"

CSS = """
:root {--ink:#152b3a;--accent:#09685f;--line:#c5d3d4;--tint:#eff6f4}
* {box-sizing:border-box}
body {font: 17px/1.56 Georgia,"Times New Roman",serif;color:var(--ink)}
main {max-width:960px;padding:2.6rem 3rem 6rem}
header {border-top:5px solid var(--accent);padding:1.3rem 0 0}
.eyebrow,nav,button,h4,.cap,figcaption,.lbl,td,th {font-family:Arial,Helvetica,sans-serif}
.eyebrow {color:var(--accent);font-size:.74rem;font-weight:bold;letter-spacing:.13em;text-transform:uppercase}
h1 {font-size:clamp(2rem,4.6vw,3.1rem);line-height:1.04;letter-spacing:-.028em;margin:.55em 0 .33em;max-width:18em}
nav {display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;margin:1.6rem 0 2.5rem;
     padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:.82rem}
nav a {font-weight:bold;text-decoration:none}
a {color:var(--accent);text-underline-offset:3px;overflow-wrap:anywhere}
a.cite {text-decoration:none}
a:focus-visible,a:hover {text-decoration:underline;color:#0f4773}
button {background:var(--ink);color:white;cursor:pointer;padding:8px 13px;border:0;border-radius:3px;margin-left:auto}
h2 {font-size:1.85em;line-height:1.12;padding:.5em 0 .35em;border-top:2px solid var(--ink);margin:2.35em 0 .45em}
header + section h2 {margin-top:.6em} h3 {font-size:1.36em;color:var(--accent);margin:1.6em 0 .52em}
h4 {font-size:.99em;margin:1.6em 0 .5em}
h5 {font-weight:bold;font-style:italic;font-size:1em;margin:1.15em 0 .32em}
h2,h3,h4,h5,figure,.bib,.scroll {scroll-margin-top:1.4em}
p {margin:.68em 0;hyphens:auto}
p.eq {font-family:"Cambria Math","Times New Roman",serif;font-size:1.04em;
      white-space:normal;overflow:visible;padding:.75em 1em;border-left:3px solid var(--accent);background:var(--tint)}
sub {line-height:0}
code {overflow-wrap:anywhere;font-size:.88em;color:#174b60}
li {margin:.45em 0}
p.cap,figcaption {font-size:.85em;line-height:1.4}
p.cap {color:#173b47;margin:1.6em 0 .6em}
.scroll {width:100%;overflow:auto}
table {font-size:.815em;line-height:1.42;font-variant-numeric:tabular-nums;margin:0 0 1em}
td,th {border:0;border-bottom:1px solid var(--line);padding:.58em .63em;overflow-wrap:anywhere}
th {background:#214856;color:white;vertical-align:bottom}
tbody tr:nth-child(even) {background:#f2f6f6}
tbody tr:last-child td {border-color:#597479}
figure {margin:1.8em auto}
figure img,figure svg {max-height:490px;width:auto;max-width:100%;object-fit:contain}
figure svg {width:100%;height:auto}
figcaption {border-top:1px solid var(--line);padding-top:.6em;margin-top:.8em}
pre.block {font-size:clamp(9px,1.2vw,13px);line-height:1.55}
.bib p {padding-left:1.55em;text-indent:-1.55em;font-size:.91em;line-height:1.43}
.bib:target p {background:#fff2c6}
@media(max-width:760px) {
 main {padding:1.5rem 1.15rem 4rem}
 body {font-size:16px}
 .scroll table {min-width:610px}
 .pair {display:block}
 .pair>div {margin:.6em 0}
 nav {gap:12px 16px}
 button {margin-left:0}
 h2 {font-size:1.5em}
}
@media print {
 @page {size:A4;margin:20mm 19mm 20mm;
  @bottom-left {content:"AAE12     /     INTERIM REPORT      +      SIMULATION";font:8pt Arial;color:#4a6668}
  @bottom-right {content:counter(page);font:9pt Arial;color:#193947}}
 body {font:10.5pt/1.33 "Times New Roman",Times,serif;color:#111}
 main {max-width:none;padding:0}
 header {border:0;padding:0} nav,button {display:none}
 .eyebrow {font-size:8pt}
 h1 {font-size:20pt;max-width:none}
 h2 {font-size:16pt;margin:1.25em 0 .5em;break-before:page}
 #literature h2,#appendix-a h2,#appendix-b h2,#appendix-c h2 {break-before:auto}
 #literature, #plan {font-size:10pt;line-height:1.28}
 #literature h3,#plan h3 {margin-top:.75em}
 #literature .scroll:first-of-type table {font-size:8pt}
 #literature .scroll:first-of-type :is(td,th) {padding:.18em .35em}
 #literature h3:last-of-type {break-after:avoid}
 #literature h3:last-of-type + p {break-inside:avoid}
 #plan h3:last-of-type + p {break-after:avoid}
 #appendix-b {break-inside:avoid}
 #literature p.cap,#plan p.cap {margin-top:.85em}
 h3 {font-size:13pt;margin:1.1em 0 .4em}
 h4,h5 {font-size:10.5pt;margin:1em 0 .4em}
 p {margin:.48em 0;orphans:2;widows:2}
 h1,h2,h3,h4,h5,.cap,p.cap {break-after:avoid;break-inside:avoid}
 p.eq {font-size:10pt;padding:.45em .75em;break-before:avoid}
 a,a.cite,code {color:inherit;text-decoration:none}
 .scroll {overflow:visible;margin-bottom:.7em}
 .scroll table {min-width:0;width:100%;margin:0}
 table {font-size:8.5pt;line-height:1.23}
 td,th {padding:.36em .38em;overflow-wrap:normal}
 th {color:#111;background:#e2eceb;border-top:1px solid #3b5357}
 figure {margin:1em auto}
 figure img,figure svg {max-height:94mm}
 pre.block {background:white;color:#111;border:1px solid #888;font-size:8.5pt;line-height:1.3;white-space:pre-wrap}
 p.cap,figcaption {font-size:9pt;line-height:1.3}
 .bib {break-inside:avoid}
 .bib p {font-size:9.6pt;line-height:1.26}
 .bib:target p {background:none}
 table,tr,.scroll,figure,pre {break-inside:avoid}
 .pair {display:flex;flex-direction:row}
}
"""

HEADER = f"""<header id="top">
<div class="eyebrow">AAE12 &nbsp; / &nbsp; Interim report &nbsp; / &nbsp; Simulation &nbsp; · &nbsp; 15 December 2026</div>
<h1>{TITLE}</h1>
<nav aria-label="Report sections">
<a href="#literature">2.6 Literature</a><a href="#methods">3.2 Methods</a>
<a href="#results">4.1 Results</a><a href="#plan">5.2 Plan</a>
<a href="#appendix-a">Appendices</a><a href="#references">References</a>
<button type="button" onclick="window.print()">Print A4</button>
</nav></header>"""


def sections(doc):
    ids = ["literature", "methods", "results", "plan", "appendix-a", "appendix-b",
           "appendix-c", "references"]
    intro, *parts = doc.partition("</main>")[0].split("<h2>")
    return (intro + "\n".join(f'<section id="{key}"><h2>{part}</section>'
                              for key, part in zip(ids, parts, strict=True))
            + "</main>\n</body>\n</html>\n")


def citations(doc):
    """Make each author-year citation jump to a unique bibliography entry."""
    main, refs = doc.split("<h2>References</h2>")
    targets = {}

    def entry(match):
        author, year = match.group(1, 2)
        key = author, year
        if key in targets:
            raise ValueError(f"Ambiguous citation {key}")
        targets[key] = f"ref-{author}-{year}"
        return f'<div class="bib" id="{targets[key]}">{match.group()}</div>'

    refs = re.sub(r"<p>([A-Za-zü\-]+)[.,][^<]*?\((\d{4})\).*?</p>", entry, refs)
    pattern = (r"\b([A-Z][A-Za-zü\-]+)(?: et al\.| (?:&amp;|and) [A-Z][A-Za-zü\-]+)?"
               r"(?:, |\s\()(\d{4})(?:, (?:Fig\. [\w.]+|Table [\w.]+|author manuscript, §[\d.]+))?")
    def link(m):
        ident = targets.get(m.group(1, 2))
        if not ident:
            return m.group()
        return f'<a class="cite" href="#{ident}">{m.group()}</a>'

    main = re.sub(pattern, link, main)
    # Include the closing bracket for narrative citations, e.g. Author (2022).
    main = re.sub(r'(<a class="cite" [^>]+>[^<>]*\([^<>]*)</a>\)', r'\1)</a>', main)
    return main + "<h2>References</h2>" + refs


def build():
    source = SOURCE.read_text(encoding="utf-8")
    labels = base.number_labels(source)
    figures = {key: (base.FIGURES / f"{key}.svg").read_text(encoding="utf-8")
               for key in ("bars", "bounds", "chain", "tornado")}
    figures["pictures"] = base.png_img(base.FIGURES / "pictures.png",
                                       "Ideal and perturbed honeycomb cross-sections")
    figures["handoff"] = base.make_handoff()
    wc = base.word_count(source)
    doc = base.render("SHORT", source, labels, figures, wc, wc)
    doc = re.sub(r"<title>.*?</title>", f"<title>AAE12 · {TITLE}</title>", doc)
    doc = re.sub(r'<div class="note">.*?<div class="doc-title">.*?</div>', HEADER, doc,
                 flags=re.S)
    doc = doc.replace("</style>", CSS + "</style>")
    doc = doc.replace("<table>", '<div class="scroll" tabindex="0"><table>')
    doc = doc.replace("</table>", "</table></div>")
    doc = doc.replace("<th>", '<th scope="col">')
    doc = citations(sections(doc))
    path = SOURCE.with_suffix(".html")
    path.write_text(doc, encoding="utf-8")
    print(path.name, wc, "counted words", {k: len(v) for k, v in labels.items()})


if __name__ == "__main__":
    build()

