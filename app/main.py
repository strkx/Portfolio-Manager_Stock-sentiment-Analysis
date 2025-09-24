from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from datetime import datetime
from zoneinfo import ZoneInfo

from .names import normalize_stock
from .pplx import call_pplx

# ⚠️ Exposed API key – for local/dev only (not safe for prod)
PPLX_API_KEY = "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"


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


app = FastAPI(title="India Sentiment (Perplexity)", version="0.1.0")


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok", "pplx_key_set": bool(PPLX_API_KEY)}


@app.get("/sentiment", response_model=SentimentOut)
def get_sentiment(stock: str = Query(..., description="NSE symbol or company name")):
    """
    Retrieve sentiment analysis for a given stock symbol or company.
    """
    if not PPLX_API_KEY:
        raise HTTPException(status_code=500, detail="PPLX_API_KEY missing in environment")

    symbol, company = normalize_stock(stock)

    try:
        result = call_pplx(company=company, symbol=symbol, api_key=PPLX_API_KEY)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calling Perplexity API: {str(e)}")

    now_ist = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()

    if isinstance(result, dict) and "sentiment" in result:
        return SentimentOut(
            stock=symbol,
            company=company,
            as_of_ist=now_ist,
            sentiment=result.get("sentiment"),
            score=result.get("score"),
            drivers=result.get("drivers", []),
            summary=result.get("summary"),
            sources=result.get("sources", []),
        )

    # fallback: return raw response
    return SentimentOut(
        stock=symbol,
        company=company,
        as_of_ist=now_ist,
        raw=str(result),
    )
