import pandas as pd
from wealth_planner.statements import normalize


def test_refunds_transfers_and_invalid_dates():
    frame = pd.DataFrame({"date":["2026-12-01","2026-12-02","2026-12-03","bad"],
                          "memo":["Grocery","Grocery refund","Credit card payment","bad"],
                          "debit":["120","","800","5"],"credit":["","20","",""]})
    result, errors = normalize(frame,"date","memo","debit","credit")
    assert errors == [5]
    assert result.spending.tolist() == [120,-20,800]
    assert result.include.tolist() == [True,True,False]


def test_investment_provider_matches_and_withdrawals():
    from wealth_planner.statements import category, investment_provider
    assert category("CARD PAYMENT ETORO UK 1234") == "Investments"
    assert category("NATIONAL-BONDS Dubai") == "Investments"
    assert category("IBKR funding") == "Investments"
    assert investment_provider("National Bonds Corporation") == "National Bonds"
    assert category("etoroid cafe") == "Dining"
    frame = pd.DataFrame({"date":["2026-12-01","2026-12-02"],
                          "memo":["eToro funding","eToro withdrawal"],
                          "amount":["-500","150"]})
    result, errors = normalize(frame,"date","memo","amount",signed=True)
    assert errors == []
    assert result.category.tolist() == ["Investments","Investments"]
    assert result.spending.tolist() == [500,-150]
    assert result.include.tolist() == [True,True]



def test_bank_investment_debits_require_confirmation():
    frame = pd.DataFrame({
        "date": ["2026-12-01"] * 4,
        "memo": ["ETORO UK", "NATIONAL BONDS CORPORATION", "eToro payout", "Groceries"],
        "debit": ["1000", "500", "", "100"],
        "credit": ["", "", "200", ""],
    })
    result, errors = normalize(frame, "date", "memo", "debit", "credit")
    assert not errors
    assert result.investment_flag.tolist() == [
        "Potential investment · eToro", "Potential investment · National Bonds", "", ""
    ]
    assert result.investment_confirmed.tolist() == [False, False, True, True]
    confirmed = result[result.include & result.category.eq("Investments") & result.investment_confirmed]
    assert confirmed.spending.sum() == -200
    result.loc[0, "investment_confirmed"] = True
    confirmed = result[result.include & result.category.eq("Investments") & result.investment_confirmed]
    assert confirmed.spending.sum() == 800
