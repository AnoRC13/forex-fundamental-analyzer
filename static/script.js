function biasClass(bias) {
    const b = String(bias || "").toLowerCase();
    if (b.includes("bullish")) return "bullish";
    if (b.includes("bearish")) return "bearish";
    return "neutral";
}

function formatTime(value) {
    if (!value) return "-";
    try {
        if (String(value).includes("T") || String(value).includes("-")) {
            return new Date(value).toLocaleString();
        }
    } catch (error) {
        return value;
    }
    return value;
}

function renderAssetScores(scores) {
    const el = document.getElementById("assetScores");
    el.innerHTML = "";
    for (const [asset, score] of Object.entries(scores || {})) {
        el.innerHTML += `<div class="score"><strong>${asset}</strong><span class="score-value">${score}</span></div>`;
    }
}

function renderPairBias(pairBias) {
    const el = document.getElementById("pairTable");
    el.innerHTML = "";
    if (!pairBias || Object.keys(pairBias).length === 0) {
        el.innerHTML = `<tr><td colspan="5">No pair bias found.</td></tr>`;
        return;
    }
    for (const [pair, info] of Object.entries(pairBias)) {
        el.innerHTML += `
            <tr>
                <td><strong>${pair}</strong></td>
                <td><span class="badge ${biasClass(info.bias)}">${info.bias}</span></td>
                <td>${info.score}</td>
                <td>${info.confidence}</td>
                <td>${info.technical_note || "-"}</td>
            </tr>`;
    }
}

function renderYields(y) {
    const el = document.getElementById("yieldData");
    if (!y) {
        el.innerHTML = `<tr><td colspan="4">No yield data loaded.</td></tr>`;
        return;
    }
    el.innerHTML = `
        <tr><td>US 10-Year Treasury Yield</td><td>${y.us_10y ?? "-"}</td><td>${y.us_10y_date || "-"}</td><td>${y.source || "-"}</td></tr>
        <tr><td>US 2-Year Treasury Yield</td><td>${y.us_2y ?? "-"}</td><td>${y.us_2y_date || "-"}</td><td>${y.source || "-"}</td></tr>`;
}

function renderCalendarEvents(events) {
    const el = document.getElementById("calendarEvents");
    el.innerHTML = "";
    if (!events || events.length === 0) {
        el.innerHTML = `<tr><td colspan="7">No calendar events loaded.</td></tr>`;
        return;
    }
    events.slice(0, 35).forEach(event => {
        el.innerHTML += `
            <tr>
                <td>${event.time || "-"}</td><td>${event.country || "-"}</td><td>${event.event || "-"}</td>
                <td>${event.actual || "-"}</td><td>${event.forecast || "-"}</td><td>${event.previous || "-"}</td><td>${event.impact || "-"}</td>
            </tr>`;
    });
}

function renderMarketNews(newsItems) {
    const el = document.getElementById("marketNews");
    el.innerHTML = "";
    if (!newsItems || newsItems.length === 0) {
        el.innerHTML = `<tr><td colspan="4">No market news loaded.</td></tr>`;
        return;
    }
    newsItems.slice(0, 20).forEach(news => {
        const headline = news.url ? `<a href="${news.url}" target="_blank">${news.title || "-"}</a>` : `${news.title || "-"}`;
        el.innerHTML += `
            <tr>
                <td>${formatTime(news.time)}</td><td>${news.source || "-"}</td>
                <td>${headline}<br><small>${news.summary || ""}</small></td>
                <td>${news.sentiment_label || news.sentiment_score || "-"}</td>
            </tr>`;
    });
}

function renderReasons(reasonsData) {
    const el = document.getElementById("reasons");
    el.innerHTML = "";
    if (!reasonsData || reasonsData.length === 0) {
        el.innerHTML = "<li>No reasons detected.</li>";
        return;
    }
    reasonsData.forEach(reason => { el.innerHTML += `<li>${reason}</li>`; });
}

async function runAnalysis() {
    const button = document.getElementById("runBtn");
    button.disabled = true;
    button.textContent = "Analyzing...";

    try {
        const response = await fetch("/api/analyze");
        const data = await response.json();

        document.getElementById("summary").textContent = data.summary || "Analysis completed.";
        document.getElementById("updated").textContent = "Last updated: " + formatTime(data.created_at);

        renderAssetScores(data.asset_scores);
        renderPairBias(data.pair_bias);
        renderYields(data.yield_data);
        renderCalendarEvents(data.live_calendar_events);
        renderMarketNews(data.market_news);
        renderReasons(data.reasons);
        await loadHistory();
    } catch (error) {
        alert("Analysis failed: " + error.message);
    } finally {
        button.disabled = false;
        button.textContent = "Run Analysis";
    }
}

async function loadHistory() {
    const response = await fetch("/api/history");
    const data = await response.json();
    const el = document.getElementById("history");
    el.innerHTML = "";
    if (!data || data.length === 0) {
        el.innerHTML = `<tr><td colspan="5">No history yet.</td></tr>`;
        return;
    }
    data.forEach(row => {
        el.innerHTML += `
            <tr>
                <td>${formatTime(row.created_at)}</td>
                <td><span class="badge ${biasClass(row.usdjpy_bias)}">${row.usdjpy_bias}</span></td>
                <td><span class="badge ${biasClass(row.gbpusd_bias)}">${row.gbpusd_bias}</span></td>
                <td><span class="badge ${biasClass(row.xauusd_bias)}">${row.xauusd_bias}</span></td>
                <td><span class="badge ${biasClass(row.btcusd_bias)}">${row.btcusd_bias || "Neutral"}</span></td>
            </tr>`;
    });
}

loadHistory();
