"""Tests for stock-market response normalization."""

import unittest
from unittest.mock import patch

from market_data import (
    LSE_FTSE_100_SYMBOLS,
    get_lse_market_movers,
    get_market_snapshot,
    get_stock,
    normalize_index,
    normalize_screener_quote,
)


class MarketDataTests(unittest.TestCase):
    def test_normalize_screener_quote(self) -> None:
        result = normalize_screener_quote(
            {
                "symbol": "ABC",
                "shortName": "Example Corp",
                "longName": "Example Corporation Limited",
                "regularMarketPrice": 12.5,
                "regularMarketChangePercent": -3.2,
                "currency": "USD",
                "fullExchangeName": "NasdaqGS",
            }
        )
        self.assertEqual(result["symbol"], "ABC")
        self.assertEqual(result["name"], "Example Corporation Limited")
        self.assertEqual(result["price"], 12.5)
        self.assertEqual(result["changePercent"], -3.2)

    def test_normalize_index_calculates_change_from_previous_close(self) -> None:
        result = normalize_index(
            "^TEST",
            "Test index",
            {
                "chart": {
                    "result": [
                        {
                            "meta": {
                                "regularMarketPrice": 105,
                                "chartPreviousClose": 100,
                                "currency": "USD",
                                "exchangeName": "Test Exchange",
                                "fiftyTwoWeekHigh": 120,
                                "fiftyTwoWeekLow": 80,
                            }
                        }
                    ]
                }
            },
            include_series=True,
        )
        self.assertEqual(result["change"], 5)
        self.assertEqual(result["changePercent"], 5)
        self.assertEqual(result["name"], "Test index")
        self.assertEqual(result["fiftyTwoWeekHigh"], 120)
        self.assertEqual(result["fiftyTwoWeekLow"], 80)

    def test_normalize_index_includes_chart_series(self) -> None:
        result = normalize_index(
            "ABC",
            "Example",
            {
                "chart": {
                    "result": [
                        {
                            "meta": {"regularMarketPrice": 12},
                            "timestamp": [100, 200, 300],
                            "indicators": {
                                "quote": [{"close": [10, None, 12]}]
                            },
                        }
                    ]
                }
            },
            include_series=True,
        )
        self.assertEqual(
            result["series"],
            [{"timestamp": 100, "price": 10}, {"timestamp": 300, "price": 12}],
        )

    def test_lse_movers_are_ranked_by_percentage_change(self) -> None:
        mock_quotes = {
            symbol: {
                "fulldayPrice": index + 100,
                "previousClose": 100,
                "fulldayChangePercent": index - 50,
                "fulldayChange": index - 50,
            }
            for index, symbol in enumerate(LSE_FTSE_100_SYMBOLS)
        }
        with patch("market_data._fetch_lse_spark", return_value=(mock_quotes, [])):
            result = get_lse_market_movers()
        self.assertEqual(result["gainers"][0]["changePercent"], 49)
        self.assertEqual(result["losers"][0]["changePercent"], -50)
        self.assertEqual(result["gainers"][0]["currency"], "GBp")

    def test_unknown_exchange_is_rejected(self) -> None:
        with patch("market_data.get_index") as get_index:
            with self.assertRaises(ValueError):
                get_market_snapshot("UNKNOWN")
        get_index.assert_not_called()

    def test_invalid_stock_symbol_is_rejected_before_fetch(self) -> None:
        with patch("market_data.fetch_json") as fetch:
            with self.assertRaises(ValueError):
                get_stock("ABC/../../invalid")
        fetch.assert_not_called()

    def test_selected_stock_includes_52_week_range_and_news(self) -> None:
        chart_payload = {
            "chart": {
                "result": [
                    {
                        "meta": {
                            "symbol": "HSBA.L",
                            "longName": "HSBC Holdings plc",
                            "regularMarketPrice": 100,
                            "chartPreviousClose": 98,
                            "currency": "GBp",
                            "fiftyTwoWeekHigh": 120,
                            "fiftyTwoWeekLow": 80,
                            "regularMarketDayHigh": 102,
                            "regularMarketDayLow": 97,
                        },
                        "timestamp": [100, 200],
                        "indicators": {"quote": [{"close": [99, 100]}]},
                    }
                ]
            }
        }
        rss_feed = """<?xml version="1.0"?>
            <rss><channel>
              <item>
                <title>HSBC shares update</title>
                <link>https://finance.yahoo.com/news/hsbc-update</link>
                <pubDate>Thu, 17 Dec 2026 10:00:00 GMT</pubDate>
                <source>Example News</source>
              </item>
            </channel></rss>"""
        with patch("market_data.fetch_json", return_value=chart_payload), patch(
            "market_data.fetch_text", return_value=rss_feed
        ):
            result = get_stock("HSBA.L")

        self.assertEqual(result["name"], "HSBC Holdings plc")
        self.assertEqual(result["fiftyTwoWeekHigh"], 120)
        self.assertEqual(result["fiftyTwoWeekLow"], 80)
        self.assertEqual(result["dayHigh"], 102)
        self.assertEqual(result["dayLow"], 97)
        self.assertEqual(result["news"][0]["title"], "HSBC shares update")
        self.assertEqual(result["news"][0]["publisher"], "Example News")
        self.assertIsNone(result["newsError"])


if __name__ == "__main__":
    unittest.main()
