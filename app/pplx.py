import requests, json, re, time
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


def call_pplx(company: str = None, symbol: str = None, prompt: str = None,
              api_key: str | None = None, timeout: int = 45):
    """
    Universal Perplexity helper.
    ✅ Handles both fusion-mode (prompt) and JSON-mode (company,symbol).
    ✅ Auto-fallback between sonar models.
    ✅ Returns string OR dict depending on context.
    """
    key = api_key or PPLX_API_KEY
    if not key:
        raise ValueError("PPLX_API_KEY not provided")

    # Model preference fallback chain
    models = [PPLX_MODEL or "sonar-pro", "sonar-medium-chat", "sonar-small-chat"]

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }

    # 1️⃣ Decide message mode
    if prompt:
        messages = [
            {"role": "system", "content": "You are a financial sentiment fusion analyst. Combine data accurately and briefly."},
            {"role": "user", "content": prompt[:7000]},  # trim long prompts
        ]
    else:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(company=company, symbol=symbol)},
        ]

    # 2️⃣ Loop through models for fallback
    for model in models:
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 800,
            # Prevent live search burst
            "search_domain_filter": [],
        }

        try:
            resp = requests.post(PPLX_URL, headers=headers, json=payload, timeout=timeout)

            # ✅ Success
            if resp.status_code == 200:
                data = resp.json()
                text = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                # If it's fusion free text, return string
                if prompt:
                    return text
                # Else parse JSON output
                return parse_json_strict(text)

            # ⚠️ Model unavailable
            elif resp.status_code == 401 and "unavailable" in resp.text.lower():
                print(f"⚠️ {model} temporarily unavailable — retrying next model...")
                time.sleep(2)
                continue

            # ⏳ Temporary overload
            elif resp.status_code in (429, 503):
                print(f"⏳ Perplexity busy ({resp.status_code}) — waiting 5s...")
                time.sleep(5)
                continue

            else:
                print(f"❌ Error {resp.status_code}: {resp.text}")
                time.sleep(1)
                continue

        except Exception as e:
            print(f"⚠️ Exception with {model}: {e}")
            time.sleep(2)
            continue

    raise RuntimeError("All Perplexity models failed or temporarily unavailable.")


def parse_json_strict(text: str):
    """
    Try to parse Perplexity's output as JSON safely.
    If not valid JSON, return a dict with raw text.
    """
    if not text:
        return {"raw": ""}

    # Try direct parse
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try extracting JSON block
    m = re.search(r"\{.*\}", text, flags=re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass

    # Fallback raw
    return {"raw": text}
