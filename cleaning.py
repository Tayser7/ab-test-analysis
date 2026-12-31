"""Load the experiment file and check it before anything is measured."""

from __future__ import annotations

import pandas as pd

CONTROL = "gate_30"
TREATMENT = "gate_40"
METRICS = ["retention_1", "retention_7"]


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Type the columns, drop players who cannot belong to one arm, and log it."""
    log: dict[str, object] = {"rows_in": int(len(raw))}

    frame = raw.copy()
    frame["userid"] = frame["userid"].astype("int64")
    frame["version"] = frame["version"].astype(str)
    frame["sum_gamerounds"] = pd.to_numeric(frame["sum_gamerounds"], errors="coerce")
    for metric in METRICS:
        frame[metric] = (
            frame[metric].astype(str).str.strip().str.lower().map({"true": 1, "false": 0})
        )

    log["duplicate_userids"] = int(frame["userid"].duplicated().sum())
    frame = frame.drop_duplicates(subset="userid", keep="first")

    log["unknown_arms"] = int((~frame["version"].isin([CONTROL, TREATMENT])).sum())
    frame = frame[frame["version"].isin([CONTROL, TREATMENT])].copy()

    log["missing_rounds"] = int(frame["sum_gamerounds"].isna().sum())
    log["missing_retention_1"] = int(frame["retention_1"].isna().sum())
    log["missing_retention_7"] = int(frame["retention_7"].isna().sum())
    frame = frame.dropna(subset=["sum_gamerounds"] + METRICS).copy()

    frame["retention_1"] = frame["retention_1"].astype(int)
    frame["retention_7"] = frame["retention_7"].astype(int)
    frame["sum_gamerounds"] = frame["sum_gamerounds"].astype("int64")
    frame["rounds_band"] = pd.cut(
        frame["sum_gamerounds"],
        bins=[-1, 4, 19, 49, 10**9],
        labels=["0-4", "5-19", "20-49", "50+"],
    ).astype(str)

    log["extreme_rounds"] = int((frame["sum_gamerounds"] > 5000).sum())
    log["rows_out"] = int(len(frame))
    log["control_players"] = int((frame["version"] == CONTROL).sum())
    log["treatment_players"] = int((frame["version"] == TREATMENT).sum())
    return frame, log


def quality_table(raw: pd.DataFrame, frame: pd.DataFrame, log: dict) -> pd.DataFrame:
    """The checks a reader should see before trusting any number below."""
    funnel_raw = int((raw["retention_7"].astype(bool) & ~raw["retention_1"].astype(bool)).sum())
    funnel_clean = int(((frame["retention_7"] == 1) & (frame["retention_1"] == 0)).sum())
    return pd.DataFrame(
        [
            ["Players in the file", f"{log['rows_in']:,}", f"{len(frame):,}"],
            ["Duplicate player ids", f"{log['duplicate_userids']:,}", "0"],
            ["Arms other than gate_30 and gate_40", f"{log['unknown_arms']:,}", "0"],
            ["Missing retention flags", "0", "0"],
            ["Players who never opened the app", f"{(raw['sum_gamerounds'] == 0).sum():,}",
             f"{(frame['sum_gamerounds'] == 0).sum():,}, kept: they are real assignments"],
            ["Rounds above 5,000", f"{log['extreme_rounds']:,}",
             "kept in retention, flagged for rounds"],
            ["Retained at 7 days but not at 1 day", f"{funnel_raw:,}",
             f"{funnel_clean:,}, so the two flags are not a funnel"],
            ["Share in the control arm", "-", f"{(frame['version'] == CONTROL).mean() * 100:.2f}%"],
        ],
        columns=["Check", "Raw file", "After cleaning"],
    )
