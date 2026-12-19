"""Streamlit entry point for Wealth Planner."""
from copy import deepcopy
import json
import os

import pandas as pd
import plotly.express as px
import streamlit as st

from wealth_planner import storage
from wealth_planner.inflation import lookup
from wealth_planner.model import default_plan, project, annual_projection, validate
from wealth_planner.statements import CATEGORIES, read_csv, normalize, classify_ai, investment_provider

st.set_page_config(page_title="Wealth Planner", page_icon="🌱", layout="wide")
if "plan" not in st.session_state:
    st.session_state.plan = default_plan()
plan = st.session_state.plan

st.title("Wealth Planner")
st.caption("Project 2 · Your income, spending and long-term wealth in one plan.")
with st.sidebar:
    st.subheader("Local profiles")
    profile = st.text_input("Profile name", "My plan")
    existing = storage.names()
    selected = st.selectbox("Saved plans", [""] + existing)
    if st.button("Load selected plan", disabled=not selected):
        st.session_state.plan = {**default_plan(), **storage.load(selected)}
        st.session_state.editor_version = st.session_state.get("editor_version", 0) + 1
        st.rerun()
    if st.button("Load sample plan"):
        sample = default_plan()
        sample.update(cash=10000, increment=3, inflation=3, scenario_increment=5)
        sample["income"] = [{"name": "Salary", "monthly": 9000}]
        sample["expenses"] = [{"name": "Living expenses", "monthly": 6000}]
        sample["investments"] = [{"name": "Index fund", "type": "Equities", "opening": 5000, "monthly": 500, "lump": 0, "month": 1, "return": 6}]
        st.session_state.plan = sample
        st.session_state.editor_version = st.session_state.get("editor_version", 0) + 1
        st.rerun()
    years = st.radio("Projection horizon", [5, 10], horizontal=True)
    plan["currency"] = st.selectbox("Currency", ["AED", "INR", "USD", "EUR", "GBP"], index=["AED", "INR", "USD", "EUR", "GBP"].index(plan["currency"]))
    st.caption("Use one currency throughout. Profiles share this local SQLite database.")

tabs = st.tabs(["Plan", "Projection", "Statements", "Assumptions"])
version = st.session_state.get("editor_version", 0)


def edit_table(field, columns, config=None):
    frame = pd.DataFrame(plan[field], columns=columns)
    for column in set(columns) - {"name", "type", "repeat"}:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").astype(float)
    if "repeat" in frame:
        frame["repeat"] = frame["repeat"].astype(bool)
    edited = st.data_editor(frame, num_rows="dynamic", column_config=config or {},
                            key=f"{field}_{version}", use_container_width=True)
    plan[field] = json.loads(edited.to_json(orient="records"))
    for row in plan[field]:
        for key, value in row.items():
            if value is None:
                row[key] = "" if key in ("name", "type") else False if key == "repeat" else 0


with tabs[0]:
    a, b, c = st.columns(3)
    plan["start"] = a.date_input("First plan month", pd.Timestamp(plan["start"]).date()).replace(day=1).isoformat()
    plan["cash"] = b.number_input("Opening cash balance", value=float(plan["cash"]))
    plan["debt"] = c.number_input("Outstanding debt", min_value=0.0, value=float(plan["debt"]))
    left, right = st.columns(2)
    with left:
        st.subheader("Monthly income")
        edit_table("income", ["name", "monthly"])
    with right:
        st.subheader("Monthly expenditure")
        edit_table("expenses", ["name", "monthly"])
    a, b, c = st.columns(3)
    plan["increment"] = a.number_input("Annual salary increment (%)", -100.0, 100.0, float(plan["increment"]))
    plan["city"] = b.text_input("City", plan["city"])
    plan["country"] = c.text_input("Country code", plan["country"])
    if st.button("Retrieve inflation"):
        try:
            rate, source, url = lookup(plan["city"], plan["country"])
            plan["inflation"] = rate
            plan["inflation_source"] = f"{source} · {url}"
            st.session_state[f"inflation_input_{version}"] = rate
        except Exception as error:
            st.error(f"Lookup unavailable. Enter a manual rate. {error}")
    plan["inflation"] = st.number_input("Annual inflation (%)", -99.0, 100.0, float(plan["inflation"]), key=f"inflation_input_{version}")
    st.caption(plan["inflation_source"] or "Manual assumption. City data is available for selected US metros. Other cities use a clearly labeled national fallback.")
    st.subheader("One-time and annual expenses")
    st.caption("Month is relative to the plan start. Repeat schedules the same bill every 12 months.")
    edit_table("one_off", ["name", "amount", "month", "repeat"])
    with st.expander("Investments · optional", expanded=bool(plan["investments"])):
        st.caption("Opening values are existing holdings. Monthly and lump-sum contributions are funded from cash.")
        edit_table("investments", ["name", "type", "opening", "monthly", "lump", "month", "return"],
                   {"type": st.column_config.SelectboxColumn(options=["Equities", "Bonds", "Fixed deposit"])})
    with st.expander("Real estate, vehicles and other assets", expanded=bool(plan["assets"])):
        st.caption("Use positive annual growth for property appreciation and negative growth for vehicle depreciation.")
        edit_table("assets", ["name", "type", "value", "growth"],
                   {"type": st.column_config.SelectboxColumn(options=["Real estate", "Vehicle", "Other"])})
    st.subheader("What-if scenario")
    a, b = st.columns(2)
    plan["scenario_increment"] = a.number_input("Scenario annual salary increment (%)", -100.0, 100.0, float(plan["scenario_increment"]))
    plan["scenario_expense_change"] = b.number_input("Monthly expense change", value=float(plan["scenario_expense_change"]))

