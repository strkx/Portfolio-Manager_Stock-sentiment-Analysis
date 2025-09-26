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
def fetch_tweets(query: str, max_pages: int = 5):
    """
    Fetch tweets from TwitterAPI.io (20 per page).
    Handles pagination with cursor and free-tier rate limit (1 request/5s).
    Filters tweets within last 10 days only.
    """
    headers = {"X-API-Key": TWITTER_API_KEY}

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=10)

    params = {
        "query": query,
        "queryType": "Latest",
        "cursor": "",
        "startDate": start_date.strftime("%Y-%m-%d"),
        "endDate": end_date.strftime("%Y-%m-%d")
    }

    all_tweets = []
    for page in range(max_pages):
        try:
            resp = requests.get(BASE_URL, headers=headers, params=params)
            if resp.status_code == 200:
                data = resp.json()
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
                params["cursor"] = data.get("next_cursor", "")
            elif resp.status_code == 429:
                print("⏳ Rate limit hit. Waiting 6s...")
                time.sleep(6)
                continue
            else:
                print(f"❌ Error {resp.status_code}: {resp.text}")
                break

            # Respect free-tier limit (1 request per 5s)
            time.sleep(6)

        except Exception as e:
            print(f"⚠️ Error fetching tweets: {e}")
            break

    return all_tweets

# ----------------- MAIN -----------------
if __name__ == "__main__":
    stock = input("Enter stock/company name to fetch tweets: ").strip()
    if not stock:
        print("❌ No stock name provided.")
        sys.exit(1)

    tweets = fetch_tweets(stock, max_pages=5)  # ~100 tweets
    if tweets:
        print(f"\n✅ Found {len(tweets)} relevant stock-related tweets about {stock} (last 10 days):\n")
        for i, tw in enumerate(tweets, 1):
            print(f"{i}. {tw}\n")
    else:
        print("❌ No relevant tweets found.")
