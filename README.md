# Nifty 100 Financial Intelligence

Interactive dashboard and curated CSV dataset for analyzing Nifty 100 company fundamentals, health scores, sectors, profitability, growth, cash-flow strength, and trend signals.

## Features

- Company search by name or symbol
- Sector and health-label filters
- Top-company ranking by overall financial score
- Company detail panel with ROE, ROCE, growth, cash-flow, and summary data
- Sector score leaderboard
- Health-label distribution
- No external runtime dependencies

## Run Locally

```bash
npm start
```

Open:

```text
http://localhost:4000
```

## Data

Cleaned datasets live in `data/clean`:

- `dim_company.csv`
- `dim_sector.csv`
- `dim_health_label.csv`
- `fact_ml_scores.csv`
- `fact_analysis.csv`
- `fact_profit_loss.csv`
- `fact_balance_sheet.csv`
- `fact_cash_flow.csv`
- `fact_documents.csv`
- `fact_pros_cons.csv`

Raw source CSVs live in `data/raw`.

## Project Structure

```text
public/       Dashboard UI
data/raw/     Original CSV exports
data/clean/   Clean analytical CSV tables
server.js     Small static file server
```
