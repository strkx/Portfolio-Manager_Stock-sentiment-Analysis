import os
import praw
import requests
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

# 🔑 Reddit credentials (script app logic)
reddit = praw.Reddit(
    client_id=os.getenv("REDDIT_CLIENT_ID"),
    client_secret=os.getenv("REDDIT_SECRET"),
    user_agent=os.getenv("REDDIT_USER_AGENT")
)

# 🔑 Perplexity credentials
PPLX_API_KEY = os.getenv("PPLX_API_KEY")
PPLX_MODEL = os.getenv("PPLX_MODEL", "sonar-pro")


def fetch_reddit_posts(stock_name, limit=20):
    """
    Fetch recent Reddit posts mentioning the stock from multiple subreddits.
    Filters out low-quality posts (stickied, link-only, or low score).
    """
    subreddits = "stocks+investing+wallstreetbets+IndianStockMarket+IndiaInvestments"
    posts = []
    subreddit = reddit.subreddit(subreddits)

    for post in subreddit.search(stock_name, sort="new", time_filter="week", limit=limit * 2):
        # ✅ Skip pinned/stickied posts
        if post.stickied:
            continue
        # ✅ Skip low engagement posts (score <= 5)
        if post.score <= 5:
            continue
        # ✅ Skip link-only posts with no discussion
        if not post.selftext and ("http" in post.title.lower()):
            continue

        text = post.title.strip()
        if post.selftext:
            text += " " + post.selftext[:300]  # include snippet of body

        posts.append(text)

        # Stop once we collect enough
        if len(posts) >= limit:
            break

    return posts


def build_perplexity_prompt(stock_name, posts):
    """Format Reddit posts into a strict, high-quality prompt for Perplexity."""
    numbered_posts = [f"{i+1}. \"{p}\"" for i, p in enumerate(posts)]
    posts_block = "\n".join(numbered_posts)

    prompt = f"""You are a retail sentiment analyst.

Analyze the following Reddit posts about "{stock_name}". Your job is to strictly summarize **actual retail voices**.

Rules:
- Ignore posts that do not mention "{stock_name}" directly.
- If posts are about unrelated global events (e.g., Nvidia, China, Fed), do not speculate connections.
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
    return prompt


def query_perplexity(prompt):
    """Send prompt to Perplexity API and return summarized sentiment."""
    url = "https://api.perplexity.ai/chat/completions"
    headers = {
        "Authorization": f"Bearer {PPLX_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": PPLX_MODEL,
        "messages": [
            {"role": "system", "content": "You are a financial sentiment analyst."},
            {"role": "user", "content": prompt}
        ]
    }

    resp = requests.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


if __name__ == "__main__":
    import sys

    # Take stock name from command line args (default to Reliance Industries)
    stock = "Reliance Industries"
    if len(sys.argv) > 1:
        stock = " ".join(sys.argv[1:])

    print(f"🔍 Fetching Reddit posts about: {stock}")
    posts = fetch_reddit_posts(stock, limit=15)

    if not posts:
        print("❌ No relevant Reddit posts found.")
    else:
        print(f"📌 Found {len(posts)} high-quality posts")
        prompt = build_perplexity_prompt(stock, posts)
        print("\n🧠 Prompt sent to Perplexity:\n")
        print(prompt)

        print("\n📈 Retail Sentiment Summary:\n")
        answer = query_perplexity(prompt)
        print(answer)
