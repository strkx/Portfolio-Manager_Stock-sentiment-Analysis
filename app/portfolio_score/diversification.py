"""
Diversification module for Portfolio Score Engine.

Computes:
- HHI Index (Herfindahl–Hirschman Index of portfolio weights)
- Gini coefficient + Lorenz curve data
- Top 3 & Top 5 concentration ratios
- Sector allocation (%)
- Market cap split (%)
"""

from typing import Dict, List
from collections import defaultdict


def _compute_weights(holdings: Dict, prices: Dict[str, float]) -> Dict[str, float]:
    """Compute portfolio weights from holdings and current prices."""
    values = {
        symbol: h["quantity"] * prices.get(symbol, h["buy_price"])
        for symbol, h in holdings.items()
    }
    total_value = sum(values.values()) or 1  # avoid division by zero
    return {symbol: val / total_value for symbol, val in values.items()}


def _compute_hhi(weights: List[float]) -> float:
    """Herfindahl–Hirschman Index = sum of squared weights."""
    return sum(w ** 2 for w in weights)


def _compute_lorenz_curve(weights: List[float]) -> List[float]:
    """
    Compute Lorenz curve cumulative shares.
    Returns a list of cumulative proportions (including 0 and 1 at ends).
    """
    sorted_w = sorted(weights)
    cumulative = [0.0]
    cum_sum = 0.0
    for w in sorted_w:
        cum_sum += w
        cumulative.append(cum_sum)
    return [c / cum_sum for c in cumulative] if cum_sum else cumulative


def _compute_gini(weights: List[float]) -> float:
    """Compute Gini coefficient from portfolio weights."""
    sorted_w = sorted(weights)
    n = len(sorted_w)
    if n == 0:
        return 0.0
    cum_w = 0.0
    cum_sum = 0.0
    for i, w in enumerate(sorted_w, start=1):
        cum_w += w
        cum_sum += i * w
    gini = (2 * cum_sum) / (n * cum_w) - (n + 1) / n
    return gini


def _aggregate_by_key(weights: Dict[str, float],
                      meta_map: Dict[str, Dict[str, str]],
                      key: str,
                      default_value: str) -> Dict[str, float]:
    """
    Aggregate weights by a given meta_map key (e.g., 'sector' or 'mcap').
    Returns dict with % allocation rounded to 2 decimals.
    """
    agg = defaultdict(float)
    for symbol, weight in weights.items():
        group = meta_map.get(symbol, {}).get(key, default_value)
        agg[group] += weight * 100  # convert to %
    return {k: round(v, 2) for k, v in agg.items()}


def run_diversification_module(
    holdings: Dict[str, Dict[str, float]],
    meta_map: Dict[str, Dict[str, str]],
    prices: Dict[str, float]
) -> Dict:
    """
    Compute diversification metrics for a portfolio.

    Args:
        holdings: dict of stock holdings with quantity and buy_price
        meta_map: dict with sector and mcap info per stock
        prices: dict with current prices per stock

    Returns:
        dict with diversification metrics
    """
    # 1. Compute weights
    weights_map = _compute_weights(holdings, prices)
    weights_list = list(weights_map.values())

    # 2. Core metrics
    hhi_index = _compute_hhi(weights_list)
    lorenz_curve = _compute_lorenz_curve(weights_list)
    gini_coefficient = _compute_gini(weights_list)

    # 3. Concentration ratios
    sorted_weights = sorted(weights_list, reverse=True)
    top3_concentration = round(sum(sorted_weights[:3]) * 100, 2)
    top5_concentration = round(sum(sorted_weights[:5]) * 100, 2)

    # 4. Sector allocation (dummy mapping if missing)
    sector_allocation = _aggregate_by_key(weights_map, meta_map, "sector", "Unknown")

    # 5. Market cap split
    market_cap_split = _aggregate_by_key(weights_map, meta_map, "mcap", "Unknown")

    return {
        "hhi_index": round(hhi_index, 4),
        "gini_coefficient": round(gini_coefficient, 4),
        "lorenz_curve": lorenz_curve,
        "top3_concentration": top3_concentration,
        "top5_concentration": top5_concentration,
        "sector_allocation": sector_allocation,
        "market_cap_split": market_cap_split
    }
