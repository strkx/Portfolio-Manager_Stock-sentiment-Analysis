from app.portfolio_score.diversification import run_diversification_module

# --- Dummy Data ---
holdings = {
    "RELIANCE": {"quantity": 10, "buy_price": 2500},
    "TCS": {"quantity": 5, "buy_price": 3400},
    "INFY": {"quantity": 8, "buy_price": 1500},
    "HDFCBANK": {"quantity": 12, "buy_price": 1600},
}

# pretend current prices
prices = {
    "RELIANCE": 2600,
    "TCS": 3800,
    "INFY": 1600,
    "HDFCBANK": 1700,
}

# meta_map with sector + mcap (dummy)
meta_map = {
    "RELIANCE": {"sector": "Energy", "mcap": "Large"},
    "TCS": {"sector": "IT", "mcap": "Large"},
    "INFY": {"sector": "IT", "mcap": "Large"},
    "HDFCBANK": {"sector": "Financials", "mcap": "Large"},
}

# --- Run Diversification Module ---
result = run_diversification_module(holdings, meta_map, prices)

# --- Print nicely ---
import pprint
pprint.pprint(result)
