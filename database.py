import sqlite3
import os
import json
from datetime import datetime
from config import DB_PATH


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        usd_score REAL NOT NULL,
        gbp_score REAL NOT NULL,
        jpy_score REAL NOT NULL,
        gold_score REAL NOT NULL,
        btc_score REAL DEFAULT 0,
        usdjpy_bias TEXT NOT NULL,
        gbpusd_bias TEXT NOT NULL,
        xauusd_bias TEXT NOT NULL,
        btcusd_bias TEXT DEFAULT 'Neutral',
        confidence TEXT NOT NULL,
        summary TEXT NOT NULL,
        raw_json TEXT NOT NULL
    )
    """)

    for statement in [
        "ALTER TABLE analyses ADD COLUMN btc_score REAL DEFAULT 0",
        "ALTER TABLE analyses ADD COLUMN btcusd_bias TEXT DEFAULT 'Neutral'"
    ]:
        try:
            cur.execute(statement)
        except sqlite3.OperationalError:
            pass

    conn.commit()
    conn.close()


def save_analysis(result):
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().isoformat()

    cur.execute("""
    INSERT INTO analyses (
        created_at, usd_score, gbp_score, jpy_score, gold_score, btc_score,
        usdjpy_bias, gbpusd_bias, xauusd_bias, btcusd_bias,
        confidence, summary, raw_json
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        now,
        result["asset_scores"].get("USD", 0),
        result["asset_scores"].get("GBP", 0),
        result["asset_scores"].get("JPY", 0),
        result["asset_scores"].get("GOLD", 0),
        result["asset_scores"].get("BTC", 0),
        result["pair_bias"].get("USDJPY", {}).get("bias", "Neutral"),
        result["pair_bias"].get("GBPUSD", {}).get("bias", "Neutral"),
        result["pair_bias"].get("XAUUSD", {}).get("bias", "Neutral"),
        result["pair_bias"].get("BTCUSD", {}).get("bias", "Neutral"),
        result.get("overall_confidence", "Neutral"),
        result.get("summary", ""),
        json.dumps(result)
    ))

    analysis_id = cur.lastrowid
    conn.commit()
    conn.close()
    return analysis_id


def get_recent_analyses(limit=30):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM analyses ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows
