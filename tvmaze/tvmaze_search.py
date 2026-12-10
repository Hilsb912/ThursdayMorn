"""Search TVMaze for a film or series and keep a local search history."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROJECT_DIR = Path(__file__).resolve().parent
HISTORY_PATH = PROJECT_DIR / "history.json"
SEARCH_URL = "https://api.tvmaze.com/search/shows"


def search_tvmaze(title: str) -> list[dict[str, Any]]:
    """Fetch title matches from TVMaze's public show-search API."""
    request_url = f"{SEARCH_URL}?{urlencode({'q': title})}"
    request = Request(request_url, headers={"User-Agent": "tvmaze-search/1.0"})
    with urlopen(request, timeout=10) as response:
        search_matches = json.load(response)

    if not isinstance(search_matches, list):
        raise ValueError("TVMaze returned an unexpected response.")

    # Keep useful show details, not the API's wrapper score and response metadata.
    results = []
    for match in search_matches:
        if not isinstance(match, dict) or not isinstance(match.get("show"), dict):
            raise ValueError("TVMaze returned an invalid search result.")
        show = match["show"]
        results.append(
            {
                "id": show.get("id"),
                "name": show.get("name", "Unknown title"),
                "type": show.get("type"),
                "premiered": show.get("premiered"),
                "genres": show.get("genres", []),
                "url": show.get("url"),
                "summary": show.get("summary") or "",
                "image": (show.get("image") or {}).get("medium"),
            }
        )
    return results


def read_history() -> list[dict[str, Any]]:
    """Load prior searches, returning an empty list when no history exists yet."""
    if HISTORY_PATH.exists():
        with HISTORY_PATH.open("r", encoding="utf-8") as history_file:
            history = json.load(history_file)
        if not isinstance(history, list):
            raise ValueError(f"Search history must be a JSON list: {HISTORY_PATH}")
        return history
    return []


def record_search(title: str, results: list[dict[str, Any]]) -> None:
    """Append a title search and its TVMaze matches to the JSON history."""
    history = read_history()
    history.append(
        {
            "searched_at": datetime.now(timezone.utc).isoformat(),
            "title": title,
            "results": results,
        }
    )
    with HISTORY_PATH.open("w", encoding="utf-8") as history_file:
        json.dump(history, history_file, indent=2, ensure_ascii=False)
        history_file.write("\n")
