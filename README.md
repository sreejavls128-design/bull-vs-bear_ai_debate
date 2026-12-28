Bull vs. Bear: Multi-Agent AI Stock Debate

Live App: bull-vs-bear-aidebate.streamlit.app

An interactive financial reasoning application that pits adversarial AI equity analysts (Bull Agent vs. Bear Agent) against each other using verified SEC EDGAR 10-K filings and live valuation data, adjudicated by an independent Judge/Moderator Agent (gemini-2.5-flash).

Key Features

• SEC EDGAR XBRL Integration: Automatically resolves ticker symbols to 10-digit CIKs and extracts audited annual (10-K) US-GAAP fundamentals (Revenue, Net Income, Operating Income, Long-Term Debt, Assets, Liabilities, and Diluted EPS).
• Resilient Multi-Source Market Data Pipeline: Combines yfinance, fast_info, SEC Diluted EPS calculations, and HTML/API fallbacks with 1-hour Streamlit caching (@st.cache_data) to prevent rate-limiting on cloud servers.
• Adversarial Multi-Agent Debate:
	• Bull Analyst Agent: Constructs a data-backed investment thesis highlighting growth catalysts, margins, and balance sheet strength.
	• Bear Analyst Agent: Challenges the valuation by stress-testing leverage, cyclical risks, and downside multiples.
	• Judge Agent: Evaluates both arguments strictly against the underlying SEC financial facts, assigns evidence scores (1–10), and delivers a final committee verdict.
• Raw Data Transparency: Includes an expandable JSON inspector so users can audit every metric fed into the LLM prompts.

Tech Stack

• Frontend & Hosting: Streamlit, Streamlit Community Cloud
• AI & Orchestration: Google GenAI SDK (gemini-2.5-flash)
• Financial Data & ETL: SEC EDGAR API (data.sec.gov), yfinance, requests

Run Locally

1. Clone the repository:bash
git clone https://github.com/sreejavls128-design/bull-vs-bear_ai_debate.git
cd bull-vs-bear_ai_debate
Use code with caution.
2. Install dependencies:bash
pip install -r requirements.txt
Use code with caution.
3. Configure your API key:
Create a .streamlit/secrets.toml file in the root directory:toml
GEMINI_API_KEY = "your_google_ai_studio_api_key"
Use code with caution.
4. Launch the app:bash
streamlit run app.py
Use code with caution.
