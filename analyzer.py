import re
from datetime import datetime


def to_float(value):
    if value is None:
        return None
    text = str(value).replace("%", "").replace(",", "").strip()
    multiplier = 1
    if text.upper().endswith("K"):
        multiplier = 1_000
        text = text[:-1]
    elif text.upper().endswith("M"):
        multiplier = 1_000_000
        text = text[:-1]
    elif text.upper().endswith("B"):
        multiplier = 1_000_000_000
        text = text[:-1]
    match = re.search(r"-?\d+(\.\d+)?", text)
    return float(match.group(0)) * multiplier if match else None


def get_currency_from_country(country):
    mapping = {
        "US": "USD", "USA": "USD", "UNITED STATES": "USD",
        "GB": "GBP", "UK": "GBP", "UNITED KINGDOM": "GBP",
        "JP": "JPY", "JAPAN": "JPY",
    }
    return mapping.get(str(country).upper().strip(), "")


def event_weight(event):
    impact = str(event.get("impact", "")).lower()
    title = str(event.get("event", "")).lower()
    weight = 1
    if "high" in impact:
        weight += 3
    elif "medium" in impact:
        weight += 2
    elif "low" in impact:
        weight += 1
    for word in ["federal funds rate", "official bank rate", "policy rate", "interest rate", "fomc", "boe", "boj", "non-farm", "non farm", "nfp", "cpi", "pce", "gdp", "unemployment", "average hourly earnings", "ism services", "pmi", "jolts", "retail sales"]:
        if word in title:
            weight += 2
            break
    return min(weight, 6)


def classify_event(title):
    title = title.lower()
    if any(x in title for x in ["unemployment", "jobless claims", "claimant count"]):
        return "inverse"
    if any(x in title for x in ["non-farm", "non farm", "nfp", "employment change", "jolts", "job openings"]):
        return "normal"
    if any(x in title for x in ["cpi", "inflation", "pce", "average hourly earnings", "wages", "earnings"]):
        return "inflation"
    if any(x in title for x in ["gdp", "retail sales", "pmi", "ism services", "manufacturing", "services"]):
        return "growth"
    if any(x in title for x in ["federal funds rate", "official bank rate", "policy rate", "cash rate", "overnight rate", "interest rate"]):
        return "interest_rate"
    if any(x in title for x in ["fomc", "fed chair", "boe", "bailey", "mpc", "boj", "bank of japan", "ueda"]):
        return "central_bank_text"
    return "normal"


