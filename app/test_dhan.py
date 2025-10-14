from datetime import date
import pprint
import yfinance as yf

# Local imports
from portfolio_score.performance import run_performance_module

if __name__ == "__main__":
    # -------------------
    # 1. Dummy Holdings
    # -------------------
    dummy_holdings = {
        "RELIANCE": {"quantity": 10, "buy_price": 2500},
        "TCS": {"quantity": 5, "buy_price": 3400},
    }
    print("\n=== Dummy Holdings ===")
    pprint.pprint(dummy_holdings)

    # -------------------
    # 2. Fetch OHLC using Yahoo Finance
    # -------------------
    try:
        data_rel = yf.download("RELIANCE.NS", start="2025-09-01", end="2025-09-29")
        data_tcs = yf.download("TCS.NS", start="2025-09-01", end="2025-09-29")

        # Convert into list of dicts (floats only, no FutureWarning)
        rel_bars = [
            {
                "date": str(idx.date()),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
            }
            for idx, row in data_rel.iterrows()
        ]
        tcs_bars = [
            {
                "date": str(idx.date()),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
            }
            for idx, row in data_tcs.iterrows()
        ]

        ohlc_map = {"RELIANCE": rel_bars, "TCS": tcs_bars}

        print("\n=== Reliance OHLC Sample ===")
        for b in rel_bars[:5]:
            print(b)

    except Exception as e:
        print("Error fetching OHLC with yfinance:", e)
        ohlc_map = {}

    # -------------------
    # 3. Run Performance Module
    # -------------------
    try:
        if ohlc_map:
            report = run_performance_module(dummy_holdings, ohlc_map)
            print("\n=== Performance Report ===")
            pprint.pprint(report)
        else:
            print("\nSkipped performance module (no OHLC data).")
    except Exception as e:
        print("Error in performance module:", e)
