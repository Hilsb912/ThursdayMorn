"""Fetch current market data from Yahoo Finance's public endpoints."""

import json
import re
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from settings import SETTINGS

BASE_URL = "https://query1.finance.yahoo.com"
USER_AGENT = "ThursdayMorn-Stocks/1.0"
INDEXES = SETTINGS.indexes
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
LSE_COMPANY_NAMES = {
    "III.L": "3i Group plc",
    "ABDN.L": "abrdn plc",
    "ADM.L": "Admiral Group plc",
    "AAF.L": "Airtel Africa plc",
    "ALW.L": "Alliance Witan plc",
    "AAL.L": "Anglo American plc",
    "ANTO.L": "Antofagasta plc",
    "ABF.L": "Associated British Foods plc",
    "AZN.L": "AstraZeneca plc",
    "AUTO.L": "Auto Trader Group plc",
    "AV.L": "Aviva plc",
    "BAB.L": "Babcock International Group plc",
    "BA.L": "BAE Systems plc",
    "BBY.L": "Balfour Beatty plc",
    "BARC.L": "Barclays plc",
    "BTRW.L": "Barratt Redrow plc",
    "BP.L": "BP p.l.c.",
    "BATS.L": "British American Tobacco p.l.c.",
    "BLND.L": "British Land Company plc",
    "BT-A.L": "BT Group plc",
    "BNZL.L": "Bunzl plc",
    "BRBY.L": "Burberry Group plc",
    "CNA.L": "Centrica plc",
    "CCEP.L": "Coca-Cola Europacific Partners plc",
    "CCH.L": "Coca-Cola HBC AG",
    "CPG.L": "Compass Group plc",
    "CCC.L": "Computacenter plc",
    "CTEC.L": "ConvaTec Group plc",
    "CRDA.L": "Croda International plc",
    "DCC.L": "DCC plc",
    "DGE.L": "Diageo plc",
    "DPLM.L": "Diploma plc",
    "EZJ.L": "easyJet plc",
    "EDV.L": "Endeavour Mining plc",
    "EXPN.L": "Experian plc",
    "FCIT.L": "F&C Investment Trust plc",
    "FRES.L": "Fresnillo plc",
    "GAW.L": "Games Workshop Group plc",
    "GLEN.L": "Glencore plc",
    "GSK.L": "GSK plc",
    "HLN.L": "Haleon plc",
    "HLMA.L": "Halma plc",
    "HSX.L": "Hiscox Ltd",
    "HWDN.L": "Howden Joinery Group plc",
    "HSBA.L": "HSBC Holdings plc",
    "ICG.L": "ICG plc",
    "IGG.L": "IG Group Holdings plc",
    "IHG.L": "InterContinental Hotels Group plc",
    "IMI.L": "IMI plc",
    "IMB.L": "Imperial Brands plc",
    "INF.L": "Informa plc",
    "IAG.L": "International Consolidated Airlines Group S.A.",
    "ITRK.L": "Intertek Group plc",
    "INVP.L": "Investec plc",
    "ITH.L": "Ithaca Energy plc",
    "JD.L": "JD Sports Fashion plc",
    "BGEO.L": "Lion Finance Group PLC",
    "KGF.L": "Kingfisher plc",
    "LAND.L": "Land Securities Group plc",
    "LGEN.L": "Legal & General Group plc",
    "LLOY.L": "Lloyds Banking Group plc",
    "LMP.L": "LondonMetric Property plc",
    "LSEG.L": "London Stock Exchange Group plc",
    "MNG.L": "M&G plc",
    "MKS.L": "Marks and Spencer Group plc",
    "MRO.L": "Melrose Industries plc",
    "MTLN.L": "Metlen Energy & Metals S.A.",
    "NG.L": "National Grid plc",
    "NWG.L": "NatWest Group plc",
    "NXT.L": "Next plc",
    "PSON.L": "Pearson plc",
    "PSH.L": "Pershing Square Holdings, Ltd.",
    "PCT.L": "Polar Capital Technology Trust plc",
    "PRU.L": "Prudential plc",
    "RKT.L": "Reckitt Benckiser Group plc",
    "REL.L": "RELX plc",
    "RTO.L": "Rentokil Initial plc",
    "RIO.L": "Rio Tinto plc",
    "RR.L": "Rolls-Royce Holdings plc",
    "SGE.L": "The Sage Group plc",
    "SBRY.L": "J Sainsbury plc",
    "SMT.L": "Scottish Mortgage Investment Trust plc",
    "SGRO.L": "SEGRO plc",
    "SVT.L": "Severn Trent plc",
    "SHEL.L": "Shell plc",
    "SMIN.L": "Smiths Group plc",
    "SN.L": "Smith & Nephew plc",
    "SPX.L": "Spirax Group plc",
    "SSE.L": "SSE plc",
    "STAN.L": "Standard Chartered plc",
    "SDLF.L": "Standard Life plc",
    "STJ.L": "St. James's Place plc",
    "TSCO.L": "Tesco plc",
    "BBOX.L": "Tritax Big Box REIT plc",
    "ULVR.L": "Unilever plc",
    "UU.L": "United Utilities Group plc",
    "VOD.L": "Vodafone Group plc",
    "WEIR.L": "The Weir Group plc",
    "WTB.L": "Whitbread plc",
    "WPP.L": "WPP plc",
}


