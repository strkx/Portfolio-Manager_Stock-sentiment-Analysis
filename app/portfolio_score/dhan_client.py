import requests
from datetime import date
from typing import List, Dict
from pydantic import BaseModel
import config   # using constants from config.py

class PriceBar(BaseModel):
    date: date
    open: float
    high: float
    low: float
    close: float

class DhanClient:
    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key or config.DHAN_API_KEY
        self.base_url = base_url or "https://api.dhan.co"
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"{self.api_key}"})  # Dhan expects raw token

    def get_holdings(self) -> List[Dict]:
        url = f"{self.base_url}/v2/holdings"
        r = self.session.get(url, timeout=20)
        r.raise_for_status()
        return r.json()

    def get_ohlc(
        self, symbol: str, start: date, end: date, interval: str = "1d"
    ) -> List[PriceBar]:
        """
        Dhan expects symbol format like RELIANCE-EQ, exchangeSegment = NSE_EQ
        """
        url = (
            f"{self.base_url}/v2/marketfeed/ohlc?"
            f"symbol={symbol}-EQ&exchangeSegment=NSE_EQ"
            f"&fromDate={start}&toDate={end}&interval={interval}"
        )
        r = self.session.get(url, timeout=20)
        r.raise_for_status()
        rows = r.json().get("data", [])
        return [
            PriceBar(
                date=row["date"],
                open=row["open"],
                high=row["high"],
                low=row["low"],
                close=row["close"],
            )
            for row in rows
        ]
