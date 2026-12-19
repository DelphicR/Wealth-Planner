# Wealth Planner
**Project 2 — Personal Finance & Wealth Planner**

A Python application for modeling household cash flow and long-term net worth. Built with Streamlit, SQLite and Plotly, with optional OpenAI transaction classification.

## Run locally
Requires Python 3.11 or newer.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Use **Load sample plan** to explore the application without personal data. Save a named profile to persist it in SQLite. The default database is `data/wealth.db`; override with `WEALTH_DB`.

## Features
- Editable monthly income and spending
- Annual salary increments and expense what-if scenarios
- Metropolitan inflation for New York, Los Angeles and Chicago, retrieved from BLS
- Explicit World Bank national fallback for other cities and a manual inflation override
- One-time bills in any month, with optional annual recurrence
- Equities, bonds and fixed deposits, including opening holdings, monthly contributions, lump sums and expected annual returns
- Property appreciation, vehicle depreciation and outstanding debt
- Nominal and inflation-adjusted net worth over five or ten years
- Bank/card CSV import with explicit column mapping, rule-based category suggestions, editable inclusion and optional AI classification
- Monthly plan/actual comparisons, annual imported spending totals, and CSV exports
- SQLite profiles, automated financial regression tests and GitHub Actions

## Model conventions
Month 1 is the first selected calendar month. Opening cash and existing investments are separate values. Salary increments begin in month 13. The scenario replaces the base salary increment and adds its expense change from month 1.

Recurring expenses rise monthly at the entered inflation rate. The same rate discounts nominal net worth into today's money. One-time bills keep their entered amounts. Each recurring annual bill repeats 12 months after its first occurrence.

Investment returns compound at `(1 + annual_return) ** (1/12)`. Contributions arrive at month end and are deducted from cash. Fixed assets grow or depreciate from their opening values. Debt remains constant. Net worth equals cash + investments + fixed assets − debt.

Negative cash represents a funding shortfall. There is no automatic borrowing or interest, tax, fee or loan amortization calculation. Expected returns and appreciation are user assumptions, not forecasts supplied by the app.

## Statement workflow
1. Export each bank/card statement as CSV. A sample is in `sample_data/statement.csv`.
2. Map its date, description and debit/amount columns. Select a credit column when present.
3. For signed amounts, choose whether positive numbers mean spending. For separate debit/credit columns the app subtracts credits.
4. Set date order for ambiguous dates. Invalid rows are reported.
5. Review categories and inclusion. Card repayments and common own-account transfers are suggested exclusions. Refunds reduce spending.
6. Optionally remove exact duplicates. Review overlapping exports manually.
7. Compare imported calendar months with matching months of the base plan.

Uploaded rows stay in Streamlit session memory and are not written to SQLite. Included transactions outside the projection show no matching planned amount. Annual actual totals reflect only imported records and may cover incomplete years. Supported uploads are CSV exports. PDF, scanned statements and spreadsheet formats need conversion.

## Optional AI classification
Set `OPENAI_API_KEY` in the server environment. Optionally set `OPENAI_MODEL`; the default is `gpt-4o-mini`. In the Statements tab, select consent and press **Suggest categories with AI**. API charges may apply.

Only description strings are submitted, in batches of 50. Descriptions can contain personal details, so review them first. Suggestions must match the category list and remain editable. With no API key the rule-based categories and manual editing work normally.

## Persistence and deployment
This version is a local, single-user portfolio application. A hosted instance processes statements on its Python server. SQLite profiles share one database and have no user authentication or isolation. Use a private deployment with a persistent disk for personal use. A commercial multi-user release needs authentication, per-user authorization, encrypted backups, retention controls, deployment monitoring and a reviewed data handling policy.

The earlier Monthly Margin Site remains a separate application. This repository is its Python successor.

## Development
```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Structure:
- `app.py` — Streamlit UI and Plotly charts
- `wealth_planner/model.py` — validated monthly projection engine
- `wealth_planner/statements.py` — statement parsing and classification
- `wealth_planner/inflation.py` — sourced inflation lookup
- `wealth_planner/storage.py` — atomic SQLite persistence
- `tests/` — model, import, persistence and app-entry checks

## Publish to GitHub
After authenticating your own GitHub account, run these commands from this folder:
```bash
git init
git add .
git commit -m "Build Wealth Planner finance app"
gh auth login
gh repo create wealth-planner --private --source=. --push
```

Choose public visibility when you are ready to share it as a portfolio project. The repository excludes databases, API credentials and personal statements. Use synthetic data in screenshots and examples.

## Sources
- [BLS metropolitan CPI](https://www.bls.gov/cpi/)
- [World Bank annual consumer price inflation](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG)
- [Streamlit documentation](https://docs.streamlit.io/)

AI assisted implementation. Review the calculations, adapt the assumptions and develop further features as part of your portfolio.

## Investment transaction detection
Statement descriptions matching eToro, National Bonds, Interactive Brokers / IBKR,
Sarwa or StashAway are suggested as Investments before ordinary merchant rules.
Matching is case-insensitive and supports common punctuation in provider names.
AI suggestions retain these known provider matches.

Included investment rows appear in a separate monthly planned-contribution comparison
and provider totals. They are excluded from expenditure totals. Positive amounts mean
contributions and negative amounts mean withdrawals or distributions. Review these
suggestions, especially payouts and fees. A bank transfer identifies the provider,
but does not establish which assets were purchased or their current market value.
Statement imports do not automatically change projected investment holdings.

Provider-matched bank debits now display a **Potential investment** flag and an alert
in the upload section. Tick **Confirm investment** in the review table to count a
flagged debit as an investment contribution. Pending investment rows stay out of
investment and expenditure totals. Change the category to treat a flagged row as
an ordinary expense, or clear Include to exclude it. Credits from a provider are
shown as withdrawals/distributions and do not receive a bank-debit flag.
