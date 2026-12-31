"""Turn output/summary.json into the report (HTML, then PDF).

Nothing here holds a number. Every figure is read from the JSON that
analysis.py writes, so a rerun of the analysis updates the report as well.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
REPORT = ROOT / "report"

CSS = """
@page { size: A4; margin: 18mm 16mm 16mm 16mm; }
body { font-family: "Source Serif 4", "Charter", "DejaVu Serif", Georgia, serif;
       font-size: 10.2pt; line-height: 1.44; color: #1f2a37; }
h1 { font-size: 20pt; line-height: 1.18; margin: 0 0 6px 0; }
h2 { font-size: 13.5pt; margin: 20px 0 7px 0; page-break-after: avoid; border-bottom: 2px solid #B8860B; padding-bottom: 4px; }
h3 { font-size: 11pt; margin: 13px 0 5px 0; page-break-after: avoid; }
p { margin: 0 0 8px 0; }
.kicker { letter-spacing: 2px; text-transform: uppercase; font-size: 8.5pt; color: #B8860B; font-weight: bold; }
.sub { color: #4b5563; font-size: 11pt; }
.rule { height: 3px; background: #B8860B; width: 90px; margin: 12px 0 14px 0; }
dl { display: grid; grid-template-columns: 130px 1fr; gap: 2px 12px; font-size: 9pt; margin-top: 12px; }
dt { color: #6b7280; }
dd { margin: 0; }
table { width: 100%; border-collapse: collapse; margin: 8px 0 10px 0; font-size: 9pt; }
thead { display: table-header-group; }
th { text-align: left; background: #f3f0e6; padding: 5px 8px; border-bottom: 1px solid #d8d2c0; }
td { padding: 4px 8px; border-bottom: 1px solid #eee; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
tr { page-break-inside: avoid; }
table.keep { page-break-inside: avoid; }
figure { margin: 9px 0 11px 0; page-break-inside: avoid; }
figure img { width: 100%; }
figure.half img { width: 62%; display: block; margin: 0 auto; }
figure.wide img { width: 86%; display: block; margin: 0 auto; }
figcaption { font-size: 8.5pt; color: #6b7280; margin-top: 4px; }
.kpi { display: flex; gap: 10px; margin: 11px 0 2px 0; }
.kpi div { flex: 1; border-top: 3px solid #B8860B; padding-top: 6px; }
.kpi b { display: block; font-size: 16pt; }
.kpi span { font-size: 8.5pt; color: #6b7280; }
ul { margin: 6px 0 10px 18px; padding: 0; }
li { margin-bottom: 5px; }
.note { background: #f7f5ee; border-left: 3px solid #B8860B; padding: 9px 12px; font-size: 9.5pt; margin: 12px 0; }
.meta { font-size: 8.5pt; color: #6b7280; }
.pagebreak { page-break-after: always; }
.url { color: #1f4e79; display: block; font-family: monospace; font-size: 8.5pt; }
"""


def num(value, dec: int = 0) -> str:
    return f"{value:,.{dec}f}"


def pct(value, dec: int = 2) -> str:
    return f"{value:,.{dec}f}%"


def money(value, dec: int = 0) -> str:
    return f"${value:,.{dec}f}"


def figure(name: str, number: int, caption: str, cls: str = "") -> str:
    return (f'<figure class="{cls}"><img src="../charts/{name}" alt="{caption}">'
            f'<figcaption>Figure {number}. {caption}</figcaption></figure>')


def signed(value, dec: int = 2) -> str:
    return f"{value:+,.{dec}f}"


def build_html() -> str:
    s = json.loads((OUTPUT / "summary.json").read_text())
    a = s["arms"]
    control, treatment = a["gate_30"], a["gate_40"]
    t1, t7 = s["tests"]["retention_1"], s["tests"]["retention_7"]
    p = s["power"]
    v = s["value"]
    d = s["decision"]
    rounds = s["rounds"]

    quality_rows = "".join(
        f'<tr><td>{r["Check"]}</td><td class="num">{r["Raw file"]}</td>'
        f'<td class="num">{r["After cleaning"]}</td></tr>' for r in s["quality_table"]
    )
    test_rows = "".join(
        f'<tr><td>{label}</td><td class="num">{pct(t["control_rate"] * 100)}</td>'
        f'<td class="num">{pct(t["treatment_rate"] * 100)}</td>'
        f'<td class="num">{signed(t["diff_pp"])}</td>'
        f'<td class="num">[{t["ci_low_pp"]:+.2f}, {t["ci_high_pp"]:+.2f}]</td>'
        f'<td class="num">{t["p_value"]:.4f}</td></tr>'
        for label, t in (("came back after 1 day", t1), ("came back after 7 days", t7))
    )
    segment_rows = "".join(
        f'<tr><td>{r["rounds_band"]} rounds</td><td class="num">{num(r["players"])}</td>'
        f'<td class="num">{pct(r["control_rate_pct"])}</td>'
        f'<td class="num">{pct(r["treatment_rate_pct"])}</td>'
        f'<td class="num">{signed(r["diff_pp"])}</td>'
        f'<td class="num">[{r["ci_low_pp"]:+.2f}, {r["ci_high_pp"]:+.2f}]</td>'
        f'<td class="num">{r["p_value"]:.3f}</td></tr>' for r in s["segments"]
    )

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><style>{CSS}</style></head><body>

<div class="kicker">Experiment readout</div>
<h1>Moving the gate from level 30 to level 40</h1>
<p class="sub">A two-arm test on {num(s['source']['players'])} players of a mobile game, and whether the change should ship.</p>
<div class="rule"></div>

<div class="kpi">
  <div><b>{signed(t7['diff_pp'])} pp</b><span>7-day retention, treatment minus control</span></div>
  <div><b>{t7['p_value']:.4f}</b><span>p-value on that difference</span></div>
  <div><b>{pct(p['mde_pp'])}</b><span>smallest effect this sample could catch</span></div>
  <div><b>{d['call']}</b><span>the call the interval supports</span></div>
</div>

<h2>1. What was tested</h2>
<p>Players installing the game were randomised into two arms. In the control arm the
gate that blocks progress sat at level 30; in the treatment arm it sat at level 40, so
players got ten more levels before hitting it. The question is whether that change
moved retention, and whether it moved it enough to be worth the change.</p>
<table><thead><tr><th>Arm</th><th class="num">Players</th><th class="num">1-day retention</th><th class="num">7-day retention</th></tr></thead><tbody>
<tr><td>gate at level 30 (control)</td><td class="num">{num(control['players'])}</td><td class="num">{pct(control['retention_1']['rate'] * 100)}</td><td class="num">{pct(control['retention_7']['rate'] * 100)}</td></tr>
<tr><td>gate at level 40 (treatment)</td><td class="num">{num(treatment['players'])}</td><td class="num">{pct(treatment['retention_1']['rate'] * 100)}</td><td class="num">{pct(treatment['retention_7']['rate'] * 100)}</td></tr>
</tbody></table>

<h3>The split itself</h3>
<p>The randomiser put {pct(s['srm']['control_share_pct'])} of players in the control arm.
A sample-ratio check gives chi-square {num(s['srm']['chi2'], 2)} and p {s['srm']['p_value']:.3f}.
That is a mild imbalance, short of the p &lt; 0.001 usually treated as a broken randomiser,
and it is noted rather than waved away. Its effect is measurable: with the arms forced to
equal size the standard error on the seven-day difference would move from
{num(s['srm']['se_actual_pp'], 4)} to {num(s['srm']['se_if_balanced_pp'], 4)} points, a
change of {s['srm']['se_change_pct']:.2f}%, so the conclusion does not turn on it.</p>

<h3>Checks before any measurement</h3>
<table><thead><tr><th>Check</th><th class="num">Raw file</th><th class="num">After cleaning</th></tr></thead>
<tbody>{quality_rows}</tbody></table>

<h2>2. Did retention move</h2>
{table_html(t1, t7)}
{figure('chart_01_retention.png', 1, 'Retention in each arm with 95% intervals.', 'half')}
{figure('chart_02_difference.png', 2, 'The difference between the arms, with 95% intervals. The dashed line is no change.', 'wide')}

<p>Seven-day retention fell from {pct(t7['control_rate'] * 100)} to {pct(t7['treatment_rate'] * 100)},
a drop of {abs(t7['diff_pp']):.2f} points or {abs(t7['relative_pct']):.1f}% relative. The interval on that
difference runs from {t7['ci_low_pp']:.2f} to {t7['ci_high_pp']:.2f} points and does not include zero,
so this sample does not support "no effect". One-day retention fell by
{abs(t1['diff_pp']):.2f} points, which is inside what noise can produce on its own
(p = {t1['p_value']:.3f}).</p>

<p>Two tests were run on the same players, so the Bonferroni threshold is
{pct(s['multiplicity']['bonferroni_alpha'] * 100)}. The seven-day result survives it
(p = {t7['p_value']:.4f}); the one-day result was never significant on its own.</p>

<p>The two retention flags are not a funnel: {num(s['funnel']['retained_7_without_1'])} players
({s['funnel']['share_of_7_pct']:.1f}% of those retained at seven days) are flagged as retained
at day 7 but not at day 1, so the seven-day flag measures a different behaviour rather than a
stricter version of the one-day flag.</p>

<p>That is the whole result: moving the gate later cost retention rather than buying it,
and the clearer signal is on the seven-day measure. The sample could have caught a change
of {pct(p['mde_pp'])} points, so a smaller real effect would still be hiding here. A study
sized to resolve one point would need about {num(p['players_per_arm_for_1pp'])} players per
arm, which this one comfortably exceeds.</p>

<h2>3. The guardrail</h2>
<p>Rounds played is the metric that moves first if a gate change annoys players, and it is
heavy-tailed: the busiest player is at {num(rounds['control']['max'])} rounds, so the mean
is not a fair summary of a typical player. Median rounds were
{num(rounds['control']['median'])} in control and {num(rounds['treatment']['median'])} in
treatment, a difference of {num(rounds['median_diff'])}; the 90th percentile was
{num(rounds['control']['p90'])} against {num(rounds['treatment']['p90'])}. The means differ by
{rounds['mean_diff_pct']:+.1f}%, which is the kind of gap one extreme player can create, so
the median is the number to read.</p>
{figure('chart_03_rounds.png', 3, 'Rounds played in each arm, capped at 200 so the shape is visible.', 'wide')}

<h2>4. Where the effect sits</h2>
<p>Players were split by how much they played, and the same test was run inside each
slice. These are post-hoc slices of one experiment, so they are a description of where the
difference lives, not four independent findings.</p>
<table><thead><tr><th>Slice</th><th class="num">Players</th><th class="num">Control</th><th class="num">Treatment</th><th class="num">Diff (pp)</th><th class="num">95% interval</th><th class="num">p</th></tr></thead>
<tbody>{segment_rows}</tbody></table>
{figure('chart_04_segments.png', 4, 'Seven-day retention difference inside each slice of players.', 'wide')}

<h2>5. What it is worth</h2>
<p>The file has no revenue column, so money only enters through assumptions, and they are
written here so a reader can disagree with them:</p>
<table><thead><tr><th>Assumption</th><th class="num">Value</th><th>Why</th></tr></thead><tbody>
<tr><td>New players a month who would see the change</td><td class="num">{num(v['assumptions']['monthly_players'])}</td><td>a scale assumption, not from the file</td></tr>
<tr><td>Value of one player still playing on day 7</td><td class="num">{money(v['assumptions']['value_per_retained'], 2)}</td><td>kept low on purpose; the file has no spending data</td></tr>
<tr><td>Build and launch cost</td><td class="num">{money(v['assumptions']['build_cost'])}</td><td>one-off engineering cost of moving the gate</td></tr>
<tr><td>Break-even lift</td><td class="num">{pct(v['break_even_pp'])}</td><td>earns back the build cost within a year</td></tr>
</tbody></table>

<p>At the measured change of {signed(t7['diff_pp'])} points, the change costs about
{money(abs(v['at_measured_lift']['monthly_net']))} a month against the current gate: roughly
{num(abs(v['at_measured_lift']['extra_retained_players']))} players a month who would have
stayed and now do not. Shipping it also carries the {money(v['assumptions']['build_cost'])}
build cost, so its first year nets {money(v['at_measured_lift']['first_year_net'])}. On the
same assumptions a change worth one point of retention would earn
{money(v['at_plus_one_point']['monthly_net'])} a month and
{money(v['at_plus_one_point']['first_year_net'])} in its first year, which is where the
break-even line in the figure comes from.</p>
{figure('chart_05_value.png', 5, 'First-year money against the size of the retention change. The dashed line is the break-even lift.', 'wide')}

<div class="note"><b>The call.</b> {d['call'].capitalize()}, because {d['why']}.
The interval runs from {d['ci_low_pp']:.2f} to {d['ci_high_pp']:.2f} points and the
break-even lift is {pct(d['break_even_pp'])}, so every plausible value on this interval
loses money at this scale.</div>

<p class="meta">Data: {s['source']['name']}, mirror recorded in download_data.py. Every figure
here is read from output/summary.json.</p>

<h2>6. Limits</h2>
<ul>
<li>The file is one experiment on one game, without dates, country or device. Nothing here
says how another game or another market would respond.</li>
<li>Retention is measured at one and seven days only; the file has no revenue, so the money
section is arithmetic on an assumption.</li>
<li>Rounds played is heavy-tailed and the top player is at {num(rounds['control']['max'])}
rounds. Any average of that column is unstable, which is why the median leads.</li>
<li>The four slices in section 4 are post-hoc. With four tests, one borderline p-value is
what chance produces, so read them as a map, not as four decisions.</li>
<li>Players were randomised at install, so the arms are comparable by design; this does not
prove the randomiser was wired correctly in the product, only that the split matches.</li>
</ul>

</body></html>"""


def table_html(t1: dict, t7: dict) -> str:
    rows = "".join(
        f'<tr><td>{label}</td><td class="num">{pct(t["control_rate"] * 100)}</td>'
        f'<td class="num">{pct(t["treatment_rate"] * 100)}</td>'
        f'<td class="num">{signed(t["diff_pp"])}</td>'
        f'<td class="num">[{t["ci_low_pp"]:+.2f}, {t["ci_high_pp"]:+.2f}]</td>'
        f'<td class="num">{t["p_value"]:.4f}</td></tr>'
        for label, t in (("came back after 1 day", t1), ("came back after 7 days", t7))
    )
    return ('<table class="keep"><thead><tr><th>Metric</th><th class="num">Control</th>'
            '<th class="num">Treatment</th><th class="num">Diff (pp)</th>'
            '<th class="num">95% interval</th><th class="num">p</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


def render_pdf(html_path: Path) -> Path:
    chrome = next(
        (shutil.which(name) for name in ("google-chrome", "chromium", "chromium-browser", "chrome") if shutil.which(name)),
        None,
    )
    pdf_path = REPORT / "ab_report.pdf"
    if chrome is None:
        raise SystemExit("no Chrome or Chromium found; install one to render the PDF")
    subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", f"--print-to-pdf={pdf_path}",
         "--no-pdf-header-footer", "--virtual-time-budget=8000", html_path.as_uri()],
        check=True, capture_output=True,
    )
    return pdf_path


def main() -> None:
    REPORT.mkdir(exist_ok=True)
    html = build_html()
    html_path = REPORT / "ab_report.html"
    html_path.write_text(html)
    print(f"html -> {html_path}")
    pdf = render_pdf(html_path)
    print(f"pdf  -> {pdf} ({pdf.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
