"""The statistics of the readout: two rates, one difference, and how sure we are.

Every function takes counts, never a rate that has already been rounded, and
returns the numbers a decision needs: the difference, its interval, the p-value,
the smallest effect this sample could have caught, and the sample a smaller
effect would need.
"""

from __future__ import annotations

import math

import pandas as pd
from scipy import stats

ALPHA = 0.05
POWER = 0.80


def two_proportion(control_success: int, control_n: int,
                   treatment_success: int, treatment_n: int,
                   alpha: float = ALPHA) -> dict:
    """Difference in rates (treatment minus control) with a Wald interval."""
    p_control = control_success / control_n
    p_treatment = treatment_success / treatment_n
    diff = p_treatment - p_control
    se = math.sqrt(
        p_control * (1 - p_control) / control_n
        + p_treatment * (1 - p_treatment) / treatment_n
    )
    z_crit = float(stats.norm.ppf(1 - alpha / 2))
    z = diff / se if se else float("nan")
    p_value = float(2 * (1 - stats.norm.cdf(abs(z)))) if se else float("nan")
    return {
        "control_rate": p_control,
        "treatment_rate": p_treatment,
        "control_success": int(control_success),
        "control_n": int(control_n),
        "treatment_success": int(treatment_success),
        "treatment_n": int(treatment_n),
        "diff_pp": diff * 100,
        "ci_low_pp": (diff - z_crit * se) * 100,
        "ci_high_pp": (diff + z_crit * se) * 100,
        "relative_pct": diff / p_control * 100 if p_control else float("nan"),
        "z": z,
        "p_value": p_value,
        "significant": bool(p_value < alpha),
    }


def sample_ratio_mismatch(control_n: int, treatment_n: int) -> dict:
    """Did the randomiser actually split the traffic the way it was meant to?"""
    total = control_n + treatment_n
    expected = total / 2
    chi2 = (control_n - expected) ** 2 / expected + (treatment_n - expected) ** 2 / expected
    p_value = float(1 - stats.chi2.cdf(chi2, df=1))
    return {
        "control_n": int(control_n),
        "treatment_n": int(treatment_n),
        "control_share_pct": control_n / total * 100,
        "chi2": float(chi2),
        "p_value": p_value,
        "mismatch": bool(p_value < 0.001),
    }


def minimum_detectable_effect(baseline_rate: float, n_per_arm: int,
                              alpha: float = ALPHA, power: float = POWER) -> float:
    """The smallest absolute change this sample size could catch, in points."""
    z_alpha = float(stats.norm.ppf(1 - alpha / 2))
    z_beta = float(stats.norm.ppf(power))
    se = math.sqrt(2 * baseline_rate * (1 - baseline_rate) / n_per_arm)
    return (z_alpha + z_beta) * se


def sample_size_for(baseline_rate: float, effect: float,
                    alpha: float = ALPHA, power: float = POWER) -> int:
    """Players needed per arm to catch an effect of that size."""
    z_alpha = float(stats.norm.ppf(1 - alpha / 2))
    z_beta = float(stats.norm.ppf(power))
    variance = baseline_rate * (1 - baseline_rate)
    return math.ceil(2 * (z_alpha + z_beta) ** 2 * variance / effect ** 2)


def segment_table(frame: pd.DataFrame, metric: str, by: str,
                  control: str, treatment: str) -> pd.DataFrame:
    """The same test inside each slice, with the slice sizes kept visible."""
    rows = []
    for name, group in frame.groupby(by, observed=True):
        arms = group.groupby("version")[metric].agg(["sum", "size"])
        if control not in arms.index or treatment not in arms.index:
            continue
        result = two_proportion(
            int(arms.loc[control, "sum"]), int(arms.loc[control, "size"]),
            int(arms.loc[treatment, "sum"]), int(arms.loc[treatment, "size"]),
        )
        rows.append({
            by: str(name),
            "players": int(len(group)),
            "control_rate_pct": round(result["control_rate"] * 100, 2),
            "treatment_rate_pct": round(result["treatment_rate"] * 100, 2),
            "diff_pp": round(result["diff_pp"], 2),
            "ci_low_pp": round(result["ci_low_pp"], 2),
            "ci_high_pp": round(result["ci_high_pp"], 2),
            "p_value": round(result["p_value"], 4),
        })
    return pd.DataFrame(rows)


def rounds_summary(frame: pd.DataFrame, control: str, treatment: str) -> dict:
    """Rounds played is the heavy-tailed guardrail metric, so report it carefully."""
    def block(arm: str) -> dict:
        values = frame.loc[frame["version"] == arm, "sum_gamerounds"]
        return {
            "players": int(len(values)),
            "mean": float(values.mean()),
            "median": float(values.median()),
            "p90": float(values.quantile(0.9)),
            "max": int(values.max()),
            "share_zero_pct": float((values == 0).mean() * 100),
        }

    control_block = block(control)
    treatment_block = block(treatment)
    return {
        "control": control_block,
        "treatment": treatment_block,
        "median_diff": treatment_block["median"] - control_block["median"],
        "mean_diff_pct": (treatment_block["mean"] / control_block["mean"] - 1) * 100,
    }
