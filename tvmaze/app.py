"""Serve the TVMaze search interface and its local JSON API."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.error import URLError

from tvmaze_search import PROJECT_DIR, read_history, record_search, search_tvmaze

HOST = "127.0.0.1"
PORT = 8000
MAX_REQUEST_BYTES = 10_000


class TvMazeHandler(BaseHTTPRequestHandler):
    """Handle the app page, history requests, and title searches."""

    def do_GET(self) -> None:
        """Serve the web page or the saved search history."""
        if self.path == "/":
            self._send_app()
        elif self.path == "/api/history":
            try:
                self._send_json(200, read_history())
            except (OSError, ValueError) as error:
                self._send_json(500, {"error": f"Could not read search history: {error}"})
        else:
            self.send_error(404, "Not found")

    def do_POST(self) -> None:
        """Validate a title search, query TVMaze, and store its results."""
        if self.path != "/api/search":
            self.send_error(404, "Not found")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length > MAX_REQUEST_BYTES:
                self._send_json(413, {"error": "Search request is too large."})
                return
            payload = json.loads(self.rfile.read(content_length))
            if not isinstance(payload, dict) or not isinstance(payload.get("title"), str):
                raise ValueError("Provide a title to search for.")
            title = payload["title"].strip()
            if not title:
                raise ValueError("Provide a title to search for.")
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
            self._send_json(400, {"error": str(error)})
            return

        try:
            results = search_tvmaze(title)
        except (URLError, TimeoutError, ValueError) as error:
            self._send_json(502, {"error": f"TVMaze search failed: {error}"})
            return
        try:
            record_search(title, results)
        except (OSError, ValueError) as error:
            self._send_json(500, {"error": f"Could not save search history: {error}"})
            return
        self._send_json(200, {"title": title, "results": results})

    def _send_app(self) -> None:
        """Return the HTML application from the project directory."""
        try:
            app_path = Path(PROJECT_DIR) / "index.html"
            app_content = app_path.read_bytes()
        except OSError as error:
            self.send_error(500, f"Could not read the app: {error}")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(app_content)))
        self.end_headers()
        self.wfile.write(app_content)

    def _send_json(self, status: int, payload: Any) -> None:
        """Serialize a response as UTF-8 JSON with the supplied status."""
        response = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


def main() -> None:
    """Start the local web server on the loopback interface."""
    with HTTPServer((HOST, PORT), TvMazeHandler) as server:
        print(f"TVMaze Search is running at http://{HOST}:{PORT}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nTVMaze Search stopped.")


if __name__ == "__main__":
    main()
