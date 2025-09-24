nse_name_map = {
    "RELIANCE": "Reliance Industries Ltd",
    "TCS": "Tata Consultancy Services Ltd",
    "HDFCBANK": "HDFC Bank Ltd",
    "INFY": "Infosys Ltd",
    "ICICIBANK": "ICICI Bank Ltd",
    "LT": "Larsen & Toubro Ltd",
    "SBIN": "State Bank of India",
}

def normalize_stock(q: str):
    s = q.strip().upper()
    company = nse_name_map.get(s) or q.strip().title()
    symbol = s if s in nse_name_map else s.replace(" ", "")
    return symbol, company
