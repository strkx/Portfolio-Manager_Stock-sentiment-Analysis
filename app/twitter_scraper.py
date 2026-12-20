import os
import sys
import time
import re
import requests
from dotenv import load_dotenv
from datetime import datetime, timedelta

# Load environment variables
load_dotenv()

# TwitterAPI.io credentials
TWITTER_API_KEY = os.getenv("x-api-key")

BASE_URL = "https://api.twitterapi.io/twitter/tweet/advanced_search"

# ----------------- FILTER KEYWORDS -----------------
KEYWORDS = [
    "stock", "stocks", "share", "shares", "invest", "investment", "investor",
    "market", "trading", "trade", "portfolio", "valuation", "price", "target",
    "loss", "profit", "earnings", "revenue", "buy", "sell", "hold", "ipo",
    "dividend", "capital", "marketcap", "intraday", "equity", "futures",
    "option", "derivative", "split", "merger", "acquisition", "bullish",
    "bearish", "short", "long", "company", "business", "growth", "fundamental"
]

def is_relevant_tweet(text: str) -> bool:
    """Check if a tweet is relevant to stocks/finance context."""
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in KEYWORDS)

# ----------------- CLEANING FUNCTION -----------------
def clean_tweet(text: str) -> str:
    """Remove URLs, mentions, hashtags, HTML entities from tweet text."""
    text = re.sub(r"http\S+", "", text)  # remove URLs
    text = re.sub(r"@\w+", "", text)     # remove mentions
    text = re.sub(r"#\w+", "", text)     # remove hashtags
    text = re.sub(r"&\w+;", "", text)    # remove HTML entities
    return text.strip()

# ----------------- FETCH TWEETS -----------------
def fetch_tweets(query: str, max_pages: int = 5, *, provider: str = "twitterapi_io"):
    """Fetch up to max_pages of recent search results, then apply the finance filter.

    Use --provider blipbird in the CLI with a separate BLIPBIRD_API_KEY.
    Returned posts are billable before filtering. The web caller stays on its default.
    """
    if provider not in ("twitterapi_io", "blipbird"):
        raise ValueError("Unknown search provider")
    blipbird = provider == "blipbird"
    if blipbird:
        key = os.getenv("BLIPBIRD_API_KEY", "").strip()
        if not key:
            raise ValueError("Set BLIPBIRD_API_KEY for Blipbird search")
        url = "https://api.blipbird.com/twitter/tweet/advanced_search"
    else:
        key = TWITTER_API_KEY
        url = BASE_URL
    headers = {"X-API-Key": key}

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=10)

    params = {
        "query": query,
        "queryType": "Latest",
        "cursor": "",
        "startDate": start_date.strftime("%Y-%m-%d"),
        "endDate": end_date.strftime("%Y-%m-%d")
    }

    if blipbird:
        # Advanced search uses X query operators, not separate date parameters.
        params = {"query": f"({query}) since:{start_date:%Y-%m-%d}", "queryType": "Latest"}

    seen_cursors = set()
    all_tweets = []
    for page in range(max_pages):
        try:
            resp = requests.get(url, headers=headers, params=params.copy(),
                                timeout=30, allow_redirects=False)
            if resp.status_code == 200:
                data = resp.json()
                if blipbird and not isinstance(data.get("tweets"), list):
                    raise RuntimeError("Invalid search response")
                tweets = data.get("tweets", [])
                for t in tweets:
                    text = t.get("text", "").strip()
                    if text:
                        clean = clean_tweet(text)
                        if is_relevant_tweet(clean):
                            all_tweets.append(clean)
                # Stop if no next page
                if not data.get("has_next_page"):
                    break
                cursor = data.get("next_cursor")
                if not cursor or cursor in seen_cursors:
                    break
                seen_cursors.add(cursor)
                params["cursor"] = cursor
            elif blipbird:
                raise RuntimeError(f"Search failed (HTTP {resp.status_code})")
            elif resp.status_code == 429:
                print("⏳ Rate limit hit. Waiting 6s...")
                time.sleep(6)
                continue
            else:
                print(f"❌ Error {resp.status_code}: {resp.text}")
                break

            if not blipbird:
                time.sleep(6)

        except Exception as e:
            if blipbird:
                if isinstance(e, RuntimeError):
                    raise
                raise RuntimeError("Search request failed") from None
            print(f"⚠️ Error fetching tweets: {e}")
            break

    return all_tweets

# ----------------- MAIN -----------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Search for stock-related tweets.")
    parser.add_argument("--provider", choices=("twitterapi_io", "blipbird"), default="twitterapi_io",
                        help="Blipbird requires BLIPBIRD_API_KEY and bills posts before filtering.")
    args = parser.parse_args()
    stock = input("Enter stock/company name to fetch tweets: ").strip()
    if not stock:
        print("❌ No stock name provided.")
        sys.exit(1)

    try:
        tweets = fetch_tweets(stock, max_pages=5, provider=args.provider)
    except (ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
    if tweets:
        print(f"\n✅ Found {len(tweets)} relevant stock-related tweets about {stock} (last 10 days):\n")
        for i, tw in enumerate(tweets, 1):
            print(f"{i}. {tw}\n")
    else:
        print("❌ No relevant tweets found.")
