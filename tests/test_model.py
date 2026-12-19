import pytest
from wealth_planner.model import default_plan, project, annual_projection


def test_cash_contributions_and_net_worth():
    p = default_plan()
    p.update(cash=1000, debt=200, increment=10)
    p["income"] = [{"name":"Salary", "monthly":1000}]
    p["expenses"] = [{"name":"Bills", "monthly":500}]
    p["investments"] = [{"opening":100, "monthly":100, "lump":200, "month":2, "return":0}]
    p["one_off"] = [{"amount":50, "month":2, "repeat":False}]
    p["assets"] = [{"value":1000, "growth":-20}]
    result = project(p)
    assert result.iloc[2].cash == 1550
    assert result.iloc[2].investments == 500
    assert result.iloc[13].income == 1100
    assert result.iloc[14].one_off == 0
    assert result.iloc[12].assets == pytest.approx(800)
    assert result.iloc[0].net_worth == 1900
    assert len(annual_projection(result)) == 10


def test_inflation_and_repeated_bills():
    p = default_plan()
    p.update(cash=1000, inflation=10)
    p["one_off"] = [{"amount":50,"month":2,"repeat":True}]
    frame = project(p,5)
    assert frame.iloc[14].one_off == 50
    assert frame.iloc[12].real_wealth == pytest.approx(frame.iloc[12].net_worth/1.1)
    p["inflation"] = float("nan")
    with pytest.raises(ValueError):
        project(p)
