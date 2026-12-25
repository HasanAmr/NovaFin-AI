"""Streamlit interface for the Nova stock-market analysis project (Analyst workbench layout)."""
from __future__ import annotations

import re
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import dashboard
import reasoning_agent
import stock_analysis
import ui

st.set_page_config(
    page_title="Nova Market Monitor", page_icon="📈", layout="wide", initial_sidebar_state="collapsed"
)
dashboard.initialize_database()
st.html(ui.CSS)

SOURCES = ["Demo data", "Upload CSV", "Yahoo Finance"]
PERIODS = ["3mo", "6mo", "1y", "2y", "5y"]
DEFAULT_SYMBOLS = "AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA"

for key, value in {
    "report": None, "report_id": None, "prices": None, "source": None,
    "load_error": None, "last_mode": None,
}.items():
    st.session_state.setdefault(key, value)


# ----------------------------------------------------------------------------- actions

def load_and_analyze(mode: str, uploaded_file=None, default_ticker: str = "AAPL",
                     symbols: list[str] | None = None, period: str = "1y") -> None:
    """Load prices, analyze them, persist the report and alerts, and make it current."""
    if mode == "Demo data":
        prices = stock_analysis.make_sample_data()
        selected_source = "Simulated demo"
    elif mode == "Upload CSV":
        if uploaded_file is None:
            raise ValueError("Choose a CSV file first.")
        prices = dashboard.normalize_market_data(pd.read_csv(uploaded_file), default_ticker=default_ticker)
        selected_source = f"CSV upload: {uploaded_file.name}"
    else:
        symbols = symbols or []
        if not symbols:
            raise ValueError("Enter at least one ticker symbol.")
        prices = dashboard.fetch_yahoo_history(symbols, period)
        selected_source = f"Yahoo Finance ({period})"
    report = stock_analysis.analyze_market(prices)
    report_id = dashboard.save_report(report, selected_source)
    dashboard.save_autonomous_alerts(report_id, report)
    st.session_state.update(
        report=report, report_id=report_id, prices=prices, source=selected_source,
        last_answer=None, last_mode=None, load_error=None,
    )


def open_saved(report_id: int, label: str) -> None:
    loaded = dashboard.load_report(report_id)
    if loaded:
        st.session_state.update(
            report=loaded, report_id=report_id, prices=None,
            source=label.split(" · ", 2)[-1], last_answer=None, last_mode=None, load_error=None,
        )


def reload_args(source: str | None, report: dict) -> dict | None:
    """How to re-fetch an archived report's prices, if the source allows it."""
    if not source:
        return None
    if source.startswith("Simulated demo"):
        return {"mode": "Demo data"}
    match = re.match(r"Yahoo Finance \((\w+)\)", source)
    if match:
        tickers = [row["ticker"] for row in report.get("results", [])]
        return {"mode": "Yahoo Finance", "symbols": tickers, "period": match.group(1)}
    return None


def ask(question: str, report: dict) -> None:
    question = question.strip()
    if not question:
        return
    agent = reasoning_agent.MarketReasoningAgent()
    memory = dashboard.recent_queries_for_report(st.session_state.report_id, limit=8)
    response = agent.answer(question, report, conversation_history=memory)
    dashboard.save_query(question, response.answer, st.session_state.report_id, tools_used=response.tools_used)
    st.session_state.last_answer = (question, response.answer, response.tools_used, response.mode)
    st.session_state.last_mode = response.mode


# ----------------------------------------------------------------------------- top bar

saved = dashboard.recent_reports(limit=10)
report_labels = {
    item["id"]: f"#{item['id']} · {item['as_of'] or 'No date'} · {item['source']}" for item in saved
}

