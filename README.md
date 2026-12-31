# A/B test: moving the gate from level 30 to level 40

A two-arm experiment on 90,189 players of a mobile game. The control arm met the level gate at 30, the treatment arm at 40. This reads out whether the change moved retention, how sure the data is, and what the move is worth.

The change **lowered seven-day retention by 0.82 points** (p = 0.0016), so the honest answer to "did it help" is no: it cost retention.

## Questions this answers

| Question | Answer |
| --- | --- |
| Did retention move? | 7-day retention 19.02% to 18.20%, a change of -0.82 points |
| Is that change real? | p = 0.0016, 95% interval [-1.33, -0.31] points |
| Was the split clean? | 49.56% in control, sample-ratio p = 0.009: a mild imbalance, not a broken randomiser |
| Could this sample have missed something? | It can catch 0.74 points; a 1-point change would need only 24,179 players per arm |
| Did players play less? | Median rounds 17 against 16, one round fewer |
| What does it cost? | About $32,805 a month at 1,000,000 players |
| Should it ship? | do not ship: the whole interval is below zero, the change cost retention |

## What was tested

Players installing the game were randomised into two arms. The gate blocks progress until the player reaches a level, so moving it from 30 to 40 hands out ten more levels before the wall. The metrics in the file are whether the player came back one day later, seven days later, and how many rounds they played in their first fourteen days.

| Arm | Players | 1-day retention | 7-day retention |
| --- | ---: | ---: | ---: |
| gate at level 30 (control) | 44,700 | 44.82% | 19.02% |
| gate at level 40 (treatment) | 45,489 | 44.23% | 18.20% |

The split is 49.56% control and 50.44% treatment, a sample-ratio test at p = 0.009. That is a mild imbalance rather than a broken randomiser (the usual alarm threshold is p < 0.001). Its size on the result is measurable: with the arms forced to equal size the standard error would move from 0.2592 to 0.2603 points, a change of 0.43%, so the conclusion does not turn on it.

Before any measurement, the file itself: 90,189 rows, 0 duplicate player ids, 0 players outside the two arms, no missing retention flags, and one player at 49,854 rounds who is kept in the retention numbers and flagged for the rounds metric. The full check list is in `output/quality_checks.csv`.

## Did retention move

![Retention by arm](charts/chart_01_retention.png)

![The difference between the arms](charts/chart_02_difference.png)

Seven-day retention fell from 19.02% to 18.20%, a change of -0.82 points or -4.3% relative. The 95% interval runs from -1.33 to -0.31 points and does not include zero, so "no effect" is not one of the stories this sample supports. One-day retention moved by -0.59 points, which noise alone can produce (p = 0.074).

With 44,700 players in the smaller arm, the smallest change this test could have caught is 0.74 points. Catching a change of one point would only need about 24,179 players per arm, so the test was comfortably sized for that; anything smaller than 0.74 points stays invisible here.

Two tests were run on the same players, so the honest threshold is the Bonferroni one: 0.025. The seven-day result survives it (p = 0.0016); the one-day result was never significant on its own.

The two retention flags are not a funnel: 3,599 players (21.4% of those retained at seven days) are flagged as retained at day 7 but not at day 1. The seven-day flag is therefore its own measure of coming back, not a stricter step of the one-day flag.

## The guardrail: rounds played

Rounds played is heavy-tailed, so the median leads and the mean is reported only to show how little it means: 52.5 against 51.3 rounds, with one player at 49,854. Median rounds were 17 and 16, and the 90th percentile 135 against 134. Players in the treatment arm did not play less; they left slightly more often.

![Rounds played by arm](charts/chart_03_rounds.png)

## Where the effect sits

Players split by how much they played, with the same test inside each slice:

| Slice | Players | Control | Treatment | Diff (pp) | 95% interval | p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0-4 rounds | 21,725 | 1.13% | 1.25% | +0.12 | [-0.17, +0.41] | 0.413 |
| 5-19 rounds | 27,044 | 4.58% | 4.30% | -0.28 | [-0.77, +0.22] | 0.271 |
| 20-49 rounds | 18,255 | 15.37% | 13.98% | -1.39 | [-2.42, -0.36] | 0.008 |
| 50+ rounds | 23,165 | 55.83% | 53.35% | -2.48 | [-3.77, -1.20] | 0.000 |

![The difference inside each slice](charts/chart_04_segments.png)

These are post-hoc slices of one experiment: a description of where the difference lives, not four independent findings.

## What it is worth

The file has no revenue column, so money comes from assumptions written in `value.py`:

| Assumption | Value |
| --- | ---: |
| New players a month who would see the change | 1,000,000 |
| Value of one player still playing on day 7 | $4.00 |
| Build and launch cost | $25,000 |
| Break-even lift | 0.05 points |

At the measured change the move costs about $32,805 a month against the current gate: roughly 8,201 players a month who would have stayed and now do not. Shipping it also carries the $25,000 build cost, so the first year nets $-418,662. On the same assumptions a change worth one point of retention would earn $40,000 a month and $455,000 in its first year.

![Monthly money against the size of the change](charts/chart_05_value.png)

## The call

**Do not ship**, because the whole interval is below zero, the change cost retention. The interval is [-1.33, -0.31] points and the break-even lift is 0.05 points, so every plausible value on that interval loses money at this scale. If the team still wants the extra levels, the change has to be tested differently: something that does not cost the seven-day return.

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

`output/summary.json` is the single source of every number here and in `report/ab_report.pdf`.

## Run it

```
pip install -r requirements.txt
python download_data.py
python analysis.py
python build_report.py
python build_readme.py
pytest -q
```

The PDF needs a local Chrome or Chromium; `build_report.py` looks for one and says so if it cannot find it.

## Data

Mobile Games A/B Testing with Cookie Cats (Tactile Entertainment), 90,189 players and 5 columns. Public page: https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats The file is not committed; `download_data.py` pulls it from the mirror it names.