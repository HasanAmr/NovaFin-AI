"""Presentation helpers for the Nova Streamlit app (Analyst workbench design).

Everything here is display-only: HTML fragments and CSS. Analysis, storage and
agent logic stay in stock_analysis.py, dashboard.py and reasoning_agent.py.
"""
from __future__ import annotations

import re
from html import escape
from typing import Any, Iterable

GROUND = "#10171E"
PANEL = "#18222B"
RULE = "#2B3843"
INK = "#EDF3F7"
INK_2 = "#A3B2BE"
ACCENT = "#79BDE8"
GAIN = "#55C79A"
LOSS = "#F0787C"
MEDIUM = "#E2B45B"

TOOL_LABELS = {
    "compare_stocks": "Stock comparison",
    "get_stock_analysis": "Stock analysis",
    "get_recent_news": "Recent headlines",
    "classify_risk": "Risk classification",
    "get_top_losers": "Top losers",
    "get_top_gainers": "Top gainers",
    "find_unusual_movements": "Unusual move check",
    "summarize_market": "Market summary",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&display=swap');
html, body, .stApp, .stApp * { font-family: 'Instrument Sans', sans-serif; }
.stApp { background: #10171E; }
[data-testid="stMain"] { overflow-x: clip; }
[data-testid="stHeader"] { display: none; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
.block-container, [data-testid="stMainBlockContainer"] {
  max-width: 1600px; padding: 0 1.5rem 2rem 1.5rem !important;
}
.nv-num { font-variant-numeric: tabular-nums; }

/* ---------- top bar & source strip ---------- */
.st-key-topbar {
  padding: 10px 0; position: sticky;
  background: #10171E; box-shadow: 0 0 0 100vmax #10171E; clip-path: inset(0 -100vmax); position: sticky; top: 0; z-index: 50;
}
.st-key-topbar [data-testid="stHorizontalBlock"] { align-items: center; }
.st-key-strip {
  margin-bottom: 1.25rem; padding: 8px 0; position: relative;
  background: #131C24; box-shadow: 0 0 0 100vmax #131C24; clip-path: inset(0 -100vmax);
}
.st-key-strip [data-testid="stHorizontalBlock"] { align-items: center; }
.nv-brand { display:flex; align-items:center; gap:10px; color:#EDF3F7; font-weight:600; font-size:15px; }
.nv-nav { display:flex; gap:4px; }
.nv-nav a { color:#A3B2BE !important; text-decoration:none !important; font-weight:500; font-size:14px;
  padding:7px 12px; border-radius:6px; }
.nv-nav a:hover { background:#18222B; color:#EDF3F7 !important; }
.nv-nav a.on { background:#18222B; color:#EDF3F7 !important; }
.nv-nav.off a { pointer-events:none; color:#6F808E !important; }
.nv-status { color:#A3B2BE; font-size:12px; text-align:right; }
.st-key-load_btn button, .st-key-load_btn_empty button {
  background:#79BDE8 !important; color:#0B1722 !important; border:none !important; font-weight:600 !important;
}
.st-key-load_btn button:hover, .st-key-load_btn_empty button:hover { background:#93CBEE !important; }
.st-key-load_btn button p, .st-key-load_btn_empty button p { color:#0B1722 !important; font-weight:600; }

.st-key-topbar::after, .st-key-strip::after { content:''; position:absolute; left:-100vmax; right:-100vmax;
  bottom:0; height:1px; background:#2B3843; }
/* ---------- panels ---------- */
[class*="st-key-panel"] {
  background:#18222B; border:1px solid #2B3843; border-radius:8px; padding:18px 20px;
}
.st-key-panel_alerts { padding:0 !important; overflow:hidden; }
.st-key-panel_alerts [data-testid="stElementContainer"] { margin:0; }
.st-key-setup { background:#18222B; border:1px solid #2B3843; border-radius:8px; padding:16px 20px; margin-bottom:8px; }
.nv-h1 { font-size:20px; font-weight:600; line-height:28px; color:#EDF3F7; margin:0; }
.nv-h2 { font-size:16px; font-weight:600; line-height:24px; color:#EDF3F7; margin:0; }
.nv-meta { font-size:12px; color:#A3B2BE; line-height:18px; }
.nv-row { display:flex; justify-content:space-between; align-items:center; gap:12px; }
.nv-card { background:#18222B; border:1px solid #2B3843; border-radius:8px; }

/* metrics */
.nv-metrics { display:flex; flex-wrap:wrap; align-items:flex-end; gap:16px 40px; margin:16px 0 14px; }
.nv-metric .l { font-size:12px; color:#A3B2BE; line-height:18px; }
.nv-metric .v { font-size:28px; font-weight:600; line-height:34px; color:#EDF3F7; font-variant-numeric:tabular-nums; }
.nv-metric .d { font-size:16px; font-weight:600; margin-left:8px; font-variant-numeric:tabular-nums; }
.nv-vr { width:1px; height:40px; background:#2B3843; }
.nv-lede { max-width:680px; font-size:15px; line-height:22px; color:#C9D4DC; margin:0 0 4px; }

/* movers */
.nv-mv { display:flex; align-items:center; gap:12px; height:28px; }
.nv-mv .t { width:72px; flex:none; font-size:13px; font-weight:500; color:#EDF3F7; }
.nv-mv .bars { display:flex; align-items:center; flex:1; height:16px; }
.nv-mv .neg { display:flex; justify-content:flex-end; height:100%; }
.nv-mv .pos { display:flex; height:100%; }
.nv-mv .zero { width:1px; height:24px; background:#4A5A67; flex:none; }
.nv-mv .bn { background:#7A4549; border-radius:4px 0 0 4px; height:100%; }
.nv-mv .bp { background:#2F6B57; border-radius:0 4px 4px 0; height:100%; }
.nv-mv .p { width:60px; flex:none; text-align:right; font-size:13px; font-variant-numeric:tabular-nums; }
.nv-mv .r { width:64px; flex:none; }
.nv-hot { background:#22191C; border-radius:6px; padding:6px 0; margin-top:4px; }
.nv-hot .nv-mv .t, .nv-hot .nv-mv .p { font-weight:600; }
.nv-hot .nv-mv .bars { height:20px; }
.nv-hot .nv-mv .bn { background:#F0787C; }
.nv-hot .nv-mv .bp { background:#55C79A; }
.nv-hot .why { padding-left:84px; font-size:12px; color:#F3B3B5; line-height:18px; }
.nv-tag { display:inline-block; font-size:11px; font-weight:600; line-height:16px; border-radius:4px; padding:2px 6px; }
.nv-tag.High { color:#F0787C; background:#3A2A2C; }
.nv-tag.Medium { color:#E2B45B; background:#3A3424; }
.nv-tag.Low { color:#55C79A; background:#1F3A31; }

/* risk */
.nv-lane { padding:14px 0; border-bottom:1px solid #2B3843; }
.nv-lane:last-child { border-bottom:none; padding-bottom:0; }
.nv-lane .name { font-size:13px; font-weight:600; }
.nv-chips { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }
.nv-chip { font-size:12px; font-weight:500; color:#EDF3F7; border:1px solid #2B3843; background:#10171E;
  border-radius:6px; padding:3px 8px; }
.nv-chip.focus { border-color:#79BDE8; background:#1D3445; }
details.nv-more summary { list-style:none; cursor:pointer; }
details.nv-more summary::-webkit-details-marker { display:none; }

/* alerts */
.nv-alerts details { border-top:1px solid #2B3843; padding:10px 20px; }
.nv-alerts details.unusual { background:#1E1A1E; }
.nv-alerts summary { cursor:pointer; list-style:none; display:flex; justify-content:space-between;
  font-size:13px; color:#EDF3F7; }
.nv-alerts summary::-webkit-details-marker { display:none; }
.nv-alerts summary::after { content:'⌄'; color:#A3B2BE; }
.nv-alerts details[open] summary::after { content:'⌃'; }
.nv-alerts .body { font-size:12px; color:#C9D4DC; line-height:18px; margin-top:6px; }

/* empty / skeleton */
.nv-src { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin:16px 0 24px; }
.nv-src .c { border:1px solid #2B3843; background:#18222B; border-radius:8px; padding:16px; }
.nv-src .c.on { border-color:#79BDE8; background:#152634; }
.nv-src .c b { display:block; color:#EDF3F7; font-size:14px; margin-bottom:6px; }
.nv-src .c span { color:#A3B2BE; font-size:13px; line-height:19px; }
.nv-skel { border:1px dashed #2B3843; border-radius:8px; padding:18px; margin-top:8px; }
.nv-skel .b { background:#18222B; border-radius:6px; }
@media (max-width: 760px) { .nv-src { grid-template-columns:1fr; } .nv-nav { display:none; } }
.nv-banner { display:flex; justify-content:space-between; align-items:center; gap:12px; border:1px solid #2B4A60;
  background:#14283A; color:#C9DFEE; border-radius:8px; padding:10px 14px; font-size:13px; }
.nv-empty-chart { border:1px dashed #2B3843; border-radius:8px; padding:28px; text-align:center; color:#A3B2BE; font-size:13px; }

/* ---------- Nova dock ---------- */
.st-key-nova_dock {
  background:#141D25; border:1px solid #2B3843; border-radius:8px; padding:16px;
  position:sticky; top:72px; max-height:calc(100vh - 88px); overflow-y:auto;
}
.nv-user { display:flex; justify-content:flex-end; margin:4px 0 10px; }
.nv-user span { background:#22303B; color:#EDF3F7; border-radius:10px; padding:8px 12px; font-size:13px; max-width:85%; }
.nv-who { font-size:11px; font-weight:600; color:#79BDE8; margin-bottom:2px; }
[class*="st-key-nova_ans"] p, [class*="st-key-nova_ans"] li { font-size:14px; line-height:21px; color:#EDF3F7; }
[class*="st-key-nova_ans"] { border-bottom:1px solid #222E38; padding-bottom:10px; margin-bottom:6px; }
.nv-tools { border:1px solid #2B3843; border-radius:6px; padding:8px 10px; font-size:12px; color:#A3B2BE; }
.nv-tools summary { cursor:pointer; color:#EDF3F7; }
.nv-ctx { font-size:11px; font-weight:600; color:#79BDE8; background:#1D3445; border-radius:4px; padding:3px 8px; }
.st-key-nova_dock [data-testid="stForm"] { border:1px solid #2B3843; border-radius:8px; padding:10px; background:#10171E; }
.st-key-nova_dock [class*="st-key-suggest"] button { font-size:12px; padding:2px 10px; min-height:30px;
  background:transparent; border:1px solid #2B3843; color:#C9D4DC; }

/* footer */
.nv-foot { border-top:1px solid #2B3843; margin-top:28px; padding-top:16px; }
.nv-foot b { color:#EDF3F7; font-size:12px; font-weight:600; }
.nv-foot p { color:#A3B2BE; font-size:12px; margin:4px 0 0; }
</style>
"""

_LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" '
    'stroke="#79BDE8" stroke-width="1.8"><rect x="2" y="2" width="20" height="20" rx="5"/>'
    '<path d="M6 15 L10 11 L13 13.5 L18 8"/></svg>'
)
LOGO = (
    '<img alt="" width="24" height="24" src="data:image/svg+xml;base64,'
    + __import__("base64").b64encode(_LOGO_SVG.encode()).decode() + '"/>'
)


def pct(value: float) -> str:
    sign = "+" if value > 0 else ("−" if value < 0 else "")
    return f"{sign}{abs(value):.2f}%"


def tone(value: float) -> str:
    return GAIN if value > 0 else (LOSS if value < 0 else INK_2)


def brand(active: bool) -> str:
    nav_class = "nv-nav" if active else "nv-nav off"
    return (
        f'<div style="display:flex;align-items:center;gap:28px">'
        f'<div class="nv-brand">{LOGO}<span>Nova Market Monitor</span></div>'
        f'<nav class="{nav_class}"><a class="on" href="#overview">Overview</a>'
        f'<a href="#prices">Prices</a><a href="#performance">Performance</a></nav></div>'
    )


def metrics(summary: dict[str, Any], analyzed: int, best: dict, worst: dict) -> str:
    def block(label: str, value: str, color: str = INK, delta: str = "", delta_color: str = INK) -> str:
        d = f'<span class="d" style="color:{delta_color}">{delta}</span>' if delta else ""
        return (f'<div class="nv-metric"><div class="l">{label}</div>'
                f'<div class="v" style="color:{color}">{value}{d}</div></div>')

    return (
        '<div id="overview" class="nv-h1">Market overview</div><div class="nv-metrics">'
        + block("Stocks analyzed", str(analyzed))
        + block("Up", str(summary.get("increased", 0)), GAIN)
        + block("Down", str(summary.get("decreased", 0)), LOSS)
        + '<div class="nv-vr"></div>'
        + block("Top gainer", escape(best["ticker"]), INK, pct(best["change_pct"]), tone(best["change_pct"]))
        + block("Largest decline", escape(worst["ticker"]), INK, pct(worst["change_pct"]), tone(worst["change_pct"]))
        + "</div>"
    )


def lede(results: list[dict], worst: dict) -> str:
    up = sum(r["change_pct"] > 0 for r in results)
    down = sum(r["change_pct"] < 0 for r in results)
    if down > up:
        mood = "Most stocks fell today."
    elif up > down:
        mood = "Most stocks rose today."
    else:
        mood = "Gains and losses were evenly split today."
    unusual_worst = worst.get("unusual")
    detail = f" {escape(worst['ticker'])} had the largest decline" if worst["change_pct"] < 0 else ""
    if detail and unusual_worst:
        detail += ", flagged as an unusual move."
    elif detail:
        detail += "."
    return (f'<p class="nv-lede">{mood}{detail} These indicators describe what moved, '
            f'not why.</p>')


def _short_reason(row: dict) -> str:
    """Condense the analyzer's own reason strings so the numbers match the alerts exactly."""
    parts = []
    for reason in row.get("unusual_reasons", []):
        sd = re.match(r"move is ([\d.]+) standard deviations", reason)
        vol = re.match(r"volume is ([\d.]+x)", reason)
        if sd:
            parts.append(f"{sd.group(1)} standard deviations")
        elif vol:
            parts.append(f"Volume {vol.group(1)}")
        elif "differently" in reason:
            parts.append("Unlike its peers")
    return " · ".join(["Unusual move", *parts])


def movers(results: list[dict]) -> str:
    rows = sorted(results, key=lambda r: r["change_pct"], reverse=True)
    lo = min(0.0, min(r["change_pct"] for r in rows))
    hi = max(0.0, max(r["change_pct"] for r in rows))
    span = (hi - lo) or 1.0
    neg_w, pos_w = -lo / span * 100, hi / span * 100

    def line(r: dict) -> str:
        c = r["change_pct"]
        neg = f'<div class="bn" style="width:{(-c / -lo * 100) if c < 0 and lo else 0:.1f}%"></div>'
        pos = f'<div class="bp" style="width:{(c / hi * 100) if c > 0 and hi else 0:.1f}%"></div>'
        risk = escape(str(r.get("risk", "")))
        return (
            f'<div class="nv-mv"><span class="t">{escape(r["ticker"])}</span>'
            f'<div class="bars"><div class="neg" style="width:{neg_w:.1f}%">{neg}</div>'
            f'<div class="zero"></div><div class="pos" style="width:{pos_w:.1f}%">{pos}</div></div>'
            f'<span class="p" style="color:{tone(c)}">{pct(c)}</span>'
            f'<span class="r"><span class="nv-tag {risk}">{risk}</span></span></div>'
        )

    body = []
    for r in rows:
        if r.get("unusual"):
            body.append(f'<div class="nv-hot">{line(r)}<div class="why">{escape(_short_reason(r))}</div></div>')
        else:
            body.append(line(r))
    return (
        f'<div class="nv-row"><span class="nv-h2">Today&#39;s movers</span>'
        f'<span class="nv-meta">Daily change · all {len(rows)} stocks</span></div>'
        f'<div style="margin-top:14px">{"".join(body)}</div>'
    )


def risk(results: list[dict], focus: str | None) -> str:
    colors = {"High": LOSS, "Medium": MEDIUM, "Low": GAIN}
    lanes = []
    for level in ("High", "Medium", "Low"):
        tickers = [r["ticker"] for r in results if r.get("risk") == level]
        chips = "".join(
            f'<span class="nv-chip{" focus" if t == focus else ""}">{escape(t)}</span>' for t in tickers
        ) or '<span class="nv-meta">None</span>'
        count = f"{len(tickers)} stock{'s' if len(tickers) != 1 else ''}"
        head = (f'<div class="nv-row"><span class="name" style="color:{colors[level]}">{level}</span>'
                f'<span class="nv-meta">{count}</span></div>')
        if len(tickers) > 5:
            lanes.append(
                f'<div class="nv-lane"><details class="nv-more"><summary>{head}'
                f'<div class="nv-meta" style="margin-top:2px">{escape(", ".join(tickers))} · show</div>'
                f'</summary><div class="nv-chips">{chips}</div></details></div>'
            )
        else:
            lanes.append(f'<div class="nv-lane">{head}<div class="nv-chips">{chips}</div></div>')
    return f'<div class="nv-h2">Risk</div><div class="nv-meta">Based on volatility and drawdown</div>{"".join(lanes)}'


def alerts(items: list[dict]) -> str:
    if not items:
        return ('<div style="padding:16px 20px"><div class="nv-h2">Monitoring alerts</div>'
                '<div class="nv-meta" style="margin-top:6px">Nova monitored this report and found no alert '
                'conditions.</div></div>')
    ordered = sorted(items, key=lambda a: a.get("alert_type") != "unusual_movement")
    rows = []
    for i, a in enumerate(ordered):
        unusual = a.get("alert_type") == "unusual_movement"
        title = f'{escape(a["ticker"])} · {"Unusual movement" if unusual else "Classified High risk"}'
        weight = "600" if unusual else "400"
        rows.append(
            f'<details class="{"unusual" if unusual else ""}"{" open" if i == 0 and unusual else ""}>'
            f'<summary><span style="font-weight:{weight}">{title}</span></summary>'
            f'<div class="body">{escape(a["message"])}</div></details>'
        )
    return (
        f'<div class="nv-row" style="padding:16px 20px 12px"><span class="nv-h2">Monitoring alerts · {len(items)}'
        f'</span><span class="nv-meta">Auto-generated</span></div><div class="nv-alerts">{"".join(rows)}</div>'
    )


def source_cards(selected: str) -> str:
    cards = [
        ("Demo data", "Synthetic prices for previewing the dashboard. Not real market information."),
        ("Upload CSV", "Your own price history. Needs date, ticker and close; adjusted close preferred, volume optional."),
        ("Yahoo Finance", "Adjusted daily history for the tickers you choose. Needs an internet connection."),
    ]
    html = "".join(
        f'<div class="c{" on" if name == selected else ""}"><b>{name}</b><span>{text}</span></div>'
        for name, text in cards
    )
    return f'<div class="nv-src">{html}</div>'


def skeleton(label: str = "") -> str:
    bar = lambda w, h: f'<div class="b" style="width:{w};height:{h}px;margin-bottom:10px"></div>'  # noqa: E731
    caption = f'<div class="nv-meta" style="margin-bottom:12px">{escape(label)}</div>' if label else ""
    return (
        f'<div class="nv-skel">{caption}<div style="display:flex;gap:40px;margin-bottom:18px">'
        + "".join(bar("90px", 44) for _ in range(5))
        + '</div><div style="display:flex;gap:20px"><div style="flex:1">'
        + "".join(bar(f"{w}%", 18) for w in (82, 64, 51, 40, 30, 22))
        + f'</div><div style="width:32%">{bar("100%", 70)}{bar("100%", 110)}</div></div></div>'
    )


def tools_used(tools: Iterable[str], mode: str | None = None) -> str:
    tools = list(tools)
    labels = "".join(f"<div>{escape(TOOL_LABELS.get(t, t))}</div>" for t in tools) or "<div>None</div>"
    mode_txt = f" · {escape(mode.capitalize())}" if mode else ""
    return (f'<details class="nv-tools"><summary>Tools used · {len(tools)}{mode_txt}</summary>'
            f'<div style="margin-top:6px;line-height:20px">{labels}</div></details>')


def footer() -> str:
    return (
        '<div class="nv-foot"><b>Educational use only. Not investment advice.</b>'
        '<p>Demo data is synthetic. Uploaded data depends on its provider, and Yahoo Finance availability and '
        'terms may change. Historical indicators are descriptive, not forecasts.</p></div>'
    )
