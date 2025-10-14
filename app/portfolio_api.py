# app/portfolio_api.py
from fastapi import FastAPI
from typing import Dict
from pydantic import BaseModel
from datetime import date

from app.portfolio_score.diversification import run_diversification_module

# ---------- Pydantic models ----------
class Holding(BaseModel):
    symbol: str
    quantity: int
    buy_price: float
    buy_date: date

class PortfolioRequest(BaseModel):
    goal: str = ""
    holdings: list[Holding]

# ---------- FastAPI app ----------
app = FastAPI(title="Portfolio Score Engine")

@app.get("/")
def root():
    """Simple health check"""
    return {"message": "Portfolio Score Engine API is running 🚀"}

@app.post("/diversification")
def diversification_api(payload: PortfolioRequest) -> Dict:
    """
    Compute diversification metrics for the given portfolio.
    Right now uses dummy sector/mcap info and prices.
    """
    holdings_dict = {
        h.symbol: {"quantity": h.quantity, "buy_price": h.buy_price}
        for h in payload.holdings
    }

    # Dummy meta_map (replace later with Dhan API data)
    meta_map = {h.symbol: {"sector": "Unknown", "mcap": "Large"} for h in payload.holdings}
    # Dummy prices (replace later with live prices)
    prices = {h.symbol: h.buy_price for h in payload.holdings}

    result = run_diversification_module(holdings_dict, meta_map, prices)
    return result