def analyze_calendar_event(event):
    title = event.get("event", "Economic Event")
    currency = get_currency_from_country(event.get("country", ""))
    if not currency:
        return None

    actual = to_float(event.get("actual"))
    forecast = to_float(event.get("forecast"))
    weight = event_weight(event)
    event_type = classify_event(title)

    if actual is None or forecast is None:
        return {"currency": currency, "score_change": 0, "gold_change": 0, "btc_change": 0, "reason": f"{title}: important {currency} event detected, but no actual/forecast value. News sentiment is needed for tone."}

    surprise = actual - forecast
    if surprise == 0:
        return {"currency": currency, "score_change": 0, "gold_change": 0, "btc_change": 0, "reason": f"{title}: actual matched forecast, neutral for {currency}."}

    score_change = 0
    reason = ""

    if event_type in ["normal", "growth"]:
        score_change = weight if surprise > 0 else -weight
        reason = f"{title}: actual {'beat' if surprise > 0 else 'missed'} forecast, {'bullish' if surprise > 0 else 'bearish'} {currency}."
    elif event_type == "inverse":
        score_change = -weight if surprise > 0 else weight
        reason = f"{title}: unemployment/jobless data {'worse' if surprise > 0 else 'better'} than forecast, {'bearish' if surprise > 0 else 'bullish'} {currency}."
    elif event_type == "inflation":
        score_change = weight if surprise > 0 else -weight
        reason = f"{title}: inflation/wage data {'beat' if surprise > 0 else 'missed'} forecast, {'bullish' if surprise > 0 else 'bearish'} {currency} through rate expectations."
    elif event_type == "interest_rate":
        score_change = (weight + 1) if surprise > 0 else -(weight + 1)
        reason = f"{title}: rate came out {'higher' if surprise > 0 else 'lower'} than forecast, {'strongly bullish' if surprise > 0 else 'strongly bearish'} {currency}."

    gold_change = 0
    btc_change = 0
    if currency == "USD":
        if score_change > 0:
            gold_change -= abs(score_change)
            btc_change -= max(1, abs(score_change) // 2)
            reason += " Stronger USD/rate expectations usually pressure XAUUSD and BTCUSD."
        elif score_change < 0:
            gold_change += abs(score_change)
            btc_change += max(1, abs(score_change) // 2)
            reason += " Weaker USD/rate expectations usually support XAUUSD and BTCUSD."
    if currency == "JPY":
        reason += " Stronger JPY can pressure USDJPY." if score_change > 0 else " Weaker JPY can support USDJPY."

    return {"currency": currency, "score_change": score_change, "gold_change": gold_change, "btc_change": btc_change, "reason": reason}


def analyze_news_item(item):
    text = f"{item.get('title', '')} {item.get('summary', '')}".lower()
    scores = {"USD": 0, "GBP": 0, "JPY": 0, "GOLD": 0, "BTC": 0}
    reasons = []

    def add(asset, points, reason):
        scores[asset] += points
        reasons.append(reason)

    if any(k in text for k in ["dollar strengthens", "usd strengthens", "stronger dollar", "strong dollar"]):
        add("USD", 3, "News detected stronger dollar: bullish USD."); add("GOLD", -2, "Stronger dollar detected: bearish XAUUSD."); add("BTC", -2, "Stronger dollar detected: bearish BTCUSD.")
    if any(k in text for k in ["dollar weakens", "usd weakens", "weaker dollar", "weak dollar"]):
        add("USD", -3, "News detected weaker dollar: bearish USD."); add("GOLD", 2, "Weaker dollar detected: bullish XAUUSD."); add("BTC", 2, "Weaker dollar detected: bullish BTCUSD.")
    if any(k in text for k in ["fed hawkish", "hawkish fed", "higher for longer", "rate hike", "higher interest rates"]):
        add("USD", 3, "Hawkish Fed/rate hike wording detected: bullish USD."); add("GOLD", -3, "Hawkish Fed/rate hike wording detected: bearish gold."); add("BTC", -3, "Hawkish Fed/rate hike wording detected: bearish BTCUSD.")
    if any(k in text for k in ["fed dovish", "dovish fed", "rate cut", "lower interest rates"]):
        add("USD", -3, "Dovish Fed/rate cut wording detected: bearish USD."); add("GOLD", 3, "Dovish Fed/rate cut wording detected: bullish gold."); add("BTC", 3, "Dovish Fed/rate cut wording detected: bullish BTCUSD.")
    if any(k in text for k in ["yields rise", "treasury yields rise", "higher yields", "bond yields rise"]):
        add("USD", 2, "Rising yields detected: bullish USD."); add("JPY", -1, "Rising yields can pressure JPY."); add("GOLD", -3, "Rising yields detected: bearish gold."); add("BTC", -2, "Rising yields detected: bearish BTCUSD.")
    if any(k in text for k in ["yields fall", "treasury yields fall", "lower yields", "bond yields fall"]):
        add("USD", -2, "Falling yields detected: bearish USD."); add("JPY", 1, "Falling yields can support JPY."); add("GOLD", 3, "Falling yields detected: bullish gold."); add("BTC", 2, "Falling yields detected: bullish BTCUSD.")
    if any(k in text for k in ["war", "conflict", "geopolitical", "safe haven", "safe-haven", "risk off", "risk-off", "market panic"]):
        add("GOLD", 4, "Geopolitical/risk-off wording detected: bullish gold safe-haven demand."); add("JPY", 2, "Risk-off wording detected: bullish JPY safe-haven demand."); add("GBP", -1, "Risk-off wording can pressure GBP."); add("BTC", -2, "Risk-off wording can pressure BTCUSD.")
    if any(k in text for k in ["risk on", "risk-on", "stocks rally", "nasdaq rises", "tech stocks rally"]):
        add("BTC", 2, "Risk-on market sentiment detected: bullish BTCUSD.")
    if any(k in text for k in ["boe hawkish", "hawkish boe", "uk rate hike", "pound strengthens", "gbp strengthens"]):
        add("GBP", 3, "GBP-positive BoE/pound wording detected.")
    if any(k in text for k in ["boe dovish", "dovish boe", "uk rate cut", "pound weakens", "gbp weakens"]):
        add("GBP", -3, "GBP-negative BoE/pound wording detected.")
    if any(k in text for k in ["boj hawkish", "hawkish boj", "japan rate hike", "yen strengthens", "jpy strengthens"]):
        add("JPY", 3, "JPY-positive BoJ/yen wording detected.")
    if any(k in text for k in ["boj dovish", "dovish boj", "japan keeps rates low", "yen weakens", "jpy weakens"]):
        add("JPY", -3, "JPY-negative BoJ/yen wording detected.")
    if any(k in text for k in ["bitcoin rises", "btc rises", "bitcoin rallies", "btc rallies", "crypto rallies", "bitcoin gains"]):
        add("BTC", 4, "Bitcoin/crypto bullish momentum news detected: bullish BTCUSD.")
    if any(k in text for k in ["bitcoin falls", "btc falls", "bitcoin drops", "btc drops", "crypto selloff", "crypto falls"]):
        add("BTC", -4, "Bitcoin/crypto bearish momentum news detected: bearish BTCUSD.")
    if any(k in text for k in ["spot bitcoin etf inflows", "bitcoin etf inflows", "institutional inflows", "crypto inflows"]):
        add("BTC", 4, "Bitcoin ETF/institutional inflow news detected: bullish BTCUSD.")
    if any(k in text for k in ["bitcoin etf outflows", "spot bitcoin etf outflows", "crypto outflows"]):
        add("BTC", -4, "Bitcoin ETF/outflow news detected: bearish BTCUSD.")
    if any(k in text for k in ["crypto regulation", "sec lawsuit", "crypto crackdown", "exchange hacked", "crypto hack"]):
        add("BTC", -3, "Negative crypto regulation/security news detected: bearish BTCUSD.")

    return scores, reasons


def apply_yield_analysis(yield_data):
    scores = {"USD": 0, "GBP": 0, "JPY": 0, "GOLD": 0, "BTC": 0}
    reasons = []
    ten_year = yield_data.get("us_10y")
    two_year = yield_data.get("us_2y")
    if ten_year is None:
        return scores, reasons
    if ten_year >= 4.5:
        scores["USD"] += 1; scores["GOLD"] -= 1; scores["JPY"] -= 1; scores["BTC"] -= 1
        reasons.append("US 10Y yield is elevated: supports USD and pressures gold/JPY/BTC.")
    elif ten_year <= 3.5:
        scores["USD"] -= 1; scores["GOLD"] += 1; scores["JPY"] += 1; scores["BTC"] += 1
        reasons.append("US 10Y yield is low: pressures USD and supports gold/JPY/BTC.")
    if two_year is not None and two_year > ten_year:
        scores["GOLD"] += 1
        reasons.append("US 2Y yield is above 10Y yield: recession concern can support gold.")
    return scores, reasons


def interpret_score(score):
    if score >= 7: return "Strong Bullish"
    if score >= 3: return "Bullish"
    if score >= 1: return "Mild Bullish"
    if score == 0: return "Neutral"
    if score <= -7: return "Strong Bearish"
    if score <= -3: return "Bearish"
    return "Mild Bearish"


def confidence(score):
    if abs(score) >= 8: return "High"
    if abs(score) >= 4: return "Medium"
    if abs(score) >= 1: return "Low"
    return "Neutral"


def technical_note(pair, bias):
    if "Bullish" in bias:
        return f"{pair}: look for buy confirmations only after bullish structure break, pullback, and rejection from support."
    if "Bearish" in bias:
        return f"{pair}: look for sell confirmations only after bearish structure break, pullback, and rejection from resistance."
    return f"{pair}: no clear fundamental bias. Wait for stronger data or cleaner technical setup."


def analyze_market(data):
    scores = {"USD": 0, "GBP": 0, "JPY": 0, "GOLD": 0, "BTC": 0}
    reasons = []

    for event in data.get("calendar", []):
        analyzed = analyze_calendar_event(event)
        if not analyzed:
            continue
        scores[analyzed["currency"]] += analyzed["score_change"]
        scores["GOLD"] += analyzed["gold_change"]
        scores["BTC"] += analyzed["btc_change"]
        reasons.append(analyzed["reason"])

    for item in data.get("news", []):
        ns, nr = analyze_news_item(item)
        for asset, value in ns.items():
            scores[asset] += value
        reasons.extend(nr)

    ys, yr = apply_yield_analysis(data.get("yields", {}))
    for asset, value in ys.items():
        scores[asset] += value
    reasons.extend(yr)

    pair_scores = {
        "USDJPY": scores["USD"] - scores["JPY"],
        "GBPUSD": scores["GBP"] - scores["USD"],
        "XAUUSD": scores["GOLD"] - scores["USD"],
        "BTCUSD": scores["BTC"] - scores["USD"],
    }

    pair_bias = {}
    for pair, score in pair_scores.items():
        bias = interpret_score(score)
        pair_bias[pair] = {"score": score, "bias": bias, "confidence": confidence(score), "technical_note": technical_note(pair, bias)}

    strongest = sorted(pair_bias.items(), key=lambda x: abs(x[1]["score"]), reverse=True)[0]

    return {
        "created_at": datetime.now().isoformat(),
        "asset_scores": scores,
        "pair_bias": pair_bias,
        "overall_confidence": strongest[1]["confidence"],
        "summary": f"Strongest current bias: {strongest[0]} is {strongest[1]['bias']} with {strongest[1]['confidence']} confidence.",
        "reasons": reasons[:60],
    }