with st.container(key="topbar"):
    brand_col, pick_col, open_col = st.columns([3.2, 2.2, 0.55], vertical_alignment="center")
    brand_col.html(ui.brand(st.session_state.report is not None))
    if saved:
        current = st.session_state.report_id if st.session_state.report_id in report_labels else None
        picked = pick_col.selectbox(
            "Saved reports", options=list(report_labels), format_func=report_labels.get,
            index=list(report_labels).index(current) if current else 0, label_visibility="collapsed",
        )
        if open_col.button("Open", use_container_width=True, help="Open the selected saved report"):
            open_saved(picked, report_labels[picked])
            st.rerun()
    else:
        pick_col.html('<div class="nv-status">Reports appear here after the first analysis.</div>')

# ----------------------------------------------------------------------------- source strip

report = st.session_state.report
with st.container(key="strip"):
    mode_col, button_col, status_col = st.columns([2.3, 1.2, 3.5], vertical_alignment="center")
    source_mode = mode_col.segmented_control(
        "Data source", SOURCES, default="Demo data", key="source_mode", label_visibility="collapsed",
        help="Demo prices are synthetic. Yahoo Finance downloads adjusted daily history via yfinance.",
    ) or "Demo data"
    run_analysis = button_col.button("Load data and analyze", key="load_btn", use_container_width=True)
    if report is not None:
        status = f"As of {report.get('as_of') or 'N/A'} · Source: {st.session_state.source or 'saved report'}"
    else:
        status = "No report loaded"
    status_col.html(f'<div class="nv-status">{escape(status)}</div>')

uploaded_file, default_ticker, symbols_text, period = None, "AAPL", DEFAULT_SYMBOLS, "1y"
if source_mode == "Upload CSV":
    with st.container(key="setup"):
        file_col, ticker_col = st.columns([2, 1])
        uploaded_file = file_col.file_uploader("Price history CSV", type=["csv"])
        default_ticker = ticker_col.text_input("Default ticker (only if CSV has no ticker column)", value="AAPL")
        ticker_col.caption("Required: date, ticker, close. Adjusted close is preferred; volume is optional.")
elif source_mode == "Yahoo Finance":
    with st.container(key="setup"):
        symbols_col, period_col = st.columns([2, 1])
        symbols_text = symbols_col.text_input("Ticker symbols", value=DEFAULT_SYMBOLS)
        period = period_col.segmented_control("History window", PERIODS, default="1y") or "1y"
        st.caption("Requires an internet connection. Data is retrieved from Yahoo Finance.")

if st.session_state.load_error:
    st.error(st.session_state.load_error)

# ----------------------------------------------------------------------------- layout

main_col, nova_col = st.columns([2.85, 1], gap="large")


def render_empty() -> None:
    st.html(
        '<div class="nv-h1" style="font-size:24px;line-height:32px">Load market data to start a report</div>'
        '<p class="nv-lede" style="margin-top:6px">Nova reviews performance, historical risk, unusual '
        'activity, and saved conversations. Pick a source above, then choose '
        '<b>Load data and analyze</b>. Start with Demo data to preview the dashboard.</p>'
        + ui.source_cards(source_mode)
    )
    if saved:
        st.html('<div class="nv-h2">Or open a recent report</div>')
        with st.container(key="panel_recent"):
            for item in saved[:4]:
                label_col, button_col = st.columns([5, 1], vertical_alignment="center")
                label_col.html(
                    f'<div style="font-size:13px;color:#EDF3F7">#{item["id"]} · '
                    f'{escape(str(item["as_of"] or "No date"))} · {escape(item["source"])}</div>'
                )
                if button_col.button("Open", key=f"open_{item['id']}", use_container_width=True):
                    open_saved(item["id"], report_labels[item["id"]])
                    st.rerun()
    st.html(ui.skeleton("Your report will show summary figures, today's movers and risk here."))


