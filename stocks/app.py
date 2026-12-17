"""Serve a local stock-market dashboard and its JSON API."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

from market_data import get_market_snapshot, get_stock, search_stocks
from settings import SETTINGS

APP_DIR = Path(__file__).resolve().parent


class StocksHandler(BaseHTTPRequestHandler):
    """Serve the dashboard and request market data."""

    def do_GET(self) -> None:
        request = urlsplit(self.path)
        if request.path == "/":
            self._send_app()
        elif request.path == "/api/config":
            self._send_json(
                200,
                {
                    "defaultExchange": SETTINGS.default_exchange,
                    "refreshIntervalSeconds": SETTINGS.refresh_interval_seconds,
                    "chartRange": SETTINGS.chart_range,
                    "chartInterval": SETTINGS.chart_interval,
                },
            )
        elif request.path == "/api/market":
            exchange = parse_qs(request.query).get("exchange", ["LSE"])[0]
            self._run_api(lambda: get_market_snapshot(exchange))
        elif request.path == "/api/search":
            query = parse_qs(request.query).get("q", [""])[0]
            self._run_api(lambda: {"results": search_stocks(query)})
        elif request.path == "/api/stock":
            symbol = parse_qs(request.query).get("symbol", [""])[0]
            self._run_api(lambda: get_stock(symbol))
        else:
            self.send_error(404, "Not found")

    def _run_api(self, operation: Callable[[], Any]) -> None:
        try:
            result = operation()
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except (URLError, TimeoutError, OSError) as error:
            self._send_json(502, {"error": f"Yahoo Finance request failed: {error}"})
        except Exception as error:
            self._send_json(502, {"error": f"Could not load market data: {error}"})
        else:
            self._send_json(200, result)

    def _send_app(self) -> None:
        try:
            app_content = (APP_DIR / "index.html").read_bytes()
        except OSError as error:
            self.send_error(500, f"Could not read the app: {error}")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(app_content)))
        self.end_headers()
        self.wfile.write(app_content)

    def _send_json(self, status: int, payload: Any) -> None:
        response = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


def main() -> None:
    """Start the dashboard on the local machine."""
    with ThreadingHTTPServer((SETTINGS.host, SETTINGS.port), StocksHandler) as server:
        print(f"Stocks dashboard is running at http://{SETTINGS.host}:{SETTINGS.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStocks dashboard stopped.")


if __name__ == "__main__":
    main()
