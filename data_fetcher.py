import requests
from datetime import datetime, timedelta
from config import FINNHUB_API_KEY, ALPHAVANTAGE_API_KEY, FRED_API_KEY


def fetch_market_data():
    return {
        "calendar": fetch_finnhub_calendar(),
        "news": fetch_alpha_vantage_news(),
        "yields": fetch_fred_yields()
    }


def fetch_finnhub_calendar():
    if not FINNHUB_API_KEY:
        print("No Finnhub API key found. Using demo calendar data.")
        return demo_calendar_data()

    today = datetime.utcnow().date()
    end_date = today + timedelta(days=7)
    url = "https://finnhub.io/api/v1/calendar/economic"
    params = {"from": today.isoformat(), "to": end_date.isoformat(), "token": FINNHUB_API_KEY}

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        events = response.json().get("economicCalendar", [])

        cleaned = []
        for event in events:
            country = str(event.get("country", "")).upper().strip()
            if country == "UK":
                country = "GB"
            if country not in ["US", "GB", "JP"]:
                continue

            cleaned.append({
                "event": event.get("event", "") or event.get("title", ""),
                "country": country,
                "actual": event.get("actual", ""),
                "forecast": event.get("estimate", "") or event.get("forecast", ""),
                "previous": event.get("prev", "") or event.get("previous", ""),
                "impact": event.get("impact", "Medium"),
                "time": event.get("time", "")
            })

        if not cleaned:
            print("No US/GB/JP events found. Using demo calendar data.")
            return demo_calendar_data()

        print(f"Loaded {len(cleaned)} live Finnhub economic events.")
        return cleaned
    except Exception as e:
        print("Finnhub API error:", e)
        return demo_calendar_data()


def fetch_alpha_vantage_news():
    if not ALPHAVANTAGE_API_KEY:
        print("No Alpha Vantage API key found. Using demo news data.")
        return demo_news_data()

    url = "https://www.alphavantage.co/query"
    params = {
        "function": "NEWS_SENTIMENT",
        "topics": "financial_markets,economy_macro,blockchain",
        "sort": "LATEST",
        "limit": 50,
        "apikey": ALPHAVANTAGE_API_KEY
    }

    try:
        response = requests.get(url, params=params, timeout=25)
        response.raise_for_status()
        data = response.json()

        if "Note" in data:
            print("Alpha Vantage API limit message:", data["Note"])
            return demo_news_data()
        if "Information" in data:
            print("Alpha Vantage information message:", data["Information"])
            return demo_news_data()

        feed = data.get("feed", [])
        important_words = [
            "dollar", "usd", "fed", "fomc", "treasury", "yield", "yields",
            "inflation", "cpi", "pce", "jobs", "payroll", "unemployment",
            "rate cut", "rate hike", "interest rates", "gdp", "pmi", "retail sales",
            "pound", "gbp", "boe", "bailey", "uk economy", "britain",
            "yen", "jpy", "boj", "bank of japan", "ueda", "japan",
            "gold", "xau", "war", "geopolitical", "safe haven", "safe-haven",
            "risk-off", "risk off", "risk-on", "risk on", "recession",
            "bitcoin", "btc", "crypto", "cryptocurrency", "ethereum", "eth",
            "spot bitcoin etf", "bitcoin etf", "crypto etf", "blackrock bitcoin",
            "coinbase", "binance", "sec crypto", "crypto regulation",
            "institutional inflows", "crypto inflows", "crypto outflows"
        ]

        cleaned = []
        for item in feed:
            title = item.get("title", "")
            summary = item.get("summary", "")
            text = f"{title} {summary}".lower()
            if not any(word in text for word in important_words):
                continue
            cleaned.append({
                "title": title,
                "summary": summary,
                "url": item.get("url", ""),
                "source": item.get("source", ""),
                "sentiment_score": item.get("overall_sentiment_score", ""),
                "sentiment_label": item.get("overall_sentiment_label", ""),
                "time": item.get("time_published", "")
            })

        if not cleaned:
            print("No important USD/GBP/JPY/Gold/BTC news found. Using demo news data.")
            return demo_news_data()

        print(f"Loaded {len(cleaned)} live Alpha Vantage news items.")
        return cleaned
    except Exception as e:
        print("Alpha Vantage API error:", e)
        return demo_news_data()


def fetch_fred_latest_series(series_id):
    if not FRED_API_KEY:
        print("No FRED API key found. Using demo yield data.")
        return None

    today = datetime.utcnow().date()
    start_date = today - timedelta(days=30)
    url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "observation_start": start_date.isoformat(),
        "sort_order": "desc",
        "limit": 10
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        observations = response.json().get("observations", [])
        for obs in observations:
            value = obs.get("value")
            if value and value != ".":
                return {"series_id": series_id, "date": obs.get("date"), "value": float(value)}
        return None
    except Exception as e:
        print(f"FRED API error for {series_id}:", e)
        return None


def fetch_fred_yields():
    ten = fetch_fred_latest_series("DGS10")
    two = fetch_fred_latest_series("DGS2")

    if ten is None:
        ten = {"series_id": "DGS10", "date": datetime.now().date().isoformat(), "value": 4.55, "demo": True}
    if two is None:
        two = {"series_id": "DGS2", "date": datetime.now().date().isoformat(), "value": 4.85, "demo": True}

    source = "FRED"
    if ten.get("demo") or two.get("demo"):
        source = "Demo/Fallback"

    print(f"US 10Y yield loaded: {ten['value']} from {ten['date']}")
    print(f"US 2Y yield loaded: {two['value']} from {two['date']}")

    return {
        "us_10y": ten["value"],
        "us_2y": two["value"],
        "us_10y_date": ten["date"],
        "us_2y_date": two["date"],
        "source": source
    }


def demo_calendar_data():
    return [
        {"event": "US CPI y/y", "country": "US", "actual": "3.6%", "forecast": "3.3%", "previous": "3.2%", "impact": "High", "time": datetime.now().isoformat()},
        {"event": "UK GDP m/m", "country": "GB", "actual": "0.0%", "forecast": "0.2%", "previous": "0.3%", "impact": "Medium", "time": datetime.now().isoformat()},
        {"event": "Japan BOJ Policy Rate", "country": "JP", "actual": "0.75%", "forecast": "0.75%", "previous": "0.75%", "impact": "High", "time": datetime.now().isoformat()}
    ]


def demo_news_data():
    return [
        {"title": "Dollar strengthens as US inflation beats forecasts and Treasury yields rise", "summary": "Markets price in a more hawkish Federal Reserve path after inflation data.", "url": "", "source": "Demo", "sentiment_score": "0.25", "sentiment_label": "Bullish", "time": datetime.now().isoformat()},
        {"title": "Gold falls as higher yields reduce demand for non-yielding assets", "summary": "XAUUSD remains pressured by stronger dollar and rising yields.", "url": "", "source": "Demo", "sentiment_score": "-0.18", "sentiment_label": "Bearish", "time": datetime.now().isoformat()},
        {"title": "Geopolitical tension keeps safe-haven demand alive", "summary": "War risk remains a supportive factor for gold and the Japanese yen.", "url": "", "source": "Demo", "sentiment_score": "-0.30", "sentiment_label": "Bearish", "time": datetime.now().isoformat()},
        {"title": "Bitcoin ETF inflows increase as risk appetite improves", "summary": "Institutional inflows support Bitcoin while broader risk sentiment improves.", "url": "", "source": "Demo", "sentiment_score": "0.35", "sentiment_label": "Bullish", "time": datetime.now().isoformat()}
    ]
