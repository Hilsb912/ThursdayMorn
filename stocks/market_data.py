"""Fetch current market data from Yahoo Finance's public endpoints."""

import json
import re
from datetime import datetime, timezone
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from typing import Any
from urllib.error import HTTPError

BASE_URL = "https://query1.finance.yahoo.com"
USER_AGENT = "ThursdayMorn-Stocks/1.0"
INDEXES = (
    ("S&P 500", "^GSPC"),
    ("Dow Jones", "^DJI"),
    ("Nasdaq Composite", "^IXIC"),
    ("Russell 2000", "^RUT"),
    ("FTSE 100", "^FTSE"),
    ("DAX", "^GDAXI"),
    ("Nikkei 225", "^N225"),
)
SYMBOL_PATTERN = re.compile(r"^[A-Za-z0-9.^=-]{1,32}$")
LSE_FTSE_100_SYMBOLS = (
    "III.L", "ABDN.L", "ADM.L", "AAF.L", "ALW.L", "AAL.L", "ANTO.L", "ABF.L",
    "AZN.L", "AUTO.L", "AV.L", "BAB.L", "BA.L", "BBY.L", "BARC.L", "BTRW.L",
    "BP.L", "BATS.L", "BLND.L", "BT-A.L", "BNZL.L", "BRBY.L", "CNA.L", "CCEP.L",
    "CCH.L", "CPG.L", "CCC.L", "CTEC.L", "CRDA.L", "DCC.L", "DGE.L", "DPLM.L",
    "EZJ.L", "EDV.L", "EXPN.L", "FCIT.L", "FRES.L", "GAW.L", "GLEN.L", "GSK.L",
    "HLN.L", "HLMA.L", "HSX.L", "HWDN.L", "HSBA.L", "ICG.L", "IGG.L", "IHG.L",
    "IMI.L", "IMB.L", "INF.L", "IAG.L", "ITRK.L", "INVP.L", "ITH.L", "JD.L",
    "BGEO.L", "KGF.L", "LAND.L", "LGEN.L", "LLOY.L", "LMP.L", "LSEG.L", "MNG.L",
    "MKS.L", "MRO.L", "MTLN.L", "NG.L", "NWG.L", "NXT.L", "PSON.L", "PSH.L",
    "PCT.L", "PRU.L", "RKT.L", "REL.L", "RTO.L", "RIO.L", "RR.L", "SGE.L",
    "SBRY.L", "SMT.L", "SGRO.L", "SVT.L", "SHEL.L", "SMIN.L", "SN.L", "SPX.L",
    "SSE.L", "STAN.L", "SDLF.L", "STJ.L", "TSCO.L", "BBOX.L", "ULVR.L", "UU.L",
    "VOD.L", "WEIR.L", "WTB.L", "WPP.L",
)


def fetch_json(url: str) -> dict[str, Any]:
    """Fetch and decode a Yahoo Finance JSON response."""
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=12) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("Yahoo Finance returned an unexpected response.")
    return payload


def _screener_quotes(payload: dict[str, Any]) -> list[dict[str, Any]]:
    finance = payload.get("finance", {})
    results = finance.get("result") if isinstance(finance, dict) else None
    if not isinstance(results, list) or not results:
        raise ValueError("Yahoo Finance returned no screener results.")
    quotes = results[0].get("quotes")
    if not isinstance(quotes, list):
        raise ValueError("Yahoo Finance returned invalid screener data.")
    return [quote_data for quote_data in quotes if isinstance(quote_data, dict)]


def normalize_screener_quote(quote_data: dict[str, Any]) -> dict[str, Any]:
    """Return the fields used by the market movers table."""
    return {
        "symbol": quote_data.get("symbol", ""),
        "name": quote_data.get("shortName") or quote_data.get("longName") or "",
        "price": quote_data.get("regularMarketPrice"),
        "changePercent": quote_data.get("regularMarketChangePercent"),
        "currency": quote_data.get("currency", "USD"),
        "exchange": quote_data.get("fullExchangeName") or quote_data.get("exchange", ""),
    }


