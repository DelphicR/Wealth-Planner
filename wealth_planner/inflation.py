"""Sourced metropolitan CPI with an explicit national fallback."""
import requests

METROS = {
    "new york": "CUURS12ASA0", "los angeles": "CUURS49ASA0", "chicago": "CUURS23ASA0",
}


def lookup(city, country):
    city = city.strip().lower()
    if city in METROS:
        try:
            response = requests.get("https://api.bls.gov/publicAPI/v2/timeseries/data/" + METROS[city], timeout=12)
            response.raise_for_status()
            data = response.json()["Results"]["series"][0]["data"]
            indexed = {(int(row["year"]), row["period"]): row for row in data if row["period"] != "M13"}
            for year, period in sorted(indexed, reverse=True):
                if (year - 1, period) in indexed:
                    current = indexed[year, period]
                    previous = indexed[year - 1, period]
                    rate = (float(current["value"]) / float(previous["value"]) - 1) * 100
                    return rate, f"BLS metro CPI · {city.title()} · {current['periodName']} {year} YoY", "https://www.bls.gov/cpi/"
        except (requests.RequestException, KeyError, ValueError, TypeError):
            pass
        country = "US"
    country = country.strip().upper()
    if len(country) != 2 or not country.isalpha():
        raise ValueError("Enter a two-letter country code for a national fallback.")
    response = requests.get(f"https://api.worldbank.org/v2/country/{country}/indicator/FP.CPI.TOTL.ZG",
                            params={"format": "json", "per_page": 20}, timeout=12)
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, list) or len(body) < 2 or not body[1]:
        raise ValueError("No national inflation data found. Enter a manual rate.")
    for row in body[1]:
        if row["value"] is not None:
            return float(row["value"]), f"National fallback · {row['country']['value']} · {row['date']} · World Bank", "https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG"
    raise ValueError("No published rate found. Enter a manual rate.")
