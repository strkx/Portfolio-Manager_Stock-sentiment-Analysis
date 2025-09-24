import requests

PPLX_API_KEY = "sk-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"

res = requests.post(
    "https://api.perplexity.ai/chat/completions",
    headers={
        "Authorization": f"Bearer {PPLX_API_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "model": "pplx-70b-online",
        "messages": [
            {"role": "system", "content": "Return only the word: test"},
            {"role": "user", "content": "say test"}
        ]
    }
)

print("Status Code:", res.status_code)
try:
    print("Response JSON:", res.json())
except Exception as e:
    print("Error parsing JSON:", e)
    print("Raw Text:", res.text)