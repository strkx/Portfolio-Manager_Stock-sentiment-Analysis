import os
import sys
import requests
import praw
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Import tweets from twitter_scraper
from app.twitter_scraper import fetch_tweets  

# Import Google News fetcher
from app.google_news_fetcher import fetch_google_news

# Load environment variables
load_dotenv()

# 🔑 Perplexity credentials
PPLX_API_KEY = os.getenv("PPLX_API_KEY")
PPLX_MODEL = os.getenv("PPLX_MODEL", "sonar-pro")

# 🔑 Reddit credentials
reddit = praw.Reddit(
    client_id=os.getenv("REDDIT_CLIENT_ID"),
    client_secret=os.getenv("REDDIT_SECRET"),
    user_agent=os.getenv("REDDIT_USER_AGENT")
)


# ---------- Synonym Expansion ----------
def expand_stock_query(stock_name: str):
    synonyms = {
        "Reliance Industries": ["Reliance", "RIL", "Jio"],
        "Adani Enterprises": ["Adani", "Adani Group", "Adani Ports", "Adani Green"],
        "Tata Motors": ["Tata", "Tata EV", "TML"],
        "HDFC Bank": ["HDFC", "HDFC Bank", "HDFC Ltd"]
    }
    expanded = [stock_name]
    if stock_name in synonyms:
        expanded.extend(synonyms[stock_name])
    return list(set(expanded))


# ---------- Build Twitter Prompt ----------
def build_twitter_prompt(stock_name, tweets):
    tweet_list = "\n".join([f"{i+1}. \"{t}\"" for i, t in enumerate(tweets)])
    return f"""You are a retail sentiment analyst.

Based only on the following tweets about "{stock_name}", summarize the sentiment:

Rules:
- Ignore tweets not related to "{stock_name}" or its industry.
- Do not generalize across other sectors or companies.
- Summarize retail investor mood only (ignore pure news/price tickers).
- If irrelevant tweets exist, ignore them instead of speculating.

Provide:
1. Overall sentiment (positive, negative, or mixed)
2. Top reasons for this sentiment (only stock/industry specific)
3. Short summary with key retail patterns

Tweets:
{tweet_list}
"""


# ---------- Reddit ----------
def fetch_reddit_posts(stock_name, limit=200):
    subreddits = "stocks+investing+wallstreetbets+IndianStockMarket+IndiaInvestments"
    posts = []
    subreddit = reddit.subreddit(subreddits)
    cutoff = datetime.utcnow() - timedelta(days=10)

    for query in expand_stock_query(stock_name):
        for post in subreddit.search(query, sort="new", time_filter="month", limit=limit * 2):
            if post.stickied or post.score <= 5:
                continue
            if not post.selftext and ("http" in post.title.lower()):
                continue
            post_time = datetime.utcfromtimestamp(post.created_utc)
            if post_time < cutoff:
                continue

            text = post.title.strip()
            if post.selftext:
                text += " " + post.selftext[:300]
            posts.append((post.id, text))

            if len(posts) >= limit:
                break
    return posts


def fetch_reddit_comments(post_ids, max_comments=5):
    all_comments = []
    for pid in post_ids:
        submission = reddit.submission(id=pid)
        submission.comments.replace_more(limit=0)
        for c in submission.comments[:max_comments]:
            if len(c.body.strip()) > 20:
                all_comments.append(c.body.strip())
    return all_comments


def build_reddit_prompt(stock_name, posts):
    numbered_posts = [f"{i+1}. \"{p[1]}\"" for i, p in enumerate(posts)]
    posts_block = "\n".join(numbered_posts)
    return f"""You are a retail sentiment analyst.

Analyze the following Reddit posts about "{stock_name}". Rules:
- Ignore unrelated/global news.
- Summarize only actual retail voices/opinions.
- If too few relevant posts, say so clearly.

Provide:
1. Overall sentiment (positive, negative, mixed, insufficient data)
2. Top reasons
3. Short retail summary

Posts:
{posts_block}
"""


