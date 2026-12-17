# Market Pulse

A local stock dashboard for major market indices, the day's biggest movers on
the London Stock Exchange or US markets, and stock lookup by ticker or company
name. LSE movers are ranked from FTSE 100 constituents. Choose an index as the
benchmark to compare against a stock's daily percentage move; select a mover
or search result to see its intraday price chart.

## Run

Requires Python 3.9 or newer. No third-party packages or API key are needed.

```powershell
python app.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Press `Ctrl+C` in the
terminal to stop the server. The dashboard refreshes market data every minute;
use **Refresh** to request it sooner.

Data is fetched from Yahoo Finance's public endpoints. Intraday charts show
available 5-minute prices during the latest trading day (not overnight trading).
Quotes may be delayed, and availability depends on Yahoo Finance. This dashboard
is informational and is not investment advice.

## Tests

```powershell
python -m unittest
```
