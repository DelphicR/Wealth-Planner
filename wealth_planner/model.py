"""Deterministic monthly cash, investment, asset and debt projections."""
from copy import deepcopy
from datetime import date
import math

import pandas as pd


def default_plan():
    return {
        "currency": "AED", "start": date.today().replace(day=1).isoformat(),
        "cash": 0.0, "debt": 0.0, "increment": 0.0, "inflation": 0.0,
        "income": [{"name": "Salary", "monthly": 0.0}],
        "expenses": [{"name": "Living expenses", "monthly": 0.0}],
        "one_off": [], "investments": [], "assets": [],
        "scenario_increment": 5.0, "scenario_expense_change": 0.0,
        "city": "", "country": "AE", "inflation_source": "",
    }


def validate(plan):
    def finite(value, label, minimum=None, maximum=None):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"{label} must be finite.")
        if minimum is not None and number < minimum:
            raise ValueError(f"{label} must be at least {minimum}.")
        if maximum is not None and number > maximum:
            raise ValueError(f"{label} must be at most {maximum}.")
        return number

    date.fromisoformat(plan["start"])
    finite(plan["cash"], "Cash")
    finite(plan["debt"], "Debt", 0)
    finite(plan["inflation"], "Inflation", -99, 100)
    for field in ("increment", "scenario_increment"):
        finite(plan[field], field, -100, 100)
    finite(plan["scenario_expense_change"], "Expense change")
    for group in ("income", "expenses"):
        for row in plan[group]:
            finite(row["monthly"], group, 0)
    for row in plan["one_off"]:
        finite(row["amount"], "One-time amount", 0)
        month = finite(row["month"], "Expense month", 1, 120)
        if not month.is_integer():
            raise ValueError("Expense month must be a whole number.")
    for row in plan["investments"]:
        for field in ("opening", "monthly", "lump"):
            finite(row[field], field, 0)
        finite(row["return"], "Investment return", -100, 100)
        month = finite(row["month"], "Investment month", 1, 120)
        if not month.is_integer():
            raise ValueError("Investment month must be a whole number.")
    for row in plan["assets"]:
        finite(row["value"], "Asset value", 0)
        finite(row["growth"], "Asset growth", -100, 100)


def project(plan, years=10, scenario=False):
    validate(plan)
    if years not in (5, 10):
        raise ValueError("Choose a five- or ten-year projection.")
    plan = deepcopy(plan)
    cash = float(plan["cash"])
    income = sum(float(row["monthly"]) for row in plan["income"])
    expenses = sum(float(row["monthly"]) for row in plan["expenses"])
    if scenario:
        expenses = max(0, expenses + float(plan["scenario_expense_change"]))
    increment = float(plan["scenario_increment"] if scenario else plan["increment"]) / 100
    balances = [float(row["opening"]) for row in plan["investments"]]
    start = pd.Timestamp(plan["start"]).replace(day=1)
    rows = []
    for month in range(years * 12 + 1):
        earned = spent = bills = contributed = 0.0
        if month:
            earned = income * (1 + increment) ** ((month - 1) // 12)
            spent = expenses * (1 + float(plan["inflation"]) / 100) ** ((month - 1) / 12)
            bills = sum(float(row["amount"]) for row in plan["one_off"]
                        if (row["repeat"] and (month - int(row["month"])) % 12 == 0
                            and month >= int(row["month"])) or month == int(row["month"]))
            for index, row in enumerate(plan["investments"]):
                contribution = float(row["monthly"]) + (float(row["lump"]) if month == int(row["month"]) else 0)
                contributed += contribution
                balances[index] = balances[index] * (1 + float(row["return"]) / 100) ** (1 / 12) + contribution
            cash += earned - spent - bills - contributed
        investments = sum(balances)
        assets = sum(float(row["value"]) * (1 + float(row["growth"]) / 100) ** (month / 12)
                     for row in plan["assets"])
        net_worth = cash + investments + assets - float(plan["debt"])
        rows.append({
            "month": month, "date": start + pd.DateOffset(months=max(0, month - 1)),
            "income": earned, "expenses": spent, "one_off": bills, "contributions": contributed,
            "cash": cash, "investments": investments, "assets": assets,
            "debt": float(plan["debt"]), "net_worth": net_worth,
            "real_wealth": net_worth / (1 + float(plan["inflation"]) / 100) ** (month / 12),
        })
    return pd.DataFrame(rows)


def annual_projection(monthly):
    rows = []
    for year in range(1, (len(monthly) - 1) // 12 + 1):
        period = monthly.iloc[(year - 1) * 12 + 1:year * 12 + 1]
        final = period.iloc[-1]
        row = {"year": year}
        row.update({field: period[field].sum() for field in ("income", "expenses", "one_off", "contributions")})
        row.update({field: final[field] for field in ("cash", "investments", "assets", "debt", "net_worth", "real_wealth")})
        rows.append(row)
    return pd.DataFrame(rows)
