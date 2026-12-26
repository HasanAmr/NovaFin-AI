# NovaFin-AI

NovaFin-AI is an educational stock-market monitoring dashboard built with Python and Streamlit. It collects market prices, calculates performance and risk indicators, displays charts and tables, stores reports in SQLite, and lets users ask Nova questions about the loaded report.

> NovaFin-AI is for education and research. It is not financial advice and does not predict or guarantee investment results.

## What NovaFin-AI does

- Loads demo market data, a CSV file, or Yahoo Finance data.
- Calculates daily price changes, historical volatility, and maximum drawdown.
- Classifies stocks as High, Medium, or Low historical risk.
- Shows gainers, losers, unusual movements, charts, and risk tables.
- Generates monitoring alerts for high-risk and unusual stocks.
- Provides an Ask Nova chat interface for market questions.
- Stores reports, questions, answers, and alerts in a local SQLite database.
- Can optionally use Gemini, OpenAI, Groq, or another OpenAI-compatible provider for answer wording. Without an API provider, Nova uses its local analysis tools.

## First-time setup on Windows

### 1. Install Python

Install Python 3.11 or newer from:

<https://www.python.org/downloads/>

During installation, enable **Add Python to PATH**.

To check that Python is installed, open PowerShell and run:

```powershell
python --version
```

### 2. Download the project

If you use Git, open PowerShell and run:

```powershell
cd "$HOME\Documents"
git clone https://github.com/HasanAmr/NovaFin-AI.git
cd NovaFin-AI
```

If you downloaded the project as a ZIP file, extract it and open PowerShell in the extracted folder. You must be in the folder that contains `app.py` and `requirements.txt`.

Check the folder with:

```powershell
Get-ChildItem
```

You should see files such as `app.py`, `dashboard.py`, and `requirements.txt`.

### 3. Create a virtual environment

Run this once from the project root:

```powershell
python -m venv .venv
```

A virtual environment keeps NovaFin's packages separate from your other Python projects.

### 4. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run PowerShell as your normal user and execute:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

This may take a few minutes.

### 6. Start NovaFin-AI

```powershell
python -m streamlit run app.py
```

A browser window should open automatically. If it does not, open:

<http://localhost:8501>

Keep the PowerShell window open while using the application. To stop NovaFin, press `Ctrl+C` in that window.

## Running NovaFin again later

Open PowerShell and run:

```powershell
cd "C:\path\to\NovaFin-AI"
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

Replace `C:\path\to\NovaFin-AI` with the actual folder location.

You do not need to recreate the virtual environment or reinstall packages every time.

## Using the dashboard

1. Choose **Demo data** for the fastest first test.
2. Click **Load data and analyze**.
3. Review the market overview, movers, risk groups, alerts, charts, and table.
4. Ask Nova questions such as:
   - `Which stocks have the highest risk?`
   - `What were the top gainers and losers?`
   - `Compare MSFT and NVDA`
   - `Which stocks had unusual movements?`
5. Use **Upload CSV** if you have your own price history.
6. Use **Yahoo Finance** for online market history. This requires an internet connection and may be slower or temporarily unavailable.

### CSV format

A CSV file should contain at least:

```text
date,ticker,close
2026-01-01,AAPL,250.00
2026-01-02,AAPL,252.00
```

Accepted alternatives include `symbol` for `ticker`, and `adj_close` or `adjusted_close` for `close`. `volume` is optional.

## Optional AI providers

The dashboard works without an API key. Local analysis does not require Gemini, OpenAI, or Groq.

### Groq

1. Create a key at <https://console.groq.com/keys>.
2. Start a new PowerShell session.
3. Set the variables before launching Streamlit:

```powershell
$env:OPENAI_API_KEY = "gsk_YOUR_GROQ_KEY"
$env:OPENAI_BASE_URL = "https://api.groq.com/openai/v1"
$env:NOVA_LLM_MODEL = "llama-3.1-8b-instant"
python -m streamlit run app.py
```

### Gemini

```powershell
$env:GEMINI_API_KEY = "YOUR_GEMINI_KEY"
python -m streamlit run app.py
```

Do not commit API keys to GitHub or paste them into chat. Free provider quotas can be limited. If a provider is unavailable, Nova can use its local fallback analysis.

## SQLite database

Nova automatically creates `nova_market.sqlite3` beside `app.py` after the first report is saved. It stores local report history, questions, answers, and alerts.

The database is local and is not uploaded to GitHub. To clear saved history, stop the app and delete `nova_market.sqlite3`. It will be recreated the next time Nova runs.

## Running tests

From the project root with the virtual environment active:

```powershell
python -m unittest test_data_collection.py test_reasoning_agent.py test_dashboard.py test_evaluation.py test_stock_analysis.py
```

A successful run ends with:

```text
OK
```

## Project files

- `app.py` - Streamlit user interface.
- `dashboard.py` - SQLite persistence, report history, and alert integration.
- `data_collection.py` - CSV cleaning, Yahoo Finance collection, and news retrieval.
- `stock_analysis.py` - Performance, volatility, drawdown, risk, and unusual-movement analysis.
- `reasoning_agent.py` - Question routing, evidence-based answers, and optional AI wording.
- `orchestrator.py` - Tool schemas and tool execution for market analysis.
- `investment_research.py` - Optional company fundamentals and valuation research.
- `evaluation.py` - Anomaly-detection evaluation metrics.
- `sample_prices.csv` - Example CSV input.
- `test_*.py` - Automated tests.
- `docs/WallStreet_AI_Prototype.ipynb` - Earlier exploratory notebook kept for project demonstration; it is not required to run NovaFin.

## Common problems

### `python` is not recognized

Reinstall Python and enable **Add Python to PATH**, then reopen PowerShell.

### `streamlit` is not recognized

Use the virtual-environment command instead:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### `requirements.txt` cannot be found

You are in the wrong folder. Change to the folder containing both `app.py` and `requirements.txt`.

### The Yahoo Finance loader is slow

Use **Demo data** to test the application immediately, or reduce the number of Yahoo Finance tickers and select a shorter history period.

### Nova shows a local response

This means the optional AI provider is unavailable, rate-limited, or not configured. The local response is expected and uses Nova's deterministic analysis tools. You can continue using the dashboard without an API key.
