"""Investment research helpers for Nova.

Collects company fundamentals, valuation metrics, financial health, and recent
price performance for a ticker. Data comes from Yahoo Finance via yfinance and
is used as evidence, not investment advice.
"""
from __future__ import annotations

from typing import Any

import data_collection


def _info(ticker: str) -> dict[str, Any]:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("Investment research requires yfinance; install requirements.txt.") from exc
    symbol = data_collection.normalize_tickers([ticker])
    if not symbol:
        raise ValueError("Ticker is required.")
    ticker_obj = yf.Ticker(symbol[0])
    try:
        info = ticker_obj.info or {}
    except Exception:
        info = {}
    return symbol[0], info, ticker_obj


def _value(info: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = info.get(key)
        if value is not None:
            return value
    return None


def _pct(value: Any) -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value) * 100:.2f}%"
    except (TypeError, ValueError):
        return str(value)


def research_company(ticker: str) -> dict[str, Any]:
    """Return a fundamentals/valuation research summary for one ticker."""
    symbol, info, ticker_obj = _info(ticker)
    price = _value(info, "currentPrice", "regularMarketPrice", "previousClose")
    history = None
    performance: dict[str, Any] = {}
    try:
        history = ticker_obj.history(period="1y", auto_adjust=True)
    except Exception:
        history = None
    if history is not None and not history.empty:
        closes = history["Close"].dropna()
        if len(closes) >= 2:
            latest = float(closes.iloc[-1])
            def _ret(days: int) -> float | None:
                if len(closes) < days + 1:
                    return None
                base = float(closes.iloc[-(days + 1)])
                return (latest / base - 1) * 100 if base else None
            performance = {
                "1w_pct": _ret(5),
                "1m_pct": _ret(21),
                "3m_pct": _ret(63),
                "1y_pct": _ret(252) if len(closes) > 252 else _ret(len(closes) - 1),
            }

    market_cap = _value(info, "marketCap")
    research = {
        "ticker": symbol,
        "name": _value(info, "shortName", "longName") or symbol,
        "sector": _value(info, "sector"),
        "industry": _value(info, "industry"),
        "exchange": _value(info, "exchange"),
        "price": price,
        "market_cap": market_cap,
        "valuation": {
            "trailing_pe": _value(info, "trailingPE"),
            "forward_pe": _value(info, "forwardPE"),
            "price_to_book": _value(info, "priceToBook"),
            "price_to_sales": _value(info, "priceToSalesTrailing12Months"),
            "peg_ratio": _value(info, "pegRatio"),
            "ev_to_ebitda": _value(info, "enterpriseToEbitda"),
        },
        "profitability": {
            "eps_trailing": _value(info, "trailingEps"),
            "eps_forward": _value(info, "forwardEps"),
            "profit_margin": _value(info, "profitMargins"),
            "operating_margin": _value(info, "operatingMargins"),
            "roe": _value(info, "returnOnEquity"),
            "roa": _value(info, "returnOnAssets"),
        },
        "financial_health": {
            "revenue": _value(info, "totalRevenue"),
            "revenue_growth": _value(info, "revenueGrowth"),
            "earnings_growth": _value(info, "earningsGrowth"),
            "debt_to_equity": _value(info, "debtToEquity"),
            "current_ratio": _value(info, "currentRatio"),
            "quick_ratio": _value(info, "quickRatio"),
            "free_cash_flow": _value(info, "freeCashflow"),
        },
        "shareholder_returns": {
            "dividend_yield": _value(info, "dividendYield"),
            "payout_ratio": _value(info, "payoutRatio"),
            "beta": _value(info, "beta"),
        },
        "range_52w": {
            "low": _value(info, "fiftyTwoWeekLow"),
            "high": _value(info, "fiftyTwoWeekHigh"),
        },
        "analyst": {
            "recommendation": _value(info, "recommendationKey"),
            "target_mean": _value(info, "targetMeanPrice"),
            "target_high": _value(info, "targetHighPrice"),
            "target_low": _value(info, "targetLowPrice"),
            "number_of_analysts": _value(info, "numberOfAnalystOpinions"),
        },
        "performance": performance,
        "news": data_collection.fetch_company_news(symbol, 3),
    }
    return research


def summarize_research(research: dict[str, Any]) -> str:
    """Produce an evidence-only textual summary from a research dict."""
    v = research.get("valuation", {})
    p = research.get("profitability", {})
    h = research.get("financial_health", {})
    perf = research.get("performance", {})
    parts = [
        f"{research['name']} ({research['ticker']}) — {research.get('sector') or 'Unknown sector'}, "
        f"{research.get('industry') or 'Unknown industry'}.",
        f"Price: {research.get('price')} | Market cap: {research.get('market_cap')}.",
        f"Valuation: P/E (trailing/forward) {v.get('trailing_pe')}/{v.get('forward_pe')}, "
        f"P/B {v.get('price_to_book')}, PEG {v.get('peg_ratio')}.",
        f"Profitability: EPS (trailing/forward) {p.get('eps_trailing')}/{p.get('eps_forward')}, "
        f"profit margin { _pct(p.get('profit_margin'))}, ROE {_pct(p.get('roe'))}.",
        f"Financial health: revenue growth {_pct(h.get('revenue_growth'))}, "
        f"debt/equity {h.get('debt_to_equity')}, current ratio {h.get('current_ratio')}.",
        f"Performance: 1w {perf.get('1w_pct')}%, 1m {perf.get('1m_pct')}%, "
        f"3m {perf.get('3m_pct')}%, 1y {perf.get('1y_pct')}%.",
        f"Analyst consensus: {research.get('analyst', {}).get('recommendation')} "
        f"(target mean {research.get('analyst', {}).get('target_mean')}).",
        "This is descriptive company research, not investment advice or a prediction.",
    ]
    return " ".join(str(x) for x in parts if x)
