from flask import Flask, render_template, jsonify
from database import init_db, save_analysis, get_recent_analyses
from data_fetcher import fetch_market_data
from analyzer import analyze_market
from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze")
def api_analyze():
    data = fetch_market_data()
    result = analyze_market(data)
    analysis_id = save_analysis(result)

    result["analysis_id"] = analysis_id
    result["live_calendar_events"] = data.get("calendar", [])
    result["market_news"] = data.get("news", [])
    result["yield_data"] = data.get("yields", {})

    return jsonify(result)


@app.route("/api/history")
def api_history():
    return jsonify(get_recent_analyses())


if __name__ == "__main__":
    init_db()
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
