import os
import requests
from dotenv import load_dotenv

# 🔐 Load API keys securely
load_dotenv()
API_KEY = os.getenv("PPLX_API_KEY")
MODEL = os.getenv("PPLX_MODEL", "sonar-pro")

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

def fetch_recent_tweets(stock_name, max_results=10):
    # 🐦 You can replace this later with real Twitter scraping
    return [
        "Reliance is the future of India's energy sector!",
        "Not happy with Reliance stock performance this week.",
        "Reliance launching new green energy plant — bullish news!",
        "I’m dumping my RIL shares, not worth the hold.",
        "Massive investment by Reliance in tech sector. Good move.",
        "Avoiding Reliance for now. Too volatile.",
        "Reliance is building a strong EV presence — watch out!",
        "Stock looks weak this month... probably better picks than Reliance.",
        "Big contracts coming in for Reliance. Seems promising.",
        "Reliance is just too big to fail. I'm holding long-term."
    ]

def build_prompt(stock_name, tweets):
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

def call_perplexity(prompt):
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a financial sentiment analysis expert."},
            {"role": "user", "content": prompt}
        ]
    }

    response = requests.post("https://api.perplexity.ai/chat/completions", headers=headers, json=body)

    if response.status_code == 200:
        return response.json()["choices"][0]["message"]["content"]
    else:
        raise Exception(f"❌ API Error {response.status_code}: {response.text}")

if __name__ == "__main__":
    stock = "Reliance Industries"
    tweets = fetch_recent_tweets(stock)
    prompt = build_prompt(stock, tweets)

    print("🧠 Prompt sent to Perplexity:\n")
    print(prompt)
    
    print("\n📈 Retail Sentiment Summary:\n")
    try:
        result = call_perplexity(prompt)
        print(result)
    except Exception as e:
        print(str(e))
        