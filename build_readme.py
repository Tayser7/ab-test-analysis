"""Render README.md from output/summary.json so no figure is typed by hand."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
S = json.loads((ROOT / "output" / "summary.json").read_text())

a = S["arms"]
control, treatment = a["gate_30"], a["gate_40"]
t1, t7 = S["tests"]["retention_1"], S["tests"]["retention_7"]
p = S["power"]
v = S["value"]
d = S["decision"]
r = S["rounds"]


def n(x, dec=0):
    return f"{x:,.{dec}f}"


def sgn(x, dec=2):
    return f"{x:+,.{dec}f}"


def row(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


seg_rows = "\n".join(
    row(f'{s["rounds_band"]} rounds', n(s["players"]), f'{s["control_rate_pct"]:.2f}%',
        f'{s["treatment_rate_pct"]:.2f}%', sgn(s["diff_pp"]),
        f'[{s["ci_low_pp"]:+.2f}, {s["ci_high_pp"]:+.2f}]', f'{s["p_value"]:.3f}')
    for s in S["segments"]
)

readme = f"""# A/B test: moving the gate from level 30 to level 40

A two-arm experiment on {n(S['source']['players'])} players of a mobile game. The control
arm met the level gate at 30, the treatment arm at 40. This reads out whether the change
moved retention, how sure the data is, and what the move is worth.

The change **lowered seven-day retention by {abs(t7['diff_pp']):.2f} points**
(p = {t7['p_value']:.4f}), so the honest answer to "did it help" is no: it cost retention.

## Questions this answers

| Question | Answer |
| --- | --- |
| Did retention move? | 7-day retention {t7['control_rate']*100:.2f}% to {t7['treatment_rate']*100:.2f}%, a change of {sgn(t7['diff_pp'])} points |
| Is that change real? | p = {t7['p_value']:.4f}, 95% interval [{t7['ci_low_pp']:+.2f}, {t7['ci_high_pp']:+.2f}] points |
| Was the split clean? | {S['srm']['control_share_pct']:.2f}% in control, sample-ratio p = {S['srm']['p_value']:.3f}: a mild imbalance, not a broken randomiser |
| Could this sample have missed something? | It can catch {p['mde_pp']:.2f} points; a 1-point change would need only {n(p['players_per_arm_for_1pp'])} players per arm |
| Did players play less? | Median rounds {n(r['control']['median'])} against {n(r['treatment']['median'])}, one round fewer |
| What does it cost? | About ${n(abs(v['at_measured_lift']['monthly_net']))} a month at {n(v['assumptions']['monthly_players'])} players |
| Should it ship? | {d['call']}: {d['why']} |

## What was tested

Players installing the game were randomised into two arms. The gate blocks progress until
the player reaches a level, so moving it from 30 to 40 hands out ten more levels before the
wall. The metrics in the file are whether the player came back one day later, seven days
later, and how many rounds they played in their first fourteen days.

{row('Arm', 'Players', '1-day retention', '7-day retention')}
{row('---', '---:', '---:', '---:')}
{row('gate at level 30 (control)', n(control['players']), f"{control['retention_1']['rate']*100:.2f}%", f"{control['retention_7']['rate']*100:.2f}%")}
{row('gate at level 40 (treatment)', n(treatment['players']), f"{treatment['retention_1']['rate']*100:.2f}%", f"{treatment['retention_7']['rate']*100:.2f}%")}

The split is {S['srm']['control_share_pct']:.2f}% control and {100 - S['srm']['control_share_pct']:.2f}%
treatment, a sample-ratio test at p = {S['srm']['p_value']:.3f}. That is a mild imbalance
rather than a broken randomiser (the usual alarm threshold is p < 0.001). Its size on the
result is measurable: with the arms forced to equal size the standard error would move from
{S['srm']['se_actual_pp']:.4f} to {S['srm']['se_if_balanced_pp']:.4f} points, a change of
{S['srm']['se_change_pct']:.2f}%, so the conclusion does not turn on it.

Before any measurement, the file itself: {n(S['cleaning_log']['rows_in'])} rows,
{S['cleaning_log']['duplicate_userids']} duplicate player ids,
{S['cleaning_log']['unknown_arms']} players outside the two arms, no missing retention
flags, and one player at {n(r['control']['max'])} rounds who is kept in the retention
numbers and flagged for the rounds metric. The full check list is in
`output/quality_checks.csv`.

## Did retention move

![Retention by arm](charts/chart_01_retention.png)

![The difference between the arms](charts/chart_02_difference.png)

Seven-day retention fell from {t7['control_rate']*100:.2f}% to {t7['treatment_rate']*100:.2f}%,
a change of {sgn(t7['diff_pp'])} points or {sgn(t7['relative_pct'], 1)}% relative. The 95%
interval runs from {t7['ci_low_pp']:+.2f} to {t7['ci_high_pp']:+.2f} points and does not
include zero, so "no effect" is not one of the stories this sample supports. One-day
retention moved by {sgn(t1['diff_pp'])} points, which noise alone can produce
(p = {t1['p_value']:.3f}).

With {n(p['n_per_arm'])} players in the smaller arm, the smallest change this test could
have caught is {p['mde_pp']:.2f} points. Catching a change of one point would only need
about {n(p['players_per_arm_for_1pp'])} players per arm, so the test was comfortably sized
for that; anything smaller than {p['mde_pp']:.2f} points stays invisible here.