def render_price_chart(prices: pd.DataFrame, focus: str | None) -> None:
    tickers = sorted(prices["ticker"].astype(str).unique())
    defaults = tickers[:6]
    if focus in tickers and focus not in defaults:
        defaults = [focus, *tickers[:5]]
    first, last = prices["date"].min(), prices["date"].max()
    st.html(
        f'<div id="prices" class="nv-row"><span class="nv-h2">Adjusted closing price</span>'
        f'<span class="nv-meta">{pd.Timestamp(first):%b %Y} – {pd.Timestamp(last):%b %Y}</span></div>'
    )
    chosen = st.pills("Stocks to chart", tickers, selection_mode="multi", default=defaults,
                      label_visibility="collapsed")
    if not chosen:
        st.caption("Select one or more tickers to display the price chart.")
        return
    data = prices[prices["ticker"].isin(chosen)][["date", "ticker", "close"]].copy()
    data["date"] = pd.to_datetime(data["date"])
    muted = ["#7C8FB8", "#6FA3A0", "#9AA7C7", "#5C8DAE", "#8A9BAA", "#B4BED6", "#86B2CC", "#8EC0BD"]
    palette = [ui.ACCENT if t == focus else muted[i % len(muted)] for i, t in enumerate(chosen)]
    color = alt.Color("ticker:N", legend=None, scale=alt.Scale(domain=list(chosen), range=palette))
    base = alt.Chart(data).encode(
        x=alt.X("date:T", title=None, axis=alt.Axis(format="%b", grid=False, labelColor=ui.INK_2,
                                                     domainColor=ui.RULE, tickColor=ui.RULE)),
        y=alt.Y("close:Q", title=None, scale=alt.Scale(zero=False),
                axis=alt.Axis(gridColor=ui.RULE, labelColor=ui.INK_2, domain=False, ticks=False)),
    )
    lines = base.mark_line().encode(
        color=color,
        strokeWidth=alt.condition(alt.datum.ticker == (focus or ""), alt.value(3), alt.value(1.6)),
    )
    hover = alt.selection_point(fields=["date"], nearest=True, on="pointerover", empty=False, clear="pointerout")
    rule = base.mark_rule(color="#4A5A67", strokeDash=[4, 4]).encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("date:T", title="Date"), alt.Tooltip("ticker:N", title="Ticker"),
                 alt.Tooltip("close:Q", title="Close", format=".2f")],
    ).add_params(hover)
    points = base.mark_circle(size=40).encode(color=color, opacity=alt.condition(hover, alt.value(1), alt.value(0)))
    ends = data.sort_values("date").groupby("ticker").tail(1)
    labels = alt.Chart(ends).mark_text(align="left", dx=8, fontSize=11, fontWeight=500, font="Instrument Sans, sans-serif").encode(
        x="date:T", y="close:Q", text="ticker:N", color=color,
    )
    chart = (
        alt.layer(lines, rule, points, labels)
        .properties(height=320, padding={"left": 4, "right": 64, "top": 8, "bottom": 4})
        .configure(background="transparent", font="Instrument Sans, sans-serif")
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, use_container_width=True, theme=None)


def render_table(report: dict, focus: str | None) -> None:
    table = stock_analysis.to_table(report)
    header_col, download_col = st.columns([4, 1], vertical_alignment="center")
    header_col.html('<div id="performance" class="nv-h2">Performance and risk</div>')
    if table.empty:
        st.caption("No rows to show.")
        return
    download_col.download_button(
        "Download CSV", table.to_csv(index=False).encode(), file_name=f"nova_report_{report.get('as_of')}.csv",
        mime="text/csv", use_container_width=True,
    )
    view = table[["ticker", "close", "change_pct", "volatility_pct", "max_drawdown_pct", "risk",
                  "confidence_score"]]

    def highlight(row: pd.Series) -> list[str]:
        on = row["ticker"] == focus
        return ["background-color:#1D3445; font-weight:600" if on else "" for _ in row]

    def change_color(value: float) -> str:
        return f"color:{ui.tone(value)}"

    styled = view.style.apply(highlight, axis=1).map(change_color, subset=["change_pct"])
    st.dataframe(
        styled, use_container_width=True, hide_index=True, row_height=34, height=min(34 * (len(view) + 1) + 3, 547),
        column_config={
            "ticker": st.column_config.TextColumn("Ticker"),
            "close": st.column_config.NumberColumn("Close", format="%.2f"),
            "change_pct": st.column_config.NumberColumn("Daily change", format="%+.2f%%"),
            "volatility_pct": st.column_config.NumberColumn("Volatility", format="%.2f%%"),
            "max_drawdown_pct": st.column_config.NumberColumn("Max drawdown", format="%.2f%%"),
            "risk": st.column_config.TextColumn("Risk"),
            "confidence_score": st.column_config.ProgressColumn("Data confidence", min_value=0, max_value=100,
                                                                format="%d"),
        },
    )
    skipped = report.get("skipped", [])
    if skipped:
        st.warning("Skipped for insufficient history: " + "; ".join(
            f"{item['ticker']} ({item['reason']})" for item in skipped
        ))


