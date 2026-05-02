# Forex Fundamental Analyzer Web App - Final

Analyzes trusted market data for USDJPY, GBPUSD, XAUUSD, and BTCUSD.

Sources:
- Finnhub Economic Calendar
- Alpha Vantage News Sentiment
- FRED Treasury Yields

Run:
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py

Open:
http://127.0.0.1:5000

Put API keys in .env, not config.py.
