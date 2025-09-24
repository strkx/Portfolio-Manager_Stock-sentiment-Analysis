import requests, json, re
from .config import PPLX_API_KEY, PPLX_MODEL

PPLX_URL = "https://api.perplexity.ai/chat/completions"

SYSTEM_PROMPT = (
    "You are a cautious India-equity sentiment analyst. "
    "You must browse recent reputable sources and return STRICT JSON only. "
    "No financial advice. Be concise and neutral."
)

USER_TEMPLATE = '''Perform a brief market sentiment read for the Indian stock below.

Stock input: "{company}" (symbol hint: {symbol})
Region focus: India (NSE/BSE coverage). Consider last 7-14 days of credible news, filings, and analyst commentary.
Task: Return STRICT JSON with keys:
- sentiment: one of ["bullish","bearish","neutral"]
- score: integer 0-100 (confidence-weighted sentiment; 50=neutral)
- drivers: array of 2-5 short bullet points (facts only)
- summary: one short paragraph in simple language
- sources: array of 2-5 URLs you used

Rules:
- Always be evidence-based. If signals are mixed, pick 'neutral' near 50.
- Avoid price targets or advice; do not fabricate sources.
- Prefer Indian publications (NSE/BSE, company press, RBI, business dailies).'''

def call_pplx(company: str, symbol: str, api_key: str | None = None, timeout: int = 45):
    # Use provided or config API key
    key = api_key or PPLX_API_KEY
    if not key:
        raise ValueError("PPLX_API_KEY not provided")

    # Use sonar if set, else fallback
    model = PPLX_MODEL or "sonar"
    
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_TEMPLATE.format(company=company, symbol=symbol)},
    ]

    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 600,
    }

    resp = requests.post(PPLX_URL, headers=headers, json=payload, timeout=timeout)

    if resp.status_code != 200:
        # throw error so calling code handles
        raise RuntimeError(f"Perplexity API error {resp.status_code}: {resp.text}")

    data = resp.json()

    text = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )

    return parse_json_strict(text)


def parse_json_strict(text: str):
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try to find JSON object inside text
    m = re.search(r"\{.*\}", text, flags=re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass

    return {"raw": text}