def render_report(report: dict) -> str | None:
    """Render the loaded report. Returns the focused ticker (used by Nova's context chip)."""
    prices = st.session_state.prices
    archived = prices is None
    if archived:
        args = reload_args(st.session_state.source, report)
        banner_col, reload_col = st.columns([4, 1.2], vertical_alignment="center")
        banner_col.html(
            f'<div class="nv-banner">Viewing saved report #{st.session_state.report_id} · '
            f'{escape(st.session_state.source or "saved report")} · as of {escape(str(report.get("as_of")))}</div>'
        )
        if args and reload_col.button("Reload with fresh data", use_container_width=True, key="reload_top"):
            st.session_state.reload_request = args

    results = [
        row for row in report.get("results", [])
        if not report.get("as_of") or row.get("date") == report.get("as_of")
    ]
    if not results:
        st.warning("No stocks had enough valid history for analysis. Check the input data and required columns.")
        return None

    summary = report.get("summary", {})
    best = max(results, key=lambda row: row["change_pct"])
    worst = min(results, key=lambda row: row["change_pct"])
    unusual = sorted((r for r in results if r.get("unusual")), key=lambda r: abs(r["change_pct"]), reverse=True)
    focus = unusual[0]["ticker"] if unusual else worst["ticker"]

    st.html(ui.metrics(summary, summary.get("analyzed", len(report.get("results", []))), best, worst)
            + ui.lede(results, worst))

    movers_col, side_col = st.columns([1.75, 1], gap="medium")
    with movers_col, st.container(key="panel_movers"):
        st.html(ui.movers(results))
    with side_col:
        with st.container(key="panel_risk"):
            st.html(ui.risk(results, focus))
        with st.container(key="panel_alerts"):
            st.html(ui.alerts(dashboard.recent_alerts(report_id=st.session_state.report_id, limit=20)))

    with st.container(key="panel_prices"):
        if not archived and not prices.empty:
            render_price_chart(prices, focus)
        else:
            st.html(
                '<div id="prices" class="nv-h2">Adjusted closing price</div>'
                '<div class="nv-empty-chart" style="margin-top:12px">Price history isn&#39;t stored in saved '
                'reports. Load the data again to see the chart.</div>'
            )
            args = reload_args(st.session_state.source, report)
            if args and st.button(f"Reload {st.session_state.source}", key="reload_chart"):
                st.session_state.reload_request = args

    with st.container(key="panel_table"):
        render_table(report, focus)
    return focus


