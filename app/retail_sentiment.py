import os
import sys
import requests
import praw
from datetime import datetime, timedelta
from dotenv import load_dotenv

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

# ---------- Synonym Expansion (basic) ----------
def expand_stock_query(stock_name: str):
    """
    Expand stock query with common synonyms / aliases.
    For now just simple rules; can be replaced with smarter mapping.
    """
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


# ---------- Twitter (Mocked for Now) ----------
def fetch_recent_tweets(stock_name, max_results=10):
    """
    Fetch recent tweets mentioning the stock.
    (Currently mocked; replace with real scraper later)
    """
    return [
        f"{stock_name} is the future of India's energy sector!",
        f"Not happy with {stock_name} stock performance this week.",
        f"{stock_name} launching new green energy plant — bullish news!",
        f"I’m dumping my {stock_name} shares, not worth the hold.",
        f"Massive investment by {stock_name} in tech sector. Good move.",
        f"Avoiding {stock_name} for now. Too volatile.",
        f"{stock_name} is building a strong EV presence — watch out!",
        f"Stock looks weak this month... probably better picks than {stock_name}.",
        f"Big contracts coming in for {stock_name}. Seems promising.",
        f"{stock_name} is just too big to fail. I'm holding long-term."
    ][:max_results]


def build_twitter_prompt(stock_name, tweets):
    tweet_list = "\n".join([f"{i+1}. \"{t}\"" for i, t in enumerate(tweets)])
    return f"""You are a retail sentiment analyst.

Based on the following recent tweets about "{stock_name}", summarize the public sentiment in 3 points:
1. Overall sentiment (positive, negative, or mixed)
2. Top reasons for that sentiment
3. Short summary with key patterns

Only focus on actual retail voices (not news headlines or analysts). Avoid sentiment based on price action or technicals.

Tweets:
{tweet_list}
"""


# ---------- Reddit ----------
def fetch_reddit_posts(stock_name, limit=200):
    """
    Fetch recent Reddit posts (last 10 days) mentioning the stock.
    Includes multiple subreddits and filters low-quality posts.
    """
    subreddits = "stocks+investing+wallstreetbets+IndianStockMarket+IndiaInvestments"
    posts = []
    subreddit = reddit.subreddit(subreddits)

    # Calculate 10-day cutoff
    cutoff = datetime.utcnow() - timedelta(days=10)

    for query in expand_stock_query(stock_name):
        for post in subreddit.search(query, sort="new", time_filter="month", limit=limit * 2):
            if post.stickied or post.score <= 5:
                continue
            if not post.selftext and ("http" in post.title.lower()):
                continue

            # Filter by created_utc (last 10 days only)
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
    """
    Fetch top-level comments from a list of post IDs.
    """
    all_comments = []
    for pid in post_ids:
        submission = reddit.submission(id=pid)
        submission.comments.replace_more(limit=0)
        for c in submission.comments[:max_comments]:
            if len(c.body.strip()) > 20:  # ignore tiny comments
                all_comments.append(c.body.strip())
    return all_comments


def build_reddit_prompt(stock_name, posts):
    numbered_posts = [f"{i+1}. \"{p[1]}\"" for i, p in enumerate(posts)]
    posts_block = "\n".join(numbered_posts)

    return f"""You are a retail sentiment analyst.

Analyze the following Reddit posts about "{stock_name}". Your job is to strictly summarize **actual retail voices**.

Rules:
- Ignore posts that do not mention "{stock_name}" directly.
- If posts are about unrelated global events, do not speculate connections.
- If there are too few relevant posts, clearly say so instead of guessing.
- Only summarize personal opinions, concerns, or excitement from users.
- Avoid price/technical analysis unless explicitly mentioned.

Provide your analysis in 3 parts:
1. Overall sentiment (positive, negative, mixed, or insufficient data)
2. Top reasons for that sentiment
3. Short summary with key patterns

Reddit Posts:
{posts_block}
"""


def build_reddit_comments_prompt(stock_name, comments):
    numbered_comments = [f"{i+1}. \"{c}\"" for i, c in enumerate(comments)]
    comments_block = "\n".join(numbered_comments)

    return f"""You are a retail sentiment analyst.

Analyze the following Reddit **comments** about "{stock_name}". Summarize only the actual voices of retail investors.

Provide your analysis in 3 parts:
1. Overall tone (supportive, critical, skeptical, or mixed)
2. Common themes or concerns
3. Short summary highlighting key retail chatter

Reddit Comments:
{comments_block}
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


# ---------- Main ----------
if __name__ == "__main__":
    stock = "Reliance Industries"
    if len(sys.argv) > 1:
        stock = " ".join(sys.argv[1:])

    print(f"🔍 Analyzing Retail Sentiment for: {stock}")

    # Twitter
    tweets = fetch_recent_tweets(stock)
    if tweets:
        twitter_prompt = build_twitter_prompt(stock, tweets)
        print("\n🐦 Twitter Sentiment:\n")
        print(call_perplexity(twitter_prompt))
    else:
        print("\n🐦 No tweets found.\n")

    # Reddit Posts
    posts = fetch_reddit_posts(stock, limit=100)
    if posts:
        reddit_prompt = build_reddit_prompt(stock, posts)
        print("\n👥 Reddit Post Sentiment:\n")
        print(call_perplexity(reddit_prompt))

        # Reddit Comments
        post_ids = [p[0] for p in posts]
        comments = fetch_reddit_comments(post_ids, max_comments=5)
        if comments:
            reddit_comments_prompt = build_reddit_comments_prompt(stock, comments)
            print("\n💬 Reddit Comments Sentiment:\n")
            print(call_perplexity(reddit_comments_prompt))
        else:
            print("\n💬 No relevant Reddit comments found.\n")
    else:
        print("\n👥 No relevant Reddit posts found.\n")
