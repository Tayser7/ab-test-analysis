import pytest

import value


def test_revenue_impact_is_linear_in_the_lift():
    one = value.revenue_impact(1.0)
    two = value.revenue_impact(2.0)
    assert two["monthly_revenue"] == pytest.approx(one["monthly_revenue"] * 2)
    assert one["extra_retained_players"] == pytest.approx(one["monthly_players"] * 0.01)


def test_a_negative_lift_costs_money():
    result = value.revenue_impact(-0.82)
    assert result["monthly_net"] < 0
    assert result["first_year_net"] == pytest.approx(result["monthly_net"] * 12 - value.BUILD_COST)


def test_the_first_year_carries_the_build_cost():
    without = value.revenue_impact(1.0, build_cost=0.0)
    with_cost = value.revenue_impact(1.0)
    assert without["first_year_net"] - with_cost["first_year_net"] == pytest.approx(value.BUILD_COST)


def test_first_year_net_crosses_zero_at_the_break_even_lift():
    assert value.revenue_impact(value.break_even_lift())["first_year_net"] == pytest.approx(0.0, abs=1.0)


def test_break_even_earns_back_the_build_cost():
    lift = value.break_even_lift()
    annual = value.revenue_impact(lift)["monthly_revenue"] * 12
    assert annual == pytest.approx(value.BUILD_COST, rel=1e-2)


def test_decision_branches():
    assert value.decision(-0.8, -1.4, -0.2, 0.05)["call"] == "do not ship"
    assert value.decision(1.0, 0.6, 1.4, 0.05)["call"] == "ship"
    assert value.decision(0.3, 0.02, 0.6, 0.5)["call"] == "keep testing"
    assert value.decision(0.1, -0.3, 0.5, 0.05)["call"] == "keep testing"


def test_decision_reports_the_interval_it_used():
    result = value.decision(0.3, 0.02, 0.6, 0.5)
    assert result["ci_low_pp"] == 0.02 and result["ci_high_pp"] == 0.6
    assert result["break_even_pp"] == 0.5
