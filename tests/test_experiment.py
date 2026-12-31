import math

import pandas as pd
import pytest

import experiment


def test_two_proportions_by_hand():
    result = experiment.two_proportion(100, 1000, 120, 1000)
    assert result["control_rate"] == pytest.approx(0.10)
    assert result["diff_pp"] == pytest.approx(2.0)
    se = math.sqrt(0.1 * 0.9 / 1000 + 0.12 * 0.88 / 1000)
    assert result["z"] == pytest.approx(0.02 / se)
    assert result["ci_low_pp"] < result["diff_pp"] < result["ci_high_pp"]


def test_a_clear_difference_is_significant():
    small = experiment.two_proportion(190, 1000, 230, 1000)
    assert small["significant"]
    assert small["p_value"] < 0.05


def test_the_same_difference_in_a_small_sample_is_not():
    result = experiment.two_proportion(19, 100, 22, 100)
    assert not result["significant"]


def test_interval_widens_as_the_sample_shrinks():
    wide = experiment.two_proportion(190, 1000, 220, 1000)
    narrow = experiment.two_proportion(19000, 100000, 22000, 100000)
    assert (narrow["ci_high_pp"] - narrow["ci_low_pp"]) < (wide["ci_high_pp"] - wide["ci_low_pp"])


def test_sample_ratio_mismatch_flags_an_uneven_split():
    even = experiment.sample_ratio_mismatch(45000, 45000)
    uneven = experiment.sample_ratio_mismatch(40000, 50000)
    assert not even["mismatch"] and even["p_value"] > 0.05
    assert uneven["mismatch"] and uneven["p_value"] < 0.001


def test_mde_falls_as_the_sample_grows():
    small = experiment.minimum_detectable_effect(0.19, 10000)
    large = experiment.minimum_detectable_effect(0.19, 40000)
    assert large < small
    assert large == pytest.approx(small / 2, rel=0.01)


def test_sample_size_and_mde_agree():
    needed = experiment.sample_size_for(0.19, 0.01)
    assert experiment.minimum_detectable_effect(0.19, needed) <= 0.01 + 1e-9


def test_segment_table_has_one_row_per_slice(cleaned):
    frame, _ = cleaned
    table = experiment.segment_table(frame, "retention_7", "rounds_band", "gate_30", "gate_40")
    assert len(table) == 4
    assert table["players"].sum() == len(frame)
    assert set(table.columns) >= {"rounds_band", "diff_pp", "ci_low_pp", "ci_high_pp", "p_value"}


def test_rounds_summary_uses_the_median_not_the_mean(cleaned):
    frame, _ = cleaned
    result = experiment.rounds_summary(frame, "gate_30", "gate_40")
    assert result["control"]["max"] == 49854
    assert result["control"]["median"] < result["control"]["mean"]
    assert result["control"]["players"] + result["treatment"]["players"] == len(frame)