try:
    validate(plan)
except (ValueError, TypeError, KeyError) as error:
    st.error(f"Review the plan inputs. {error}")
    st.stop()

with st.sidebar:
    if st.button("Save plan"):
        storage.save(profile, plan)
        st.success("Plan saved.")
    st.download_button("Export plan JSON", json.dumps(plan, indent=2), "wealth-plan.json", "application/json")

base = project(plan, years)
scenario = project(plan, years, scenario=True)
with tabs[1]:
    currency = plan["currency"]
    a, b, c = st.columns(3)
    a.metric("Current net worth", f"{currency} {base.iloc[0].net_worth:,.0f}")
    b.metric(f"Year {years} net worth", f"{currency} {base.iloc[-1].net_worth:,.0f}")
    c.metric("Scenario difference", f"{currency} {scenario.iloc[-1].net_worth-base.iloc[-1].net_worth:,.0f}")
    chart = pd.concat([base.assign(plan="Current"), scenario.assign(plan="What-if")])
    measure = st.selectbox("Chart measure", ["net_worth", "cash", "investments", "real_wealth"])
    st.plotly_chart(px.line(chart, x="month", y=measure, color="plan", color_discrete_sequence=["#237A57", "#B66C35"]), use_container_width=True)
    if min(base.cash.min(), scenario.cash.min()) < 0:
        st.warning("Cash falls below zero. The forecast shows the funding shortfall and assumes no borrowing interest.")
    chosen = st.radio("Table scenario", ["Current", "What-if"], horizontal=True)
    selected_projection = base if chosen == "Current" else scenario
    st.subheader("First 12 months")
    st.dataframe(selected_projection.iloc[1:13].drop(columns="month").set_index("date"), use_container_width=True)
    st.subheader(f"{years}-year annual projection")
    annual = annual_projection(selected_projection)
    st.dataframe(annual.set_index("year"), use_container_width=True)
    st.download_button("Download projection CSV", selected_projection.to_csv(index=False), "projection.csv", "text/csv")