def get_market_movers(screen_id: str) -> list[dict[str, Any]]:
    """Return the most active daily gainers or losers from Yahoo Finance."""
    query = urlencode(
        {"formatted": "false", "scrIds": screen_id, "count": "10", "region": "US"}
    )
    payload = fetch_json(f"{BASE_URL}/v1/finance/screener/predefined/saved?{query}")
    return [normalize_screener_quote(item) for item in _screener_quotes(payload)]


def normalize_index(
    symbol: str, name: str, payload: dict[str, Any], include_series: bool = False
) -> dict[str, Any]:
    """Extract the latest price and daily change from a chart response."""
    chart = payload.get("chart", {})
    results = chart.get("result") if isinstance(chart, dict) else None
    if not isinstance(results, list) or not results or not isinstance(results[0], dict):
        error = chart.get("error") if isinstance(chart, dict) else None
        message = error.get("description") if isinstance(error, dict) else None
        raise ValueError(message or f"Yahoo Finance returned no data for {symbol}.")

    meta = results[0].get("meta", {})
    price = meta.get("regularMarketPrice")
    previous_close = meta.get("chartPreviousClose") or meta.get("previousClose")
    indicators = results[0].get("indicators", {})
    quote_list = indicators.get("quote", []) if isinstance(indicators, dict) else []
    closes = quote_list[0].get("close", []) if quote_list else []
    timestamps = results[0].get("timestamp", [])
    if price is None:
        price = next((value for value in reversed(closes) if value is not None), None)
    if price is None:
        raise ValueError(f"Yahoo Finance returned no current price for {symbol}.")

    change = price - previous_close if previous_close is not None else None
    change_percent = (change / previous_close * 100) if change is not None and previous_close else None
    market_time = meta.get("regularMarketTime")
    return {
        "symbol": symbol,
        "name": name,
        "price": price,
        "previousClose": previous_close,
        "change": change,
        "changePercent": change_percent,
        "currency": meta.get("currency", ""),
        "exchange": meta.get("exchangeName", ""),
        "series": [
            {"timestamp": timestamp, "price": close}
            for timestamp, close in zip(timestamps, closes)
            if close is not None
        ]
        if include_series
        else [],
        "marketTime": datetime.fromtimestamp(market_time, timezone.utc).isoformat()
        if isinstance(market_time, (int, float))
        else None,
    }


def get_index(name: str, symbol: str) -> dict[str, Any]:
    """Fetch one index's latest quote."""
    encoded_symbol = quote(symbol, safe="")
    payload = fetch_json(
        f"{BASE_URL}/v8/finance/chart/{encoded_symbol}?{urlencode({'range': '1d', 'interval': '1m'})}"
    )
    return normalize_index(symbol, name, payload)


def _fetch_lse_spark(symbols: tuple[str, ...]) -> tuple[dict[str, Any], list[str]]:
    """Fetch intraday quotes in batches, isolating unsupported symbols as needed."""
    if not symbols:
        return {}, []
    query = urlencode(
        {"symbols": ",".join(symbols), "range": "1d", "interval": "5m"}
    )
    try:
        payload = fetch_json(f"{BASE_URL}/v8/finance/spark?{query}")
    except HTTPError as error:
        if error.code != 400 or len(symbols) == 1:
            if len(symbols) == 1:
                return {}, [f"{symbols[0]}: {error}"]
            raise
        midpoint = len(symbols) // 2
        left, left_errors = _fetch_lse_spark(symbols[:midpoint])
        right, right_errors = _fetch_lse_spark(symbols[midpoint:])
        return {**left, **right}, left_errors + right_errors
    if not isinstance(payload, dict):
        raise ValueError("Yahoo Finance returned invalid LSE market data.")
    return payload, []