def fetch_json(url: str) -> dict[str, Any]:
    """Fetch and decode a Yahoo Finance JSON response."""
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=SETTINGS.request_timeout_seconds) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("Yahoo Finance returned an unexpected response.")
    return payload


def fetch_text(url: str) -> str:
    """Fetch a text response such as Yahoo Finance's RSS news feed."""
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=SETTINGS.request_timeout_seconds) as response:
        return response.read().decode("utf-8")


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
        "name": quote_data.get("longName") or quote_data.get("shortName") or "",
        "price": quote_data.get("regularMarketPrice"),
        "changePercent": quote_data.get("regularMarketChangePercent"),
        "currency": quote_data.get("currency", "USD"),
        "exchange": quote_data.get("fullExchangeName") or quote_data.get("exchange", ""),
    }


def get_market_movers(screen_id: str) -> list[dict[str, Any]]:
    """Return the most active daily gainers or losers from Yahoo Finance."""
    query = urlencode(
        {
            "formatted": "false",
            "scrIds": screen_id,
            "count": str(SETTINGS.movers_per_side),
            "region": SETTINGS.us_region,
        }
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
        "fiftyTwoWeekHigh": meta.get("fiftyTwoWeekHigh"),
        "fiftyTwoWeekLow": meta.get("fiftyTwoWeekLow"),
        "dayHigh": meta.get("regularMarketDayHigh"),
        "dayLow": meta.get("regularMarketDayLow"),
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
        f"{BASE_URL}/v8/finance/chart/{encoded_symbol}?{urlencode({'range': '1d', 'interval': SETTINGS.chart_interval})}"
    )
    return normalize_index(symbol, name, payload)


def get_company_news(symbol: str) -> list[dict[str, str]]:
    """Fetch and normalize recent ticker-specific headlines from Yahoo's RSS feed."""
    news_url = "https://feeds.finance.yahoo.com/rss/2.0/headline?" + urlencode(
        {
            "s": symbol,
            "region": SETTINGS.news_region,
            "lang": SETTINGS.news_language,
        }
    )
    root = ElementTree.fromstring(fetch_text(news_url))
    articles = []
    for item in root.findall(".//item")[: SETTINGS.article_count]:
        title = item.findtext("title", "").strip()
        link = item.findtext("link", "").strip()
        if not title or not link:
            continue
        source = item.findtext("source", "").strip()
        articles.append(
            {
                "title": title,
                "link": link,
                "publisher": source or "Yahoo Finance",
                "publishedAt": item.findtext("pubDate", "").strip(),
            }
        )
    return articles


def _fetch_lse_spark(symbols: tuple[str, ...]) -> tuple[dict[str, Any], list[str]]:
    """Fetch intraday quotes in batches, isolating unsupported symbols as needed."""
    if not symbols:
        return {}, []
    query = urlencode(
        {
            "symbols": ",".join(symbols),
            # Movers always compare today's trade against the previous close.
            "range": "1d",
            "interval": SETTINGS.chart_interval,
        }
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
                "name": LSE_COMPANY_NAMES.get(symbol, symbol.removesuffix(".L")),
                "price": price,
                "changePercent": percent,
                "currency": "GBp",
                "exchange": "London Stock Exchange",
            }
        )
    if not movers:
        raise ValueError("Yahoo Finance returned no usable LSE quotes.")
    movers.sort(key=lambda item: item["changePercent"])
    mover_count = SETTINGS.movers_per_side
    return {
        "gainers": list(reversed(movers[-mover_count:])),
        "losers": movers[:mover_count],
        "errors": errors,
    }


def get_market_snapshot(exchange: str = SETTINGS.default_exchange) -> dict[str, Any]:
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
    """Fetch a stock's quote, 52-week range, intraday series, and recent news."""
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(symbol):
        raise ValueError("Enter a valid stock ticker symbol.")
    encoded_symbol = quote(symbol, safe="")
    payload = fetch_json(
        f"{BASE_URL}/v8/finance/chart/{encoded_symbol}?{urlencode({'range': '1d', 'interval': SETTINGS.chart_interval})}"
    )
    stock = normalize_index(symbol, symbol, payload, include_series=True)
    chart = payload.get("chart", {})
    chart_results = chart.get("result") if isinstance(chart, dict) else None
    metadata = chart_results[0].get("meta", {}) if chart_results else {}
    stock["name"] = metadata.get("longName") or metadata.get("shortName") or symbol

    # RSS provides ticker-specific headlines even when Yahoo's search endpoint
    # has no indexed news for exchange suffixes such as ".L".
    try:
        stock["news"] = get_company_news(symbol)
    except (HTTPError, TimeoutError, OSError, UnicodeDecodeError, ElementTree.ParseError) as error:
        # A news outage should not hide a successful price quote; expose its cause
        # so the dashboard can tell the user why headlines are temporarily absent.
        stock["news"] = []
        stock["newsError"] = str(error)
    else:
        stock["newsError"] = None
    return stock