with main_col:
    reload_request = st.session_state.pop("reload_request", None)
    if run_analysis or reload_request:
        holder = st.empty()
        holder.html(ui.skeleton("Loading market history and calculating risk…"))
        try:
            with st.spinner("Loading market history and calculating risk…"):
                if reload_request:
                    load_and_analyze(**reload_request)
                else:
                    load_and_analyze(
                        source_mode, uploaded_file=uploaded_file, default_ticker=default_ticker,
                        symbols=[s.strip() for s in symbols_text.split(",") if s.strip()], period=period,
                    )
            st.toast("Analysis saved to report history.")
        except Exception as error:  # surfaced to the user in the strip
            st.session_state.load_error = str(error)
        holder.empty()
        st.rerun()

    focus_ticker = None
    if report is None:
        render_empty()
    else:
        focus_ticker = render_report(report)
    st.html(ui.footer())

    # A reload requested from the report body runs on the next pass.
    if st.session_state.get("reload_request"):
        st.rerun()


# ----------------------------------------------------------------------------- Nova dock

with nova_col, st.container(key="nova_dock"):
    report = st.session_state.report
    context = (f'<span class="nv-ctx">Context: {escape(focus_ticker)}</span>' if focus_ticker else "")
    sub = f"About report #{st.session_state.report_id} · {report.get('as_of')}" if report else "No report loaded"
    st.html(f'<div class="nv-row"><div><div class="nv-h2">Ask Nova</div><div class="nv-meta">{escape(sub)}'
            f'</div></div>{context}</div>')

    if report is None:
        st.html('<p class="nv-lede" style="font-size:14px;margin-top:8px">Load a report to ask Nova about it. '
                'Nova answers questions about stocks, risk, movers and comparisons in the report.</p>')
        for example in ("Why was NVDA's move unusual?", "Which stocks had the highest risk?"):
            st.button(example, disabled=True, key=f"suggest_disabled_{example}")
        st.text_input("Question", placeholder="Ask about this report", disabled=True, label_visibility="collapsed")
    else:
        agent = reasoning_agent.MarketReasoningAgent()
        history = dashboard.recent_queries_for_report(st.session_state.report_id, limit=8)
        if not history:
            st.html('<p class="nv-meta" style="font-size:13px;line-height:20px;margin:10px 0">Nova routes questions '
                    'to stock, risk, mover, comparison, and (for ‘why’ questions) headline tools. Headlines are '
                    'context, not proof of cause.</p>')
        shown = list(reversed(history[:3]))
        for index, item in enumerate(shown):
            st.html(f'<div class="nv-user"><span>{escape(item["question"])}</span></div>')
            with st.container(key=f"nova_ans_{item['id']}"):
                st.html('<div class="nv-who">Nova</div>')
                st.markdown(item["answer"])
                mode = st.session_state.last_mode if index == len(shown) - 1 else None
                if item.get("tools_used") or mode:
                    st.html(ui.tools_used(item.get("tools_used", []), mode))
        if len(history) > 3:
            with st.expander(f"Earlier questions · {len(history) - 3}"):
                for item in history[3:]:
                    st.markdown(f"**{item['question']}**")
                    st.write(item["answer"])
                    st.caption(item["created_at"])

        suggestion = None
        focus_q = f"Why is {focus_ticker} flagged?" if focus_ticker else "Why did stocks move today?"
        for i, text in enumerate((focus_q, "Which stocks had the highest risk?")):
            if st.button(text, key=f"suggest_{i}"):
                suggestion = text

        with st.form("market-chat", clear_on_submit=True, border=False):
            question = st.text_input("Question", placeholder="Ask about this report", label_visibility="collapsed")
            submitted = st.form_submit_button("Ask", type="primary", use_container_width=True)
        if submitted or suggestion:
            with st.spinner("Nova is reading the report…"):
                ask(suggestion or question, report)
            st.rerun()

        if agent.provider == "gemini":
            note = ("Gemini is enabled. Your question and report evidence are sent to Google; "
                    "free-tier limits and data-use terms apply.")
        elif agent.provider == "openai":
            note = "OpenAI is enabled. Your question and report evidence are sent to OpenAI; usage may incur charges."
        else:
            note = "Local tool-based reasoning is active. Set GEMINI_API_KEY or OPENAI_API_KEY for model wording."
        st.caption(note)
