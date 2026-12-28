import requests
import yfinance as yf
import streamlit as st

# Replace with your own email address
SEC_HEADERS = {"User-Agent": "BullBearStudentProject your_email@gmail.com"}


def get_cik_from_ticker(ticker: str) -> str:
  """Converts a ticker like AAPL into a 10-digit SEC CIK string."""
  url = "https://www.sec.gov/files/company_tickers.json"
  res = requests.get(url, headers=SEC_HEADERS, timeout=10)
  res.raise_for_status()

  for entry in res.json().values():
    if entry["ticker"].upper() == ticker.upper():
      return str(entry["cik_str"]).zfill(10)
  raise ValueError(f"Ticker '{ticker}' not found in SEC EDGAR.")


def get_sec_fundamentals(cik: str) -> dict:
  """Fetches latest annual (10-K) US-GAAP figures from SEC EDGAR."""
  url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
  res = requests.get(url, headers=SEC_HEADERS, timeout=15)
  res.raise_for_status()

  us_gaap = res.json().get("facts", {}).get("us-gaap", {})
  metrics = {}

  tags = [
      "Revenues",
      "RevenueFromContractWithCustomerExcludingAssessedTax",
      "NetIncomeLoss",
      "OperatingIncomeLoss",
      "LongTermDebt",
      "Assets",
      "Liabilities",
  ]

  for tag in tags:
    if tag in us_gaap:
      usd_records = us_gaap[tag].get("units", {}).get("USD", [])
      annual_records = [r for r in usd_records if r.get("form") == "10-K"]
      if annual_records:
        latest = annual_records[-1]
        metrics[tag] = {
            "value_usd": latest["val"],
            "period_end": latest["end"],
        }
  return metrics

@st.cache_data(ttl=3600) 
def get_market_data(ticker: str) -> dict:
  """Fetches live share price and valuation multiples via yfinance."""
  info = yf.Ticker(ticker).info
  return {
      "company_name": info.get("longName", ticker.upper()),
      "sector": info.get("sector", "N/A"),
      "current_price": info.get("currentPrice"),
      "market_cap": info.get("marketCap"),
      "trailing_pe": info.get("trailingPE"),
      "forward_pe": info.get("forwardPE"),
      "debt_to_equity": info.get("debtToEquity"),
      "revenue_growth": info.get("revenueGrowth"),
      "business_summary": info.get("longBusinessSummary", "")[:600],
  }
