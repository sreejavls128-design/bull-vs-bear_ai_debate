import os
import time
import streamlit as st
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, Field

api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY")
client = genai.Client(vertexai=api_key.startswith("AQ."), api_key=api_key)
# Primary model + backup models in case of temporary 503 high-demand spikes
MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-3.0-flash",
    "gemini-2.5-flash-lite",
]


class JudgeVerdict(BaseModel):
  winner: str = Field(description="Must be either 'Bull' or 'Bear'")
  bull_score: int = Field(description="Score from 1 to 10 based on evidence")
  bear_score: int = Field(description="Score from 1 to 10 based on evidence")
  decisive_fact: str = Field(
      description="The single strongest SEC/market fact that decided the debate"
  )
  reasoning: str = Field(
      description="3-sentence explanation of why the winner made a stronger case"
  )


def _call_with_retry(contents: str, config: types.GenerateContentConfig):
  """Retries on temporary 503 overload errors and falls back across models."""
  last_error = None
  for model_id in MODELS_TO_TRY:
    for attempt in range(2):
      try:
        return client.models.generate_content(
            model=model_id,
            contents=contents,
            config=config,
        )
      except APIError as e:
        last_error = e
        if e.code in (429, 503):
          time.sleep(2 * (attempt + 1))  # Wait 2s, then 4s
          continue
        if e.code == 404:
          break  # Skip deprecated/unavailable model and try next one
        raise e
  raise last_error


def generate_argument(role: str, financial_context: str) -> str:
  if role == "Bull":
    system_instruction = (
        "You are a senior Bullish Equity Analyst. Argue why investors should"
        " BUY this stock. Cite exact numbers from the provided SEC EDGAR and"
        " yfinance context. Keep your argument punchy, structured into 3"
        " bullet points, and under 200 words."
    )
  else:
    system_instruction = (
        "You are a skeptical Bearish Short-Seller Analyst. Argue why investors"
        " should AVOID or SELL this stock. Attack valuation multiples, debt,"
        " and risks using exact numbers from the provided context. Keep your"
        " argument punchy, structured into 3 bullet points, and under 200 words."
    )

  response = _call_with_retry(
      contents=(
          f"Analyze this company data and make your case:\n\n{financial_context}"
      ),
      config=types.GenerateContentConfig(
          system_instruction=system_instruction,
          temperature=0.4,
      ),
  )
  return response.text


def run_judge(
    financial_context: str, bull_arg: str, bear_arg: str
) -> JudgeVerdict:
  prompt = f"""
    Compare the Bull and Bear arguments below against the raw financial facts.
    Penalize any claim that exaggerates or ignores the provided SEC/yfinance numbers.

    RAW FACTS:
    {financial_context}

    BULL ARGUMENT:
    {bull_arg}

    BEAR ARGUMENT:
    {bear_arg}
    """

  response = _call_with_retry(
      contents=prompt,
      config=types.GenerateContentConfig(
          system_instruction="You are an impartial Investment Committee Judge.",
          response_mime_type="application/json",
          response_schema=JudgeVerdict,
          temperature=0.1,
      ),
  )
  return JudgeVerdict.model_validate_json(response.text)
