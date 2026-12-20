from pathlib import Path
import csv
from base64 import b64encode
from collections import defaultdict
from html import escape
s=defaultdict(dict)
for row in csv.reader(Path('Panel_B_Sweep.csv').open()):
    if row[0]=='t30_um': continue
    a=list(map(float,row))
    s[a[0]][int(a[1])]=a
ref=s[.27]
A={int(r['d_um']):r for r in csv.DictReader(Path("results/sweep_structure_d.csv").open())}
main = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Panel B — Pore width at fixed porosity</title>
<style>
*{box-sizing:border-box}
:root{--ink:#182735;--line:#c4cdd2;--note:#415561;--rust:#9f3218}
body{margin:0;background:#edf1f3;color:var(--ink);font:17px/1.44 Georgia,'Liberation Serif',serif}
main,nav{max-width:925px;margin:auto}
nav{padding:16px 12px 2px;display:flex;gap:15px;align-items:center;flex-wrap:wrap;font:14px Arial,sans-serif}
nav strong{margin-right:auto}details{margin:18px 0 0;border-top:1px solid var(--line);padding-top:12px;font:15px/1.35 Arial,sans-serif}summary{cursor:pointer;font-weight:bold}
nav a,button{color:#1d4e63;font:inherit;border:none;text-decoration:underline;text-underline-offset:3px;background:none;cursor:pointer;padding:0}
article,section{margin:14px auto 22px;padding:42px 54px 44px;background:white;box-shadow:0 1px 5px #30445914}
.page-head{display:flex;justify-content:space-between;align-items:baseline;gap:15px;font:700 12px/1.3 Arial,sans-serif;letter-spacing:.105em;text-transform:uppercase;color:var(--note);padding:0 0 10px;border-bottom:1.5px solid var(--ink)}
h1{font-size:32px;line-height:1.13;letter-spacing:-.015em;margin:20px 0 10px} h2{font-size:21px;margin:18px 0 5px}p{margin:7px 0 11px}
sub,sup{font-size:72%;line-height:0}
table{width:100%;border-collapse:collapse;font:15px/1.34 Arial,'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums;white-space:nowrap;margin:0}
.scroll{overflow-x:auto;margin:14px 0 10px}
th,td{padding:7px 10px;text-align:right;border-bottom:1px solid #d8dfe3}th:first-child,td:first-child{text-align:left}
thead th{border-top:1.4px solid var(--ink);border-bottom:1px solid #8897a1;background:#eff3f5}
tbody tr:last-child>*{border-bottom:1.35px solid var(--ink)}tbody th{font-weight:400}
tr.highlight>*{font-weight:700;background:#fff5f0;color:#983719}
caption{font:700 15px/1.4 Arial,sans-serif;text-align:left;white-space:normal;padding:0 0 6px}
.eq{text-align:center;font-size:20px;padding:4px 0;margin:6px 0}
.note,figcaption{font:14px/1.38 Arial,'Liberation Sans',sans-serif;color:var(--note);margin:9px 0}
.note.end{padding-top:10px;margin-top:15px;border-top:1px solid var(--line)}
figure{margin:11px 0 10px}figure+figure{border-top:1px solid var(--line);margin-top:16px;padding-top:12px}svg{display:block;width:100%;height:auto}
@media screen and (max-width:760px){body{font-size:16px}section,article{padding:22px 16px}h1{font-size:26px}nav{font-size:13px;gap:12px}nav strong{width:100%}.page-head{font-size:10px}.eq{font-size:17px}table{font-size:14px}th,td{padding:6px}figure{overflow:auto}svg{min-width:650px}}
@page{size:A4;margin:14mm 16mm}
@media print{
  body{background:#fff;font-size:10.9pt;line-height:1.31;print-color-adjust:exact;-webkit-print-color-adjust:exact}
  article,section{margin:0;padding:0;box-shadow:none}nav,details{display:none}section{break-before:page}
  .page-head{font-size:8.4pt;padding-bottom:5pt} h1{font-size:21pt;margin:12pt 0 6pt}h2{font-size:14pt;margin:10pt 0 3pt}
  .scroll{overflow:visible;margin:8pt 0 6pt}table{font-size:9.4pt;line-height:1.21}caption{font-size:10pt;padding-bottom:3pt}
  td,th{padding:4pt 5pt}p{margin:5pt 0 7pt}.eq{font-size:13pt;padding:1pt 0}
  .note,figcaption{font-size:8.8pt;margin:5pt 0}.note.end{margin-top:7pt;padding-top:6pt}
  figure{margin:4pt 0}figure+figure{margin-top:5pt;padding-top:5pt}
  figure,table, .eq{break-inside:avoid}
}
</style></head><body>
<nav aria-label="Download data and figures"><strong>Panel B &nbsp; / &nbsp; Sweep files</strong><a href="#plots">View figures</a>
<a href="data:image/svg+xml;base64,@@TSVG@@" download="Panel_B_Transverse.svg">Transverse SVG</a>
<a href="data:image/svg+xml;base64,@@ASVG@@" download="Panel_B_Axial.svg">Axial SVG</a>
<a download="Panel_B_Sweep.csv" href="data:text/csv;base64,@@DATA@@">Full CSV</a><button type="button" onclick="window.print()">Print</button></nav>
<main>
<article>
<div class="page-head"><span>Simulation results &nbsp; / &nbsp; Panel B</span><span>Dry reference aerogel</span></div>
<h1>Effect of pore width at fixed porosity</h1>
<p>In Panel A, increasing the pore width reduced the solid fraction of the layer. To isolate the effect of pore size at a constant solid fraction, we repeated the sweep from 5 to 1,200 µm in 1 µm steps. For each curve, the wall thickness increased in proportion to pore width, following <i>t</i> = <i>t</i><sub>30</sub>(<i>d</i> / 30 µm), where <i>t</i><sub>30</sub> is the wall thickness at a pore width of 30 µm.</p>
<p>Both axial and transverse conductivities increased with pore width at all five porosities. Both reached their lowest values at 5 µm, the lower limit of the sweep. No curve showed an interior minimum.</p>
<div class="scroll"><table>
<caption>Table 1. Design comparison at the reference porosity of 98.224%</caption>
<thead><tr><th>Parameter</th><th>Reference<br>geometry</th><th>Lowest<br><i>k</i><sub>⊥</sub></th><th>Highest<br><i>k</i><sub>∥</sub></th><th>Design<br>objective</th></tr></thead><tbody>@@COMP@@</tbody></table></div>
<p class="note">Conductivities are in mW/(m·K). The reference geometry is based on Chan et al. (2022). All conductivity values are model predictions. The two extremes refer to the tested range at this porosity.</p>
<h2>Why both conductivities rise by the same amount</h2>
<p>At fixed porosity, the solid contributions remain constant. The model assigns the same gas and radiation terms to both directions, so subtracting the two conductivities removes both terms. At the reference porosity, the difference remains constant throughout the sweep.</p>
<p class="eq"><i>k</i><sub>∥</sub> − <i>k</i><sub>⊥</sub> = ½(1 − φ)<i>k</i><sub>wall</sub> ≈ 35.52 mW/(m·K)</p>
<p>From 5 to 1,200 µm, both conductivities rose by 7.06 mW/(m·K). Radiation accounted for 84.8% of this increase. Gas conduction accounted for the remainder as collisions with the pore walls became less frequent. The same increase represents a larger percentage of the lower transverse conductivity, reducing the anisotropy ratio from 1.59 to 1.53.</p>
<div class="scroll"><table>
<caption>Table 2. Effect of the geometric constraint at a pore width of 460 µm</caption>
<thead><tr><th>Case</th><th><i>d</i> (µm)</th><th><i>t</i> (µm)</th><th>φ (%)</th><th><i>k</i><sub>∥</sub></th><th><i>k</i><sub>⊥</sub></th><th><i>k</i><sub>∥</sub> / <i>k</i><sub>⊥</sub></th></tr></thead>
<tbody>@@AB@@</tbody></table></div>
<h2>Limitation for directional heat transfer</h2>
<p>At 460 µm, Panel A reached its lowest transverse conductivity on the 0.27 µm curve. At the same pore width in Panel B, the walls were 4.14 µm thick and both conductivities exceeded their reference values. The reduction in Panel A therefore depended on the decreasing solid fraction.</p>
<p>For a design requiring high axial conductivity for heat dissipation and low transverse conductivity for insulation, the two objectives compete. None of the 5,980 combinations tested in Panel B increased <i>k</i><sub>∥</sub> and decreased <i>k</i><sub>⊥</sub> relative to the 30 µm reference. A larger anisotropy ratio alone does not guarantee improved axial heat transfer.</p>
<p class="note end">Aerosim · revision 1071857 · Air at 300 K and 101.325 kPa · <i>k</i><sub>wall</sub> = 4.0 W/(m·K). The dry honeycomb model uses thin-wall conduction, Knudsen-corrected air and opaque walls with assumed emissivity 0.9. The Rayleigh check gives zero additional convection throughout. The results describe the dry layer and do not establish the performance of the cured CFRP laminate.</p>
</article>
<section id="plots">
<div class="page-head"><span>Panel B &nbsp; / &nbsp; Directional conductivities</span><span>1,196 widths per curve</span></div>
<figure>@@TRANS@@</figure>
<figure>@@AXIAL@@</figure>
<p class="note">Both plots use logarithmic pore-width axes. The left plots show the five porosities. The right plots enlarge the red curve at a reference wall thickness of 0.27 µm. The labels at 5, 30, 500 and 1,200 µm show the calculated conductivity in mW/(m·K).</p>
<details open><summary>Endpoint values for all five porosities</summary>
<div class="scroll"><table><thead><tr><th rowspan="2"><i>t</i><sub>30</sub> (µm)</th><th rowspan="2">φ (%)</th><th colspan="2" style="text-align:center">5 µm</th><th colspan="2" style="text-align:center">1,200 µm</th><th rowspan="2">Rise in<br>each <i>k</i></th></tr><tr><th><i>k</i><sub>∥</sub></th><th><i>k</i><sub>⊥</sub></th><th><i>k</i><sub>∥</sub></th><th><i>k</i><sub>⊥</sub></th></tr></thead><tbody>@@ENDPTS@@</tbody></table></div>
<p class="note">All conductivities and changes are in mW/(m·K). Changes use unrounded results. The reference curve matches all eight fixed-porosity checkpoints in the original 5–500 µm sweep. Both directions rise by 3.55 mW/(m·K) over that interval.</p></details>
</section></main>

</body></html>'''
def tr(cells,style=''):
    return f'<tr class="{style}"><th scope="row">{cells[0]}</th>'+''.join(f'<td>{x}</td>' for x in cells[1:])+'</tr>'
comp=''
for i,title,fmt,goal in [(1,'Pore width (µm)',',.0f','Undetermined'),(2,'Wall thickness (µm)','.3f','Scales with <i>d</i>'),(10,'Axial <i>k</i><sub>∥</sub>','.2f','High'),(11,'Transverse <i>k</i><sub>⊥</sub>','.2f','Low'),(12,'Anisotropy <i>k</i><sub>∥</sub> / <i>k</i><sub>⊥</sub>','.2f','Preferably high')]:
    cells=[format(ref[d][i],fmt) for d in [30,5,1200]]
    comp+=tr([title,*cells,goal], 'highlight' if i==12 else '')
ab=''
for label,d,flag in [('Common reference',30,False),('A · Fixed thickness',460,True),('B · Fixed porosity',460,False)]:
    r=ref[d]
    if flag:
        t=.27
        p=100*(d/(d+t))**2
        k1,k2,ratio=[float(A[d][k]) for k in ['total_par_mW_mK','total_trans_mW_mK','anisotropy']]
    else: t,p,k1,k2,ratio=r[2],r[3],r[10],r[11],r[12]
    ab+=tr([label,d,f'{t:.2f}',f'{p:.3f}',f'{k1:.2f}',f'{k2:.2f}',f'{ratio:.2f}'],'highlight' if label.startswith('B ') else '')
ep=''
for t,group in s.items():
    z=group[5]
    y=group[1200]
    ep+=tr([f'{t:.2f}',f'{z[3]:.3f}',f'{z[10]:.2f}',f'{z[11]:.2f}',f'{y[10]:.2f}',f'{y[11]:.2f}',f'{y[10]-z[10]:.2f}'],'highlight' if t==.27 else '')
for s,v in [('TSVG',b64encode(Path('Panel_B_Transverse.svg').read_bytes()).decode()),('ASVG',b64encode(Path('Panel_B_Axial.svg').read_bytes()).decode()),('ENDPTS',ep),('COMP',comp),('AB',ab),('TRANS',Path('Panel_B_Transverse.svg').read_text()),('AXIAL',Path('Panel_B_Axial.svg').read_text()),('DATA',b64encode(Path('Panel_B_Sweep.csv').read_bytes()).decode())]: main=main.replace('@@'+s+'@@',v)
Path('Panel_B_Results.html').write_text(main)
