from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from datetime import datetime
from zoneinfo import ZoneInfo
import logging, json

# Local imports
from app.retail_sentiment import run_all_sources   # your multi-source collector
from app.pplx import call_pplx                    # updated Perplexity API helper
from app.names import normalize_stock             # name-symbol normalizer


# -------------------- Settings --------------------
PPLX_API_KEY = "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"  # ⚠️ move to .env later


# -------------------- Logging ---------------------
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
logger = logging.getLogger("fusion-api")


# -------------------- Models ----------------------
class SentimentOut(BaseModel):
    stock: str
    company: str
    as_of_ist: str
    sentiment: str | None = None
    score: int | None = None
    drivers: list[str] = Field(default_factory=list)
    summary: str | None = None
    sources: list[str] = Field(default_factory=list)
    disclaimer: str = "Informational only; not investment advice."
    raw: str | None = None


# -------------------- FastAPI App -----------------
app = FastAPI(
    title="🇮🇳 India Sentiment Fusion API",
    version="0.4.0",
    description="Collects Twitter, Reddit, and News sentiments — fused into one unified market view using Perplexity Sonar LLM."
)


@app.get("/health")
def health():
    """Basic health check"""
    logger.info("Health check pinged")
    return {"status": "ok", "pplx_key_set": bool(PPLX_API_KEY)}


@app.get("/sentiment", response_model=SentimentOut)
def get_sentiment(stock: str = Query(..., description="Stock name or symbol, e.g. 'Reliance' or 'TCS'")):
    """
    🔍 Main endpoint — Collects retail + market sentiment from Twitter, Reddit & News,
    then fuses them using Perplexity Sonar models.
    """
    symbol, company = normalize_stock(stock)
    now_ist = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()
    logger.info(f"🔎 Analyzing sentiment for: {company} ({symbol})")

    # Step 1️⃣ Collect data from all sources
    try:
        src_data = run_all_sources(company)
        logger.info("✅ Source data collected successfully")
    except Exception as e:
        logger.exception("❌ Error while collecting data sources")
        raise HTTPException(status_code=500, detail=f"Error collecting sources: {e}")

    # Step 2️⃣ Build the fusion prompt (trim if too long)
    fusion_prompt = f"""
You are an equity sentiment fusion analyst.

Below are independent retail and market sentiment summaries for "{company}":

--- 🐦 Twitter Sentiment ---
{src_data.get('twitter') or 'No Twitter data available.'}

--- 👥 Reddit Posts Sentiment ---
{src_data.get('reddit') or 'No Reddit post data available.'}

--- 💬 Reddit Comments Sentiment ---
{src_data.get('reddit_comments') or 'No Reddit comment data available.'}

--- 📰 Google News Sentiment ---
{src_data.get('news') or 'No News data available.'}

Your task:
1. Combine all insights into one coherent assessment.
2. Label the overall sentiment as Positive, Negative, or Mixed.
3. Assign a short numeric sentiment score between -100 and +100.
4. List the top 3 factors driving this sentiment.
5. Conclude with a short 3-line retail-style summary.
    """.strip()

    # Keep prompt size safe (<7000 chars)
    fusion_prompt = fusion_prompt[:7000]

    # Step 3️⃣ Call Perplexity LLM for fusion
    try:
        logger.info("🧠 Sending fusion prompt to Perplexity...")
        fused_summary = call_pplx(prompt=fusion_prompt, api_key=PPLX_API_KEY)
        logger.info("✅ Fused sentiment generated successfully")
    except Exception as e:
        logger.exception("❌ Error during LLM fusion")
        raise HTTPException(status_code=500, detail=f"Fusion LLM error: {e}")

    # Step 4️⃣ Handle dict/string safely
    if isinstance(fused_summary, dict):
        fused_text = fused_summary.get("raw") or json.dumps(fused_summary)
    else:
        fused_text = str(fused_summary)

    # Step 5️⃣ Detect sentiment label
    lower_text = fused_text.lower()
    sentiment = (
        "Positive" if "positive" in lower_text
        else "Negative" if "negative" in lower_text
        else "Mixed" if "mixed" in lower_text
        else None
    )

    # Step 6️⃣ Construct final structured response
    return SentimentOut(
        stock=symbol,
        company=company,
        as_of_ist=now_ist,
        sentiment=sentiment,
        summary=fused_text[:1500],
        sources=[k for k, v in src_data.items() if v],
        raw=fused_text
    )