Two tests were run on the same players, so the honest threshold is the Bonferroni one:
{S['multiplicity']['bonferroni_alpha']:.3f}. The seven-day result survives it
(p = {t7['p_value']:.4f}); the one-day result was never significant on its own.

The two retention flags are not a funnel: {n(S['funnel']['retained_7_without_1'])} players
({S['funnel']['share_of_7_pct']:.1f}% of those retained at seven days) are flagged as
retained at day 7 but not at day 1. The seven-day flag is therefore its own measure of
coming back, not a stricter step of the one-day flag.

## The guardrail: rounds played

Rounds played is heavy-tailed, so the median leads and the mean is reported only to show
how little it means: {n(r['control']['mean'], 1)} against {n(r['treatment']['mean'], 1)}
rounds, with one player at {n(r['control']['max'])}. Median rounds were
{n(r['control']['median'])} and {n(r['treatment']['median'])}, and the 90th percentile
{n(r['control']['p90'])} against {n(r['treatment']['p90'])}. Players in the treatment arm
did not play less; they left slightly more often.

![Rounds played by arm](charts/chart_03_rounds.png)

## Where the effect sits

Players split by how much they played, with the same test inside each slice:

{row('Slice', 'Players', 'Control', 'Treatment', 'Diff (pp)', '95% interval', 'p')}
{row('---', '---:', '---:', '---:', '---:', '---:', '---:')}
{seg_rows}

![The difference inside each slice](charts/chart_04_segments.png)

These are post-hoc slices of one experiment: a description of where the difference lives,
not four independent findings.

## What it is worth

The file has no revenue column, so money comes from assumptions written in `value.py`:

{row('Assumption', 'Value')}
{row('---', '---:')}
{row('New players a month who would see the change', n(v['assumptions']['monthly_players']))}
{row('Value of one player still playing on day 7', f"${v['assumptions']['value_per_retained']:.2f}")}
{row('Build and launch cost', f"${n(v['assumptions']['build_cost'])}")}
{row('Break-even lift', f"{v['break_even_pp']:.2f} points")}

At the measured change the move costs about
${n(abs(v['at_measured_lift']['monthly_net']))} a month against the current gate: roughly
{n(abs(v['at_measured_lift']['extra_retained_players']))} players a month who would have
stayed and now do not. Shipping it also carries the
${n(v['assumptions']['build_cost'])} build cost, so the first year nets
${n(v['at_measured_lift']['first_year_net'])}. On the same assumptions a change worth one
point of retention would earn ${n(v['at_plus_one_point']['monthly_net'])} a month and
${n(v['at_plus_one_point']['first_year_net'])} in its first year.

![Monthly money against the size of the change](charts/chart_05_value.png)

## The call

**{d['call'].capitalize()}**, because {d['why']}. The interval is
[{d['ci_low_pp']:.2f}, {d['ci_high_pp']:.2f}] points and the break-even lift is
{d['break_even_pp']:.2f} points, so every plausible value on that interval loses money at
this scale. If the team still wants the extra levels, the change has to be tested
differently: something that does not cost the seven-day return.

## Limits

- One experiment, one game, no dates, country or device in the file. Nothing here says how
  another game or market would respond.
- Retention is measured at one and seven days only. The money section is arithmetic on an
  assumption, not a measurement.
- Rounds played is unstable at the mean because of one extreme player, so the median leads.
- The slices in "Where the effect sits" are post-hoc, and four tests produce one borderline
  p-value by chance.

## Files

| File | What it does |
| --- | --- |
| `download_data.py` | Fetches the experiment file into `data/` |
| `cleaning.py` | Types the columns, checks the split, builds the rounds bands |
| `experiment.py` | Two-proportion test, interval, sample-ratio check, power, slices |
| `value.py` | Money per point of retention, break-even lift, the ship call |
| `analysis.py` | Runs everything, writes `output/summary.json`, CSVs and charts |
| `build_report.py` | Renders the PDF report from `output/summary.json` |
| `build_readme.py` | Renders this file from `output/summary.json` |
| `tests/` | Tests over the cleaning, the statistics and the money arithmetic |

`output/summary.json` is the single source of every number here and in
`report/ab_report.pdf`.

## Run it

```
pip install -r requirements.txt
python download_data.py
python analysis.py
python build_report.py
python build_readme.py
pytest -q
```

The PDF needs a local Chrome or Chromium; `build_report.py` looks for one and says so if it
cannot find it.

## Data

{S['source']['name']}, {n(S['source']['players'])} players and {S['source']['columns']} columns.
Public page: {S['source']['url']}
The file is not committed; `download_data.py` pulls it from the mirror it names.
"""

SKIP = ("|", "#", "![", "- ", "```", ">")


def reflow(text):
    out = []
    for block in text.split("\n\n"):
        lines = block.split("\n")
        if any(line.startswith(SKIP) for line in lines) or block.startswith("    "):
            out.append(block)
        else:
            out.append(" ".join(line.strip() for line in lines if line.strip()))
    return "\n\n".join(out)


(ROOT / "README.md").write_text(reflow(readme))
print(f"README.md written, {len(reflow(readme).splitlines())} lines")