def build_reddit_comments_prompt(stock_name, comments):
    numbered_comments = [f"{i+1}. \"{c}\"" for i, c in enumerate(comments)]
    comments_block = "\n".join(numbered_comments)
    return f"""You are a retail sentiment analyst.

Analyze the following Reddit comments about "{stock_name}". Focus strictly on retail voices.

Provide:
1. Tone (supportive, critical, skeptical, or mixed)
2. Common themes
3. Short summary

Comments:
{comments_block}
"""


# ---------- Google News ----------
def build_news_prompt(stock_name, news_items):
    numbered_news = [f"{i+1}. \"{n['title']}\" (sentiment: {n['sentiment']})" for i, n in enumerate(news_items)]
    news_block = "\n".join(numbered_news)
    return f"""You are a retail sentiment analyst.

Analyze the following recent news headlines about "{stock_name}".

Rules:
- Focus only on this company's stock implications.
- Ignore generic market noise.
- Summarize retail perception based on these news headlines.

Provide:
1. Overall sentiment (positive, negative, mixed)
2. Top reasons
3. Short summary

News:
{news_block}
"""


# ---------- Perplexity API ----------
def call_perplexity(prompt):
    url = "https://api.perplexity.ai/chat/completions"
    headers = {
        "Authorization": f"Bearer {PPLX_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": PPLX_MODEL,
        "messages": [
            {"role": "system", "content": "You are a financial sentiment analysis expert."},
            {"role": "user", "content": prompt}
        ]
    }
    resp = requests.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


# ---------- Unified Runner for All Sources ----------
def run_all_sources(stock_name: str):
    """
    Collects and summarizes sentiment from Twitter, Reddit, and Google News.
    Returns a dictionary with all results for integration with LLM fusion layer.
    """
    results = {"twitter": None, "reddit": None, "reddit_comments": None, "news": None}

    # 🐦 Twitter
    try:
        tweets = fetch_tweets(stock_name, max_pages=5)
        if tweets:
            twitter_prompt = build_twitter_prompt(stock_name, tweets)
            results["twitter"] = call_perplexity(twitter_prompt)
    except Exception as e:
        results["twitter"] = f"Error fetching Twitter data: {e}"

    # 👥 Reddit
    try:
        posts = fetch_reddit_posts(stock_name, limit=100)
        if posts:
            reddit_prompt = build_reddit_prompt(stock_name, posts)
            results["reddit"] = call_perplexity(reddit_prompt)

            post_ids = [p[0] for p in posts]
            comments = fetch_reddit_comments(post_ids, max_comments=5)
            if comments:
                reddit_comments_prompt = build_reddit_comments_prompt(stock_name, comments)
                results["reddit_comments"] = call_perplexity(reddit_comments_prompt)
    except Exception as e:
        results["reddit"] = f"Error fetching Reddit data: {e}"

    # 📰 Google News
    try:
        news = fetch_google_news(stock_name, lookback_days=7)
        if news:
            news_prompt = build_news_prompt(stock_name, news[:10])
            results["news"] = call_perplexity(news_prompt)
    except Exception as e:
        results["news"] = f"Error fetching Google News data: {e}"

    return results


# ---------- Main (standalone CLI runner) ----------
if __name__ == "__main__":
    stock = "Reliance Industries"
    if len(sys.argv) > 1:
        stock = " ".join(sys.argv[1:])

    print(f"🔍 Analyzing Retail Sentiment for: {stock}")

    all_data = run_all_sources(stock)

    print("\n🐦 Twitter Sentiment:\n", all_data.get("twitter", "N/A"))
    print("\n👥 Reddit Post Sentiment:\n", all_data.get("reddit", "N/A"))
    print("\n💬 Reddit Comments Sentiment:\n", all_data.get("reddit_comments", "N/A"))
    print("\n📰 Google News Sentiment:\n", all_data.get("news", "N/A"))
