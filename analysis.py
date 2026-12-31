"""Run the readout: clean, test, price, draw. Writes output/summary.json and charts."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import cleaning
import experiment
import value

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "cookie_cats.csv"
CHARTS = ROOT / "charts"
OUTPUT = ROOT / "output"

CONTROL, TREATMENT = cleaning.CONTROL, cleaning.TREATMENT
INK, GOLD, GREY, RED = "#1f2a37", "#B8860B", "#9ca3af", "#9f3a38"

plt.rcParams.update({
    "figure.dpi": 200,
    "font.size": 9,
    "axes.edgecolor": "#d1d5db",
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": "#4b5563",
    "ytick.color": "#4b5563",
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def save(fig, name: str) -> Path:
    path = CHARTS / name
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def chart_retention(arms: dict) -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    labels = ["came back after 1 day", "came back after 7 days"]
    keys = ["retention_1", "retention_7"]
    width = 0.34
    x = np.arange(len(keys))
    for offset, arm, colour, name in (
        (-width / 2, CONTROL, GOLD, "gate at level 30"),
        (width / 2, TREATMENT, "#5b6b7d", "gate at level 40"),
    ):
        rates = [arms[arm][k]["rate"] * 100 for k in keys]
        errors = [arms[arm][k]["se"] * 196 for k in keys]
        ax.bar(x + offset, rates, width, yerr=errors, capsize=3, color=colour, label=name)
        for xi, rate in zip(x + offset, rates):
            ax.text(xi, rate + 1.4, f"{rate:.2f}%", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("share of players")
    ax.set_ylim(0, 56)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.set_title("Retention by arm, with 95% intervals", loc="left", fontsize=10, color=INK)
    return save(fig, "chart_01_retention.png")


def chart_difference(tests: dict) -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    keys = ["retention_1", "retention_7"]
    labels = ["1-day retention", "7-day retention"]
    y = np.arange(len(keys))
    for i, key in enumerate(keys):
        t = tests[key]
        colour = RED if t["significant"] else GREY
        ax.plot([t["ci_low_pp"], t["ci_high_pp"]], [i, i], color=colour, lw=2.4, solid_capstyle="round")
        ax.plot(t["diff_pp"], i, "o", color=colour, ms=7)
        label = f'{t["diff_pp"]:+.2f} pp  (p={t["p_value"]:.4f})'
        if t["diff_pp"] < 0:
            ax.text(t["ci_low_pp"] - 0.06, i, label, va="center", ha="right", fontsize=8, color=INK)
        else:
            ax.text(t["ci_high_pp"] + 0.06, i, label, va="center", ha="left", fontsize=8, color=INK)
    ax.axvline(0, color=INK, lw=1, ls=(0, (4, 3)))
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("change from moving the gate (percentage points)")
    ax.set_xlim(min(t["ci_low_pp"] for t in tests.values()) - 1.0,
                max(t["ci_high_pp"] for t in tests.values()) + 0.3)
    ax.set_title("The change lowered both metrics; only the 7-day drop is clear of zero",
                 loc="left", fontsize=10)
    return save(fig, "chart_02_difference.png")


def chart_rounds(frame: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for arm, colour, name in ((CONTROL, GOLD, "gate at level 30"), (TREATMENT, "#5b6b7d", "gate at level 40")):
        values = frame.loc[frame["version"] == arm, "sum_gamerounds"].clip(upper=200)
        ax.hist(values, bins=60, histtype="step", lw=1.6, color=colour, label=name, density=True)
    ax.set_xlabel("rounds played in the first 14 days (capped at 200)")
    ax.set_ylabel("share of players")
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("Rounds played: the two arms sit on top of each other", loc="left", fontsize=10)
    return save(fig, "chart_03_rounds.png")


def chart_segments(segments: pd.DataFrame, metric_label: str) -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    y = np.arange(len(segments))[::-1]
    for yi, (_, row) in zip(y, segments.iterrows()):
        colour = RED if row["ci_high_pp"] < 0 else (GOLD if row["ci_low_pp"] > 0 else GREY)
        ax.plot([row["ci_low_pp"], row["ci_high_pp"]], [yi, yi], color=colour, lw=2.2, solid_capstyle="round")
        ax.plot(row["diff_pp"], yi, "o", color=colour, ms=6)
        ax.text(row["ci_high_pp"] + 0.1, yi, f'{row["players"]:,} players', va="center", fontsize=7.5, color="#6b7280")
    ax.axvline(0, color=INK, lw=1, ls=(0, (4, 3)))
    ax.set_yticks(y)
    ax.set_yticklabels([f'{row["rounds_band"]} rounds' for _, row in segments.iterrows()])
    ax.set_xlabel(f"change in {metric_label} (percentage points)")
    ax.set_title("Inside each slice of players, the same small negative difference",
                 loc="left", fontsize=10)
    return save(fig, "chart_04_segments.png")


def chart_value(observed_pp: float, break_even_pp: float) -> Path:
    lifts = np.linspace(-1.2, 1.2, 241)
    year = [value.revenue_impact(l)["first_year_net"] for l in lifts]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.plot(lifts, year, color=INK, lw=1.8)
    ax.axhline(0, color=GREY, lw=1)
    ax.axvline(break_even_pp, color=GOLD, lw=1.4, ls=(0, (4, 3)))
    ax.axvline(observed_pp, color=RED, lw=1.4)
    ax.annotate(f"measured {observed_pp:+.2f} pp",
                xy=(observed_pp, 0), xytext=(observed_pp + 0.06, min(year) * 0.75),
                fontsize=8, color=RED)
    ax.annotate(f"break-even {break_even_pp:.2f} pp",
                xy=(break_even_pp, 0), xytext=(break_even_pp + 0.08, max(year) * 0.72),
                fontsize=8, color=GOLD)
    ax.set_xlabel("change in 7-day retention (percentage points)")
    ax.set_ylabel("first-year net, dollars")
    ax.set_title("First-year money against the size of the change", loc="left", fontsize=10)
    return save(fig, "chart_05_value.png")


def arm_summary(frame: pd.DataFrame) -> dict:
    arms = {}
    for arm in (CONTROL, TREATMENT):
        subset = frame[frame["version"] == arm]
        block = {"players": int(len(subset))}
        for metric in cleaning.METRICS:
            rate = float(subset[metric].mean())
            block[metric] = {
                "successes": int(subset[metric].sum()),
                "rate": rate,
                "se": float(np.sqrt(rate * (1 - rate) / len(subset))),
            }
        arms[arm] = block
    return arms


def main() -> None:
    CHARTS.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)

    raw = pd.read_csv(DATA)
    frame, log = cleaning.clean(raw)
    quality = cleaning.quality_table(raw, frame, log)
    arms = arm_summary(frame)

    tests = {
        metric: experiment.two_proportion(
            arms[CONTROL][metric]["successes"], arms[CONTROL]["players"],
            arms[TREATMENT][metric]["successes"], arms[TREATMENT]["players"],
        )
        for metric in cleaning.METRICS
    }
    srm = experiment.sample_ratio_mismatch(arms[CONTROL]["players"], arms[TREATMENT]["players"])
    balanced_n = min(arms[CONTROL]["players"], arms[TREATMENT]["players"])
    se_balanced = np.sqrt(
        arms[CONTROL]["retention_7"]["rate"] * (1 - arms[CONTROL]["retention_7"]["rate"]) / balanced_n
        + arms[TREATMENT]["retention_7"]["rate"] * (1 - arms[TREATMENT]["retention_7"]["rate"]) / balanced_n
    )
    se_actual = np.sqrt(
        arms[CONTROL]["retention_7"]["se"] ** 2 + arms[TREATMENT]["retention_7"]["se"] ** 2
    )
    srm["se_if_balanced_pp"] = float(se_balanced * 100)
    srm["se_actual_pp"] = float(se_actual * 100)
    srm["se_change_pct"] = float((se_balanced - se_actual) / se_actual * 100)
    n_per_arm = min(arms[CONTROL]["players"], arms[TREATMENT]["players"])
    mde = experiment.minimum_detectable_effect(arms[CONTROL]["retention_7"]["rate"], n_per_arm)
    needed = experiment.sample_size_for(arms[CONTROL]["retention_7"]["rate"], 0.01)

    segments = experiment.segment_table(frame, "retention_7", "rounds_band", CONTROL, TREATMENT)
    band_order = ["0-4", "5-19", "20-49", "50+"]
    segments = segments.set_index("rounds_band").loc[band_order].reset_index()
    rounds = experiment.rounds_summary(frame, CONTROL, TREATMENT)
    funnel_breaks = int(((frame["retention_7"] == 1) & (frame["retention_1"] == 0)).sum())

    break_even = value.break_even_lift()
    observed = tests["retention_7"]["diff_pp"]
    impact = value.revenue_impact(observed)
    upside = value.revenue_impact(1.0)
    call = value.decision(observed, tests["retention_7"]["ci_low_pp"],
                          tests["retention_7"]["ci_high_pp"], break_even)

    summary = {
        "source": {
            "name": "Mobile Games A/B Testing with Cookie Cats (Tactile Entertainment)",
            "url": "https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats",
            "mirror": "https://raw.githubusercontent.com/yfsui/Mobile-Games-AB-Testing-Project/master/cookie_cats.csv",
            "players": int(len(frame)),
            "columns": int(raw.shape[1]),
        },
        "cleaning_log": log,
        "quality_table": quality.to_dict(orient="records"),
        "arms": arms,
        "tests": tests,
        "srm": srm,
        "power": {
            "n_per_arm": int(n_per_arm),
            "mde_pp": mde * 100,
            "players_per_arm_for_1pp": int(needed),
        },
        "funnel": {
            "retained_7_without_1": funnel_breaks,
            "share_of_7_pct": funnel_breaks / int(frame["retention_7"].sum()) * 100,
        },
        "multiplicity": {
            "tests_run": 2,
            "bonferroni_alpha": 0.025,
            "still_significant": bool(tests["retention_7"]["p_value"] < 0.025),
        },
        "segments": segments.to_dict(orient="records"),
        "rounds": rounds,
        "value": {
            "assumptions": {
                "monthly_players": value.MONTHLY_PLAYERS,
                "value_per_retained": value.VALUE_PER_RETAINED,
                "build_cost": value.BUILD_COST,
                "monthly_cost": value.MONTHLY_COST,
            },
            "at_measured_lift": impact,
            "at_plus_one_point": upside,
            "break_even_pp": break_even,
        },
        "decision": call,
    }
    (OUTPUT / "summary.json").write_text(json.dumps(summary, indent=1))

    pd.DataFrame([{"metric": m, **tests[m]} for m in cleaning.METRICS]).to_csv(
        OUTPUT / "tests.csv", index=False)
    segments.to_csv(OUTPUT / "segments.csv", index=False)
    quality.to_csv(OUTPUT / "quality_checks.csv", index=False)

    chart_retention(arms)
    chart_difference(tests)
    chart_rounds(frame)
    chart_segments(segments, "7-day retention")
    chart_value(observed, break_even)

    print(f"players {len(frame):,}  control {arms[CONTROL]['players']:,}  treatment {arms[TREATMENT]['players']:,}")
    print(f"retention_7 {arms[CONTROL]['retention_7']['rate']*100:.2f}% vs {arms[TREATMENT]['retention_7']['rate']*100:.2f}%  "
          f"diff {observed:+.2f} pp  p={tests['retention_7']['p_value']:.4f}")
    print(f"mde {mde*100:.2f} pp  break-even {break_even:.3f} pp  decision: {call['call']}")
    print(f"monthly money at measured lift ${impact['monthly_net']:,.0f}")
    print(f"charts -> {CHARTS}")


if __name__ == "__main__":
    main()
