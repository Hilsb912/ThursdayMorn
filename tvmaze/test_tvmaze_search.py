"""Unit tests for TVMaze searching and local history."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tvmaze_search


def configure_api_response(urlopen_mock, payload):
    """Make the mocked TVMaze response return the supplied JSON payload."""
    response = io.BytesIO(json.dumps(payload).encode("utf-8"))
    urlopen_mock.return_value.__enter__.return_value = response


def sample_search_response():
    """Build one representative TVMaze search result for tests."""
    return [
        {
            "score": 0.9,
            "show": {
                "id": 10,
                "name": "Example",
                "type": "Scripted",
                "premiered": "2020-01-01",
                "genres": ["Drama"],
                "url": "https://www.tvmaze.com/shows/10/example",
                "summary": "<p>A sample show.</p>",
                "image": {"medium": "https://static.tvmaze.com/example.jpg"},
            },
        }
    ]


class TvmazeSearchTests(unittest.TestCase):
    """Verify search response handling and JSON history behavior."""

    def setUp(self):
        """Give each test an isolated history file."""
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.history_path = Path(temporary_directory.name) / "history.json"
        history_patch = patch.object(tvmaze_search, "HISTORY_PATH", self.history_path)
        history_patch.start()
        self.addCleanup(history_patch.stop)

    @patch("tvmaze_search.urlopen")
    def test_search_tvmaze_builds_query_and_extracts_show_details(self, urlopen_mock):
        # Verify the API query is encoded and useful details are retained.
        configure_api_response(urlopen_mock, sample_search_response())

        results = tvmaze_search.search_tvmaze("Example Name")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Example")
        self.assertEqual(results[0]["image"], "https://static.tvmaze.com/example.jpg")
        request = urlopen_mock.call_args.args[0]
        self.assertIn("q=Example+Name", request.full_url)

    def test_record_search_appends_to_existing_history(self):
        # Preserve older entries while adding new-format searches without a media filter.
        self.history_path.write_text(
            '[{"title": "Earlier", "media_type": "series"}]', encoding="utf-8"
        )
        results = [{"id": 7, "name": "Sample", "type": "Scripted"}]

        tvmaze_search.record_search("Sample", results)

        history = json.loads(self.history_path.read_text(encoding="utf-8"))
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["media_type"], "series")
        self.assertNotIn("media_type", history[-1])
        self.assertEqual(history[-1]["results"], results)
        self.assertIn("searched_at", history[-1])

    # A missing history file is the normal first-run state, not an error.
    def test_read_history_returns_empty_list_when_file_is_missing(self):
        self.assertEqual(tvmaze_search.read_history(), [])

    def test_search_tvmaze_rejects_malformed_results(self):
        # Reject malformed API data instead of treating it as an empty success.
        with patch("tvmaze_search.urlopen") as urlopen_mock:
            configure_api_response(urlopen_mock, [{"not_show": {}}])
            with self.assertRaisesRegex(ValueError, "invalid search result"):
                tvmaze_search.search_tvmaze("Bad response")


if __name__ == "__main__":
    unittest.main()
