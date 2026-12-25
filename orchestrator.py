"""LLM tool-calling orchestrator for Nova market-report questions.

Exposes the report tools as machine-readable schemas so an LLM can decide
which tool(s) to call instead of relying on keyword matching.
"""
from __future__ import annotations

import json
from typing import Any, Callable

# Tool schemas in OpenAI function-calling format (provider-agnostic).
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "summarize_market",
        "description": "Summarize overall market movement: how many stocks analyzed, gainers vs losers, top gainers, top losers, unusual flags.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_stock_analysis",
        "description": "Return detailed analysis for one or more specified tickers (change %, volatility, drawdown, risk, volume ratio, confidence).",
        "parameters": {
            "type": "object",
            "properties": {
                "tickers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Ticker symbols to look up.",
                }
            },
            "required": ["tickers"],
        },
    },
    {
        "name": "compare_stocks",
        "description": "Compare two or more tickers side-by-side on daily change, risk, volatility, and max drawdown.",
        "parameters": {
            "type": "object",
            "properties": {
                "tickers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tickers to compare (at least 2).",
                }
            },
            "required": ["tickers"],
        },
    },
    {
        "name": "classify_risk",
        "description": "Group stocks by their historical risk category (High/Medium/Low) optionally filtered to one level.",
        "parameters": {
            "type": "object",
            "properties": {
                "level": {
                    "type": "string",
                    "enum": ["High", "Medium", "Low"],
                    "description": "Optional single risk level to return.",
                }
            },
            "required": [],
        },
    },
    {
        "name": "get_top_gainers",
        "description": "Return the stocks with the largest positive daily change.",
        "parameters": {
            "type": "object",
            "properties": {"n": {"type": "integer", "description": "How many to return (default 5)."}},
            "required": [],
        },
    },
    {
        "name": "get_top_losers",
        "description": "Return the stocks with the largest negative daily change.",
        "parameters": {
            "type": "object",
            "properties": {"n": {"type": "integer", "description": "How many to return (default 5)."}},
            "required": [],
        },
    },
    {
        "name": "find_unusual_movements",
        "description": "Return stocks flagged for unusual movements (statistical/volume outliers).",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_recent_news",
        "description": "Fetch recent headlines for one or more tickers as context (not proof of causation).",
        "parameters": {
            "type": "object",
            "properties": {
                "tickers": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["tickers"],
        },
    },
    {
        "name": "research_company",
        "description": "Return fundamentals, valuation metrics, and recent performance for one ticker.",
        "parameters": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol."
                }
            },
            "required": ["ticker"]
        },
    },
]


class ToolExecutor:
    """Runs the selected tools against a report and returns evidence dict."""

    def __init__(self, report: dict[str, Any], results: list[dict[str, Any]],
                 mentioned: list[str], news_fetcher: Callable[[str, int], list[dict[str, str]]] | None = None):
        import data_collection
        self.report = report
        self.results = results
        self.mentioned = [t.upper() for t in mentioned]
        self.news_fetcher = news_fetcher or data_collection.fetch_company_news

    @staticmethod
    def _stock(item: dict[str, Any]) -> dict[str, Any]:
        fields = (
            "ticker", "date", "change_pct", "close", "previous_close", "direction",
            "volatility_pct", "max_drawdown_pct", "risk", "unusual", "unusual_reasons",
            "volume_ratio", "confidence", "confidence_score",
        )
        return {f: item.get(f) for f in fields if f in item}

    def summarize_market(self, **kw) -> dict[str, Any]:
        gainers = sorted(self.results, key=lambda x: x["change_pct"], reverse=True)[:5]
        losers = sorted(self.results, key=lambda x: x["change_pct"])[:5]
        summary = self.report.get("summary", {})
        return {
            "as_of": self.report.get("as_of"),
            "analyzed": summary.get("analyzed", len(self.results)),
            "increased": summary.get("increased", sum(r.get("direction") == "Increased" for r in self.results)),
            "decreased": summary.get("decreased", sum(r.get("direction") == "Decreased" for r in self.results)),
            "unchanged": sum(r.get("direction") == "Unchanged" for r in self.results),
            "top_gainers": [self._stock(r) for r in gainers],
            "top_losers": [self._stock(r) for r in losers],
            "unusual": [self._stock(r) for r in self.results if r.get("unusual")],
        }

    def get_stock_analysis(self, tickers=None, **kw) -> dict[str, Any]:
        want = {t.upper() for t in (tickers or self.mentioned)}
        stocks = [self._stock(r) for r in self.results if r["ticker"].upper() in want]
        return {"stocks": stocks}

    def compare_stocks(self, tickers=None, **kw) -> dict[str, Any]:
        want = {t.upper() for t in (tickers or self.mentioned)}
        rows = [self._stock(r) for r in self.results if r["ticker"].upper() in want]
        return {"comparison": rows}

    def classify_risk(self, level=None, **kw) -> dict[str, Any]:
        grouped = {lvl: [r["ticker"] for r in self.results if r.get("risk") == lvl] for lvl in ("High", "Medium", "Low")}
        if level:
            grouped = {level: grouped.get(level, [])}
        return {"risk_groups": grouped}

    def get_top_gainers(self, n=5, **kw) -> dict[str, Any]:
        movers = sorted(self.results, key=lambda x: x["change_pct"], reverse=True)[:n]
        return {"movers": [self._stock(r) for r in movers]}

    def get_top_losers(self, n=5, **kw) -> dict[str, Any]:
        movers = sorted(self.results, key=lambda x: x["change_pct"])[:n]
        return {"movers": [self._stock(r) for r in movers]}

    def find_unusual_movements(self, **kw) -> dict[str, Any]:
        unusual = [self._stock(r) for r in self.results if r.get("unusual")]
        return {"unusual": unusual}

    def get_recent_news(self, tickers=None, **kw) -> dict[str, Any]:
        want = tickers or self.mentioned
        news = {}
        for t in want:
            try:
                news[t.upper()] = self.news_fetcher(t.upper(), 5)
            except Exception:
                news[t.upper()] = []
        return {"news": news}

    def research_company(self, ticker: str, **kw) -> dict[str, Any]:
        from investment_research import research_company as rc
        result = rc(ticker)
        return {"research": result}

    DISPATCH = {
        "summarize_market": summarize_market,
        "get_stock_analysis": get_stock_analysis,
        "compare_stocks": compare_stocks,
        "classify_risk": classify_risk,
        "get_top_gainers": get_top_gainers,
        "get_top_losers": get_top_losers,
        "find_unusual_movements": find_unusual_movements,
        "get_recent_news": get_recent_news,
        "research_company": research_company,
    }

    def execute(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        args = arguments or {}
        fn = self.DISPATCH.get(name)
        if fn is None:
            raise ValueError(f"Unknown tool: {name}")
        return fn(self, **args)


def dispatch_from_llm_tool_calls(
    tool_calls: list[dict[str, Any]],
    executor: ToolExecutor,
) -> tuple[list[str], dict[str, Any]]:
    """Execute a list of LLM tool calls and merge results into one evidence dict."""
    tools_used: list[str] = []
    evidence: dict[str, Any] = {"as_of": executor.report.get("as_of")}
    for call in tool_calls:
        name = call["name"]
        args = call.get("arguments", {})
        if isinstance(args, str):
            args = json.loads(args) if args else {}
        result = executor.execute(name, args)
        tools_used.append(name)
        evidence.update(result)
    return tools_used, evidence
