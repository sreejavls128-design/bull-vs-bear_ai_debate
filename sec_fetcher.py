import os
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
      "EarningsPerShareDiluted",
  ]

  for tag in tags:
    if tag in us_gaap:
      units = us_gaap[tag].get("units", {})
      records = units.get("USD") or units.get("USD/shares") or []
      annual_records = [r for r in records if r.get("form") == "10-K"]
      if annual_records:
        latest = annual_records[-1]
        metrics[tag] = {
            "value_usd": latest["val"],
            "period_end": latest["end"],
        }
  return metrics


@st.cache_data(ttl=3600)
def get_market_data(ticker: str) -> dict:
  """Fetches live share price and valuation multiples with cloud-safe fallbacks."""
  symbol = ticker.upper()
  yticker = yf.Ticker(symbol)

  try:
    info = yticker.info or {}
  except Exception:
    info = {}

  company_name = info.get("longName") or symbol
  sector = info.get("sector") or "N/A"
  price = info.get("currentPrice")
  market_cap = info.get("marketCap")
  trailing_pe = info.get("trailingPE")
  forward_pe = info.get("forwardPE")

  # 1. Yahoo fast_info fallback for Share Price & Market Cap
  try:
    if price is None:
      price = getattr(yticker.fast_info, "last_price", None)
    if market_cap is None:
      market_cap = getattr(yticker.fast_info, "market_cap", None)
  except Exception:
    pass

  # 2. Finnhub fallback for Share Price & Trailing P/E
  finnhub_key = st.secrets.get("FINNHUB_API_KEY") or os.environ.get("FINNHUB_API_KEY")
  if finnhub_key and (price is None or trailing_pe is None):
    try:
      if price is None:
        quote_url = "https://finnhub.io" + "/api/v1/quote"
        q = requests.get(
            quote_url,
            params={"symbol": symbol, "token": finnhub_key},
            timeout=5,
        ).json()
        if q.get("c"):
          price = q["c"]

      if trailing_pe is None:
        metric_url = "https://finnhub.io" + "/api/v1/stock/metric"
        m = (
            requests.get(
                metric_url,
                params={"symbol": symbol, "metric": "all", "token": finnhub_key},
                timeout=5,
            )
            .json()
            .get("metric", {})
        )
        trailing_pe = m.get("peBasicExclExtraTTM") or m.get("peTTM")
    except Exception as e:
      print(f"Finnhub fallback error for {symbol}: {e}")

  # 3. Direct Finviz + Yahoo HTML fallback for Forward P/E (no API key or crumb needed)
  if forward_pe is None:
    import re
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }
    # Primary: Finviz quote table (fast, cloud-friendly, clean HTML)
    try:
      finviz_url = "https://" + "finviz.com" + f"/quote.ashx?t={symbol}"
      html = requests.get(finviz_url, headers=headers, timeout=6).text
      match = re.search(r"Forward P/E</td><td[^>]*><b>([\d,\.]+)</b>", html)
      if match:
        forward_pe = float(match.group(1).replace(",", ""))
    except Exception as e:
      print(f"Finviz Forward P/E error for {symbol}: {e}")

    # Secondary: Yahoo Finance key-statistics page
    if forward_pe is None:
      try:
        yahoo_url = "https://" + "finance." + "yahoo.com" + f"/quote/{symbol}/key-statistics/"
        html = requests.get(yahoo_url, headers=headers, timeout=6).text
        match = re.search(r"Forward P/E.*?<td[^>]*>([\d,\.]+)</td>", html, re.S)
        if match:
          forward_pe = float(match.group(1).replace(",", ""))
      except Exception as e:
        print(f"Yahoo HTML Forward P/E error for {symbol}: {e}")


  # 4. Zero-key Backup: Compute Trailing P/E from Share Price / SEC Diluted EPS
  if price is not None and trailing_pe is None:
    try:
      cik = get_cik_from_ticker(symbol)
      sec_data = get_sec_fundamentals(cik)
      eps = sec_data.get("EarningsPerShareDiluted", {}).get("value_usd")
      if eps and eps > 0:
        trailing_pe = round(price / eps, 2)
    except Exception:
      pass

  return {
      "company_name": company_name,
      "sector": sector,
      "current_price": round(price, 2) if price is not None else None,
      "market_cap": market_cap,
      "trailing_pe": round(trailing_pe, 2) if trailing_pe is not None else None,
      "forward_pe": round(forward_pe, 2) if forward_pe is not None else None,
      "debt_to_equity": info.get("debtToEquity"),
      "revenue_growth": info.get("revenueGrowth"),
      "business_summary": info.get("longBusinessSummary", "")[:600],
  }

