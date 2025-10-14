# app/portfolio_score/performance.py
import numpy as np
import pandas as pd
from typing import Dict, List, Union
from .dhan_client import PriceBar

# --- Core Functions ---

def equity_curve_for_holding(
    bars: List[Union[PriceBar, dict]], quantity: float, symbol: str
) -> pd.Series:
    """
    Return daily market value timeseries for one stock holding.
    Handles both PriceBar objects and dicts.
    """
    records = [b.dict() if hasattr(b, "dict") else b for b in bars]
    df = pd.DataFrame(records).set_index("date").sort_index()
    return quantity * df["close"].rename(symbol)

def portfolio_timeseries(
    holdings: Dict[str, Dict], ohlc_map: Dict[str, List[Union[PriceBar, dict]]]
) -> pd.Series:
    """
    holdings: {"RELIANCE": {"quantity": 10, "buy_price": 2500}, ...}
    ohlc_map: {"RELIANCE": [PriceBar or dict, ...], ...}
    """
    series_list = []
    for sym, row in holdings.items():
        if sym not in ohlc_map:
            raise ValueError(f"No OHLC data provided for {sym}")
        series_list.append(equity_curve_for_holding(ohlc_map[sym], row["quantity"], sym))
    # fillna(method="ffill") → replaced with .ffill() to avoid deprecation warning
    df = pd.concat(series_list, axis=1).ffill()
    return df.sum(axis=1)

def invested_value(holdings: Dict[str, Dict]) -> float:
    return float(sum(row["quantity"] * row["buy_price"] for row in holdings.values()))

def daily_returns(curve: pd.Series) -> pd.Series:
    return curve.pct_change().dropna()

def max_drawdown(curve: pd.Series) -> float:
    cummax = curve.cummax()
    dd = (curve - cummax) / cummax
    return float(dd.min())  # negative value

def sharpe_ratio(
    returns: pd.Series, risk_free_annual: float = 0.071, periods_per_year: int = 252
) -> float:
    """Risk-adjusted return measure."""
    if returns.empty:
        return 0.0
    rf_daily = (1 + risk_free_annual) ** (1 / periods_per_year) - 1
    excess = returns - rf_daily
    return float(
        np.sqrt(periods_per_year) * excess.mean() / (excess.std(ddof=1) + 1e-12)
    )

# --- Example Runner ---

def run_performance_module(
    holdings: Dict[str, Dict], ohlc_map: Dict[str, List[Union[PriceBar, dict]]]
) -> Dict:
    curve = portfolio_timeseries(holdings, ohlc_map)
    rets = daily_returns(curve)

    return {
        "portfolio_value": float(curve.iloc[-1]),
        "invested_value": invested_value(holdings),
        "returns_pct": (curve.iloc[-1] / invested_value(holdings) - 1) * 100,
        "sharpe_ratio": sharpe_ratio(rets),
        "max_drawdown": max_drawdown(curve),
    }
