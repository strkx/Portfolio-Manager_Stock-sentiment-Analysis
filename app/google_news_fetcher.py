import feedparser
from datetime import datetime, timezone
from typing import List, Dict

try:
    from textblob import TextBlob
except Exception:
    TextBlob = None


def _soft_sentiment(text: str) -> Dict[str, any]:
    if not TextBlob:
        return {"label": "unknown", "score": None}
    p = float(TextBlob(text).sentiment.polarity)
    label = "positive" if p > 0.15 else "negative" if p < -0.15 else "neutral"
    return {"label": label, "score": round(p, 3)}


def fetch_google_news(company: str, lookback_days: int = 7) -> List[Dict[str, any]]:
    """
    Fetch news from Google News RSS for a company.
    Returns: list of {title, link, published, sentiment}
    """
    url = f"https://news.google.com/rss/search?q={company.replace(' ', '+')}"
    feed = feedparser.parse(url)

    cutoff = datetime.now(timezone.utc).timestamp() - (lookback_days * 86400)
    out = []
    for entry in feed.entries:
        title = entry.get("title", "")
        link = entry.get("link", "")
        published_parsed = entry.get("published_parsed")
        if not published_parsed:
            continue
        published_dt = datetime(*published_parsed[:6], tzinfo=timezone.utc)
        if published_dt.timestamp() < cutoff:
            continue

        senti = _soft_sentiment(title)
        out.append(
            {
                "platform": "google_news",
                "title": title,
                "url": link,
                "published": published_dt.isoformat(),
                "sentiment": senti["label"],
                "sentiment_score": senti["score"],
            }
        )
    return out


if __name__ == "__main__":
    news = fetch_google_news("Reliance Industries Ltd", lookback_days=5)
    for n in news[:5]:
        print(n["published"], n["sentiment"], "=>", n["title"])