with tabs[2]:
    st.subheader("Bank and credit card statements")
    st.caption("CSV exports supported. Map columns, review categories, and exclude transfers or overlapping rows. Uploaded statements remain in session memory.")
    files = st.file_uploader("Upload CSV statements", type=["csv"], accept_multiple_files=True)
    mapped = []
    for index, file in enumerate(files):
        with st.expander(file.name, expanded=True):
            try:
                frame = read_csv(file.getvalue())
                st.dataframe(frame.head(3), use_container_width=True)
                columns = list(frame.columns)
                date_col = st.selectbox("Date column", columns, key=f"date_{index}")
                description = st.selectbox("Description column", columns, key=f"description_{index}")
                debit = st.selectbox("Amount or debit column", columns, key=f"amount_{index}")
                signed = st.checkbox("Single signed amount column", key=f"signed_{index}")
                credit = None if signed else st.selectbox("Credit column (optional)", [""] + columns, key=f"credit_{index}")
                positive = st.checkbox("Positive amounts mean spending", key=f"positive_{index}")
                dayfirst = st.checkbox("Day before month in ambiguous dates", value=True, key=f"dayfirst_{index}")
                transactions, invalid = normalize(frame, date_col, description, debit, credit or None, signed, positive, dayfirst)
                mapped.append(transactions)
                if invalid:
                    st.warning(f"Skipped invalid rows {invalid[:20]}.")
            except Exception as error:
                st.error(str(error))
    if mapped:
        combined = pd.concat(mapped, ignore_index=True)
        st.caption("Matching rows are flagged for review. Identical purchases can be valid, so removal is optional.")
        remove = st.checkbox("Drop exact duplicate date, description and amount rows")
        duplicate = combined.duplicated(["date", "description", "spending"]).sum()
        st.write(f"{duplicate} exact duplicates found.")
        if remove:
            combined = combined.drop_duplicates(["date", "description", "spending"]).reset_index(drop=True)
        fingerprint = combined.to_json()
        if st.session_state.get("statement_fingerprint") != fingerprint:
            st.session_state.statement_fingerprint = fingerprint
            st.session_state.review = combined
            st.session_state.review_version = st.session_state.get("review_version", 0) + 1
        flagged = combined[combined.investment_flag.ne("")]
        if not flagged.empty:
            st.warning(f"{len(flagged)} bank debits may be investment contributions. Total {plan['currency']} {flagged.spending.sum():,.2f}. Review and confirm them below.")
            st.dataframe(flagged[["date", "description", "spending", "investment_flag"]], use_container_width=True)
        consent = st.checkbox("Allow sending merchant descriptions to OpenAI for category suggestions")
        model = st.text_input("OpenAI model", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
        if st.button("Suggest categories with AI", disabled=not consent):
            try:
                updated = st.session_state.review.copy()
                updated["category"] = classify_ai(updated.description.tolist(), model)
                st.session_state.review = updated
                st.session_state.review_version = st.session_state.get("review_version", 0) + 1
            except Exception:
                st.error("AI classification failed. Check API credentials and model access. Existing categories are retained.")
        review = st.data_editor(st.session_state.review,
                                disabled=["date", "description", "spending", "investment_flag"],
                                column_config={
                                    "category": st.column_config.SelectboxColumn(options=CATEGORIES, required=True),
                                    "investment_flag": st.column_config.TextColumn("Review flag"),
                                    "investment_confirmed": st.column_config.CheckboxColumn("Confirm investment", required=True),
                                },
                                key=f"review_{st.session_state.get('review_version',0)}", use_container_width=True)
        st.caption("Confirm flagged investment debits to count them as contributions. Pending investment rows stay out of totals. For an ordinary expense, change its category. Use Include to exclude a transaction.")
        st.session_state.review = review
        investment_rows = review[review.include & review.category.eq("Investments") & review.investment_confirmed].copy()
        if not investment_rows.empty:
            st.subheader("Investment contributions and withdrawals")
            st.caption("Positive amounts are money invested. Negative amounts are withdrawals or distributions. Review provider matches before using these totals.")
            investment_rows["provider"] = investment_rows.description.map(investment_provider).replace("", "Other investment")
            investment_rows["period"] = pd.to_datetime(investment_rows.date).dt.to_period("M").astype(str)
            contributions = investment_rows.groupby("period").spending.sum().rename("actual_investment")
            planned_investments = base.iloc[1:].copy()
            planned_investments["period"] = planned_investments.date.dt.to_period("M").astype(str)
            investment_comparison = planned_investments.set_index("period")[["contributions"]].join(contributions, how="right")
            investment_comparison["difference"] = investment_comparison.actual_investment - investment_comparison.contributions
            st.dataframe(investment_comparison, use_container_width=True)
            st.dataframe(investment_rows.groupby("provider").spending.sum().rename("net_invested"))
        included = review[review.include & ~review.category.eq("Investments")].copy()
        if not included.empty:
            included["period"] = pd.to_datetime(included.date).dt.to_period("M").astype(str)
            actual = included.groupby("period").spending.sum()
            planned = base.iloc[1:].copy()
            planned["period"] = planned.date.dt.to_period("M").astype(str)
            planned["planned"] = planned.expenses + planned.one_off
            comparison = planned.set_index("period")[["planned"]].join(actual.rename("actual"), how="right")
            comparison["difference"] = comparison.actual - comparison.planned
            st.subheader("Monthly plan versus actual")
            st.dataframe(comparison, use_container_width=True)
            annual_actual = included.assign(year=pd.to_datetime(included.date).dt.year).groupby("year").spending.sum()
            st.write("Annual spending · imported transactions only")
            st.dataframe(annual_actual)
            st.plotly_chart(px.bar(included.groupby("category", as_index=False).spending.sum(), x="category", y="spending"), use_container_width=True)
        st.download_button("Export reviewed transactions", review.to_csv(index=False), "reviewed-transactions.csv", "text/csv")
with tabs[3]:
    st.markdown("""
- Salary increments start in month 13 and compound annually.
- Inflation increases recurring expenditure monthly and discounts net worth into today's money.
- Annual expenses repeat only when selected. Their amounts remain fixed.
- Investment returns compound monthly. Contributions arrive at month end. Opening holdings are additional to opening cash.
- Real estate and vehicles use the growth rates you enter. Depreciation reduces asset value without reducing cash.
- Outstanding debt stays constant. Include loan repayments in expenditure, and adjust debt manually.
- Forecasts exclude tax, fees and borrowing interest. Expected returns are assumptions.
- SQLite profiles are for a local, single-user deployment. Uploaded statements are processed by this Python server.
- AI classification requires OPENAI_API_KEY in the server environment and explicit consent. Only descriptions are sent.
""")
