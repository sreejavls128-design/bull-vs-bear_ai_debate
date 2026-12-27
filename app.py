import json
from debate_agents import generate_argument, run_judge
from sec_fetcher import get_cik_from_ticker, get_market_data, get_sec_fundamentals
import streamlit as st

st.set_page_config(page_title="Bull vs. Bear AI Debate", layout="wide")
st.title("🐂 Bull vs. 🐻 Bear: AI Stock Debate")
st.caption(
    "Grounded in real SEC EDGAR XBRL filings & live market data | Powered by"
    " Gemini 2.5 Flash"
)

st.write("**Quick Demo Tickers:**")
b1, b2, b3, b4 = st.columns(4)
if b1.button("Nvidia (NVDA)"):
  st.session_state["ticker"] = "NVDA"
if b2.button("Tesla (TSLA)"):
  st.session_state["ticker"] = "TSLA"
if b3.button("Apple (AAPL)"):
  st.session_state["ticker"] = "AAPL"
if b4.button("Boeing (BA)"):
  st.session_state["ticker"] = "BA"

ticker = (
    st.text_input(
        "Or enter any U.S. stock ticker:",
        value=st.session_state.get("ticker", "NVDA"),
    )
    .strip()
    .upper()
)

if st.button("Run AI Debate", type="primary"):
  if not ticker:
    st.warning("Please enter a valid ticker.")
  else:
    try:
      with st.spinner(
          f"Fetching SEC EDGAR filings & live market data for {ticker}..."
      ):
        cik = get_cik_from_ticker(ticker)
        market = get_market_data(ticker)
        sec_facts = get_sec_fundamentals(cik)

        combined_context = json.dumps(
            {"market": market, "sec_10k_fundamentals": sec_facts}, indent=2
        )

      st.subheader(f"{market['company_name']} ({ticker}) — SEC CIK: `{cik}`")
      m1, m2, m3 = st.columns(3)
      m1.metric("Share Price", f"${market.get('current_price', 'N/A')}")
      m2.metric(
          "Trailing P/E",
          round(market["trailing_pe"], 2) if market.get("trailing_pe") else "N/A",
      )
      m3.metric(
          "Forward P/E",
          round(market["forward_pe"], 2) if market.get("forward_pe") else "N/A",
      )

      with st.spinner("Bull & Bear agents are analyzing the filings..."):
        bull_case = generate_argument("Bull", combined_context)
        bear_case = generate_argument("Bear", combined_context)

      col_bull, col_bear = st.columns(2)
      with col_bull:
        st.success("### 🐂 The Bull Case")
        st.markdown(bull_case)

      with col_bear:
        st.error("### 🐻 The Bear Case")
        st.markdown(bear_case)

      with st.spinner("Judge agent is scoring both arguments..."):
        verdict = run_judge(combined_context, bull_case, bear_case)

      st.divider()
      st.subheader(f"⚖️ Judge's Verdict: {verdict.winner} Wins!")
      s1, s2 = st.columns(2)
      s1.metric("Bull Evidence Score", f"{verdict.bull_score} / 10")
      s2.metric("Bear Evidence Score", f"{verdict.bear_score} / 10")
      st.info(f"**Decisive Filing Fact:** {verdict.decisive_fact}")
      st.write(f"**Committee Reasoning:** {verdict.reasoning}")

      with st.expander("Inspect Raw SEC EDGAR & yfinance JSON Context"):
        st.json(json.loads(combined_context))

    except Exception as e:
      st.error(f"Error running debate: {e}")
