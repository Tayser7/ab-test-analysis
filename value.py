"""What the measured difference is worth, and where the decision turns.

The experiment moves a retention rate. Money only enters through assumptions
written here: how many players a month the change would touch, what one retained
player is worth, and what it costs to build and run the change.
"""

from __future__ import annotations

# New players a month who would see the change, an assumption about scale.
MONTHLY_PLAYERS = 1_000_000
# Value of one player who is still playing on day 7, over the months that follow.
# Deliberately low: this file has no revenue column at all.
VALUE_PER_RETAINED = 4.00
# One-off cost of building and shipping the change, and the monthly cost of the
# extra work it creates. Also assumptions.
BUILD_COST = 25_000.0
MONTHLY_COST = 0.0


def revenue_impact(lift_pp: float, monthly_players: int = MONTHLY_PLAYERS,
                   value_per_retained: float = VALUE_PER_RETAINED,
                   monthly_cost: float = MONTHLY_COST,
                   build_cost: float = BUILD_COST) -> dict:
    """Money moved by a retention change of `lift_pp` points.

    Monthly revenue is the run rate. The first year also carries the one-off
    build cost, so it is the line that answers "does this pay for itself".
    """
    extra_retained = monthly_players * (lift_pp / 100)
    revenue = extra_retained * value_per_retained
    monthly_net = revenue - monthly_cost
    return {
        "monthly_players": int(monthly_players),
        "lift_pp": round(lift_pp, 3),
        "extra_retained_players": round(extra_retained, 1),
        "monthly_revenue": round(revenue, 2),
        "monthly_net": round(monthly_net, 2),
        "first_year_net": round(monthly_net * 12 - build_cost, 2),
    }


def break_even_lift(build_cost: float = BUILD_COST, monthly_players: int = MONTHLY_PLAYERS,
                    value_per_retained: float = VALUE_PER_RETAINED,
                    months: float = 12) -> float:
    """The lift in points needed to earn back the build cost within a year."""
    revenue_per_point = monthly_players * value_per_retained / 100
    return float(build_cost / (revenue_per_point * months))


def decision(lift_pp: float, ci_low_pp: float, ci_high_pp: float,
             break_even_pp: float) -> dict:
    """Ship, do not ship, or keep testing, from the interval alone."""
    if ci_high_pp < 0:
        call = "do not ship"
        why = "the whole interval is below zero, the change cost retention"
    elif ci_low_pp > break_even_pp:
        call = "ship"
        why = "the whole interval is above the break-even lift"
    elif ci_low_pp > 0:
        call = "keep testing"
        why = "the change helps, but the interval still includes a lift too small to pay for itself"
    else:
        call = "keep testing"
        why = "the interval straddles zero, this sample cannot tell the two apart"
    return {
        "call": call,
        "why": why,
        "break_even_pp": round(break_even_pp, 3),
        "ci_low_pp": round(ci_low_pp, 3),
        "ci_high_pp": round(ci_high_pp, 3),
    }
