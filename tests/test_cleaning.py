import pandas as pd
import pytest

import cleaning


def test_every_player_is_kept(cleaned):
    frame, log = cleaned
    assert log["rows_in"] == len(frame) == 90189


def test_no_duplicate_players(cleaned):
    frame, log = cleaned
    assert log["duplicate_userids"] == 0
    assert frame["userid"].is_unique


def test_only_the_two_arms_survive(cleaned):
    frame, _ = cleaned
    assert set(frame["version"]) == {cleaning.CONTROL, cleaning.TREATMENT}
    assert frame.groupby("version").size().min() > 40000


def test_retention_flags_are_binary(cleaned):
    frame, log = cleaned
    assert log["missing_retention_1"] == 0
    assert log["missing_retention_7"] == 0
    for metric in cleaning.METRICS:
        assert set(frame[metric].unique()) <= {0, 1}


def test_rounds_band_covers_everyone(cleaned):
    frame, _ = cleaned
    assert frame["rounds_band"].isna().sum() == 0
    assert set(frame["rounds_band"]) == {"0-4", "5-19", "20-49", "50+"}
    assert frame.groupby("rounds_band").size().sum() == len(frame)


def test_extreme_player_is_flagged_not_dropped(cleaned):
    frame, log = cleaned
    assert log["extreme_rounds"] == 1
    assert frame["sum_gamerounds"].max() == 49854


def test_quality_table_has_a_row_per_check(raw, cleaned):
    frame, log = cleaned
    table = cleaning.quality_table(raw, frame, log)
    assert len(table) == 8
    assert list(table.columns) == ["Check", "Raw file", "After cleaning"]
    assert not table.isna().any().any()