def get_lse_market_movers() -> dict[str, Any]:
    """Rank the FTSE 100 constituents by today's percentage change."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    batches = [
        LSE_FTSE_100_SYMBOLS[start : start + 25]
        for start in range(0, len(LSE_FTSE_100_SYMBOLS), 25)
    ]
    quotes: dict[str, Any] = {}
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(_fetch_lse_spark, batch) for batch in batches]
        for future in as_completed(futures):
            batch_quotes, batch_errors = future.result()
            quotes.update(batch_quotes)
            errors.extend(batch_errors)

    movers = []
    for symbol in LSE_FTSE_100_SYMBOLS:
        quote_data = quotes.get(symbol)
        if not isinstance(quote_data, dict):
            errors.append(f"{symbol}: no quote data returned")
            continue
        closes = quote_data.get("close")
        previous_close = quote_data.get("chartPreviousClose") or quote_data.get("previousClose")
        price = quote_data.get("fulldayPrice")
        if price is None and isinstance(closes, list):
            price = next((value for value in reversed(closes) if value is not None), None)
        if price is None or not isinstance(previous_close, (int, float)) or not previous_close:
            errors.append(f"{symbol}: incomplete quote data")
            continue
        change = quote_data.get("fulldayChange")
        if change is None:
            change = price - previous_close
        percent = quote_data.get("fulldayChangePercent")
        if percent is None:
            percent = change / previous_close * 100
        movers.append(
            {
                "symbol": symbol,
                "name": symbol.removesuffix(".L"),
                "price": price,
                "changePercent": percent,
                "currency": "GBp",
                "exchange": "London Stock Exchange",
            }
        )
    if not movers:
        raise ValueError("Yahoo Finance returned no usable LSE quotes.")
    movers.sort(key=lambda item: item["changePercent"])
    return {
        "gainers": list(reversed(movers[-10:])),
        "losers": movers[:10],
        "errors": errors,
    }


def get_market_snapshot(exchange: str = "LSE") -> dict[str, Any]:
    """Fetch major indices and the day's biggest movers for the selected market."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    exchange = exchange.upper()
    if exchange not in {"LSE", "US"}:
        raise ValueError("Choose either the LSE or US market.")
    jobs = {}
    if exchange == "US":
        jobs.update(
            {
                "gainers": lambda: get_market_movers("day_gainers"),
                "losers": lambda: get_market_movers("day_losers"),
            }
        )
    else:
        jobs["lse_movers"] = get_lse_market_movers
    jobs.update(
        {
            f"index:{symbol}": lambda name=name, symbol=symbol: get_index(name, symbol)
            for name, symbol in INDEXES
        }
    )
    results: dict[str, Any] = {
        "exchange": exchange,
        "gainers": [],
        "losers": [],
        "indices": [],
        "errors": {},
    }
    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
        futures = {executor.submit(job): key for key, job in jobs.items()}
        for future in as_completed(futures):
            key = futures[future]
            try:
                value = future.result()
            except Exception as error:
                results["errors"][key] = str(error)
            else:
                if key.startswith("index:"):
                    results["indices"].append(value)
                elif key == "lse_movers":
                    results["gainers"] = value["gainers"]
                    results["losers"] = value["losers"]
                    results["errors"]["lse_quotes"] = value["errors"]
                else:
                    results[key] = value
    results["indices"].sort(key=lambda item: next(
        (position for position, (_, symbol) in enumerate(INDEXES) if symbol == item["symbol"]),
        len(INDEXES),
    ))
    results["updatedAt"] = datetime.now(timezone.utc).isoformat()
    return results


def search_stocks(query: str) -> list[dict[str, Any]]:
    """Search Yahoo Finance for equities by ticker or company name."""
    query = query.strip()
    if not query or len(query) > 80:
        raise ValueError("Enter a stock ticker or company name (up to 80 characters).")
    params = urlencode({"q": query, "quotesCount": "12", "newsCount": "0"})
    payload = fetch_json(f"{BASE_URL}/v1/finance/search?{params}")
    quotes = payload.get("quotes")
    if not isinstance(quotes, list):
        raise ValueError("Yahoo Finance returned invalid search results.")
    results = []
    for item in quotes:
        if not isinstance(item, dict) or item.get("quoteType") != "EQUITY":
            continue
        results.append(
            {
                "symbol": item.get("symbol", ""),
                "name": item.get("longname") or item.get("shortname") or "",
                "exchange": item.get("exchDisp") or item.get("exchange", ""),
                "currency": item.get("currency", ""),
            }
        )
    return results


def get_stock(symbol: str) -> dict[str, Any]:
    """Fetch a single stock's latest quote."""
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(symbol):
        raise ValueError("Enter a valid stock ticker symbol.")
    encoded_symbol = quote(symbol, safe="")
    payload = fetch_json(
        f"{BASE_URL}/v8/finance/chart/{encoded_symbol}?{urlencode({'range': '1d', 'interval': '5m'})}"
    )
    return normalize_index(symbol, symbol, payload, include_series=True)
